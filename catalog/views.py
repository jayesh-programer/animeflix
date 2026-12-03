import json
import random
from collections import defaultdict

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Favorite, WatchHistory, WatchlistItem
from .models import Anime, Character, Episode, Genre


def _get_recommendations(user, exclude_ids=None, limit=12):
    exclude_ids = set(exclude_ids or [])
    qs = Anime.objects.prefetch_related('genres').exclude(id__in=exclude_ids)

    if user.is_authenticated:
        fav_ids = list(Favorite.objects.filter(user=user).values_list('anime_id', flat=True))
        wl_ids = list(WatchlistItem.objects.filter(user=user).values_list('anime_id', flat=True))
        hist_ids = list(WatchHistory.objects.filter(user=user).values_list('anime_id', flat=True))
        seed_ids = set(fav_ids + wl_ids + hist_ids)

        if seed_ids:
            genre_weights = defaultdict(int)
            for g_id in Anime.objects.filter(id__in=seed_ids).values_list('genres__id', flat=True):
                if g_id:
                    genre_weights[g_id] += 1

            candidates = list(qs.exclude(id__in=fav_ids)[:80])
            candidates.sort(
                key=lambda a: (
                    sum(genre_weights.get(g.id, 0) for g in a.genres.all()),
                    float(a.rating),
                    a.popularity,
                ),
                reverse=True,
            )
            if candidates:
                return candidates[:limit]

    return list(qs.order_by('-rating', '-popularity')[:limit])


def home(request):
    featured = list(
        Anime.objects.filter(is_featured=True)
        .prefetch_related('genres')
        .order_by('featured_order', '-trending_score')[:5]
    )
    if not featured:
        featured = list(Anime.objects.prefetch_related('genres').order_by('-trending_score', '-popularity')[:5])

    trending = Anime.objects.prefetch_related('genres').order_by('-trending_score', '-popularity')[:12]
    popular = Anime.objects.prefetch_related('genres').order_by('-popularity', '-rating')[:12]
    recently_added = Anime.objects.prefetch_related('genres').order_by('-release_year', '-created_at')[:12]
    top_rated = Anime.objects.prefetch_related('genres').order_by('-rating', '-popularity')[:12]
    recommended = _get_recommendations(request.user, limit=12)

    continue_watching = []
    if request.user.is_authenticated:
        seen_anime = set()
        histories = (
            WatchHistory.objects.filter(user=request.user)
            .select_related('anime', 'episode')
            .order_by('-last_watched_at')
        )
        for h in histories:
            if h.anime_id not in seen_anime:
                seen_anime.add(h.anime_id)
                continue_watching.append(h)
            if len(continue_watching) >= 10:
                break

    user_fav_ids = set()
    user_wl_ids = set()
    if request.user.is_authenticated:
        user_fav_ids = set(Favorite.objects.filter(user=request.user).values_list('anime_id', flat=True))
        user_wl_ids = set(WatchlistItem.objects.filter(user=request.user).values_list('anime_id', flat=True))

    return render(
        request,
        'catalog/home.html',
        {
            'featured_animes': featured,
            'trending_animes': trending,
            'popular_animes': popular,
            'recently_added_animes': recently_added,
            'top_rated_animes': top_rated,
            'recommended_animes': recommended,
            'continue_watching': continue_watching,
            'user_fav_ids': user_fav_ids,
            'user_wl_ids': user_wl_ids,
        },
    )


def _apply_browse_filters(request, forced_genre=None):
    qs = Anime.objects.prefetch_related('genres').distinct()

    genre_slug = forced_genre.slug if forced_genre else request.GET.get('genre', '').strip()
    year = request.GET.get('year', '').strip()
    min_rating = request.GET.get('rating', '').strip()
    sort = request.GET.get('sort', 'trending').strip()
    q = request.GET.get('q', '').strip()

    if genre_slug:
        qs = qs.filter(genres__slug=genre_slug)
    if year and year.isdigit():
        qs = qs.filter(release_year=int(year))
    if min_rating:
        try:
            qs = qs.filter(rating__gte=float(min_rating))
        except ValueError:
            pass
    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(alternative_title__icontains=q)
            | Q(genres__name__icontains=q)
            | Q(characters__name__icontains=q)
        )

    sort_map = {
        'trending': ('-trending_score', '-popularity'),
        'popular': ('-popularity', '-rating'),
        'rating': ('-rating', '-popularity'),
        'newest': ('-release_year', '-created_at'),
        'title': ('title',),
    }
    qs = qs.order_by(*sort_map.get(sort, ('-trending_score', '-popularity')))
    return qs, {
        'genre': genre_slug,
        'year': year,
        'rating': min_rating,
        'sort': sort,
        'q': q,
    }


