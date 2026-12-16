/* &together demo – small progressive enhancements only:
   mobile menu, desktop dropdowns, FAQ accordion, demo booking card, inert links, scroll reveals. Nothing is ever sent. */
(function () {
  'use strict';
  var doc = document;

  /* Inert links (pages/resources not in this demo) */
  doc.addEventListener('click', function (e) {
    var a = e.target.closest('a[aria-disabled="true"]');
    if (a) e.preventDefault();
  });

  /* ---------- Mobile menu ---------- */
  var burger = doc.querySelector('.burger');
  var panel = doc.getElementById('mobile-menu');
  if (burger && panel) {
    var closeBtn = panel.querySelector('.mclose');
    var focusables = function () {
      return Array.prototype.filter.call(
        panel.querySelectorAll('a[href], button:not([disabled])'),
        function (el) { return el.offsetParent !== null; }
      );
    };
    var openMenu = function () {
      panel.hidden = false;
      burger.setAttribute('aria-expanded', 'true');
      doc.body.classList.add('menu-open');
      closeBtn.focus();
    };
    var closeMenu = function (returnFocus) {
      panel.hidden = true;
      burger.setAttribute('aria-expanded', 'false');
      doc.body.classList.remove('menu-open');
      if (returnFocus !== false) burger.focus();
    };
    burger.addEventListener('click', openMenu);
    closeBtn.addEventListener('click', function () { closeMenu(); });
    panel.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closeMenu(); return; }
      if (e.key !== 'Tab') return;
      var f = focusables(); if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    /* following a real link (incl. same-page #booking) closes the panel */
    panel.addEventListener('click', function (e) {
      var a = e.target.closest('a[href]');
      if (a && a.getAttribute('aria-disabled') !== 'true') closeMenu(false);
    });
    /* close if the viewport grows past the mobile breakpoint */
    var mq = window.matchMedia('(min-width: 1024px)');
    var onMq = function () { if (mq.matches && !panel.hidden) closeMenu(false); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }

  /* ---------- Desktop dropdowns ----------
     Garry 13 Dec 12:10 UK: the "About us" / "What we do" label is a link; a separate chevron button (.dd-toggle) opens the submenu.
     Hover and keyboard focus within the item also show it. aria-expanded mirrors whether the submenu is visible. */
  var dds = doc.querySelectorAll('.dd');
  var hoverable = window.matchMedia && window.matchMedia('(hover: hover)').matches;
  var sync = function (dd) {
    var btn = dd.querySelector('.dd-toggle');
    var ae = doc.activeElement;
    var focusOpens = dd.contains(ae) && ae !== btn; /* focus on the chevron itself does not open the menu */
    var vis = !dd.classList.contains('dd-closed') && (dd.classList.contains('open') || focusOpens ||
      (hoverable && dd.matches(':hover')));
    btn.setAttribute('aria-expanded', String(!!vis));
  };
  var closeAll = function (except) {
    Array.prototype.forEach.call(dds, function (dd) {
      if (dd === except) return;
      dd.classList.remove('open');
      sync(dd);
    });
  };
  Array.prototype.forEach.call(dds, function (dd) {
    var btn = dd.querySelector('.dd-toggle');
    btn.addEventListener('click', function () {
      var vis = btn.getAttribute('aria-expanded') === 'true';
      closeAll(dd);
      if (vis) { dd.classList.remove('open'); dd.classList.add('dd-closed'); }
      else { dd.classList.add('open'); dd.classList.remove('dd-closed'); }
      sync(dd);
    });
    dd.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        dd.classList.remove('open');
        dd.classList.add('dd-closed');
        btn.focus();
        sync(dd);
      }
    });
    dd.addEventListener('focusin', function () { sync(dd); });
    dd.addEventListener('focusout', function (e) {
      if (!dd.contains(e.relatedTarget)) {
        dd.classList.remove('open');
        /* keep a keyboard-opened menu closed while focus stays on the chevron */
        dd.classList.toggle('dd-closed', e.relatedTarget === btn);
      }
      setTimeout(function () { sync(dd); }, 0);
    });
    dd.addEventListener('mouseenter', function () { sync(dd); });
    dd.addEventListener('mouseleave', function () { dd.classList.remove('dd-closed'); sync(dd); });
  });
  doc.addEventListener('click', function (e) { if (!e.target.closest('.dd')) closeAll(null); });

  /* ---------- Mobile menu groups: chevron expands/collapses the sub-pages; the label navigates ---------- */
  Array.prototype.forEach.call(doc.querySelectorAll('.m-toggle'), function (btn) {
    var grp = btn.getAttribute('data-grp');
    var items = doc.querySelectorAll('.mlist li.s[data-grp="' + grp + '"]');
    var set = function (open) {
      btn.setAttribute('aria-expanded', String(open));
      Array.prototype.forEach.call(items, function (li) { li.hidden = !open; });
    };
    set(true); /* same as before: sub-pages listed when the menu opens */
    btn.addEventListener('click', function () { set(btn.getAttribute('aria-expanded') !== 'true'); });
  });

  /* ---------- FAQ accordion (only items with an answer in the design) ---------- */
  /* FAQs: items that were closed '+' in the design start closed when JS runs (Garry 14 Dec 2026 19:58 UK: "only the top plus works, please make all of them work").
     Without JS their answers stay visible, as in the markup. */
  Array.prototype.forEach.call(doc.querySelectorAll('.q[data-faq-start="closed"]'), function (btn) {
    var ans = doc.getElementById(btn.getAttribute('aria-controls')), ic = btn.querySelector('.ic');
    btn.setAttribute('aria-expanded', 'false');
    if (ans) ans.hidden = true;
    if (ic) ic.textContent = '+';
  });
  Array.prototype.forEach.call(doc.querySelectorAll('.q[aria-controls]'), function (btn) {
    var ans = doc.getElementById(btn.getAttribute('aria-controls'));
    var ic = btn.querySelector('.ic');
    btn.addEventListener('click', function () {
      var open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', String(open));
      ans.hidden = !open;
      if (ic) ic.textContent = open ? '–' : '+';
    });
  });

  /* ---------- Demo booking card / any demo form: never submits ---------- */
  Array.prototype.forEach.call(doc.querySelectorAll('form'), function (form) {
    var note = form.querySelector('.demo-note');
    var summary = form.querySelector('#booking-summary');
    var update = function () {
      if (!summary) return;
      var d = form.querySelector('input[name="day"]:checked');
      var t = form.querySelector('input[name="time"]:checked');
      summary.textContent = (d ? d.value : '–') + ' · ' + (t ? t.value : '–');
    };
    form.addEventListener('change', function () { update(); if (note) note.hidden = true; });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (note) { note.hidden = false; }
    });
  });
  /* ---------- Motion on all pages (Garry 13 Dec 12:17 UK): page hooks that feed the shared reveal system below ---------- */
  (function () {
    var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (calm || !('IntersectionObserver' in window)) return; /* static page, everything visible */
    /* Our story: pull quote revealed word by word (screen readers get the sentence once, unsplit) */
    Array.prototype.forEach.call(doc.querySelectorAll('.st-words'), function (p) {
      var t = p.textContent, words = t.split(/\s+/).filter(Boolean);
      var sr = doc.createElement('span'); sr.className = 'sr-only'; sr.textContent = t;
      var vis = doc.createElement('span'); vis.setAttribute('aria-hidden', 'true');
      words.forEach(function (w, i) {
        var s = doc.createElement('span'); s.className = 'w'; s.style.setProperty('--wi', i); s.textContent = w;
        vis.appendChild(s); if (i < words.length - 1) vis.appendChild(doc.createTextNode(' '));
      });
      p.textContent = ''; p.appendChild(sr); p.appendChild(vis);
      p.setAttribute('data-reveal', 'words');
    });
    /* & watermark drift on bands marked data-drift */
    var drifts = Array.prototype.slice.call(doc.querySelectorAll('[data-drift]'));
    if (drifts.length && window.requestAnimationFrame) {
      var dt = false;
      var drift = function () {
        dt = false;
        var vh = window.innerHeight;
        drifts.forEach(function (b) {
          var m = b.querySelector('.amp-mark'); if (!m) return;
          var r = b.getBoundingClientRect();
          if (r.bottom < 0 || r.top > vh) return;
          var p = (vh - r.top) / (vh + r.height);          /* 0 entering, 1 leaving */
          m.style.translate = '0 ' + ((0.5 - p) * 120).toFixed(1) + 'px';
        });
      };
      window.addEventListener('scroll', function () { if (!dt) { dt = true; window.requestAnimationFrame(drift); } }, { passive: true });
      drift();
    }
    /* Contact: a subtle rise on load */
    if (doc.body.classList.contains('page-contact')) doc.body.classList.add('ct-fx');
    /* Founder profiles: hero settles in on load */
    if (doc.querySelector('[data-pf-motion]')) doc.body.classList.add('pf-fx');
    /* Articles: light fade-ups for the body blocks and the side rail (the page itself is unchanged) */
    if (doc.body.classList.contains('t-article')) {
      Array.prototype.forEach.call(doc.querySelectorAll('.artbody .post > :not(.prose), .artbody .prose > *, .artbody .rail .card'), function (el) {
        if (!el.hasAttribute('data-reveal')) el.setAttribute('data-reveal', '');
      });
    }
    /* Our fees: fee rows slide in once on load (values never change or count) */
    Array.prototype.forEach.call(doc.querySelectorAll('.fee-rows'), function (fc) { fc.classList.add('fx'); });
  })();
  /* FAQs: answers fade in when opened; a chip bar slides in once the hero chips scroll away and marks the group you're in */
  Array.prototype.forEach.call(doc.querySelectorAll('.q[aria-controls]'), function (btn) {
    var ans = doc.getElementById(btn.getAttribute('aria-controls')), ic = btn.querySelector('.ic');
    btn.addEventListener('click', function () {
      if (ic) { ic.classList.remove('spin'); void ic.offsetWidth; ic.classList.add('spin'); }
      if (ans && !ans.hidden) { ans.classList.remove('fa-in'); void ans.offsetWidth; ans.classList.add('fa-in'); }
    });
  });
  (function () {
    var src = doc.querySelector('.faq-chips');
    if (!src || !('IntersectionObserver' in window)) return;
    var bar = doc.createElement('div'); bar.className = 'faq-bar'; bar.setAttribute('aria-hidden', 'true');
    var wrap = doc.createElement('div'); wrap.className = 'wrap';
    var clone = src.cloneNode(true); clone.classList.remove('faq-chips'); clone.removeAttribute('aria-label');
    Array.prototype.forEach.call(clone.querySelectorAll('a'), function (a) { a.setAttribute('tabindex', '-1'); });
    wrap.appendChild(clone); bar.appendChild(wrap); doc.body.appendChild(bar);
    var chips = Array.prototype.slice.call(clone.querySelectorAll('a'));
    var grps = chips.map(function (a) { return doc.querySelector(a.getAttribute('href')); });
    var heroGone = false, inList = false;
    var show = function () { bar.classList.toggle('on', heroGone && inList); };
    new IntersectionObserver(function (es) { heroGone = !es[0].isIntersecting && es[0].boundingClientRect.top < 0; show(); }).observe(src);
    var list = grps[0] && grps[0].parentElement;
    if (list) new IntersectionObserver(function (es) { inList = es[0].isIntersecting; show(); }, { rootMargin: '0px 0px -40% 0px' }).observe(list);
    var cur = -1;
    var spy = function () {
      var y = window.innerHeight * 0.3, idx = 0;
      grps.forEach(function (g, i) { if (g && g.getBoundingClientRect().top < y) idx = i; });
      if (idx !== cur) { cur = idx; chips.forEach(function (c, i) { c.classList.toggle('on', i === idx); }); }
    };
    var st = false;
    window.addEventListener('scroll', function () { if (!st) { st = true; window.requestAnimationFrame(function () { st = false; spy(); }); } }, { passive: true });
    spy();
    var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    [src].concat([clone]).forEach(function (nav) {
      nav.addEventListener('click', function (e) {
        var a = e.target.closest('a'); if (!a) return;
        var g = doc.querySelector(a.getAttribute('href')); if (!g || calm) return;
        g.classList.remove('faq-hit'); void g.offsetWidth; g.classList.add('faq-hit');
      });
    });
  })();
  /* once a reveal has played, drop its stagger delay so hover effects respond at once */
  doc.addEventListener('transitionend', function (e) {
    var t = e.target;
    if (t && t.hasAttribute && t.hasAttribute('data-reveal') && t.classList.contains('is-in')) t.style.setProperty('--rv-d', '0ms');
  });
  /* MOTION-ALL-HOOKS-END */

  /* ---------- Reveals + timeline line (progressive enhancement) ----------
     Content is visible by default. Only when JS runs, IntersectionObserver exists and motion is allowed
     do we add html.rv-on, under which [data-reveal] starts hidden and fades/slides in once.
     ?reveal=all or window.revealAll() shows everything at once (screenshots); so does printing. */
  (function () {
    var root = doc.documentElement;
    var items = Array.prototype.slice.call(doc.querySelectorAll('[data-reveal]'));
    var lines = Array.prototype.slice.call(doc.querySelectorAll('[data-timeline]'));
    if (!items.length && !lines.length) return;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var io = null, ticking = false;
    var revealAll = function () {
      root.classList.add('rv-all');
      items.forEach(function (el) { el.classList.add('is-in'); });
      lines.forEach(function (l) { l.style.setProperty('--tl', '1'); });
      if (io) { io.disconnect(); io = null; }
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
    var drawLines = function () {
      ticking = false;
      var vh = window.innerHeight || root.clientHeight;
      lines.forEach(function (l) {
        var r = l.getBoundingClientRect();
        var p = (vh * 0.7 - r.top) / (r.height || 1);
        l.style.setProperty('--tl', String(Math.max(0, Math.min(1, p)).toFixed(4)));
      });
    };
    function onScroll() { if (!ticking) { ticking = true; window.requestAnimationFrame(drawLines); } }
    window.revealAll = revealAll;
    window.addEventListener('beforeprint', revealAll);
    if (reduce || !('IntersectionObserver' in window) || !window.requestAnimationFrame) return; /* everything stays visible, line fully drawn */
    if (/[?&]reveal=all\b/.test(location.search)) { revealAll(); return; }
    /* anything already on screen is shown at once (no hide/flash) */
    var vh0 = window.innerHeight || root.clientHeight;
    items.forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.top < vh0 && r.bottom > 0) el.classList.add('is-in');
    });
    if (lines.length) { drawLines(); window.addEventListener('scroll', onScroll, { passive: true }); window.addEventListener('resize', onScroll, { passive: true }); }
    root.classList.add('rv-on');
    io = new IntersectionObserver(function (entries) {
      var n = 0;
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target;
        el.style.setProperty('--rv-d', Math.min(n, 4) * 90 + 'ms'); /* small stagger for siblings revealed together */
        n++;
        el.classList.add('is-in');
        io.unobserve(el);
      });
    }, { threshold: 0.15, rootMargin: '0px 0px -10% 0px' });
    items.forEach(function (el) { if (!el.classList.contains('is-in')) io.observe(el); });
  })();

  /* Pillar anchors: move keyboard focus to the section we scroll to */
  doc.addEventListener('click', function (e) {
    var a = e.target.closest('a[href="#plan"], a[href="#portfolio"], a[href="#together"]');
    if (!a || a.getAttribute('role') === 'tab') return;
    var t = doc.getElementById(a.getAttribute('href').slice(1));
    if (t) setTimeout(function () { t.focus({ preventScroll: true }); }, 0);
  });
  /* Our approach motion: staggered fade-up on the six principles + slow drift on the & watermark.
     transform/opacity/translate only; skipped entirely under prefers-reduced-motion; content is visible without JS. */
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var pf = doc.getElementById('portfolio-principles');
  if (pf && !calm && 'IntersectionObserver' in window) {
    var items = Array.prototype.slice.call(pf.children);
    var below = items.filter(function (el) { return el.getBoundingClientRect().top > window.innerHeight * 0.92; });
    below.forEach(function (el, i) { el.classList.add('rv'); el.style.setProperty('--rv-d', ((i % 3) * 110) + 'ms'); });
    var io = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('rv-in'); io.unobserve(en.target); } });
    }, { threshold: 0.15, rootMargin: '0px 0px -6% 0px' });
    below.forEach(function (el) { io.observe(el); });
  }
  var band = doc.querySelector('#together .amp-mark');
  if (band && !calm) {
    var host = band.parentElement, tick = false;
    var drift = function () {
      tick = false;
      var r = host.getBoundingClientRect(), vh = window.innerHeight;
      if (r.bottom < 0 || r.top > vh) return;
      var p = (vh - r.top) / (vh + r.height);          /* 0 as the band enters, 1 as it leaves */
      band.style.translate = '0 ' + Math.round((0.5 - p) * 90) + 'px';
    };
    window.addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(drift); } }, { passive: true });
    window.addEventListener('resize', drift);
    drift();
  }

  /* ---------- Motion: purpose panels, scroll reveals (Garry 13 Dec 11:20 UK) ---------- */
  var reduceMq = window.matchMedia('(prefers-reduced-motion: reduce)');
  var reduced = function () { return reduceMq.matches; };

  /* Our purpose panels: one always open; FLIP slide for the title strips on desktop */
  Array.prototype.forEach.call(doc.querySelectorAll('.pp'), function (pp) {
    var items = Array.prototype.slice.call(pp.querySelectorAll('.pp-item'));
    var btns = items.map(function (it) { return it.querySelector('.pp-btn'); });
    var heads = items.map(function (it) { return it.querySelector('.pp-h'); });
    var regions = items.map(function (it) { return it.querySelector('.pp-c'); });
    if (!items.length) return;
    var wide = window.matchMedia('(min-width: 1024px)');
    var current = -1;
    var setState = function (i) {
      items.forEach(function (it, j) {
        var on = j === i;
        it.classList.toggle('is-open', on);
        btns[j].setAttribute('aria-expanded', String(on));
        regions[j].hidden = !on;
      });
      current = i;
    };
    pp.classList.add('is-js');
    setState(0);
    var open = function (i) {
      if (i === current) return;
      var animate = !reduced();
      var first = heads.map(function (h) { return h.getBoundingClientRect(); });
      var clickedTop = first[i].top;
      setState(i);
      if (!wide.matches) {
        /* keep the tapped title under the finger when a panel above it closes */
        var shift = heads[i].getBoundingClientRect().top - clickedTop;
        if (shift) window.scrollTo({ top: window.pageYOffset + shift, left: 0, behavior: 'instant' });
      }
      if (!animate) return;
      if (wide.matches) {
        heads.forEach(function (h, j) {
          var dx = first[j].left - h.getBoundingClientRect().left;
          if (!dx) return;
          h.style.transition = 'none';
          h.style.transform = 'translateX(' + dx + 'px)';
          void h.offsetWidth;
          h.style.transition = 'transform 550ms cubic-bezier(.2,.7,.2,1)';
          h.style.transform = '';
          var done = function (e) {
            if (e && e.target !== h) return;
            h.style.transition = '';
            h.removeEventListener('transitionend', done);
          };
          h.addEventListener('transitionend', done);
          setTimeout(done, 700);
        });
      }
      var r = regions[i];
      r.classList.remove('pp-run');
      r.classList.add('pp-enter');
      void r.offsetWidth;
      r.classList.add('pp-run');
      r.classList.remove('pp-enter');
      setTimeout(function () { r.classList.remove('pp-run'); }, 700);
    };
    btns.forEach(function (b, i) {
      b.addEventListener('click', function () { open(i); });
      b.addEventListener('keydown', function (e) {
        var n = btns.length, next = null;
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next = (i + 1) % n;
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') next = (i - 1 + n) % n;
        else if (e.key === 'Home') next = 0;
        else if (e.key === 'End') next = n - 1;
        if (next === null) return;
        e.preventDefault();
        btns[next].focus();
      });
    });
  });

  /* Scroll reveals: home beats 2-7 and Our purpose sections below the hero.
     Only elements that start below the viewport are hidden, so nothing visible ever flashes. */
  if ('IntersectionObserver' in window && !reduced()) {
    var sections = doc.querySelectorAll('.page-home main > section:not(#beat-1), .page-our-purpose main > section:not(.hero)');
    var targets = [];
    Array.prototype.forEach.call(sections, function (sec) {
      var wrap = sec.querySelector(':scope > .wrap');
      if (!wrap) return;
      if (sec.id === 'beat-4') return; /* redesigned founders section uses its own [data-reveal] stagger */
      Array.prototype.forEach.call(wrap.children, function (el) {
        var group = el.classList.contains('g') && el.children.length > 1 && !el.classList.contains('pp');
        if (el.classList.contains('ribbon')) return; /* Home "Your plan, in three parts" ribbon is static: no reveal (Garry 14 Dec 2026 16:18 and 16:40 UK) */
        if (group) {
          Array.prototype.forEach.call(el.children, function (c, k) { targets.push([c, Math.min(k, 2) * 60]); });
        } else {
          targets.push([el, 0]);
        }
      });
    });
    var vh = window.innerHeight || doc.documentElement.clientHeight;
    var pending = [];
    var reveal = function (el) {
      if (!el.classList.contains('rv') || el.classList.contains('rv-in')) return;
      el.classList.add('rv-in');
      setTimeout(function () {
        el.classList.remove('rv', 'rv-in');
        el.style.transitionDelay = '';
      }, 700 + (parseInt(el.style.transitionDelay, 10) || 0));
    };
    var rvIo = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        rvIo.unobserve(en.target);
        reveal(en.target);
      });
    }, { rootMargin: '0px 0px -40px 0px', threshold: 0 });
    targets.forEach(function (t) {
      var el = t[0];
      if (el.getBoundingClientRect().top < vh) return;
      if (t[1]) el.style.transitionDelay = t[1] + 'ms';
      el.classList.add('rv');
      pending.push(el);
      rvIo.observe(el);
    });
    var revealAll = function () { pending.forEach(function (el) { rvIo.unobserve(el); reveal(el); }); };
    window.addEventListener('beforeprint', revealAll);
    if (reduceMq.addEventListener) reduceMq.addEventListener('change', function () { if (reduced()) revealAll(); });
  }
  /* About you motion (Garry 13 Dec 12:17 UK) */
  var ay = doc.querySelector('.page-about-you');
  if (ay) {
    var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var par = ay.querySelector('.ay-par img');
    if (par && !still) {
      var ptick = false;
      var pmove = function () {
        ptick = false;
        var r = par.parentElement.getBoundingClientRect(), vh = window.innerHeight;
        if (r.bottom < 0 || r.top > vh) return;
        var p = (r.top + r.height / 2 - vh / 2) / vh;      /* -0.5 .. 0.5 around the centre */
        par.style.transform = 'scale(1.08) translateY(' + (p * -40).toFixed(1) + 'px)';
      };
      window.addEventListener('scroll', function () { if (!ptick) { ptick = true; requestAnimationFrame(pmove); } }, { passive: true });
      pmove();
    }
    var rises = Array.prototype.slice.call(ay.querySelectorAll('.ay-rise, .ay-step'));
    if (rises.length && !still && 'IntersectionObserver' in window) {
      doc.documentElement.classList.add('js');
      var rio = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('rv-in'); rio.unobserve(e.target); } }); }, { threshold: 0.15 });
      rises.forEach(function (el) { rio.observe(el); });
    }
    var steps = Array.prototype.slice.call(ay.querySelectorAll('.ay-step'));
    var frames = Array.prototype.slice.call(ay.querySelectorAll('.ay-fimg'));
    var dots = Array.prototype.slice.call(ay.querySelectorAll('.ay-dots li'));
    if (steps.length && 'IntersectionObserver' in window) {
      var setStep = function (i) {
        steps.forEach(function (s, j) { s.classList.toggle('is-on', j === i); });
        frames.forEach(function (f, j) { f.classList.toggle('is-on', j === i); });
        dots.forEach(function (d, j) { d.classList.toggle('is-on', j === i); });
      };
      setStep(0);
      var sio = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) setStep(+e.target.getAttribute('data-step')); });
      }, { rootMargin: '-45% 0px -45% 0px' });
      steps.forEach(function (s) { sio.observe(s); });
    }
  }
})();

