from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),
    path('anime/', views.anime_list, name='anime_list'),
    path('anime/add/', views.anime_create, name='anime_create'),
    path('anime/<int:pk>/edit/', views.anime_edit, name='anime_edit'),
    path('anime/<int:pk>/delete/', views.anime_delete, name='anime_delete'),
    path('anime/<int:pk>/featured/', views.anime_toggle_featured, name='anime_toggle_featured'),
    path('anime/<int:anime_pk>/episodes/add/', views.episode_add, name='episode_add'),
    path('episodes/<int:pk>/edit/', views.episode_edit, name='episode_edit'),
    path('episodes/<int:pk>/delete/', views.episode_delete, name='episode_delete'),
    path('genres/', views.genre_manage, name='genre_manage'),
    path('genres/<int:pk>/delete/', views.genre_delete, name='genre_delete'),
    path('users/', views.user_manage, name='user_manage'),
    path('users/<int:pk>/toggle/', views.user_toggle_status, name='user_toggle_status'),
    path('featured/', views.featured_manage, name='featured_manage'),
    path('anilist/', views.anilist_import, name='anilist_import'),
]
