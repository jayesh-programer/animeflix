from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    THEME_CHOICES = [
        ('dark', 'Dark Mode'),
        ('light', 'Light Mode'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    avatar_color = models.CharField(max_length=20, default='#7c3aed')
    avatar_image = models.ImageField(upload_to='avatars/', blank=True, null=True)
    preferred_theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='dark')
    preferred_language = models.CharField(max_length=40, default='Japanese (English Sub)')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} Profile'


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


class Favorite(models.Model):
    user = models.ForeignKey(User, related_name='favorites', on_delete=models.CASCADE)
    anime = models.ForeignKey('catalog.Anime', related_name='favorited_by', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'anime')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} ♥ {self.anime.title}'


class WatchlistItem(models.Model):
    STATUS_CHOICES = [
        ('WATCHING', 'Watching'),
        ('PLAN_TO_WATCH', 'Plan to Watch'),
        ('COMPLETED', 'Completed'),
        ('ON_HOLD', 'On Hold'),
    ]

    user = models.ForeignKey(User, related_name='watchlist', on_delete=models.CASCADE)
    anime = models.ForeignKey('catalog.Anime', related_name='in_watchlists', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLAN_TO_WATCH')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'anime')
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user.username} [{self.status}] {self.anime.title}'


class WatchHistory(models.Model):
    user = models.ForeignKey(User, related_name='watch_history', on_delete=models.CASCADE)
    anime = models.ForeignKey('catalog.Anime', related_name='watch_histories', on_delete=models.CASCADE)
    episode = models.ForeignKey('catalog.Episode', related_name='watch_histories', on_delete=models.CASCADE)
    progress_seconds = models.PositiveIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    last_watched_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'episode')
        ordering = ['-last_watched_at']

    def __str__(self):
        return f'{self.user.username} - {self.episode} ({self.progress_seconds}s)'

    @property
    def progress_percent(self):
        if self.duration_seconds <= 0:
            return 0
        return min(100, int((self.progress_seconds / self.duration_seconds) * 100))
