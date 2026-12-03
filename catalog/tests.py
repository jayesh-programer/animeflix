import json
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import Favorite, WatchHistory, WatchlistItem
from catalog.models import Anime, Character, Episode, Genre
from catalog.services.anilist import REQUIRED_GENRES, ensure_default_genres


class AnimeflixPlatformTests(TestCase):
    def setUp(self):
        ensure_default_genres()
        self.client = Client()
        self.user = User.objects.create_user(username='viewer', email='v@test.local', password='Password123!')
        self.admin = User.objects.create_user(
            username='staffadmin', email='a@test.local', password='Password123!', is_staff=True
        )
        self.action = Genre.objects.get(slug='action')
        self.isekai = Genre.objects.get(slug='isekai')

        self.anime = Anime.objects.create(
            title='Astral Blade Chronicles',
            alternative_title='アストラル・ブレード',
            synopsis='A cybernetic samurai explores a floating fantasy world.',
            release_year=2025,
            rating=9.1,
            popularity=50000,
            trending_score=900,
            is_featured=True,
            air_day='Saturday',
        )
        self.anime.genres.add(self.action, self.isekai)
        Character.objects.create(anime=self.anime, name='Kaito Vance', role='MAIN')
        self.ep1 = Episode.objects.create(
            anime=self.anime,
            season_number=1,
            episode_number=1,
            title='First Ignition',
            video_source_type='mp4',
            video_url='/media/streams/animeflix_stream_1.mp4',
            is_available=True,
        )
        self.ep2 = Episode.objects.create(
            anime=self.anime,
            season_number=1,
            episode_number=2,
            title='Locked Horizon',
            video_source_type='unavailable',
            is_available=False,
        )

    def test_required_11_genres_exist(self):
        self.assertEqual(Genre.objects.count(), len(REQUIRED_GENRES))
        for name, _, _ in REQUIRED_GENRES:
            self.assertTrue(Genre.objects.filter(name=name).exists())

    def test_public_pages_render(self):
        for url in [
            reverse('catalog:home'),
            reverse('catalog:browse'),
            reverse('catalog:category_detail', kwargs={'slug': 'isekai'}),
            reverse('catalog:anime_detail', kwargs={'slug': self.anime.slug}),
            self.ep1.get_absolute_url(),
            self.ep2.get_absolute_url(),
            reverse('catalog:calendar'),
        ]:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, f'Failed on {url}')

    def test_unavailable_episode_message(self):
        res = self.client.get(self.ep2.get_absolute_url())
        self.assertContains(res, 'Episode Currently Unavailable')

    def test_search_by_title_character_genre_year(self):
        for q in ['Astral Blade', 'Kaito Vance', 'Isekai', '2025']:
            res = self.client.get(reverse('catalog:api_search'), {'q': q})
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertGreaterEqual(len(data['results']), 1, f'Search failed for {q}')

    def test_filter_api(self):
        res = self.client.get(reverse('catalog:api_filter_anime'), {'genre': 'isekai', 'rating': '8.0'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['count'], 1)

    def test_auth_watchlist_favorite_and_progress(self):
        self.client.login(username='viewer', password='Password123!')

        res = self.client.post(
            reverse('accounts:api_toggle_favorite'),
            json.dumps({'anime_id': self.anime.id}),
            content_type='application/json',
        )
        self.assertTrue(res.json()['favorited'])
        self.assertTrue(Favorite.objects.filter(user=self.user, anime=self.anime).exists())

        res = self.client.post(
            reverse('accounts:api_update_watchlist'),
            json.dumps({'anime_id': self.anime.id, 'status': 'WATCHING'}),
            content_type='application/json',
        )
        self.assertTrue(res.json()['in_watchlist'])
        self.assertEqual(WatchlistItem.objects.get(user=self.user, anime=self.anime).status, 'WATCHING')

        res = self.client.post(
            reverse('catalog:api_save_progress'),
            json.dumps({'episode_id': self.ep1.id, 'progress_seconds': 12, 'duration_seconds': 20}),
            content_type='application/json',
        )
        self.assertTrue(res.json()['ok'])
        self.assertEqual(WatchHistory.objects.get(user=self.user, episode=self.ep1).progress_seconds, 12)

    def test_admin_dashboard_permissions_and_crud(self):
        # Regular user redirected
        self.client.login(username='viewer', password='Password123!')
        res = self.client.get(reverse('dashboard:home'))
        self.assertEqual(res.status_code, 302)

        # Staff user allowed
        self.client.login(username='staffadmin', password='Password123!')
        for url in [
            reverse('dashboard:home'),
            reverse('dashboard:anime_list'),
            reverse('dashboard:genre_manage'),
            reverse('dashboard:user_manage'),
            reverse('dashboard:featured_manage'),
        ]:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)
