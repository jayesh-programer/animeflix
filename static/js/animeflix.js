(function () {
  // 1. Custom Animated Loading Screen
  const preloader = document.getElementById('af-preloader');
  if (preloader) {
    const hidePreloader = () => preloader.classList.add('is-hidden');
    if (document.readyState === 'complete') {
      setTimeout(hidePreloader, 180);
    } else {
      window.addEventListener('load', () => setTimeout(hidePreloader, 220));
      setTimeout(hidePreloader, 1600);
    }
  }

  // 2. Sticky Navbar Scroll Effect & Mobile Menu
  const navbar = document.getElementById('af-navbar');
  window.addEventListener('scroll', () => {
    if (!navbar) return;
    navbar.classList.toggle('is-scrolled', window.scrollY > 20);
  });

  const mobileToggle = document.getElementById('af-mobile-toggle');
  const navLinks = document.getElementById('af-nav-links');
  if (mobileToggle && navLinks) {
    mobileToggle.addEventListener('click', () => navLinks.classList.toggle('is-open'));
  }

  // 3. Theme Toggle (Dark / Light)
  const themeBtn = document.getElementById('af-theme-toggle');
  const applyTheme = (theme) => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('animeflix_theme', theme);
    if (themeBtn) {
      themeBtn.innerHTML = theme === 'light' ? '🌙' : '☀️';
      themeBtn.title = theme === 'light' ? 'Switch to Dark Mode' : 'Switch to Light Mode';
    }
  };
  const savedTheme = localStorage.getItem('animeflix_theme') || document.documentElement.getAttribute('data-theme') || 'dark';
  applyTheme(savedTheme);

  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
      applyTheme(next);
      fetch('/accounts/api/theme/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({ theme: next }),
      }).catch(() => {});
    });
  }

  // 4. Toast Notification Helper
  window.afToast = function (msg) {
    const container = document.getElementById('af-toast-container');
    if (!container) return;
    const el = document.createElement('div');
    el.className = 'af-toast';
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3200);
  };

  window.getCsrfToken = function () {
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : '';
  };

  // 5. Live Search Suggestions
  const searchInput = document.getElementById('af-live-search');
  const searchDropdown = document.getElementById('af-search-results');
  if (searchInput && searchDropdown) {
    let debounceTimer = null;
    searchInput.addEventListener('input', () => {
      const q = searchInput.value.trim();
      clearTimeout(debounceTimer);
      if (!q) {
        searchDropdown.classList.remove('is-open');
        searchDropdown.innerHTML = '';
        return;
      }
      debounceTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/search/?q=${encodeURIComponent(q)}`);
          const data = await res.json();
          if (!data.results.length) {
            searchDropdown.innerHTML = '<div style="padding:1rem;color:var(--text-muted);font-size:0.88rem;">No matching anime, genres, or characters found.</div>';
          } else {
            searchDropdown.innerHTML = data.results
              .map(
                (item) => `
                <a class="af-search-item" href="${item.url}">
                  <img class="af-search-thumb" src="${item.poster}" alt="${escapeHtml(item.title)}" loading="lazy" />
                  <div class="af-search-meta">
                    <h4>${escapeHtml(item.title)}</h4>
                    <p>★ ${item.rating} • ${item.year} • <span style="color:var(--blue-neon)">${escapeHtml(item.matched_by)}</span></p>
                  </div>
                </a>`
              )
              .join('');
          }
          searchDropdown.classList.add('is-open');
        } catch (err) {
          console.error(err);
        }
      }, 200);
    });

    document.addEventListener('click', (e) => {
      if (!e.target.closest('.af-search-wrap')) {
        searchDropdown.classList.remove('is-open');
      }
    });
  }

  // 6. Hero Carousel
  const slides = document.querySelectorAll('.af-hero-slide');
  const dots = document.querySelectorAll('.af-hero-dot');
  if (slides.length > 1) {
    let current = 0;
    const goTo = (idx) => {
      slides[current].classList.remove('is-active');
      if (dots[current]) dots[current].classList.remove('is-active');
      current = (idx + slides.length) % slides.length;
      slides[current].classList.add('is-active');
      if (dots[current]) dots[current].classList.add('is-active');
    };
    dots.forEach((d, idx) => d.addEventListener('click', () => goTo(idx)));
    setInterval(() => goTo(current + 1), 6500);
  }

  // 7. Favorite & Watchlist AJAX Toggles
  document.addEventListener('click', async (e) => {
    const favBtn = e.target.closest('[data-fav-anime]');
    if (favBtn) {
      e.preventDefault();
      const animeId = favBtn.getAttribute('data-fav-anime');
      const res = await fetch('/accounts/api/favorite/toggle/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({ anime_id: animeId }),
      });
      if (res.redirected || res.status === 401 || res.status === 403) {
        window.location.href = '/accounts/login/?next=' + encodeURIComponent(window.location.pathname);
        return;
      }
      const data = await res.json();
      favBtn.classList.toggle('is-active', data.favorited);
      favBtn.innerHTML = data.favorited ? '♥ Favorited' : '♡ Favorite';
      afToast(data.favorited ? 'Added to your Favorites!' : 'Removed from Favorites');
    }
  });

  const wlSelect = document.getElementById('af-watchlist-select');
  if (wlSelect) {
    wlSelect.addEventListener('change', async () => {
      const animeId = wlSelect.getAttribute('data-anime-id');
      const status = wlSelect.value;
      if (!status) return;
      const res = await fetch('/accounts/api/watchlist/update/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({ anime_id: animeId, status }),
      });
      if (res.redirected || res.status === 401 || res.status === 403) {
        window.location.href = '/accounts/login/?next=' + encodeURIComponent(window.location.pathname);
        return;
      }
      const data = await res.json();
      afToast(data.in_watchlist ? `Watchlist: ${data.label}` : 'Removed from Watchlist');
    });
  }

  // 8. Browse Page Live Filtering with Skeleton Cards
  const browseForm = document.getElementById('af-browse-filters');
  const browseGrid = document.getElementById('af-browse-grid');
  if (browseForm && browseGrid) {
    const runFilter = async () => {
      const params = new URLSearchParams(new FormData(browseForm));
      // Show skeleton shimmer
      browseGrid.innerHTML = Array.from({ length: 8 })
        .map(
          () => `
          <div class="af-skeleton-card">
            <div class="af-skeleton-box" style="aspect-ratio:2/3;"></div>
            <div style="padding:0.85rem;">
              <div class="af-skeleton-box" style="height:14px;width:80%;border-radius:6px;margin-bottom:8px;"></div>
              <div class="af-skeleton-box" style="height:11px;width:50%;border-radius:6px;"></div>
            </div>
          </div>`
        )
        .join('');
      const res = await fetch(`/api/anime/filter/?${params.toString()}`);
      const data = await res.json();
      const countBadge = document.getElementById('af-browse-count');
      if (countBadge) countBadge.textContent = `${data.count} titles`;
      if (!data.results.length) {
        browseGrid.innerHTML = '<div class="af-panel" style="grid-column:1/-1;text-align:center;">No anime match these filters. Try clearing a filter!</div>';
        return;
      }
      browseGrid.innerHTML = data.results
        .map(
          (a) => `
          <article class="af-card">
            <a href="${a.url}">
              <div class="af-card-poster-wrap">
                <img class="af-card-poster" src="${a.poster}" alt="${escapeHtml(a.title)}" loading="lazy" />
                <div class="af-card-top-badges">
                  <span class="af-badge-score">★ ${a.rating}</span>
                  <span class="af-badge-ep">${a.total_episodes} Ep</span>
                </div>
                <div class="af-card-overlay">
                  <span class="af-btn af-btn-primary af-btn-sm">▶ Watch / Details</span>
                </div>
              </div>
              <div class="af-card-body">
                <h3 class="af-card-title">${escapeHtml(a.title)}</h3>
                <p class="af-card-sub"><span>${a.release_year}</span><span>${escapeHtml(a.genres.join(', '))}</span></p>
              </div>
            </a>
          </article>`
        )
        .join('');
    };

    browseForm.querySelectorAll('select').forEach((sel) => sel.addEventListener('change', runFilter));
  }

  // 9. Custom Video Player Controller
  const video = document.getElementById('af-video');
  if (video) {
    const shell = document.getElementById('af-player-shell');
    const playBtn = document.getElementById('af-play-btn');
    const muteBtn = document.getElementById('af-mute-btn');
    const volSlider = document.getElementById('af-vol-slider');
    const seekBar = document.getElementById('af-seekbar');
    const timeLabel = document.getElementById('af-time-label');
    const speedSel = document.getElementById('af-speed-select');
    const subSel = document.getElementById('af-sub-select');
    const fsBtn = document.getElementById('af-fs-btn');
    const subOverlay = document.getElementById('af-subtitle-overlay');
    const nextUrl = shell.getAttribute('data-next-url');
    const epId = shell.getAttribute('data-episode-id');
    const resumeAt = parseInt(shell.getAttribute('data-resume-seconds') || '0', 10);
    const isAuthenticated = shell.getAttribute('data-auth') === 'true';

    const formatTime = (s) => {
      const m = Math.floor(s / 60);
      const sec = Math.floor(s % 60);
      return `${m}:${sec < 10 ? '0' : ''}${sec}`;
    };

    const togglePlay = () => (video.paused ? video.play() : video.pause());
    playBtn.addEventListener('click', togglePlay);
    video.addEventListener('click', togglePlay);
    video.addEventListener('play', () => (playBtn.textContent = '⏸ Pause'));
    video.addEventListener('pause', () => {
      playBtn.textContent = '▶ Play';
      saveProgress(false);
    });

    muteBtn.addEventListener('click', () => {
      video.muted = !video.muted;
      muteBtn.textContent = video.muted ? '🔇' : '🔊';
    });
    volSlider.addEventListener('input', () => {
      video.volume = parseFloat(volSlider.value);
      video.muted = video.volume === 0;
      muteBtn.textContent = video.muted ? '🔇' : '🔊';
    });

    speedSel.addEventListener('change', () => {
      video.playbackRate = parseFloat(speedSel.value);
      afToast(`Playback speed: ${speedSel.value}x`);
    });

    const syncSubtitles = () => {
      const lang = subSel.value;
      const tracks = video.textTracks;
      for (let i = 0; i < tracks.length; i++) {
        tracks[i].mode = tracks[i].language === lang ? 'hidden' : 'disabled';
        tracks[i].oncuechange = () => {
          if (tracks[i].language !== subSel.value) return;
          const active = tracks[i].activeCues;
          if (active && active.length > 0) {
            subOverlay.textContent = active[0].text;
            subOverlay.style.display = 'block';
          } else {
            subOverlay.style.display = 'none';
          }
        };
      }
      if (lang === 'off') subOverlay.style.display = 'none';
    };
    subSel.addEventListener('change', syncSubtitles);

    video.addEventListener('loadedmetadata', () => {
      seekBar.max = Math.floor(video.duration || 20);
      const localKey = `af_resume_${epId}`;
      const startSec = resumeAt > 1 ? resumeAt : parseInt(localStorage.getItem(localKey) || '0', 10);
      if (startSec > 1 && startSec < (video.duration - 2)) {
        video.currentTime = startSec;
        afToast(`Resumed playback from ${formatTime(startSec)}`);
      }
      syncSubtitles();
    });

    video.addEventListener('timeupdate', () => {
      seekBar.value = Math.floor(video.currentTime);
      timeLabel.textContent = `${formatTime(video.currentTime)} / ${formatTime(video.duration || 0)}`;
    });

    seekBar.addEventListener('input', () => {
      video.currentTime = parseFloat(seekBar.value);
    });

    fsBtn.addEventListener('click', () => {
      if (!document.fullscreenElement) {
        shell.requestFullscreen?.();
      } else {
        document.exitFullscreen?.();
      }
    });

    function saveProgress(completed = false) {
      if (!epId) return;
      const pos = Math.floor(video.currentTime || 0);
      const dur = Math.floor(video.duration || 20);
      localStorage.setItem(`af_resume_${epId}`, completed ? '0' : String(pos));
      if (!isAuthenticated) return;
      fetch('/api/history/progress/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({
          episode_id: epId,
          progress_seconds: pos,
          duration_seconds: dur,
          completed,
        }),
      }).catch(() => {});
    }

    setInterval(() => {
      if (!video.paused && !video.ended) saveProgress(false);
    }, 5000);

    video.addEventListener('ended', () => {
      saveProgress(true);
      if (nextUrl) {
        afToast('Episode finished! Advancing to next episode...');
        setTimeout(() => { window.location.href = nextUrl; }, 2200);
      }
    });
  }

  function escapeHtml(str) {
    return String(str || '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  }
})();
