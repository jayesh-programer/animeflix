from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Genre(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    description = models.TextField(blank=True)
    accent_color = models.CharField(max_length=20, default='#00d4ff')
    icon = models.CharField(max_length=40, default='sparkles')

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog:category_detail', kwargs={'slug': self.slug})


class Anime(models.Model):
    SEASON_CHOICES = [
        ('WINTER', 'Winter'),
        ('SPRING', 'Spring'),
        ('SUMMER', 'Summer'),
        ('FALL', 'Fall'),
    ]
    STATUS_CHOICES = [
        ('RELEASING', 'Currently Airing'),
        ('FINISHED', 'Finished Airing'),
        ('UPCOMING', 'Upcoming'),
    ]

    anilist_id = models.IntegerField(null=True, blank=True, unique=True)
    title = models.CharField(max_length=220)
    alternative_title = models.CharField(max_length=220, blank=True)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    synopsis = models.TextField()
    genres = models.ManyToManyField(Genre, related_name='animes', blank=True)

    release_year = models.PositiveIntegerField(default=2024)
    season = models.CharField(max_length=12, choices=SEASON_CHOICES, blank=True)
    season_number = models.PositiveIntegerField(default=1)
    total_episodes = models.PositiveIntegerField(default=12)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='FINISHED')
    studio = models.CharField(max_length=120, blank=True)

    rating = models.DecimalField(max_digits=3, decimal_places=1, default=8.0)
    popularity = models.PositiveIntegerField(default=0)
    trending_score = models.PositiveIntegerField(default=0)

    is_featured = models.BooleanField(default=False)
    featured_order = models.PositiveIntegerField(default=0)

    poster_image = models.ImageField(upload_to='posters/', blank=True, null=True)
    poster_url = models.URLField(max_length=500, blank=True)
    banner_image = models.ImageField(upload_to='banners/', blank=True, null=True)
    banner_url = models.URLField(max_length=500, blank=True)
    trailer_youtube_id = models.CharField(max_length=40, blank=True)

    audio_languages = models.CharField(max_length=200, default='Japanese, English')
    subtitle_languages = models.CharField(max_length=255, default='English, Español, Français')

    air_day = models.CharField(max_length=20, blank=True)
    air_time = models.CharField(max_length=20, blank=True)
    next_airing_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-trending_score', '-popularity', '-rating']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200] or 'anime'
            slug = base
            counter = 1
            while Anime.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('catalog:anime_detail', kwargs={'slug': self.slug})

    @property
    def get_poster(self):
        if self.poster_image:
            return self.poster_image.url
        if self.poster_url:
            return self.poster_url
        return '/static/img/poster-fallback.svg'

    @property
    def get_banner(self):
        if self.banner_image:
            return self.banner_image.url
        if self.banner_url:
            return self.banner_url
        return self.get_poster

    @property
    def first_available_episode(self):
        return self.episodes.filter(is_available=True).first() or self.episodes.first()

    @property
    def duration_label(self):
        return f'{self.total_episodes} Ep{"s" if self.total_episodes != 1 else ""}'


class Character(models.Model):
    ROLE_CHOICES = [
        ('MAIN', 'Main'),
        ('SUPPORTING', 'Supporting'),
    ]

    anime = models.ForeignKey(Anime, related_name='characters', on_delete=models.CASCADE)
    name = models.CharField(max_length=140)
    native_name = models.CharField(max_length=140, blank=True)
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='MAIN')
    image_url = models.URLField(max_length=500, blank=True)
    voice_actor = models.CharField(max_length=140, blank=True)

    class Meta:
        ordering = ['role', 'name']

    def __str__(self):
        return f'{self.name} ({self.anime.title})'


class Episode(models.Model):
    SOURCE_TYPES = [
        ('mp4', 'Authorized Direct Stream (MP4/WebM)'),
        ('embed', 'Official Video Embed'),
        ('unavailable', 'Unavailable / Pending License'),
    ]

    anime = models.ForeignKey(Anime, related_name='episodes', on_delete=models.CASCADE)
    season_number = models.PositiveIntegerField(default=1)
    episode_number = models.PositiveIntegerField()
    title = models.CharField(max_length=220)
    synopsis = models.TextField(blank=True)
    duration_seconds = models.PositiveIntegerField(default=1440)
    thumbnail_url = models.URLField(max_length=500, blank=True)

    video_source_type = models.CharField(max_length=15, choices=SOURCE_TYPES, default='mp4')
    video_url = models.CharField(max_length=500, blank=True)
    embed_url = models.URLField(max_length=500, blank=True)
    subtitle_en_url = models.CharField(max_length=500, blank=True)
    subtitle_es_url = models.CharField(max_length=500, blank=True)
    subtitle_file = models.FileField(upload_to='subtitles/', blank=True, null=True)

    is_available = models.BooleanField(default=True)
    unavailable_reason = models.CharField(
        max_length=255,
        blank=True,
        default='This episode is currently unavailable in your region or awaiting licensing clearance.',
    )
    air_date = models.DateField(null=True, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['season_number', 'episode_number']
        unique_together = ('anime', 'season_number', 'episode_number')

    def __str__(self):
        return f'{self.anime.title} S{self.season_number}E{self.episode_number}: {self.title}'

    def get_absolute_url(self):
        return reverse(
            'catalog:watch_episode',
            kwargs={
                'slug': self.anime.slug,
                'season': self.season_number,
                'episode': self.episode_number,
            },
        )

    @property
    def duration_minutes(self):
        return max(1, round(self.duration_seconds / 60))

    @property
    def get_thumbnail(self):
        return self.thumbnail_url or self.anime.get_banner

    @property
    def has_playable_source(self):
        if not self.is_available or self.video_source_type == 'unavailable':
            return False
        if self.video_source_type == 'mp4' and self.video_url:
            return True
        if self.video_source_type == 'embed' and self.embed_url:
            return True
        return False

    @property
    def get_subtitle_en(self):
        if self.subtitle_file:
            return self.subtitle_file.url
        return self.subtitle_en_url
