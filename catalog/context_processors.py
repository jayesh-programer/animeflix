from .models import Genre


def global_context(request):
    genres = Genre.objects.all()
    theme = 'dark'
    if request.user.is_authenticated and hasattr(request.user, 'profile'):
        theme = request.user.profile.preferred_theme or 'dark'
    return {
        'nav_genres': genres,
        'user_theme': theme,
    }
