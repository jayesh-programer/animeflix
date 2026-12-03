from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.home, name='home'),
    path('browse/', views.browse, name='browse'),
    path('category/<slug:slug>/', views.browse, name='category_detail'),
    path('anime/<slug:slug>/', views.anime_detail, name='anime_detail'),
    path('watch/<slug:slug>/', views.watch_episode, name='watch_anime'),
    path('watch/<slug:slug>/s<int:season>-e<int:episode>/', views.watch_episode, name='watch_episode'),
    path('search/', views.search_page, name='search'),
    path('random/', views.random_anime, name='random'),
    path('calendar/', views.release_calendar, name='calendar'),
    path('api/search/', views.api_search, name='api_search'),
    path('api/anime/filter/', views.api_filter_anime, name='api_filter_anime'),
    path('api/history/progress/', views.api_save_progress, name='api_save_progress'),
]
