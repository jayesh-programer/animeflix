import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Anime
from .forms import ProfileUpdateForm, SignUpForm, StyledLoginForm
from .models import Favorite, UserProfile, WatchHistory, WatchlistItem


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('catalog:home')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to ANIMEFLIX, {user.username}!')
            return redirect('catalog:home')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalog:home')
    if request.method == 'POST':
        form = StyledLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            next_url = request.GET.get('next') or 'catalog:home'
            return redirect(next_url)
    else:
        form = StyledLoginForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('catalog:home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            request.user.first_name = form.cleaned_data['first_name']
            request.user.email = form.cleaned_data['email']
            request.user.save(update_fields=['first_name', 'email'])
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)

    favorites = Favorite.objects.filter(user=request.user).select_related('anime').prefetch_related('anime__genres')
    watchlist = WatchlistItem.objects.filter(user=request.user).select_related('anime').prefetch_related('anime__genres')
    recent_history = (
        WatchHistory.objects.filter(user=request.user)
        .select_related('anime', 'episode')
        .order_by('-last_watched_at')[:20]
    )

    continue_watching = []
    seen = set()
    for h in recent_history:
        if not h.completed and h.anime_id not in seen:
            seen.add(h.anime_id)
            continue_watching.append(h)

    return render(
        request,
        'accounts/profile.html',
        {
            'profile': profile,
            'form': form,
            'favorites': favorites,
            'watchlist': watchlist,
            'continue_watching': continue_watching,
            'recent_history': recent_history,
        },
    )


@login_required
def watchlist_view(request):
    status_filter = request.GET.get('status', 'ALL')
    items = WatchlistItem.objects.filter(user=request.user).select_related('anime').prefetch_related('anime__genres')
    if status_filter != 'ALL':
        items = items.filter(status=status_filter)
    return render(
        request,
        'accounts/watchlist.html',
        {
            'items': items,
            'status_filter': status_filter,
            'status_choices': WatchlistItem.STATUS_CHOICES,
        },
    )


@login_required
@require_POST
def api_toggle_favorite(request):
    data = json.loads(request.body.decode('utf-8'))
    anime = get_object_or_404(Anime, pk=data.get('anime_id'))
    fav = Favorite.objects.filter(user=request.user, anime=anime).first()
    if fav:
        fav.delete()
        favorited = False
    else:
        Favorite.objects.create(user=request.user, anime=anime)
        favorited = True
    return JsonResponse({'favorited': favorited, 'count': anime.favorited_by.count()})


@login_required
@require_POST
def api_update_watchlist(request):
    data = json.loads(request.body.decode('utf-8'))
    anime = get_object_or_404(Anime, pk=data.get('anime_id'))
    status = data.get('status', 'PLAN_TO_WATCH')
    if status == 'REMOVE':
        WatchlistItem.objects.filter(user=request.user, anime=anime).delete()
        return JsonResponse({'in_watchlist': False, 'status': ''})

    valid = {c[0] for c in WatchlistItem.STATUS_CHOICES}
    if status not in valid:
        status = 'PLAN_TO_WATCH'
    item, _ = WatchlistItem.objects.update_or_create(
        user=request.user, anime=anime, defaults={'status': status}
    )
    return JsonResponse({'in_watchlist': True, 'status': item.status, 'label': item.get_status_display()})


@require_POST
def api_set_theme(request):
    data = json.loads(request.body.decode('utf-8'))
    theme = 'light' if data.get('theme') == 'light' else 'dark'
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.preferred_theme = theme
        profile.save(update_fields=['preferred_theme'])
    return JsonResponse({'theme': theme})
