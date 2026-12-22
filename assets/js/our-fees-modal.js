/* &together Demo3 — /our-fees/ Hybrid v1 fee calculator modal (T-183)
   From the approved mock-up (previews/demo3-our-fees-5-options/html/assets/js/our-fees-modal.js), Option 5 accordion removed.
   Uses exact Demo3 formula from assets/js/site.js: v = a * Math.pow(1 + 0.07 - F, n)
   Ids are prefixed ofh- so the site.js #fee-calc handler (T-112) never binds to this form. */
(function () {
  var R = 0.07, F1 = 0.01, F2 = 0.0167, MIN = 1000, MAX = 100000000;
  var fmt = function (n) { return Math.round(n).toLocaleString('en-GB'); };
  var fmtShort = function (n) {
    if (n >= 1000000) return '£' + (n / 1000000).toFixed(n >= 10000000 ? 1 : 2).replace(/\.00$/, '') + 'm';
    if (n >= 1000) return '£' + Math.round(n / 1000) + 'k';
    return '£' + Math.round(n);
  };

  /* Modal open/close with focus trap, body scroll lock, Esc & backdrop close */
  var modal = document.getElementById('fee-calc-modal');
  var lastTrigger = null;

  function openModal(trigger) {
    if (!modal) return;
    lastTrigger = trigger || document.activeElement;
    modal.hidden = false;
    document.body.classList.add('of-modal-open');
    var first = modal.querySelector('#ofh-fc-amount') || modal.querySelector('.of-modal-close');
    if (first) setTimeout(function () { first.focus(); }, 20);
  }

  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.classList.remove('of-modal-open');
    if (lastTrigger && typeof lastTrigger.focus === 'function') lastTrigger.focus();
  }

  document.querySelectorAll('[data-open-fee-calc]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      openModal(btn);
    });
  });

  if (modal) {
    modal.querySelectorAll('[data-close-fee-calc]').forEach(function (btn) {
      btn.addEventListener('click', closeModal);
    });
    modal.addEventListener('click', function (e) {
      if (e.target === modal) closeModal();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !modal.hidden) {
        e.preventDefault();
        closeModal();
      }
      if (e.key === 'Tab' && !modal.hidden) {
        var focusable = modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusable.length) return;
        var first = focusable[0], last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault(); last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault(); first.focus();
        }
      }
    });
  }

  /* Interactive Fee Calculator + SVG compounding curve */
  var form = document.getElementById('ofh-fee-calc');
  var amt = document.getElementById('ofh-fc-amount');
  var yrs = document.getElementById('ofh-fc-years');
  if (form && amt && yrs) {
    var q = function (k) { return form.querySelector('[data-fc="' + k + '"]'); };
    var setText = function (k, v) { var el = q(k); if (el) el.textContent = v; };
    var setWidth = function (k, v) { var el = q(k); if (el) el.style.width = v; };

    function err(input, msg) {
      var id = input.id + '-err', el = document.getElementById(id);
      if (!msg) {
        if (el) el.remove();
        input.removeAttribute('aria-invalid');
        input.setAttribute('aria-describedby', input.id + '-hint');
        return;
      }
      if (!el) {
        el = document.createElement('span');
        el.className = 'of-err';
        el.id = id;
        if (input.parentNode) input.parentNode.appendChild(el);
      }
      el.textContent = msg;
      input.setAttribute('aria-invalid', 'true');
      input.setAttribute('aria-describedby', input.id + '-hint ' + id);
    }

    function drawChart(a, n) {
      var svg = document.getElementById('ofh-fc-chart');
      if (!svg) return;
      var W = 540, H = 136, PL = 56, PR = 16, PT = 12, PB = 26;
      var iw = W - PL - PR, ih = H - PT - PB;
      var maxV = a * Math.pow(1 + R - F1, n);
      var minV = a;
      if (maxV <= minV) maxV = minV + 1;
      var xOf = function (t) { return PL + (t / n) * iw; };
      var yOf = function (v) { return PT + ih - ((v - minV) / (maxV - minV)) * ih; };

      var pts1 = [], pts2 = [];
      for (var t = 0; t <= n; t++) {
        pts1.push(xOf(t).toFixed(1) + ',' + yOf(a * Math.pow(1 + R - F1, t)).toFixed(1));
        pts2.push(xOf(t).toFixed(1) + ',' + yOf(a * Math.pow(1 + R - F2, t)).toFixed(1));
      }
      var area = 'M' + pts1.join(' L') + ' L' + pts2.slice().reverse().join(' L') + ' Z';
      var midT = Math.round(n / 2);
      var midV = (minV + maxV) / 2;

      svg.innerHTML =
        '<line x1="' + PL + '" y1="' + PT + '" x2="' + (W - PR) + '" y2="' + PT + '" stroke="#E4E3D3" stroke-width="1"/>' +
        '<line x1="' + PL + '" y1="' + yOf(midV).toFixed(1) + '" x2="' + (W - PR) + '" y2="' + yOf(midV).toFixed(1) + '" stroke="#E4E3D3" stroke-width="1"/>' +
        '<line x1="' + PL + '" y1="' + (PT + ih) + '" x2="' + (W - PR) + '" y2="' + (PT + ih) + '" stroke="#C5C4AE" stroke-width="1"/>' +
        '<text x="' + (PL - 8) + '" y="' + (PT + 4) + '" text-anchor="end" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">' + fmtShort(maxV) + '</text>' +
        '<text x="' + (PL - 8) + '" y="' + (yOf(midV) + 4).toFixed(1) + '" text-anchor="end" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">' + fmtShort(midV) + '</text>' +
        '<text x="' + (PL - 8) + '" y="' + (PT + ih + 4) + '" text-anchor="end" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">' + fmtShort(a) + '</text>' +
        '<text x="' + PL + '" y="' + (H - 8) + '" text-anchor="start" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">Yr 0</text>' +
        '<text x="' + xOf(midT).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">Yr ' + midT + '</text>' +
        '<text x="' + (W - PR) + '" y="' + (H - 8) + '" text-anchor="end" font-family="Inter,sans-serif" font-size="11" fill="#5C5B4E">Yr ' + n + '</text>' +
        '<path d="' + area + '" fill="#ECE9D6" opacity="0.9"/>' +
        '<polyline points="' + pts2.join(' ') + '" fill="none" stroke="#7B7C68" stroke-width="2" stroke-dasharray="5 4"/>' +
        '<polyline points="' + pts1.join(' ') + '" fill="none" stroke="#4E4F24" stroke-width="2.5"/>' +
        '<circle cx="' + xOf(n).toFixed(1) + '" cy="' + yOf(a * Math.pow(1 + R - F2, n)).toFixed(1) + '" r="3.5" fill="#7B7C68"/>' +
        '<circle cx="' + xOf(n).toFixed(1) + '" cy="' + yOf(a * Math.pow(1 + R - F1, n)).toFixed(1) + '" r="4" fill="#4E4F24"/>';
    }

    var timer;
    function calc() {
      var a = parseFloat(String(amt.value).replace(/[^0-9.]/g, ''));
      var n = parseInt(yrs.value, 10);
      var ok = true;
      if (!(a >= MIN && a <= MAX)) { err(amt, 'Enter an amount between £1,000 and £100,000,000.'); ok = false; } else err(amt);
      if (!(n >= 1 && n <= 50)) { err(yrs, 'Enter a number of years between 1 and 50.'); ok = false; } else err(yrs);
      if (!ok) return;
      var v1 = a * Math.pow(1 + R - F1, n);
      var v2 = a * Math.pow(1 + R - F2, n);
      setText('amount', fmt(a));
      setText('years', n);
      setText('years-unit', n === 1 ? 'year' : 'years');
      setText('v1', fmt(v1));
      setText('v2', fmt(v2));
      setText('diff', fmt(Math.round(v1) - Math.round(v2)));
      setWidth('b1', '100%');
      setWidth('b2', (v2 / v1 * 100).toFixed(2) + '%');
      drawChart(a, n);
    }

    amt.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(calc, 250); });
    yrs.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(calc, 250); });
    amt.addEventListener('blur', function () {
      var a = parseFloat(String(amt.value).replace(/[^0-9.]/g, ''));
      if (a >= MIN && a <= MAX) amt.value = fmt(a);
      calc();
    });
    yrs.addEventListener('change', calc);
    form.addEventListener('submit', function (e) { e.preventDefault(); calc(); });
    calc();
  }

  /* "Read the fees FAQs" modal (#offaq-modal): same shell as the calculator modal.
     Only an unmodified primary click opens it; modified/middle clicks and no-JS follow the link. */
  var faqModal = document.getElementById('offaq-modal');
  var faqTrigger = null;
  var FAQ_FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

  function faqFocusable() {
    return Array.prototype.filter.call(faqModal.querySelectorAll(FAQ_FOCUSABLE), function (el) {
      return el.offsetWidth > 0 || el.offsetHeight > 0 || el.getClientRects().length > 0;
    });
  }

  function openFaqModal(trigger) {
    if (!faqModal) return;
    faqTrigger = trigger || document.activeElement;
    faqModal.hidden = false;
    document.body.classList.add('of-modal-open');
    var body = faqModal.querySelector('.offaq-body');
    if (body) body.scrollTop = 0;
    var first = faqModal.querySelector('.of-modal-close');
    if (first) setTimeout(function () { first.focus(); }, 20);
  }

  function closeFaqModal() {
    if (!faqModal || faqModal.hidden) return;
    faqModal.hidden = true;
    document.body.classList.remove('of-modal-open');
    if (faqTrigger && typeof faqTrigger.focus === 'function') faqTrigger.focus();
  }

  if (faqModal) {
    document.querySelectorAll('[data-open-faqs-modal]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        openFaqModal(link);
      });
    });
    faqModal.querySelectorAll('[data-close-faqs-modal]').forEach(function (btn) {
      btn.addEventListener('click', closeFaqModal);
    });
    faqModal.addEventListener('click', function (e) {
      if (e.target === faqModal) closeFaqModal();
    });
    document.addEventListener('keydown', function (e) {
      if (faqModal.hidden) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        closeFaqModal();
        return;
      }
      if (e.key === 'Tab') {
        var focusable = faqFocusable();
        if (!focusable.length) { e.preventDefault(); return; }
        var first = focusable[0], last = focusable[focusable.length - 1];
        var active = document.activeElement;
        if (!faqModal.contains(active)) {
          e.preventDefault();
          (e.shiftKey ? last : first).focus();
        } else if (e.shiftKey && active === first) {
          e.preventDefault(); last.focus();
        } else if (!e.shiftKey && active === last) {
          e.preventDefault(); first.focus();
        }
      }
    });
  }
})();