/* Click-to-play YouTube (youtube-nocookie) players: .ytp[data-yt]. Nothing is requested from YouTube until the button is clicked. */
(function () {
  var boxes = document.querySelectorAll('.ytp[data-yt]');
  Array.prototype.forEach.call(boxes, function (box) {
    var btn = box.querySelector('.ytp-btn');
    if (!btn) return;
    btn.addEventListener('click', function () {
      if (box.querySelector('iframe')) return;
      var id = box.getAttribute('data-yt'), title = box.getAttribute('data-yt-title') || 'Video';
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0';
      f.title = title;
      f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
      f.setAttribute('allowfullscreen', '');
      f.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
      box.innerHTML = '';
      box.appendChild(f);
      f.setAttribute('tabindex', '-1');
      try { f.focus({ preventScroll: true }); } catch (e) { f.focus(); }
    });
  });
})();

/* About you tabs (Garry 13 Dec 15:46 UK). Real ARIA tabs; #how-we-help opens the second tab, #your-challenges the first.
   Runs once per .ay-tabs on the page: About you, and the Our purpose tabs that reuse this component (Garry 14 Dec 2026 08:59 UK). */
Array.prototype.forEach.call(document.querySelectorAll('.ay-tabs'), function (root) {

  var tabs = Array.prototype.slice.call(root.querySelectorAll('[role="tab"]'));
  var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });
  var phs = Array.prototype.slice.call(root.querySelectorAll('.ay-tabs-ph'));
  var list = root.querySelector('[role="tablist"]');
  function select(i) {
    tabs.forEach(function (t, j) { t.setAttribute('aria-selected', j === i ? 'true' : 'false'); t.tabIndex = j === i ? 0 : -1; });
    panels.forEach(function (p, j) { p.classList.toggle('on', j === i); });
    phs.forEach(function (p, j) { p.classList.toggle('on', j === i); });
  }
  root.classList.add('js');
  list.hidden = false;
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { select(i); });
    t.addEventListener('keydown', function (e) {
      var n = null, k = e.key;
      if (k === 'ArrowRight' || k === 'ArrowDown') n = (i + 1) % tabs.length;
      else if (k === 'ArrowLeft' || k === 'ArrowUp') n = (i - 1 + tabs.length) % tabs.length;
      else if (k === 'Home') n = 0;
      else if (k === 'End') n = tabs.length - 1;
      if (n !== null) { e.preventDefault(); select(n); tabs[n].focus(); }
    });
  });
  function fromHash(scroll) {
    var h = decodeURIComponent(location.hash.replace('#', ''));
    var i = h === 'how-we-help' ? 1 : h === 'your-challenges' ? 0 : -1;
    /* Our purpose tabs use their own panel ids (op-who, op-challenges, op-help); #who-were-for is the section id, kept for the Three steps cue link. */
    if (i < 0 && h) { if (h === 'who-were-for') h = 'op-who'; i = panels.map(function (p) { return p.id; }).indexOf(h); if (i >= 0 && h.indexOf('op-') !== 0) i = -1; }
    if (i < 0) return;
    select(i);
    if (scroll) root.scrollIntoView({ block: 'start', behavior: 'auto' });
  }
  fromHash(!!location.hash);
  window.addEventListener('hashchange', function () { fromHash(true); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href="#how-we-help"], a[href="#your-challenges"]');
    if (!a) return;
    select(a.getAttribute('href') === '#how-we-help' ? 1 : 0);
    if (location.hash === a.getAttribute('href')) { e.preventDefault(); root.scrollIntoView({ block: 'start', behavior: 'auto' }); }
  });

});


