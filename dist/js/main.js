/* ==========================================================================
   RetroPint — Interactive Enhancements
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  initMobileNav();
  initLocalScheduleTimes();
  initHardwareFilter();
  initVideoSwitcher();
  initFooterYear();
});

/**
 * Responsive mobile navigation drawer
 */
function initMobileNav() {
  const toggle = document.getElementById('nav-toggle');
  const nav = document.getElementById('primary-nav');
  if (!toggle || !nav) return;

  toggle.addEventListener('click', () => {
    const isOpen = nav.classList.toggle('is-open');
    toggle.setAttribute('aria-expanded', String(isOpen));
  });

  nav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      nav.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
    });
  });
}

/**
 * Convert Wednesday 8:00 PM EDT (00:00 Thu UTC) and Sunday 2:00 PM EDT (18:00 Sun UTC)
 * into the visitor's local timezone for convenience.
 */
function initLocalScheduleTimes() {
  const streams = [
    { key: 'wed', utcDay: 4, utcHour: 0, utcMinute: 0 }, // Wed 8pm EDT = Thu 00:00 UTC
    { key: 'sun', utcDay: 0, utcHour: 18, utcMinute: 0 } // Sun 2pm EDT = Sun 18:00 UTC
  ];

  const now = new Date();
  const tzName = Intl.DateTimeFormat(undefined, { timeZoneName: 'short' })
    .formatToParts(now)
    .find((p) => p.type === 'timeZoneName')?.value || 'Local Time';

  const dayTimeFmt = new Intl.DateTimeFormat(undefined, {
    weekday: 'long',
    hour: 'numeric',
    minute: '2-digit'
  });

  streams.forEach(({ key, utcDay, utcHour, utcMinute }) => {
    const nextDate = getNextUtcOccurrence(now, utcDay, utcHour, utcMinute);
    const localEl = document.querySelector(`[data-local-time-for="${key}"]`);
    const nextEl = document.querySelector(`[data-next-for="${key}"]`);

    if (localEl) {
      localEl.textContent = `Your time: ${dayTimeFmt.format(nextDate)} (${tzName})`;
    }

    if (nextEl) {
      const diffHours = Math.round((nextDate.getTime() - now.getTime()) / (1000 * 60 * 60));
      if (diffHours <= 24) {
        nextEl.textContent = diffHours <= 1 ? 'Starting soon!' : `Next stream in ~${diffHours}h`;
      } else {
        const diffDays = Math.ceil(diffHours / 24);
        nextEl.textContent = `Next stream in ${diffDays} days`;
      }
    }
  });
}

function getNextUtcOccurrence(fromDate, targetUtcDay, targetUtcHour, targetUtcMinute) {
  const candidate = new Date(Date.UTC(
    fromDate.getUTCFullYear(),
    fromDate.getUTCMonth(),
    fromDate.getUTCDate(),
    targetUtcHour,
    targetUtcMinute,
    0,
    0
  ));

  const dayDiff = (targetUtcDay - candidate.getUTCDay() + 7) % 7;
  candidate.setUTCDate(candidate.getUTCDate() + dayDiff);

  if (candidate.getTime() <= fromDate.getTime()) {
    candidate.setUTCDate(candidate.getUTCDate() + 7);
  }
  return candidate;
}

/**
 * Filter hardware cards by All / Currently Streaming / Upcoming
 */
function initHardwareFilter() {
  const buttons = document.querySelectorAll('.filter-btn');
  const cards = document.querySelectorAll('#hardware-grid .hw-card');
  if (!buttons.length || !cards.length) return;

  buttons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const filter = btn.dataset.filter;

      buttons.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-selected', String(active));
      });

      cards.forEach((card) => {
        const match = filter === 'all' || card.dataset.status === filter;
        card.classList.toggle('is-hidden', !match);
      });
    });
  });
}

/**
 * Swap the embedded YouTube player inside the CRT bezel
 */
function initVideoSwitcher() {
  const iframe = document.getElementById('yt-player');
  const titleEl = document.getElementById('now-playing-title');
  const items = document.querySelectorAll('.playlist-item');
  if (!iframe || !items.length) return;

  items.forEach((item) => {
    item.addEventListener('click', () => {
      items.forEach((el) => el.classList.remove('is-active'));
      item.classList.add('is-active');

      const videoId = item.dataset.videoId;
      const playlistId = item.dataset.playlistId;
      const title = item.dataset.videoTitle || 'RetroPint Stream';

      if (playlistId) {
        iframe.src = `https://www.youtube.com/embed/videoseries?list=${encodeURIComponent(playlistId)}&rel=0`;
      } else if (videoId) {
        iframe.src = `https://www.youtube.com/embed/${encodeURIComponent(videoId)}?rel=0`;
      }

      if (titleEl) {
        titleEl.textContent = title;
      }
    });
  });
}

/**
 * Keep footer year current
 */
function initFooterYear() {
  const yearEl = document.getElementById('year');
  if (yearEl) {
    yearEl.textContent = String(new Date().getFullYear());
  }
}
