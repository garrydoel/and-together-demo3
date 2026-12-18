/* &together Demo3 — compact YouTube strip (T-153 mock-up).
   Desktop: arrows page the rail 4 cards at a time (1–4 of 8 → 5–8 of 8).
   Mobile: native horizontal swipe with scroll-snap.
   Cards: lite-YouTube modal — no YouTube request until a card is clicked. */
(function () {
  var strips = document.querySelectorAll('[data-yt-strip]');
  var modal = null, lastFocus = null;

  function ensureModal() {
    if (modal) return modal;
    modal = document.createElement('div');
    modal.className = 'yt-modal';
    modal.hidden = true;
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.innerHTML = '<div class="yt-modal-box"><button type="button" class="yt-modal-close" aria-label="Close video">\u00d7</button></div><p class="yt-modal-cap"></p>';
    document.body.appendChild(modal);
    modal.addEventListener('click', function (e) { if (e.target === modal) closeModal(); });
    modal.querySelector('.yt-modal-close').addEventListener('click', closeModal);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !modal.hidden) closeModal(); });
    return modal;
  }
  function openModal(card) {
    var m = ensureModal(), box = m.querySelector('.yt-modal-box');
    var id = card.getAttribute('data-yt'), title = card.getAttribute('data-yt-title') || 'Video';
    var short = card.getAttribute('data-yt-short') === '1';
    box.classList.toggle('is-short', short);
    box.classList.toggle('is-wide', !short);
    var old = box.querySelector('iframe'); if (old) old.remove();
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0&playsinline=1';
    f.title = title;
    f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
    f.setAttribute('allowfullscreen', '');
    f.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
    box.appendChild(f);
    m.querySelector('.yt-modal-cap').textContent = title;
    lastFocus = card;
    m.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    m.querySelector('.yt-modal-close').focus();
  }
  function closeModal() {
    if (!modal) return;
    var f = modal.querySelector('iframe'); if (f) f.remove();
    modal.hidden = true;
    document.documentElement.style.overflow = '';
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }

  Array.prototype.forEach.call(strips, function (strip) {
    var rail = strip.querySelector('.yt-rail');
    var track = strip.querySelector('.yt-track');
    var cards = track.querySelectorAll('.yt-card');
    var prev = strip.querySelector('.yt-prev');
    var next = strip.querySelector('.yt-next');
    var count = strip.querySelector('.yt-count');
    var dots = strip.querySelectorAll('.yt-dots i');
    var page = 0;

    function perPage() { return window.matchMedia('(max-width: 1023px) and (min-width: 768px)').matches ? 3 : 4; }
    function isMobile() { return window.matchMedia('(max-width: 767px)').matches; }
    function render() {
      if (isMobile()) return;
      var n = perPage(), pages = Math.ceil(cards.length / n);
      page = Math.min(page, pages - 1);
      var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      var step = (cards[0].getBoundingClientRect().width + gap) * n;
      var maxShift = Math.max(0, track.scrollWidth - rail.clientWidth);
      track.style.transform = 'translateX(' + (-Math.min(page * step, maxShift)) + 'px)';
      var first = page * n + 1, last = Math.min(cards.length, (page + 1) * n);
      if (page === pages - 1) { last = cards.length; first = Math.max(1, last - n + 1); }
      count.textContent = first + '\u2013' + last + ' of ' + cards.length;
      prev.disabled = page === 0;
      next.disabled = page >= pages - 1;
      Array.prototype.forEach.call(cards, function (c, i) {
        var visible = i >= first - 1 && i < last;
        c.tabIndex = visible ? 0 : -1;
        c.setAttribute('aria-hidden', visible ? 'false' : 'true');
      });
    }
    prev.addEventListener('click', function () { page = Math.max(0, page - 1); render(); });
    next.addEventListener('click', function () { page += 1; render(); });
    window.addEventListener('resize', render);
    rail.addEventListener('scroll', function () {
      if (!dots.length || !isMobile()) return;
      var c0 = cards[0].getBoundingClientRect();
      var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      var idx = Math.round(rail.scrollLeft / (c0.width + gap));
      if (rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2) idx = cards.length - 1;
      Array.prototype.forEach.call(dots, function (d, i) { d.classList.toggle('on', i === idx); });
    }, { passive: true });
    Array.prototype.forEach.call(cards, function (c) {
      c.addEventListener('click', function () { openModal(c); });
    });
    render();
  });
})();
