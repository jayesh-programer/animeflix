# ANIMEFLIX — Free Anime Streaming Platform

A modern, responsive Django-powered anime streaming platform inspired by Netflix and Crunchyroll, built with a dark black, deep purple, and neon blue aesthetic.

## Features
- **Homepage**: Full-screen rotating hero spotlight, Continue Watching, Trending, Most Popular, Recently Added, Top Rated, and Personalized Recommendations.
- **Categories & Filtering**: Dedicated browsing for 11 genres (`Action`, `Adventure`, `Romance`, `Comedy`, `Fantasy`, `Isekai`, `Horror`, `Mystery`, `Sci-Fi`, `Sports`, `Slice of Life`) with live AJAX filters by genre, release year, minimum rating, and sort order.
- **Anime Details**: Poster & banner artwork, Japanese/alternative title, synopsis, season/episode counts, audio & subtitle metadata, character/voice cast cards, episode list, and related recommendations.
- **Custom HTML5 Video Player**: Play/pause, volume & mute, seekbar, playback speed (`0.5x`–`2.0x`), WebVTT subtitle switching (`English`, `Español`, `Off`), fullscreen, episode selector, Next Episode button, auto-saved resume playback, official YouTube trailer embed toggle, and unavailable episode handling.
- **Search System**: Instant live dropdown and full search across titles, genres, characters, and release years.
- **User Accounts**: Registration, login, profile customization, Dark/Light theme toggle, favorites, watchlist status management (`Watching`, `Plan to Watch`, `Completed`, `On Hold`), and watch history.
- **Admin Dashboard (`/dashboard/`)**: Manage anime, upload posters/banners, manage licensed episodes & subtitles, manage genres, manage users, manage featured hero titles, and 1-click import from the AniList GraphQL API.
- **Extra Features**: Random Anime button, Weekly Release Calendar, skeleton loading animations, and custom animated preloader.

## Quick Start
```powershell
cd C:\Users\Kartik\.gemini\antigravity\scratch\animeflix
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_animeflix
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

### Demo Accounts
- **Admin Dashboard (`/dashboard/`)**: `admin` / `AnimeFlixAdmin123!`
- **Member Account**: `otaku` / `AnimeFlixUser123!`