/* ---------- "Who we're for" cue under the Three steps (Garry 13 Dec 2026 16:02 UK) ----------
   The down arrow starts a gentle bounce (translateY only) about 4 s after the cue comes into view, then loops.
   No movement with prefers-reduced-motion or without IntersectionObserver; without JS the cue is a static link. */
(function () {
  var arrows = document.querySelectorAll('.s3-cue-arrow');
  if (!arrows.length || !('IntersectionObserver' in window)) return;
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
  if (calm && calm.matches) return;
  Array.prototype.forEach.call(arrows, function (arrow) {
    var started = false;
    var io = new IntersectionObserver(function (entries) {
      if (started || !entries[0].isIntersecting) return;
      started = true;
      io.disconnect();
      setTimeout(function () {
        if (!(calm && calm.matches)) arrow.classList.add('is-bounce');
      }, 4000);
    }, { threshold: 0.6 });
    io.observe(arrow);
    if (calm && calm.addEventListener) calm.addEventListener('change', function () { if (calm.matches) arrow.classList.remove('is-bounce'); });
  });
})();

document.documentElement.classList.add('js');
/* Floating "Back to top" (Garry 13 Dec 16:03 UK; 16:04 UK "it should only show once you ,move down on a page").
   Shown after about 400px of scroll, hidden again under about 400px (visibility:hidden keeps it out of the tab order while hidden).
   Click: smooth scroll to the top and focus moves to the main content; jumps with no smooth scroll under reduced motion.
   Without JavaScript the link is a plain #main link. */
