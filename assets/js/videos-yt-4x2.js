/* &together Demo3 T-173: /insights/videos/ #latest 4x2 YouTube grid.
   Opens each .vy42 card in the lite modal (classes from youtube-strip.css). No YouTube requests until a card is clicked.
   Standalone: #latest has no data-yt-strip, so youtube-16x9.js never turns it into a carousel. */
(function () {
  'use strict';
  var cards = document.querySelectorAll('.vy42 .yt-card[data-yt]');
  if (!cards.length) return;
  var modal = null, lastFocus = null, prevOverflow = '';

  function ensureModal() {
    if (modal) return modal;
    modal = document.createElement('div');
    modal.className = 'yt-modal';
    modal.hidden = true;
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.innerHTML = '<div class="yt-modal-box is-wide"><button type="button" class="yt-modal-close" aria-label="Close video">×</button></div><p class="yt-modal-cap"></p>';
    document.body.appendChild(modal);
    modal.addEventListener('click', function (e) { if (e.target === modal) closeModal(); });
    modal.querySelector('.yt-modal-close').addEventListener('click', closeModal);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !modal.hidden) closeModal(); });
    return modal;
  }

  function openModal(card) {
    var id = card.getAttribute('data-yt'), title = card.getAttribute('data-yt-title') || 'YouTube video';
    var m = ensureModal(), box = m.querySelector('.yt-modal-box');
    var old = box.querySelector('iframe'); if (old) old.remove();
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0&playsinline=1';
    f.title = title;
    f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
    f.setAttribute('allowfullscreen', '');
    f.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
    box.appendChild(f);
    m.setAttribute('aria-label', title);
    m.querySelector('.yt-modal-cap').textContent = title;
    lastFocus = card;
    prevOverflow = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    m.hidden = false;
    m.querySelector('.yt-modal-close').focus();
  }

  function closeModal() {
    if (!modal || modal.hidden) return;
    var f = modal.querySelector('iframe'); if (f) f.remove();
    modal.hidden = true;
    document.documentElement.style.overflow = prevOverflow;
    if (lastFocus) { lastFocus.focus(); lastFocus = null; }
  }

  Array.prototype.forEach.call(cards, function (card) {
    card.addEventListener('click', function (e) { e.preventDefault(); openModal(card); });
  });
})();
