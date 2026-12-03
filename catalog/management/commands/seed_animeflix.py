import datetime
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Favorite, UserProfile, WatchHistory, WatchlistItem
from catalog.models import Anime, Character, Episode
from catalog.services.anilist import (
    ensure_default_genres,
    fetch_anilist_media,
    import_anilist_item,
)
from catalog.services.stream_assets import ensure_stream_assets


FALLBACK_ANIME = [
    {
        'id': 900001,
        'title': {'english': 'Cyberia: Neon Requiem', 'romaji': 'Cyberia: Neon Requiem', 'native': 'サイベリア'},
        'description': 'In a submerged megacity lit by holographic shrines, a rogue sound-weaver discovers an encrypted signal from the orbital ark.',
        'genres': ['Action', 'Sci-Fi', 'Mystery'],
        'tags': [],
        'seasonYear': 2025,
        'season': 'FALL',
        'episodes': 12,
        'status': 'RELEASING',
        'averageScore': 89,
        'popularity': 185000,
        'trending': 9800,
        'coverImage': {'extraLarge': ''},
        'bannerImage': '',
        'studios': {'nodes': [{'name': 'Studio Astral'}]},
        'characters': {'edges': [{'role': 'MAIN', 'node': {'name': {'full': 'Ren Takahashi', 'native': '高橋レン'}, 'image': {'large': ''}}, 'voiceActors': []}]},
    },
]


class Command(BaseCommand):
    help = 'Seed ANIMEFLIX with AniList metadata, all 11 genres, authorized streams, and demo accounts.'

    def add_arguments(self, parser):
        parser.add_argument('--offline', action='store_true', help='Skip live AniList fetch and use minimal fallback')

    def handle(self, *args, **options):
        self.stdout.write('Ensuring default genres & authorized stream assets...')
        ensure_default_genres()
        ensure_stream_assets()

        imported_total = 0
        if not options['offline']:
            batches = [
                ('TRENDING_DESC', 1, 16, None, None, True),
                ('POPULARITY_DESC', 1, 16, None, None, False),
                ('SCORE_DESC', 1, 14, None, None, False),
                ('POPULARITY_DESC', 1, 8, None, 'Isekai', False),
                ('POPULARITY_DESC', 1, 6, 'Horror', None, False),
                ('POPULARITY_DESC', 1, 6, 'Sports', None, False),
                ('POPULARITY_DESC', 1, 6, 'Slice of Life', None, False),
                ('POPULARITY_DESC', 1, 6, 'Romance', None, False),
                ('POPULARITY_DESC', 1, 6, 'Mystery', None, False),
            ]
            featured_counter = 1
            for sort, page, per_page, genre, tag, mark_feat in batches:
                try:
                    items = fetch_anilist_media(
                        sort=sort, page=page, per_page=per_page, genre=genre, tag=tag
                    )
                    for idx, item in enumerate(items):
                        is_feat = mark_feat and idx < 5
                        order = featured_counter if is_feat else 0
                        if is_feat:
                            featured_counter += 1
                        anime, created = import_anilist_item(
                            item, mark_featured=is_feat, featured_order=order, create_episodes=True
                        )
                        if created:
                            imported_total += 1
                except Exception as exc:
                    self.stdout.write(self.style.WARNING(f'AniList batch ({sort}, {genre}, {tag}) warning: {exc}'))

        if Anime.objects.count() == 0:
            for idx, item in enumerate(FALLBACK_ANIME):
                import_anilist_item(item, mark_featured=(idx == 0), featured_order=1)
                imported_total += 1

        # Create demo admin & user accounts
        admin_user, created_admin = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@animeflix.local', 'is_staff': True, 'is_superuser': True},
        )
        if created_admin:
            admin_user.set_password('AnimeFlixAdmin123!')
            admin_user.save()
        UserProfile.objects.get_or_create(user=admin_user, defaults={'avatar_color': '#00d4ff', 'bio': 'Platform Administrator'})

        demo_user, created_demo = User.objects.get_or_create(
            username='otaku',
            defaults={'email': 'otaku@animeflix.local', 'first_name': 'Sora', 'last_name': 'Kazama'},
        )
        if created_demo:
            demo_user.set_password('AnimeFlixUser123!')
            demo_user.save()
        UserProfile.objects.get_or_create(
            user=demo_user,
            defaults={'avatar_color': '#a855f7', 'bio': 'Night-owl anime enthusiast & sci-fi fan.'},
        )

        # Seed demo user favorites, watchlist, and continue watching
        sample_animes = list(Anime.objects.all()[:6])
        for a in sample_animes[:3]:
            Favorite.objects.get_or_create(user=demo_user, anime=a)
        for idx, a in enumerate(sample_animes[:4]):
            WatchlistItem.objects.get_or_create(
                user=demo_user,
                anime=a,
                defaults={'status': 'WATCHING' if idx < 2 else 'PLAN_TO_WATCH'},
            )
        for a in sample_animes[:3]:
            ep = a.episodes.filter(is_available=True).first()
            if ep:
                WatchHistory.objects.get_or_create(
                    user=demo_user,
                    episode=ep,
                    defaults={
                        'anime': a,
                        'progress_seconds': 8,
                        'duration_seconds': ep.duration_seconds,
                        'completed': False,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete! Total Anime: {Anime.objects.count()} (newly imported: {imported_total}), '
                f'Episodes: {Episode.objects.count()}, Characters: {Character.objects.count()}'
            )
        )