(function () {
  var a = document.querySelector('.to-top');
  if (!a) return;
  var THRESH = 400, on = false, ticking = false;
  /* Phones (Garry 13 Dec 16:57 UK "Phones: show it only when scrolling back up"): at 760px and under the button shows only
     while scrolling up and past about 450px; it hides while scrolling down and near the top. About 8px of movement in one
     direction counts, so small jitters don't flicker it. Desktop is unchanged. If it has keyboard focus it stays visible. */
  var phone = window.matchMedia ? window.matchMedia('(max-width:760px)') : { matches: false };
  var PTHRESH = 450, JITTER = 8, lastY = window.pageYOffset || 0, anchor = lastY, dir = 0, up = false;
  function setOn(show) {
    if (!show && on && document.activeElement === a && a.matches(':focus-visible')) show = true;
    if (show !== on) { on = show; a.classList.toggle('is-on', on); }
  }
  function update() {
    ticking = false;
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    if (phone.matches) {
      var d = y - lastY; lastY = y;
      if (d > 0) { if (dir !== 1) { dir = 1; anchor = y - d; } if (y - anchor >= JITTER) up = false; }
      else if (d < 0) { if (dir !== -1) { dir = -1; anchor = y - d; } if (anchor - y >= JITTER) up = true; }
      setOn(y >= PTHRESH && up);
      return;
    }
    lastY = y;
    setOn(on ? y > THRESH - 60 : y > THRESH); /* small hysteresis so it doesn't flicker at the threshold */
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  update();
  a.addEventListener('blur', function () { if (!ticking) { ticking = true; requestAnimationFrame(update); } });
  if (phone.addEventListener) phone.addEventListener('change', function () { lastY = window.pageYOffset || 0; anchor = lastY; dir = 0; up = false; if (!ticking) { ticking = true; requestAnimationFrame(update); } });
  a.addEventListener('click', function (e) {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    e.preventDefault();
    var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, left: 0, behavior: calm ? 'auto' : 'smooth' });
    var m = document.getElementById('main');
    if (m) { try { m.focus({ preventScroll: true }); } catch (err) { m.focus(); } }
    if (history.replaceState && location.hash) history.replaceState(null, '', location.pathname + location.search);
  });
})();
/* Home "How it starts" steps: scroll reveal (Garry 14 Dec 2026 15:04 UK: "the 1,2,3,4 etc should only show as you move further down,
   so align to the scrolling"). The "Your plan, in three parts" ribbon above is static, with no motion (Garry 14 Dec 2026 16:18 and
   16:40 UK: "remove the motion on these, just leave the colours"), so the steps no longer wait for a ribbon sequence.
   Steps 1 to 4 each fade up (550ms) when reached by scrolling:
      - desktop (1024px and up): step 1 shows when its top reaches 70% of the viewport height and steps 2, 3 and 4 follow
        after 125px of further scroll each;
      - below 1024px the steps stack, so each step shows when its own top reaches 70% of the viewport height.
   If the user scrolls fast, queued steps still play in order, 150ms apart. Once shown, a step stays shown.
   html.trail-anim is added only when JS runs, IntersectionObserver exists and motion is allowed; otherwise all steps are visible. */
