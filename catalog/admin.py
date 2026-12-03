from django.contrib import admin
from .models import Anime, Character, Episode, Genre


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'accent_color')
    prepopulated_fields = {'slug': ('name',)}


class EpisodeInline(admin.TabularInline):
    model = Episode
    extra = 1


class CharacterInline(admin.TabularInline):
    model = Character
    extra = 1


@admin.register(Anime)
class AnimeAdmin(admin.ModelAdmin):
    list_display = ('title', 'release_year', 'rating', 'popularity', 'is_featured', 'status')
    list_filter = ('status', 'is_featured', 'release_year', 'genres')
    search_fields = ('title', 'alternative_title', 'studio')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [EpisodeInline, CharacterInline]


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ('anime', 'season_number', 'episode_number', 'title', 'video_source_type', 'is_available')
    list_filter = ('is_available', 'video_source_type')
    search_fields = ('title', 'anime__title')


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ('name', 'anime', 'role', 'voice_actor')
    search_fields = ('name', 'native_name', 'anime__title')
