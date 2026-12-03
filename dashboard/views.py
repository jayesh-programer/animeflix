from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import User
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import WatchHistory
from catalog.models import Anime, Episode, Genre
from catalog.services.anilist import fetch_anilist_by_id, import_anilist_item, search_anilist_api
from .forms import AnimeForm, EpisodeForm, GenreForm


def staff_required(view_func):
    return user_passes_test(lambda u: u.is_authenticated and u.is_staff, login_url='/accounts/login/')(view_func)


@staff_required
def dashboard_home(request):
    total_anime = Anime.objects.count()
    total_episodes = Episode.objects.count()
    total_users = User.objects.count()
    total_views = Episode.objects.aggregate(total=Sum('views_count'))['total'] or 0
    featured_animes = Anime.objects.filter(is_featured=True).order_by('featured_order', '-trending_score')
    recent_animes = Anime.objects.prefetch_related('genres').order_by('-updated_at')[:12]

    return render(
        request,
        'dashboard/index.html',
        {
            'total_anime': total_anime,
            'total_episodes': total_episodes,
            'total_users': total_users,
            'total_views': total_views,
            'featured_animes': featured_animes,
            'recent_animes': recent_animes,
            'active_tab': 'overview',
        },
    )


@staff_required
def anime_list(request):
    q = request.GET.get('q', '').strip()
    qs = Anime.objects.prefetch_related('genres').order_by('-updated_at')
    if q:
        qs = qs.filter(title__icontains=q)
    return render(request, 'dashboard/anime_list.html', {'animes': qs, 'q': q, 'active_tab': 'anime'})


@staff_required
def anime_create(request):
    if request.method == 'POST':
        form = AnimeForm(request.POST, request.FILES)
        if form.is_valid():
            anime = form.save()
            messages.success(request, f'Added "{anime.title}" to catalog.')
            return redirect('dashboard:anime_edit', pk=anime.pk)
    else:
        form = AnimeForm()
    return render(request, 'dashboard/anime_form.html', {'form': form, 'is_new': True, 'active_tab': 'anime'})


@staff_required
def anime_edit(request, pk):
    anime = get_object_or_404(Anime, pk=pk)
    if request.method == 'POST':
        form = AnimeForm(request.POST, request.FILES, instance=anime)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated "{anime.title}".')
            return redirect('dashboard:anime_edit', pk=anime.pk)
    else:
        form = AnimeForm(instance=anime)

    ep_form = EpisodeForm(initial={'episode_number': (anime.episodes.count() + 1)})
    episodes = anime.episodes.all()
    return render(
        request,
        'dashboard/anime_form.html',
        {
            'form': form,
            'anime': anime,
            'episodes': episodes,
            'ep_form': ep_form,
            'is_new': False,
            'active_tab': 'anime',
        },
    )


@staff_required
@require_POST
def anime_delete(request, pk):
    anime = get_object_or_404(Anime, pk=pk)
    title = anime.title
    anime.delete()
    messages.info(request, f'Deleted "{title}".')
    return redirect('dashboard:anime_list')


@staff_required
@require_POST
def anime_toggle_featured(request, pk):
    anime = get_object_or_404(Anime, pk=pk)
    anime.is_featured = not anime.is_featured
    anime.save(update_fields=['is_featured'])
    messages.success(
        request,
        f'"{anime.title}" {"added to" if anime.is_featured else "removed from"} Featured Hero.',
    )
    return redirect(request.META.get('HTTP_REFERER', 'dashboard:featured_manage'))


@staff_required
@require_POST
def episode_add(request, anime_pk):
    anime = get_object_or_404(Anime, pk=anime_pk)
    form = EpisodeForm(request.POST, request.FILES)
    if form.is_valid():
        ep = form.save(commit=False)
        ep.anime = anime
        ep.save()
        messages.success(request, f'Added S{ep.season_number}E{ep.episode_number}: {ep.title}.')
    else:
        messages.error(request, f'Could not add episode: {form.errors.as_text()}')
    return redirect('dashboard:anime_edit', pk=anime.pk)


