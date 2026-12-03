from django import forms
from catalog.models import Anime, Episode, Genre


class AnimeForm(forms.ModelForm):
    class Meta:
        model = Anime
        fields = [
            'title',
            'alternative_title',
            'synopsis',
            'genres',
            'release_year',
            'season',
            'season_number',
            'total_episodes',
            'status',
            'studio',
            'rating',
            'popularity',
            'trending_score',
            'is_featured',
            'featured_order',
            'poster_image',
            'poster_url',
            'banner_image',
            'banner_url',
            'trailer_youtube_id',
            'audio_languages',
            'subtitle_languages',
            'air_day',
            'air_time',
        ]
        widgets = {
            'synopsis': forms.Textarea(attrs={'rows': 4, 'class': 'af-input'}),
            'genres': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in ('genres', 'is_featured'):
                field.widget.attrs['class'] = 'af-input'


class EpisodeForm(forms.ModelForm):
    class Meta:
        model = Episode
        fields = [
            'season_number',
            'episode_number',
            'title',
            'synopsis',
            'duration_seconds',
            'thumbnail_url',
            'video_source_type',
            'video_url',
            'embed_url',
            'subtitle_file',
            'subtitle_en_url',
            'subtitle_es_url',
            'is_available',
            'unavailable_reason',
            'air_date',
        ]
        widgets = {
            'synopsis': forms.Textarea(attrs={'rows': 2, 'class': 'af-input'}),
            'air_date': forms.DateInput(attrs={'type': 'date', 'class': 'af-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'is_available':
                field.widget.attrs['class'] = 'af-input'


class GenreForm(forms.ModelForm):
    class Meta:
        model = Genre
        fields = ['name', 'slug', 'description', 'accent_color', 'icon']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'af-input'}),
            'accent_color': forms.TextInput(attrs={'type': 'color', 'class': 'af-color-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'accent_color':
                field.widget.attrs['class'] = 'af-input'