def browse(request, slug=None):
    active_genre = None
    if slug:
        active_genre = get_object_or_404(Genre, slug=slug)

    animes, filters = _apply_browse_filters(request, forced_genre=active_genre)
    genres = Genre.objects.annotate(anime_count=Count('animes')).order_by('name')
    years = (
        Anime.objects.values_list('release_year', flat=True)
        .distinct()
        .order_by('-release_year')
    )
    user_fav_ids = set()
    if request.user.is_authenticated:
        user_fav_ids = set(Favorite.objects.filter(user=request.user).values_list('anime_id', flat=True))

    return render(
        request,
        'catalog/browse.html',
        {
            'animes': animes,
            'genres': genres,
            'years': years,
            'active_genre': active_genre,
            'filters': filters,
            'user_fav_ids': user_fav_ids,
        },
    )


def api_filter_anime(request):
    animes, _ = _apply_browse_filters(request)
    results = []
    for a in animes[:60]:
        results.append(
            {
                'id': a.id,
                'title': a.title,
                'alternative_title': a.alternative_title,
                'slug': a.slug,
                'url': a.get_absolute_url(),
                'poster': a.get_poster,
                'release_year': a.release_year,
                'rating': str(a.rating),
                'status': a.get_status_display(),
                'total_episodes': a.total_episodes,
                'genres': [g.name for g in a.genres.all()[:3]],
            }
        )
    return JsonResponse({'count': len(results), 'results': results})


def anime_detail(request, slug):
    anime = get_object_or_404(Anime.objects.prefetch_related('genres', 'characters', 'episodes'), slug=slug)
    episodes = anime.episodes.all()
    characters = anime.characters.all()

    genre_ids = list(anime.genres.values_list('id', flat=True))
    related_animes = (
        Anime.objects.filter(genres__in=genre_ids)
        .exclude(id=anime.id)
        .prefetch_related('genres')
        .distinct()
        .order_by('-rating', '-popularity')[:8]
    )

    is_favorited = False
    watchlist_item = None
    episode_progress = {}
    last_watched_ep = None

    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(user=request.user, anime=anime).exists()
        watchlist_item = WatchlistItem.objects.filter(user=request.user, anime=anime).first()
        histories = WatchHistory.objects.filter(user=request.user, anime=anime).order_by('-last_watched_at')
        for h in histories:
            episode_progress[h.episode_id] = h.progress_percent
            if not last_watched_ep:
                last_watched_ep = h.episode

    watch_target = last_watched_ep or anime.first_available_episode

    return render(
        request,
        'catalog/anime_detail.html',
        {
            'anime': anime,
            'episodes': episodes,
            'characters': characters,
            'related_animes': related_animes,
            'is_favorited': is_favorited,
            'watchlist_item': watchlist_item,
            'episode_progress': episode_progress,
            'watch_target': watch_target,
        },
    )


def watch_episode(request, slug, season=1, episode=1):
    anime = get_object_or_404(Anime.objects.prefetch_related('genres', 'episodes'), slug=slug)
    all_episodes = list(anime.episodes.all())

    if not all_episodes:
        return render(
            request,
            'catalog/watch.html',
            {
                'anime': anime,
                'episode': None,
                'all_episodes': [],
                'next_episode': None,
                'prev_episode': None,
                'resume_seconds': 0,
            },
        )

    current_ep = (
        anime.episodes.filter(season_number=season, episode_number=episode).first()
        or anime.episodes.first()
    )

    if current_ep:
        Episode.objects.filter(pk=current_ep.pk).update(views_count=current_ep.views_count + 1)

    idx = next((i for i, e in enumerate(all_episodes) if e.id == current_ep.id), 0)
    prev_ep = all_episodes[idx - 1] if idx > 0 else None
    next_ep = all_episodes[idx + 1] if idx + 1 < len(all_episodes) else None

    resume_seconds = 0
    is_favorited = False
    watchlist_item = None
    if request.user.is_authenticated and current_ep:
        hist = WatchHistory.objects.filter(user=request.user, episode=current_ep).first()
        if hist and not hist.completed:
            resume_seconds = hist.progress_seconds
        is_favorited = Favorite.objects.filter(user=request.user, anime=anime).exists()
        watchlist_item = WatchlistItem.objects.filter(user=request.user, anime=anime).first()

    related_animes = _get_recommendations(request.user, exclude_ids=[anime.id], limit=6)

    return render(
        request,
        'catalog/watch.html',
        {
            'anime': anime,
            'episode': current_ep,
            'all_episodes': all_episodes,
            'prev_episode': prev_ep,
            'next_episode': next_ep,
            'resume_seconds': resume_seconds,
            'is_favorited': is_favorited,
            'watchlist_item': watchlist_item,
            'related_animes': related_animes,
        },
    )