@staff_required
def episode_edit(request, pk):
    ep = get_object_or_404(Episode, pk=pk)
    if request.method == 'POST':
        form = EpisodeForm(request.POST, request.FILES, instance=ep)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated Episode {ep.episode_number}.')
            return redirect('dashboard:anime_edit', pk=ep.anime.pk)
    else:
        form = EpisodeForm(instance=ep)
    return render(
        request,
        'dashboard/episode_form.html',
        {'form': form, 'episode': ep, 'anime': ep.anime, 'active_tab': 'anime'},
    )


@staff_required
@require_POST
def episode_delete(request, pk):
    ep = get_object_or_404(Episode, pk=pk)
    anime_pk = ep.anime.pk
    ep.delete()
    messages.info(request, 'Episode deleted.')
    return redirect('dashboard:anime_edit', pk=anime_pk)


@staff_required
def genre_manage(request):
    if request.method == 'POST':
        form = GenreForm(request.POST)
        if form.is_valid():
            g = form.save()
            messages.success(request, f'Genre "{g.name}" saved.')
            return redirect('dashboard:genre_manage')
    else:
        form = GenreForm()
    genres = Genre.objects.all()
    return render(
        request,
        'dashboard/genres.html',
        {'genres': genres, 'form': form, 'active_tab': 'genres'},
    )


@staff_required
@require_POST
def genre_delete(request, pk):
    g = get_object_or_404(Genre, pk=pk)
    g.delete()
    messages.info(request, 'Genre deleted.')
    return redirect('dashboard:genre_manage')


@staff_required
def user_manage(request):
    users = User.objects.select_related('profile').order_by('-date_joined')
    return render(request, 'dashboard/users.html', {'users': users, 'active_tab': 'users'})


@staff_required
@require_POST
def user_toggle_status(request, pk):
    target = get_object_or_404(User, pk=pk)
    action = request.POST.get('action')
    if target == request.user:
        messages.warning(request, 'You cannot modify your own active/staff status here.')
        return redirect('dashboard:user_manage')
    if action == 'toggle_active':
        target.is_active = not target.is_active
        target.save(update_fields=['is_active'])
    elif action == 'toggle_staff':
        target.is_staff = not target.is_staff
        target.save(update_fields=['is_staff'])
    messages.success(request, f'Updated permissions for {target.username}.')
    return redirect('dashboard:user_manage')


@staff_required
def featured_manage(request):
    featured = Anime.objects.filter(is_featured=True).order_by('featured_order', '-trending_score')
    candidates = Anime.objects.filter(is_featured=False).order_by('-trending_score', '-popularity')[:30]
    return render(
        request,
        'dashboard/featured.html',
        {'featured': featured, 'candidates': candidates, 'active_tab': 'featured'},
    )


@staff_required
def anilist_import(request):
    query = request.GET.get('q', '').strip()
    results = []
    error = ''
    if query:
        try:
            results = search_anilist_api(query, page=1, per_page=12)
        except Exception as exc:
            error = f'AniList API error: {exc}'

    if request.method == 'POST':
        anilist_id = request.POST.get('anilist_id')
        try:
            media = fetch_anilist_by_id(anilist_id)
            if media:
                anime, _ = import_anilist_item(media, create_episodes=True)
                messages.success(request, f'Imported "{anime.title}" from AniList!')
                return redirect('dashboard:anime_edit', pk=anime.pk)
        except Exception as exc:
            messages.error(request, f'Failed to import from AniList: {exc}')

    existing_ids = set(Anime.objects.exclude(anilist_id__isnull=True).values_list('anilist_id', flat=True))
    return render(
        request,
        'dashboard/anilist_import.html',
        {
            'query': query,
            'results': results,
            'error': error,
            'existing_ids': existing_ids,
            'active_tab': 'anilist',
        },
    )
