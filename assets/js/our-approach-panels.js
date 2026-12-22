/* /our-approach/ #plan visual panels: centred modal lightbox (T-181). Self-contained. */
(function () {
  'use strict';
  var scrim = document.getElementById('oa-plan-modal');
  if (!scrim) return;
  var card = scrim.querySelector('.oa-pm-card');
  var body = scrim.querySelector('.oa-pm-body');
  var tabs = Array.prototype.slice.call(scrim.querySelectorAll('[data-oa-panel-tab]'));
  var panels = { engine: document.getElementById('oa-pm-panel-engine'), timeline: document.getElementById('oa-pm-panel-timeline'), calculator: document.getElementById('oa-pm-panel-calculator') };
  var order = ['engine', 'timeline', 'calculator'];
  var TITLE_IDS = { engine: 'oa-pm-title-engine', timeline: 'oa-pm-title-timeline', calculator: 'oa-pm-title-calculator' };
  var iframe = panels.calculator ? panels.calculator.querySelector('iframe') : null;
  var extLink = scrim.querySelector('[data-oa-panel-ext]');
  var current = 'engine';
  var lastTrigger = null;
  var SVGNS = 'http://www.w3.org/2000/svg';

  function isOpen() { return !scrim.hidden; }

  function drawEngine() {
    if (!isOpen() || current !== 'engine') return;
    var root = panels.engine.querySelector('.vp-engine');
    if (!root) return;
    var grid = root.querySelector('.eng-grid');
    var svg = root.querySelector('.eng-svg');
    var core = root.querySelector('.eng-core');
    if (!grid || !svg || !core) return;
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    if (window.innerWidth <= 960) return;
    var gr = grid.getBoundingClientRect();
    if (gr.width === 0 || gr.height === 0) return;
    svg.setAttribute('viewBox', '0 0 ' + gr.width + ' ' + gr.height);
    svg.setAttribute('width', gr.width);
    svg.setAttribute('height', gr.height);

    function line(x1, y1, x2, y2) {
      var n = document.createElementNS(SVGNS, 'line');
      n.setAttribute('x1', x1); n.setAttribute('y1', y1); n.setAttribute('x2', x2); n.setAttribute('y2', y2);
      n.setAttribute('stroke', '#858669'); n.setAttribute('stroke-width', '1.35');
      svg.appendChild(n);
    }
    var cr = core.getBoundingClientRect();
    var coreL = cr.left - gr.left, coreR = cr.right - gr.left;
    var coreCY = cr.top + cr.height / 2 - gr.top;

    var left = root.querySelectorAll('.eng-item-l');
    if (left.length) {
      var startX = left[0].getBoundingClientRect().right - gr.left;
      var spineX = startX + (coreL - startX) * 0.48;
      var ys = [];
      Array.prototype.forEach.call(left, function (it) {
        var r = it.getBoundingClientRect();
        var cy = r.top + r.height / 2 - gr.top;
        ys.push(cy);
        line(startX, cy, spineX, cy);
      });
      line(spineX, Math.min.apply(null, ys), spineX, Math.max.apply(null, ys));
      line(spineX, coreCY, coreL, coreCY);
    }
    var right = root.querySelectorAll('.eng-item-r');
    if (right.length) {
      var endX = right[0].getBoundingClientRect().left - gr.left;
      var spineRX = coreR + (endX - coreR) * 0.52;
      var rys = [];
      Array.prototype.forEach.call(right, function (it) {
        var r = it.getBoundingClientRect();
        var cy = r.top + r.height / 2 - gr.top;
        rys.push(cy);
        line(spineRX, cy, endX, cy);
      });
      line(spineRX, Math.min.apply(null, rys), spineRX, Math.max.apply(null, rys));
      line(coreR, coreCY, spineRX, coreCY);
    }
  }

  function schedule() {
    requestAnimationFrame(function () { requestAnimationFrame(drawEngine); });
  }

  function setTab(name, focusTab) {
    if (!panels[name]) return;
    current = name;
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-oa-panel-tab') === name;
      t.classList.toggle('is-active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.setAttribute('tabindex', on ? '0' : '-1');
      if (on && focusTab) t.focus();
    });
    order.forEach(function (k) { panels[k].hidden = k !== name; });
    card.setAttribute('aria-labelledby', TITLE_IDS[name]);
    card.classList.toggle('is-calc', name === 'calculator');
    if (extLink) extLink.hidden = name !== 'calculator';
    if (name === 'calculator' && iframe && !iframe.getAttribute('src')) {
      iframe.setAttribute('src', iframe.getAttribute('data-src'));
    }
    body.scrollTop = 0;
    if (name === 'engine') schedule();
  }

  function focusables() {
    return Array.prototype.filter.call(
      card.querySelectorAll('button,[href],input,select,textarea,iframe,[tabindex]'),
      function (el) {
        return el.tabIndex >= 0 && !el.disabled && !el.classList.contains('oa-pm-sentinel') && !el.closest('[hidden]') && (el.offsetWidth || el.offsetHeight || el.getClientRects().length);
      });
  }

  /* T-185 QA fix: Tab trap across the same-origin calculator iframe. */
  var INNER_SEL = 'a[href],button,input,select,textarea,summary,iframe,svg[tabindex],[tabindex],[contenteditable="true"]';

  function iframeDoc() {
    if (!iframe || !iframe.getAttribute('src')) return null;
    try { return iframe.contentDocument || null; } catch (err) { return null; }
  }

  function innerFocusables() {
    var doc = iframeDoc();
    if (!doc) return [];
    var seen = [];
    Array.prototype.forEach.call(doc.querySelectorAll(INNER_SEL), function (el) {
      if (seen.indexOf(el) !== -1) return;
      if (!(el.tabIndex >= 0) || el.disabled) return;
      if (el.closest('[hidden]')) return;
      var det = el.parentNode && el.parentNode.closest ? el.parentNode.closest('details') : null;
      while (det) {
        if (!det.open) {
          var sum = null;
          for (var c = det.firstElementChild; c; c = c.nextElementSibling) {
            if (c.tagName && c.tagName.toLowerCase() === 'summary') { sum = c; break; }
          }
          if (el !== sum) return;
        }
        det = det.parentNode && det.parentNode.closest ? det.parentNode.closest('details') : null;
      }
      if (!(el.offsetWidth || el.offsetHeight || el.getClientRects().length)) return;
      seen.push(el);
    });
    return seen;
  }

  function parentBeforeIframe(f) {
    var i = f.indexOf(iframe);
    if (i > 0) return f[i - 1];
    return f.length ? f[f.length - 1] : null;
  }

  function focusFirstParent() {
    var f = focusables();
    if (f.length) f[0].focus(); else card.focus();
  }

  function focusBeforeIframe() {
    var t = parentBeforeIframe(focusables());
    if (t) t.focus(); else card.focus();
  }

  /* Returns true when it handled (and prevented) the Tab. */
  function innerTab(e, doc) {
    if (!isOpen() || current !== 'calculator') return false;
    var inner = innerFocusables();
    if (!inner.length) return false;
    var a = doc.activeElement;
    if (!e.shiftKey && a === inner[inner.length - 1]) {
      e.preventDefault(); focusFirstParent(); return true;
    }
    if (e.shiftKey && a === inner[0]) {
      e.preventDefault(); focusBeforeIframe(); return true;
    }
    if (e.shiftKey && (!a || a === doc.body || a === doc.documentElement)) {
      e.preventDefault(); inner[inner.length - 1].focus(); return true;
    }
    return false;
  }

  function onInnerKeydown(e) {
    if (e.key !== 'Tab' || e.ctrlKey || e.metaKey || e.altKey) return;
    var doc = iframeDoc();
    if (doc) innerTab(e, doc);
  }

  function bindIframe() {
    var doc = iframeDoc();
    if (!doc) return;
    try {
      if (doc.__oaPmTrap) return;
      doc.__oaPmTrap = true;
      doc.addEventListener('keydown', onInnerKeydown);
    } catch (err) { /* cross-origin or detached */ }
  }

  if (iframe) {
    iframe.addEventListener('load', bindIframe);
    var d0 = iframeDoc();
    if (d0 && d0.readyState === 'complete') bindIframe();
  }

  function mkSentinel() {
    var s = document.createElement('span');
    s.className = 'oa-pm-sentinel';
    s.setAttribute('tabindex', '0');
    s.setAttribute('aria-hidden', 'true');
    return s;
  }
  var sentStart = mkSentinel(), sentEnd = mkSentinel();
  card.insertBefore(sentStart, card.firstChild);
  card.appendChild(sentEnd);

  function onSentStart() {
    if (current === 'calculator') {
      var inner = innerFocusables();
      if (inner.length) { inner[inner.length - 1].focus(); return; }
    }
    var f = focusables();
    if (f.length) f[f.length - 1].focus(); else card.focus();
  }
  sentStart.addEventListener('focus', onSentStart);
  sentEnd.addEventListener('focus', focusFirstParent);

  function open(name, trigger) {
    lastTrigger = trigger || document.activeElement;
    scrim.hidden = false;
    document.body.classList.add('oa-pm-lock');
    setTab(name, false);
    var close = scrim.querySelector('[data-oa-panel-close]');
    (close || card).focus();
    schedule();
  }

  function close() {
    if (!isOpen()) return;
    scrim.hidden = true;
    document.body.classList.remove('oa-pm-lock');
    if (lastTrigger && document.contains(lastTrigger)) lastTrigger.focus();
    lastTrigger = null;
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-oa-panel-open]'), function (b) {
    b.addEventListener('click', function () { open(b.getAttribute('data-oa-panel-open'), b); });
  });
  tabs.forEach(function (t) {
    t.addEventListener('click', function () { setTab(t.getAttribute('data-oa-panel-tab'), false); });
  });
  Array.prototype.forEach.call(scrim.querySelectorAll('[data-oa-panel-close]'), function (b) {
    b.addEventListener('click', close);
  });
  scrim.addEventListener('click', function (e) { if (e.target === scrim) close(); });

  document.addEventListener('keydown', function (e) {
    if (!isOpen()) return;
    if (e.key === 'Escape' || e.key === 'Esc') { e.preventDefault(); close(); return; }
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && e.target.closest && e.target.closest('[role="tablist"]')) {
      e.preventDefault();
      var i = order.indexOf(current);
      i = (i + (e.key === 'ArrowRight' ? 1 : order.length - 1)) % order.length;
      setTab(order[i], true);
      return;
    }
    if (e.key === 'Tab') {
      if (document.activeElement === sentEnd) { e.preventDefault(); focusFirstParent(); return; }
      if (document.activeElement === sentStart) { e.preventDefault(); onSentStart(); return; }
      if (document.activeElement === iframe && !e.ctrlKey && !e.metaKey && !e.altKey) {
        var idoc = iframeDoc();
        if (idoc && innerTab(e, idoc)) return;
      }
      var f = focusables();
      if (!f.length) { e.preventDefault(); card.focus(); return; }
      var first = f[0], last = f[f.length - 1], a = document.activeElement;
      if (!card.contains(a)) { e.preventDefault(); first.focus(); }
      else if (e.shiftKey && (a === first || a === card)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && a === last) { e.preventDefault(); first.focus(); }
    }
  });

  window.addEventListener('message', function (e) {
    if (e.origin === window.location.origin && e.data && e.data.type === 'oa-calc-close' && isOpen()) close();
  });

  window.addEventListener('resize', schedule);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
  var grid = panels.engine.querySelector('.eng-grid');
  if (grid && typeof ResizeObserver === 'function') new ResizeObserver(schedule).observe(grid);
})();