def search_page(request):
    query = request.GET.get('q', '').strip()
    animes = []
    matched_characters = []
    if query:
        q_filter = (
            Q(title__icontains=query)
            | Q(alternative_title__icontains=query)
            | Q(genres__name__icontains=query)
            | Q(characters__name__icontains=query)
            | Q(characters__native_name__icontains=query)
            | Q(studio__icontains=query)
        )
        if query.isdigit() and len(query) == 4:
            q_filter |= Q(release_year=int(query))
        animes = Anime.objects.filter(q_filter).prefetch_related('genres').distinct().order_by('-popularity')
        matched_characters = Character.objects.filter(
            Q(name__icontains=query) | Q(native_name__icontains=query)
        ).select_related('anime')[:12]

    return render(
        request,
        'catalog/search.html',
        {
            'query': query,
            'animes': animes,
            'matched_characters': matched_characters,
        },
    )


def api_search(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 1:
        return JsonResponse({'results': []})

    q_filter = (
        Q(title__icontains=query)
        | Q(alternative_title__icontains=query)
        | Q(genres__name__icontains=query)
        | Q(characters__name__icontains=query)
        | Q(characters__native_name__icontains=query)
    )
    if query.isdigit() and len(query) == 4:
        q_filter |= Q(release_year=int(query))

    animes = (
        Anime.objects.filter(q_filter)
        .prefetch_related('genres', 'characters')
        .distinct()
        .order_by('-popularity')[:8]
    )
    results = []
    q_low = query.lower()
    for a in animes:
        matched_by = 'Title'
        if any(q_low in c.name.lower() or q_low in c.native_name.lower() for c in a.characters.all()):
            char = next(
                (c.name for c in a.characters.all() if q_low in c.name.lower() or q_low in c.native_name.lower()),
                '',
            )
            matched_by = f'Character: {char}'
        elif any(q_low in g.name.lower() for g in a.genres.all()):
            matched_by = 'Genre'
        elif query.isdigit() and str(a.release_year) == query:
            matched_by = f'Year: {a.release_year}'

        results.append(
            {
                'id': a.id,
                'title': a.title,
                'alternative_title': a.alternative_title,
                'url': a.get_absolute_url(),
                'poster': a.get_poster,
                'year': a.release_year,
                'rating': str(a.rating),
                'genres': [g.name for g in a.genres.all()[:3]],
                'matched_by': matched_by,
            }
        )
    return JsonResponse({'results': results})


def random_anime(request):
    exclude = request.GET.get('exclude')
    qs = Anime.objects.all()
    if exclude and exclude.isdigit() and qs.count() > 1:
        qs = qs.exclude(id=int(exclude))
    ids = list(qs.values_list('id', flat=True))
    if not ids:
        return redirect('catalog:home')
    picked = Anime.objects.get(id=random.choice(ids))
    return redirect(picked.get_absolute_url())


def release_calendar(request):
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    schedule = {day: [] for day in days}

    airing_animes = Anime.objects.prefetch_related('genres').order_by('-trending_score', '-popularity')
    for idx, anime in enumerate(airing_animes):
        day = anime.air_day if anime.air_day in schedule else days[idx % 7]
        if anime.status == 'RELEASING' or len(schedule[day]) < 4:
            schedule[day].append(anime)

    return render(
        request,
        'catalog/calendar.html',
        {
            'days': days,
            'schedule': schedule,
        },
    )


@login_required
@require_POST
def api_save_progress(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    ep_id = data.get('episode_id')
    progress = max(0, int(data.get('progress_seconds', 0)))
    duration = max(1, int(data.get('duration_seconds', 1)))
    completed = bool(data.get('completed', False)) or (progress / duration >= 0.9)

    episode = get_object_or_404(Episode, pk=ep_id)
    hist, _ = WatchHistory.objects.update_or_create(
        user=request.user,
        episode=episode,
        defaults={
            'anime': episode.anime,
            'progress_seconds': progress,
            'duration_seconds': duration,
            'completed': completed,
        },
    )
    return JsonResponse({'ok': True, 'percent': hist.progress_percent, 'completed': hist.completed})