(function () {
  var wrap = document.querySelector('.page-home #beat-5 [data-trail]');
  if (!wrap) return;
  var root = document.documentElement;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) return;
  var steps = Array.prototype.slice.call(wrap.querySelectorAll('.stp'));
  var shown = 0, wanted = 0, timer = null, ticking = false, all = false;
  var jumped = /(^|#)beat-5$/.test(location.hash || '');
  /* Recent scroll positions, so a jump or fast scroll is recognised even when it is animated
     (html{scroll-behavior:smooth} turns scrollTo and anchor jumps into a smooth scroll). */
  var hist = [[Date.now(), window.pageYOffset || root.scrollTop]];
  var JUMP = Math.max(300, (window.innerHeight || root.clientHeight) * 0.5), WINDOW = 300;
  var LINE = 0.7, GAP = 125, STAGGER = 150;
  function revealNext() {
    timer = null;
    if (shown >= steps.length) return;
    if (!all && shown >= wanted) return;
    /* QA R36 MED: after a jump or fresh #beat-5 load, steps already in view show straight away, with no fade and no stagger. */
    var instant = jumped && !all && docTop(steps[shown]) - (window.pageYOffset || root.scrollTop) < (window.innerHeight || root.clientHeight);
    if (instant) steps[shown].classList.add('now');
    steps[shown].classList.add('in');
    shown++;
    if (instant) { revealNext(); return; }
    if (shown < steps.length && (all || shown < wanted)) timer = setTimeout(revealNext, STAGGER);
  }
  function schedule() { if (!timer) timer = setTimeout(revealNext, shown === 0 ? 0 : STAGGER); }
  function docTop(el) { return el.getBoundingClientRect().top + (window.pageYOffset || root.scrollTop); }
  function update() {
    ticking = false;
    if (all || shown >= steps.length) return;
    var vh = window.innerHeight || root.clientHeight;
    var y = window.pageYOffset || root.scrollTop;
    /* A jump (anchor, End key, restored scroll, fast fling) moves far more than normal scrolling between checks. */
    var now = Date.now();
    hist.push([now, y]);
    while (hist.length > 1 && now - hist[0][0] > WINDOW) hist.shift();
    for (var k = 0; k < hist.length; k++) if (Math.abs(y - hist[k][1]) > JUMP) { jumped = true; break; }
    /* QA R36 MED: the steps' container (.trail-wrap) has its own generic scroll reveal (.rv, 600ms fade).
       After a jump or fresh #beat-5 load, if it is in view, show it at once with no fade. */
    if (jumped && wrap.classList.contains('rv') && !wrap.classList.contains('rv-in')) {
      var wr = wrap.getBoundingClientRect();
      if (wr.top < vh && wr.bottom > 0) { wrap.style.transition = 'none'; wrap.classList.add('rv-in'); }
    }
    var line = vh * LINE, n = 0, i;
    if (window.innerWidth >= 1024) {
      var first = docTop(steps[0]) - line;
      for (i = 0; i < steps.length; i++) if (y >= first + i * GAP) n++;
    } else {
      for (i = 0; i < steps.length; i++) if (docTop(steps[i]) - y <= line) n++;
    }
    /* QA R31: after a fresh load with #beat-5 or a jump, every step already in view shows straight away,
       even if it has not reached the 70% line. Steps below the viewport still reveal on scroll as before. */
    if (jumped) for (i = 0; i < steps.length; i++) if (i + 1 > n && docTop(steps[i]) - y < vh) n = i + 1;
    if (n > wanted) wanted = n;
    if (wanted > shown) schedule();
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  function showAll() { all = true; if (timer) { clearTimeout(timer); timer = null; } while (shown < steps.length) { steps[shown].classList.add('in'); shown++; } }
  try {
    root.classList.add('trail-anim');
    window.addEventListener('scroll', request, { passive: true });
    window.addEventListener('resize', request, { passive: true });
    window.addEventListener('hashchange', function () { if (/(^|#)beat-5$/.test(location.hash || '')) jumped = true; request(); setTimeout(request, 1200); });
    window.addEventListener('scrollend', request, { passive: true });
    window.addEventListener('load', function () { request(); setTimeout(request, 600); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(request);
    setTimeout(request, 1500);
    var sec = document.getElementById('beat-5');
    if (sec) sec.addEventListener('focusin', showAll);
    update();
  } catch (err) {
    root.classList.remove('trail-anim');
  }
})();

/* ---------- "How we get started." 5-step card: scroll-linked fill, snapping step to step (Garry 14 Dec 2026 14:32 UK; 14:40 UK) ----------
   Progress 0 -> 1 as the card scrolls through the viewport: 0 when the card top is at 80% of the viewport height,
   1 when the card bottom reaches 35% of the viewport height (or, for a tall card, when the card top reaches 8%,
   so the card is still in view when step 5 is reached, e.g. on phones). Progress is split into 5 equal bands; the
   band decides which single step is filled (1, 2, 3, 4, 5). No dot travels between steps. Scrolling back reverses it.
   Not started under prefers-reduced-motion; without JS the card stays as designed (step 1 filled).
   Later start (Garry 14 Dec 2026 16:41 UK: "please make this start moving when I have scrolled much further down"):
   step 1 stays filled until the whole card is in view and roughly centred, i.e. the card bottom reaches 75% of the
   viewport height (as an IntersectionObserver with threshold 1 and rootMargin '0px 0px -25% 0px' would fire). If the card
   is taller than that 75% zone (short screens), it starts when the card is fully in view and centred, or, if taller than
   the viewport, when the card middle reaches the viewport middle. At that point step 2 fills; from there the fill keeps
   the same pace (scroll distance per step) as before. Position-based, so it is right on load and after a hash jump too.
   Even spacing (Garry 14 Dec 2026 19:57 UK: "please make the movement start when it does now, but move evenly spaced as you move down
   the page - it seems to ump now between 2 and 5"): the start point is unchanged. From there steps 2, 3, 4, 5 each last the same scroll
   distance: 90% of the scroll left between the start point and the point where the card bottom leaves the top of the screen, split into
   3 equal parts. So step 5 is reached while the bottom of the card is still on screen, and each step lasts longer than before (about
   150-200px instead of about 95-130px), so a normal scroll no longer skips from 2 to 5.
   Marker-based end: the split now ends when the step-5 marker (not the card bottom) reaches max(80px, 10% of the viewport
   height) from the top, so every step, including step 5, fills while its marker is on screen at every width. */
(function () {
  var ol = document.querySelector('ol.steps5');
  if (!ol) return;
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
  var mks = [], ticking = false, active = false, current = -1;
  /* Card top position (px from viewport top) at which the fill may start moving. See comment above. */
  function lateStart(vh, h) {
    if (h <= vh * 0.75) return vh * 0.75 - h;
    return (vh - h) / 2;
  }
  function update() {
    ticking = false;
    if (!active) return;
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var r = ol.getBoundingClientRect();
    var start = vh * 0.8, end = Math.max(vh * 0.35 - r.height, vh * 0.08);
    var p = (start - r.top) / (start - end);
    var late = lateStart(vh, r.height);
    if (late < start - 0.2 * (start - end)) p = r.top > late ? 0 : 0.2 + (late - r.top) / (start - end);
    p = Math.max(0, Math.min(1, p));
    var n = Math.min(mks.length - 1, Math.floor(p * mks.length));
    if (late < start - 0.2 * (start - end)) {
      if (r.top > late) n = 0;
      else {
        var last = mks[mks.length - 1], dot = last.firstElementChild || last;
        var endTop = Math.max(80, vh * 0.1) - (dot.getBoundingClientRect().top - r.top);
        var perStep = Math.max(40, (late - endTop) / 3);
        n = Math.min(mks.length - 1, 1 + Math.floor((late - r.top) / perStep));
      }
    }
    if (n === current) return;
    current = n;
    mks.forEach(function (m, i) { m.classList.toggle('is-filled', i === n); });
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  function start() {
    if (active) return;
    active = true;
    current = -1;
    mks = Array.prototype.slice.call(ol.querySelectorAll('.mk'));
    ol.classList.add('s5-live');
    update();
  }
  function stop() {
    if (!active) return;
    active = false;
    current = -1;
    ol.classList.remove('s5-live');
    mks.forEach(function (m) { m.classList.remove('is-filled'); });
  }
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request, { passive: true });
  if (calm && calm.addEventListener) calm.addEventListener('change', function () { if (calm.matches) stop(); else start(); });
  if (!(calm && calm.matches)) start();
})();

/* Our story chapter anchors on a fresh hash load (QA R35 LOW, 14 Dec 2026): the browser's first jump can land before
   fonts and layout settle, so the chapter top drifts from the 24px that clicks and keyboard use. Once fonts are ready
   and the page has loaded, re-apply the same scroll (scroll-margin-top 24px) once, instantly. Skipped if the visitor
   has already scrolled, clicked, touched or typed, or if the hash changed. No effect without JS. */
(function () {
  if (!location.hash) return;
  var story = document.body.classList.contains('page-our-story');
  /* Our approach pillar anchors #plan / #portfolio / #together (Garry 14 Dec 2026 15:09 UK): on phones, about 390px, a fresh
     hash load landed with the ribbon top at about -2px instead of 20px. The browser's smooth jump starts before the web fonts
     arrive, and the font swap makes the "How we get started" card above about 22px shorter. Same cause and same fix as the
     Our story chapters above, so this block now covers both. Clicks are unchanged. */
  var pillar = document.body.classList.contains('page-our-approach');
  if (!story && !pillar) return;
  var id;
  try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
  var el = document.getElementById(id);
  if (!el) return;
  if (story && !el.classList.contains('os2-sec')) return;
  if (pillar && !(el.classList.contains('pillar-sec') && (id === 'plan' || id === 'portfolio' || id === 'together'))) return;
  var moved = false;
  function mark() { moved = true; }
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (t) { window.addEventListener(t, mark, { passive: true }); });
  window.addEventListener('hashchange', mark);
  function fix() {
    var h;
    try { h = decodeURIComponent(location.hash.slice(1)); } catch (e) { return; }
    if (moved || h !== id) return;
    var root = document.documentElement, prev = root.style.scrollBehavior;
    root.style.scrollBehavior = 'auto';
    el.scrollIntoView({ block: 'start', behavior: 'auto' });
    root.style.scrollBehavior = prev;
  }
  function settled() {
    var fonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    fonts.then(function () { requestAnimationFrame(function () { requestAnimationFrame(fix); }); });
  }
  if (document.readyState === 'complete') settled(); else window.addEventListener('load', settled);
})();

/* Home founders portraits, phones (QA R36 LOW): hide the back-to-top button while the portrait block is on screen at 760px and
   under, so it never covers Mohneet's portrait link or caption. Toggles .to-top-away on the button via IntersectionObserver.
   Desktop unchanged. Without JS or IntersectionObserver the button behaves as before. */
(function () {
  var btn = document.querySelector('.to-top');
  var block = document.querySelector('.page-home .hf-portraits');
  if (!btn || !block || !('IntersectionObserver' in window)) return;
  var mq = window.matchMedia ? window.matchMedia('(max-width:760px)') : { matches: false };
  var visible = false;
  /* QA R37 MED: never hide the button while it has keyboard focus, or focus would drop to the page body.
     While it is focused the hide is skipped; on blur it is re-evaluated and hides if the block is still in view. */
  function apply() { var focused = document.activeElement === btn; btn.classList.toggle('to-top-away', !!(mq.matches && visible && !focused)); }
  btn.addEventListener('focus', apply);
  btn.addEventListener('blur', apply);
  new IntersectionObserver(function (es) { visible = es[0].isIntersecting; apply(); }, { threshold: 0 }).observe(block);
  if (mq.addEventListener) mq.addEventListener('change', apply); else if (mq.addListener) mq.addListener(apply);
})();

/* Home: client reviews. One review shown at a time; names (or Previous/Next on phones) switch between them.
   Does nothing if the section is absent. Without JS every review stays visible and the names are jump links. */
(function () {
  var sec = document.querySelector('#beat-3.rr');
  if (!sec) return;
  var panel = sec.querySelector('.rr-panel');
  var figs = Array.prototype.slice.call(sec.querySelectorAll('.rr-q'));
  if (!panel || !figs.length) return;
  var cur = sec.querySelector('.rr-cur');
  var pager = sec.querySelector('.rr-pager');
  var btns = Array.prototype.slice.call(sec.querySelectorAll('a.rr-name')).map(function (a, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'rr-name';
    b.textContent = a.textContent;
    b.setAttribute('aria-controls', 'rr-panel');
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', function () { show(i); });
    a.parentNode.replaceChild(b, a);
    return b;
  });
  /* names: show the first few, the rest behind a "show more" button */
  var SHOW = 4, list = sec.querySelector('.rr-names'), box = null, more = null, moreTxt = null, moreIco = null;
  function setOpen(open) {
    if (!box) return;
    box.classList.toggle('is-open', open);
    more.setAttribute('aria-expanded', open ? 'true' : 'false');
    moreTxt.textContent = open ? 'Show fewer' : 'Show ' + (btns.length - SHOW) + ' more reviews';
    moreIco.textContent = open ? '–' : '+';
  }
  if (list && btns.length > SHOW) {
    if (!list.id) list.id = 'rr-names';
    box = document.createElement('div');
    box.className = 'rr-list';
    list.parentNode.insertBefore(box, list);
    box.appendChild(list);
    btns.forEach(function (b, j) { if (j >= SHOW && b.parentNode) b.parentNode.classList.add('rr-extra'); });
    more = document.createElement('button');
    more.type = 'button';
    more.className = 'rr-more';
    more.setAttribute('aria-controls', list.id);
    moreIco = document.createElement('i');
    moreIco.setAttribute('aria-hidden', 'true');
    moreTxt = document.createElement('span');
    more.appendChild(moreIco);
    more.appendChild(moreTxt);
    more.addEventListener('click', function () { setOpen(!box.classList.contains('is-open')); });
    box.appendChild(more);
    setOpen(false);
  }
  var at = -1;
  function show(i) {
    i = (i + figs.length) % figs.length;
    if (i === at) return;
    if (box && i >= SHOW && !box.classList.contains('is-open')) setOpen(true);
    figs.forEach(function (f, j) { f.classList.toggle('is-on', j === i); f.hidden = j !== i; });
    btns.forEach(function (b, j) { b.setAttribute('aria-pressed', j === i ? 'true' : 'false'); });
    if (cur) cur.textContent = String(i + 1);
    at = i;
  }
  var start = 0;
  figs.forEach(function (f, j) { if (location.hash === '#' + f.id) start = j; });
  show(start);
  sec.classList.add('rr-js');
  panel.setAttribute('aria-live', 'polite');
  if (pager) {
    pager.hidden = false;
    var prev = pager.querySelector('.rr-prev'), next = pager.querySelector('.rr-next');
    if (prev) prev.addEventListener('click', function () { show(at - 1); });
    if (next) next.addEventListener('click', function () { show(at + 1); });
  }
})();

(function () {
  var nf = document.querySelector('.page-home [data-hm-news]');
  if (nf) nf.addEventListener('submit', function (e) { e.preventDefault(); });
})();

/* Our Fees page, from demo2 (T-112) */
(function () {
  var form = document.getElementById('fee-calc');
  if (!form) return;
  var amt = document.getElementById('fc-amount'), yrs = document.getElementById('fc-years');
  var R = 0.07, F1 = 0.01, F2 = 0.0167, MIN = 1000, MAX = 100000000;
  var q = function (k) { return form.querySelector('[data-fc="' + k + '"]'); };
  var fmt = function (n) { return Math.round(n).toLocaleString('en-GB'); };
  amt.readOnly = false; yrs.readOnly = false;
  function err(input, msg) {
    var id = input.id + '-err', e = document.getElementById(id);
    if (!msg) { if (e) e.remove(); input.removeAttribute('aria-invalid'); input.setAttribute('aria-describedby', input.id + '-hint'); return; }
    if (!e) { e = document.createElement('span'); e.className = 'fx-err'; e.id = id; input.parentNode.appendChild(e); }
    e.textContent = msg; input.setAttribute('aria-invalid', 'true');
    input.setAttribute('aria-describedby', input.id + '-hint ' + id);
  }
  var timer;
  function calc() {
    var a = parseFloat(String(amt.value).replace(/[^0-9.]/g, '')), n = parseInt(yrs.value, 10), ok = true;
    if (!(a >= MIN && a <= MAX)) { err(amt, 'Enter an amount between £1,000 and £100,000,000.'); ok = false; } else err(amt);
    if (!(n >= 1 && n <= 50)) { err(yrs, 'Enter a number of years between 1 and 50.'); ok = false; } else err(yrs);
    if (!ok) return;
    var v1 = a * Math.pow(1 + R - F1, n), v2 = a * Math.pow(1 + R - F2, n);
    q('amount').textContent = fmt(a);
    q('years').textContent = n;
    if (q('years').nextSibling) q('years').nextSibling.textContent = n === 1 ? ' year' : ' years';
    q('v1').textContent = fmt(v1); q('v2').textContent = fmt(v2);
    q('diff').textContent = fmt(Math.round(v1) - Math.round(v2));
    q('b1').style.width = '100%'; q('b2').style.width = (v2 / v1 * 100).toFixed(2) + '%';
  }
  function later() { clearTimeout(timer); timer = setTimeout(calc, 350); }
  amt.addEventListener('input', later); yrs.addEventListener('input', later);
  amt.addEventListener('blur', function () {
    var a = parseFloat(String(amt.value).replace(/[^0-9.]/g, ''));
    if (a >= MIN && a <= MAX) amt.value = fmt(a);
    calc();
  });
  yrs.addEventListener('change', calc);
  form.addEventListener('submit', function (e) { e.preventDefault(); calc(); });

})();
