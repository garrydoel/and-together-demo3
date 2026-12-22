/* &together Demo3 — /about-you/ Option 5: Horizontal Accordion / Expanding Pillars (T-186). Self-contained, no dependencies. */
(function () {
  "use strict";

  var stage = document.querySelector('[data-o5-stage]');
  if (!stage) return;

  var pillars = Array.prototype.slice.call(stage.querySelectorAll('[data-o5-pillar]'));
  if (!pillars.length) return;

  var motionOK = function () {
    return !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  };
  var isStacked = function () {
    return !!(window.matchMedia && window.matchMedia('(max-width: 1023px)').matches);
  };

  function pillarForId(id) {
    for (var i = 0; i < pillars.length; i++) {
      if (pillars[i].id === id) return pillars[i];
    }
    return null;
  }

  function pillarForHash(hash) {
    if (!hash || hash.charAt(0) !== '#') return null;
    var id;
    try { id = decodeURIComponent(hash.slice(1)); } catch (e) { return null; }
    return pillarForId(id);
  }

  function scrollToPillar(target, smooth) {
    var behavior = smooth && motionOK() ? 'smooth' : 'instant';
    try {
      target.scrollIntoView({ block: 'start', behavior: behavior });
    } catch (e) {
      target.scrollIntoView(true);
    }
  }

  function focusHeading(target) {
    var heading = target.querySelector('.o5-title');
    if (!heading) return;
    heading.setAttribute('tabindex', '-1');
    heading.focus();
  }

  function expandPillar(target, focusIt, scrollIt) {
    pillars.forEach(function (p) {
      var on = p === target;
      p.setAttribute('data-expanded', on ? 'true' : 'false');
      var spine = p.querySelector('.o5-spine');
      if (spine) spine.setAttribute('aria-expanded', on ? 'true' : 'false');
      p.classList.remove('is-entering');
      if (on) {
        void p.offsetWidth; // restart the fade-in cleanly
        p.classList.add('is-entering');
      }
    });
    if (focusIt) focusHeading(target);
    if (scrollIt) scrollToPillar(target, true);
  }

  function indexOfPillar(el) {
    for (var i = 0; i < pillars.length; i++) {
      if (pillars[i].contains(el)) return i;
    }
    return -1;
  }

  // Click on a collapsed spine expands that chapter. Native <button> gives Enter/Space for free.
  // The spine is hidden once expanded, so focus moves to the new chapter heading (keeps keyboard position).
  pillars.forEach(function (p) {
    var spine = p.querySelector('.o5-spine');
    if (!spine) return;
    spine.addEventListener('click', function () {
      if (p.getAttribute('data-expanded') === 'true') return;
      expandPillar(p, true, isStacked());
    });
  });

  // Arrow / Home / End navigation from a spine button or the focused chapter heading.
  stage.addEventListener('keydown', function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var t = e.target;
    if (!t || !t.classList) return;
    if (!t.classList.contains('o5-spine') && !t.classList.contains('o5-title')) return;
    var idx = indexOfPillar(t);
    if (idx < 0) return;
    var next = -1;
    if (e.key === 'ArrowRight') next = (idx + 1) % pillars.length;
    else if (e.key === 'ArrowLeft') next = (idx - 1 + pillars.length) % pillars.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = pillars.length - 1;
    if (next < 0) return;
    e.preventDefault();
    expandPillar(pillars[next], true, false);
  });

  // Hash deep-links: on load, on hashchange, and in-page links inside the band.
  function fromHash(smooth) {
    var target = pillarForHash(location.hash);
    if (!target) return false;
    expandPillar(target, false, false);
    scrollToPillar(target, smooth);
    return true;
  }

  if (fromHash(false)) {
    // Fonts/images can shift layout after first paint; settle once more on load.
    window.addEventListener('load', function () {
      var t = pillarForHash(location.hash);
      if (t && t.getAttribute('data-expanded') === 'true') scrollToPillar(t, false);
    });
  }

  window.addEventListener('hashchange', function () { fromHash(true); });

  var band = stage.closest('.o5-band') || document;
  Array.prototype.forEach.call(band.querySelectorAll('a[href^="#"]'), function (a) {
    var target = pillarForHash(a.getAttribute('href'));
    if (!target) return;
    a.addEventListener('click', function (e) {
      if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (window.history && history.pushState && location.hash !== a.getAttribute('href')) {
        history.pushState(null, '', a.getAttribute('href'));
      }
      expandPillar(target, false, false);
      scrollToPillar(target, true);
    });
  });
})();
