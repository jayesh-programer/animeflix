from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('watchlist/', views.watchlist_view, name='watchlist'),
    path('api/favorite/toggle/', views.api_toggle_favorite, name='api_toggle_favorite'),
    path('api/watchlist/update/', views.api_update_watchlist, name='api_update_watchlist'),
    path('api/theme/', views.api_set_theme, name='api_set_theme'),
]
