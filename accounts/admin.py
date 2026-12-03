from django.contrib import admin
from .models import Favorite, UserProfile, WatchHistory, WatchlistItem


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_theme', 'preferred_language', 'created_at')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'anime', 'created_at')


@admin.register(WatchlistItem)
class WatchlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'anime', 'status', 'updated_at')
    list_filter = ('status',)


@admin.register(WatchHistory)
class WatchHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'anime', 'episode', 'progress_seconds', 'completed', 'last_watched_at')
