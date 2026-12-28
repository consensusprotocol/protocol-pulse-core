/* Protocol Pulse design system (design_f): theme, chrome, data states, saved briefs, newsletter.
   From docs/homepage_reforge/prototypes/_src/core_f.js. The page never talks to an AI service.
   Data states: LIVE, STALE (dimmed and dated) and UNAVAILABLE (never shows an old number as current). The time the
   source gives for a value and the time this browser last checked are kept apart and both are shown. */
window.PP = (function () {
  'use strict';
  var MP = 'https://mempool.space', TZ = 'America/New_York', MIN = 60e3, HR = 3600e3;
  function dtf(o) { o.timeZone = TZ; return new Intl.DateTimeFormat('en-US', o); }
  var fT = dtf({hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}), fTs = dtf({hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'});
  var fD = dtf({month: 'short', day: 'numeric'}), nf0 = new Intl.NumberFormat('en-US', {maximumFractionDigits: 0});
  function q(s, r) { return (r || document).querySelector(s); }
  function qa(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* A visitor's clock can be wrong, which would make a fresh price look stale, so the page carries the server's time. A server
     time ahead of this clock always means that the clock is slow. One behind it can also mean an old page (the browser's own copy,
     a restored tab): it counts only when the page has just come over the network. */
  var skew = 0, ahead = (Number(document.documentElement.getAttribute('data-now')) || Date.now()) - Date.now();
  var came = (performance.getEntriesByType && performance.getEntriesByType('navigation')[0]) || {};
  if (ahead > 5 * MIN || (ahead < -5 * MIN && came.transferSize > 0)) skew = ahead;
  function now() { return Date.now() + skew; }

  function etTime(ms) { return fT.format(new Date(ms)) + ' ET'; }
  function etTimeS(ms) { return fTs.format(new Date(ms)) + ' ET'; }
  function etDate(ms) { return fD.format(new Date(ms)); }
  function etStamp(ms) { return (etDate(ms) === etDate(now()) ? '' : etDate(ms) + ', ') + etTime(ms); }
  function ago(ms) {
    var s = Math.max(0, Math.round((now() - ms) / 1000));
    if (s < 60) return s + ' s ago';
    var m = Math.floor(s / 60); if (m < 60) return m + ' min ago';
    var h = Math.floor(m / 60); return h < 48 ? h + ' h ago' : Math.floor(h / 24) + ' d ago';
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  var fmt = {
    usd: function (v) { return '$' + nf0.format(v); },
    int: function (v) { return nf0.format(v); },
    pct: function (v, d) { return (v > 0 ? '+' : v < 0 ? '\u2212' : '') + Math.abs(v).toFixed(d == null ? 1 : d) + '%'; },
    arrow: function (v) { return (v >= 0 ? '\u25b2 ' : '\u25bc ') + Math.abs(v).toFixed(1) + '%'; },
    eh: function (h) { return nf0.format(h / 1e18); },
    vmb: function (v) { return (v / 1e6).toFixed(1); },
    fee: function (v) { return v >= 10 ? nf0.format(v) : String(Math.round(v * 10) / 10); }
  };

  /* ---- live network data: public mempool.space endpoints, read by the browser ---- */
  function normBlocks(a) {
    return (a || []).slice(0, 15).map(function (b) {
      var x = b.extras || {};
      return {height: b.height, t: b.timestamp * 1000, tx: b.tx_count, fee: x.medianFee > 0 ? x.medianFee : null /* 0 for a full block is a missing value */, pool: x.pool ? x.pool.name : null};
    });
  }
  var DEFS = {
    price: {label: 'BTC / USD', src: MP + '/api/v1/prices', every: MIN, kind: 'source', ok: function (d) { return d.USD > 0; }, asOf: function (j) { return j.time * 1000; }, staleAfter: 10 * MIN, expireAfter: 6 * HR},
    price24: {label: 'BTC price 24 h ago', src: function () { return MP + '/api/v1/historical-price?currency=USD&timestamp=' + Math.floor(now() / 1000 - 86400); }, every: 30 * MIN, kind: 'ref', ok: function (d) { return d.prices[0].USD > 0; }, staleAfter: 3 * HR, expireAfter: 24 * HR},
    blocks: {label: 'Latest blocks', src: MP + '/api/v1/blocks', every: 30e3, kind: 'block', norm: normBlocks, ok: function (d) { return d.length > 1 && d.every(function (b) { return b.height > 0 && b.t > 0; }); }, staleAfter: 5 * MIN, expireAfter: 6 * HR},
    fees: {label: 'Next-block fees', src: MP + '/api/v1/fees/recommended', every: MIN, kind: 'none', ok: function (d) { return d.fastestFee > 0; }, staleAfter: 5 * MIN, expireAfter: HR},
    diff: {label: 'Difficulty epoch', src: MP + '/api/v1/difficulty-adjustment', every: 5 * MIN, kind: 'none', ok: function (d) { return isFinite(d.difficultyChange) && d.remainingBlocks >= 0; }, staleAfter: 30 * MIN, expireAfter: 24 * HR},
    hash: {label: 'Hashrate (estimate)', src: MP + '/api/v1/mining/hashrate/1m', every: 30 * MIN, kind: 'none', norm: function (j) { return {currentHashrate: j.currentHashrate, hashrates: (j.hashrates || []).map(function (x) { return {timestamp: x.timestamp, avgHashrate: x.avgHashrate}; })}; }, ok: function (d) { return d.currentHashrate > 0; }, staleAfter: 3 * HR, expireAfter: 72 * HR},
    mempool: {label: 'Mempool backlog', src: MP + '/api/mempool', every: MIN, kind: 'none', norm: function (j) { return {count: j.count, vsize: j.vsize}; }, ok: function (d) { return d.count >= 0 && d.vsize >= 0; }, staleAfter: 5 * MIN, expireAfter: HR}
  };
  var recs = {}, attempts = {}, fails = {}, subs = {}, paused = {}, ticks = [], active = [];

  function basis(id) { var r = recs[id]; return !r ? NaN : (DEFS[id].kind === 'source' && isFinite(r.sourceAsOf)) ? r.sourceAsOf : r.polledAt; }
  function state(id) {
    var r = recs[id], d = DEFS[id];
    if (!r) return attempts[id] ? 'unavailable' : 'loading';
    var age = now() - basis(id);
    if (age > d.expireAfter) return 'unavailable';
    return (r.failed && age > d.every * 2) || age > d.staleAfter ? 'stale' : 'live';
  }
  function ageText(id) {
    var st = state(id), r = recs[id];
    if (st === 'loading') return 'loading\u2026';
    if (st === 'unavailable') return 'unavailable';
    if (st === 'stale') return 'stale \u00b7 last update ' + etStamp(basis(id));
    return DEFS[id].kind === 'source' && isFinite(r.sourceAsOf) ? 'as of ' + etTimeS(r.sourceAsOf) : 'checked ' + etTimeS(r.polledAt);
  }
  function detailText(id) {
    var d = DEFS[id], r = recs[id], url = (typeof d.src === 'function' ? d.src() : d.src).replace(/\?.*$/, '');
    var src = d.kind === 'source' ? (r && isFinite(r.sourceAsOf) ? 'source time ' + etStamp(r.sourceAsOf) : 'source time not given')
      : d.kind === 'block' ? 'freshness judged on the check time (blocks arrive irregularly)' : d.kind === 'ref' ? 'a reference price from 24 h ago; freshness judged on the check time' : 'the source gives no timestamp for this value';
    return d.label + ' \u2014 ' + url + ' \u2014 ' + src + ' \u2014 ' + (r ? 'checked ' + etStamp(r.polledAt) : 'not yet fetched') + (r && r.failed ? ' \u2014 last refresh failed' : '');
  }
  var GONE = {}; /* what a listener returns when its place in the page no longer exists: it is not called again */
  function on(id, fn) { (subs[id] = subs[id] || []).push(fn); }
  var RANK = {live: 0, stale: 1, loading: 2, unavailable: 3};
  function applyState(id) {
    var detail = detailText(id), age = ageText(id);
    qa('[data-state~="' + id + '"]').forEach(function (el) { /* a value made of several readings names them all: the worst one counts */
      var ids = el.getAttribute('data-state').split(' '), title = ids.map(detailText).join('\n');
      var st = ids.map(state).sort(function (a, b) { return RANK[b] - RANK[a]; })[0];
      if (el.getAttribute('data-st') !== st) { el.classList.remove('is-live', 'is-stale', 'is-unavailable', 'is-loading'); el.classList.add('is-' + st); el.setAttribute('data-st', st); }
      if (el.title !== title) el.title = title;
    });
    qa('[data-age="' + id + '"]').forEach(function (el) { if (el.textContent !== age) el.textContent = age; });
    qa('[data-detail="' + id + '"]').forEach(function (el) { if (el.textContent !== detail) el.textContent = detail; });
  }
  function emit(id) {
    applyState(id); var st = state(id), d = recs[id] && st !== 'unavailable' ? recs[id].data : null;
    (subs[id] || []).slice().forEach(function (fn) { try { if (fn(st, d, recs[id]) === GONE) subs[id].splice(subs[id].indexOf(fn), 1); } catch (e) { console.warn('render ' + id, e); } });
  }
  /* An answer without the value it is asked for counts as no answer: the last good reading stays, with its own time. */
  function put(id, j, polledAt) {
    var d = DEFS[id], data = d.norm ? d.norm(j) : j;
    if (!d.ok(data)) throw new Error('unusable answer: ' + id);
    recs[id] = {data: data, sourceAsOf: d.asOf ? d.asOf(j) : NaN, polledAt: polledAt, failed: false};
  }
  function getJSON(url, ms) {
    var c = new AbortController(), to = setTimeout(function () { c.abort(); }, ms || 9000);
    return fetch(url, {signal: c.signal}).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).finally(function () { clearTimeout(to); });
  }
  function loop(id) {
    var d = DEFS[id]; attempts[id] = (attempts[id] || 0) + 1;
    return getJSON(typeof d.src === 'function' ? d.src() : d.src).then(function (j) { put(id, j, now()); fails[id] = 0; })
      .catch(function () { fails[id] = (fails[id] || 0) + 1; if (recs[id]) recs[id].failed = true; })
      .then(function () {
        emit(id);
        setTimeout(function () { if (document.hidden) { paused[id] = true; return; } loop(id); }, Math.min(d.every * Math.pow(2, Math.min(fails[id], 4)), 30 * MIN));
      });
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) Object.keys(paused).forEach(function (id) { if (paused[id]) { paused[id] = false; loop(id); } });
  });
  /* start(ids): show what the server already had (with its own check times), then refresh from the source */
  function start(ids) {
    active = ids; var el = document.getElementById('pp-net'), seed = {};
    try { seed = el ? JSON.parse(el.textContent) : {}; } catch (e) { /* no seed: skeletons until the first read */ }
    ids.forEach(function (id) { var s = seed[id]; try { if (s && s.polled_at) put(id, s.data, s.polled_at); } catch (e) { /* not usable: as if there were none */ } if (recs[id]) emit(id); else applyState(id); });
    setInterval(function () { active.forEach(applyState); ticks.forEach(function (fn) { fn(); }); }, 1000);
    ids.forEach(function (id) { var r = recs[id]; if (r && now() - r.polledAt < Math.min(DEFS[id].every, 20e3)) setTimeout(loop, DEFS[id].every, id); else loop(id); });
  }
  function counts(ids) {
    var c = {live: 0, stale: 0, unavailable: 0, loading: 0, checked: 0};
    ids.forEach(function (id) { c[state(id)]++; if (recs[id] && recs[id].polledAt > c.checked) c.checked = recs[id].polledAt; });
    return c;
  }
  /* A panel with its own feed: PP.panel(el, at, max) says LIVE, STALE or UNAVAILABLE from `at`, the time (ms) its values were
     read at the source, and `max`, how long they count as current. at = 0 when there is nothing real to show. Call it after
     every read; the label keeps itself up to date. In the panel: [data-chip] gets the word, [data-read] the time, and .val /
     .unav inside it follow the state (pp-system.css). */
  var panels = [], panelClock;
  function drawPanel(p) {
    var age = now() - p.at, st = !p.at || age > p.max * 12 ? 'unavailable' : age > p.max ? 'stale' : 'live', chip = q('[data-chip]', p.el), read = q('[data-read]', p.el);
    p.el.classList.remove('is-live', 'is-stale', 'is-unavailable', 'is-loading'); p.el.classList.add('is-' + st); p.el.setAttribute('data-st', st); p.el.removeAttribute('data-none');
    if (chip) { chip.className = 'state state--' + st; chip.textContent = st; }
    if (read) read.textContent = st === 'unavailable' ? 'no reading' : (st === 'stale' ? 'last read ' : 'read ') + etStamp(p.at);
  }
  function panel(el, at, max) {
    el = typeof el === 'string' ? q(el) : el; if (!el) return;
    panels = panels.filter(function (x) { return x.el.isConnected; }); /* a section that was fetched again replaces the old one */
    var p = panels.filter(function (x) { return x.el === el; })[0];
    if (!p) { p = {el: el}; panels.push(p); panelClock = panelClock || setInterval(function () { panels.forEach(drawPanel); }, 5000); }
    p.at = typeof at === 'string' ? Date.parse(at) || 0 : at > 0 && at < 1e11 ? at * 1000 : at || 0; p.max = max || 10 * MIN; drawPanel(p);
  }
  function spark(v, w, h, pad) {
    if (!v || v.length < 2) return '';
    var mn = Math.min.apply(null, v), mx = Math.max.apply(null, v), rg = (mx - mn) || 1;
    return v.map(function (y, i) { return (i ? 'L' : 'M') + (pad + i * (w - 2 * pad) / (v.length - 1)).toFixed(1) + ' ' + (h - pad - (y - mn) / rg * (h - 2 * pad)).toFixed(1); }).join('');
  }

  /* ---- this browser only: saved briefs ({path: title}, the key the site already uses) and small values ---- */
  function lsGet(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  var SK = 'pp.saved.1', PATH = /^\/articles\/[A-Za-z0-9_-]+$/;
  var saved = {
    all: function () { var o = lsGet(SK, {}), out = {}; if (o && typeof o === 'object' && !Array.isArray(o)) Object.keys(o).forEach(function (p) { if (PATH.test(p)) out[p] = String(o[p]); }); return out; },
    toggle: function (p, title) { var o = saved.all(), on = !o[p]; if (on) o[p] = title; else delete o[p]; lsSet(SK, o); return on; },
    clear: function () { lsSet(SK, {}); }
  };
  function drawSaved() {
    var o = saved.all(), paths = Object.keys(o).reverse(), sec = q('[data-saved-sec]'), box = q('[data-saved]');
    qa('[data-save]').forEach(function (b) { var on = !!o[b.getAttribute('data-save')]; b.hidden = false; b.setAttribute('aria-pressed', String(on)); });
    if (!sec || !box) return;
    sec.hidden = !paths.length;
    box.innerHTML = paths.map(function (p) {
      return '<div class="srow"><a href="' + esc(p) + '">' + esc(o[p]) + '</a><button class="btn btn--ghost" type="button" data-unsave="' + esc(p) + '" aria-label="Remove ' + esc(o[p]) + '">Remove</button></div>';
    }).join('');
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-save],[data-unsave],[data-clear-saved]'), row = qa('[data-unsave]').indexOf(b), left; if (!b) return;
    if (b.hasAttribute('data-clear-saved')) { saved.clear(); toast('Saved items cleared from this device.'); }
    else { var p = b.getAttribute('data-save') || b.getAttribute('data-unsave'); toast(saved.toggle(p, b.getAttribute('data-title') || saved.all()[p] || p) ? 'Saved on this device.' : 'Removed from saved.'); }
    drawSaved();
    if (!b.offsetParent) { left = qa('[data-unsave]'); (left[Math.min(row, left.length - 1)] || q('#main')).focus({preventScroll: true}); } /* the pressed button is gone: keep the keyboard's place */
  });

  var toastT;
  function toast(msg) {
    var el = q('[data-toast]'); if (!el) return;
    el.textContent = msg; el.setAttribute('data-show', '1'); clearTimeout(toastT);
    toastT = setTimeout(function () { el.removeAttribute('data-show'); }, 3200);
  }

  /* ---- theme: the visitor's choice, else the system's ---- */
  /* A button that waits for an answer, or has nothing to do now, keeps the keyboard's place: `disabled` would take it away. */
  function off(b, is) { if (is) b.setAttribute('aria-disabled', 'true'); else b.removeAttribute('aria-disabled'); }
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('button[aria-disabled="true"]')) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);

  var root = document.documentElement;
  function theme() { return root.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }
  function setTheme(t, persist) {
    root.setAttribute('data-theme', t);
    if (persist) try { localStorage.setItem('pp-theme', t); localStorage.setItem('pulse-theme', t); } catch (e) { /* private mode: this page only */ }
    var next = t === 'dark' ? 'light' : 'dark';
    qa('[data-theme-toggle]').forEach(function (b) { b.setAttribute('aria-label', 'Switch to ' + next + ' theme'); });
    qa('[data-theme-icon]').forEach(function (u) { u.setAttribute('href', t === 'dark' ? '#i-sun' : '#i-moon'); });
    qa('meta[name="theme-color"]').forEach(function (m) { m.setAttribute('content', t === 'dark' ? '#141C18' : '#F6F3EB'); });
    document.dispatchEvent(new CustomEvent('pp:theme', {detail: t}));
  }

  function chrome() {
    setTheme(theme(), false);
    qa('[data-theme-toggle]').forEach(function (b) { b.addEventListener('click', function () { setTheme(theme() === 'dark' ? 'light' : 'dark', true); }); });
    try { matchMedia('(prefers-color-scheme: light)').addEventListener('change', function (e) { if (!localStorage.getItem('pp-theme')) setTheme(e.matches ? 'light' : 'dark', false); }); } catch (e) { /* older browser */ }

    var here = q('.subnav [aria-current]'), bar = here && here.parentNode; if (bar && bar.scrollWidth > bar.clientWidth) bar.scrollLeft = here.offsetLeft - (bar.clientWidth - here.offsetWidth) / 2;
    var more = q('[data-more]'), btn = q('[data-more-btn]');
    function setMore(o) { if (more) { more.setAttribute('data-open', o ? '1' : '0'); btn.setAttribute('aria-expanded', String(o)); } }
    if (more) {
      btn.addEventListener('click', function () { setMore(more.getAttribute('data-open') !== '1'); });
      document.addEventListener('click', function (e) { if (!more.contains(e.target)) setMore(false); });
      more.addEventListener('focusout', function (e) { if (e.relatedTarget && !more.contains(e.relatedTarget)) setMore(false); });
    }
    var src = q('.srcs--strip'); /* the strip's sources lie over the page */
    if (src) {
      document.addEventListener('click', function (e) { if (!src.contains(e.target)) src.open = false; });
      src.addEventListener('focusout', function (e) { if (e.relatedTarget && !src.contains(e.relatedTarget)) src.open = false; });
    }
    var sheet = q('#sheet'), opener = q('[data-sheet-open]');
    function setSheet(o) {
      if (!sheet) return; sheet.setAttribute('data-open', o ? '1' : '0'); opener.setAttribute('aria-expanded', String(o)); document.body.style.overflow = o ? 'hidden' : '';
      if (o) q('a', sheet).focus(); else opener.focus();
    }
    if (sheet && opener) {
      opener.addEventListener('click', function () { setSheet(true); });
      qa('[data-sheet-close]').forEach(function (el) { el.addEventListener('click', function () { setSheet(false); }); });
      sheet.addEventListener('keydown', function (e) {
        if (e.key !== 'Tab') return;
        var f = qa('a,button,summary', sheet).filter(function (x) { return x.getClientRects().length; }), a = f[0], z = f[f.length - 1];
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
      });
    }
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (sheet && sheet.getAttribute('data-open') === '1') setSheet(false);
        if (more && more.getAttribute('data-open') === '1') { setMore(false); btn.focus(); }
        if (src && src.open) { src.open = false; q('summary', src).focus(); }
      } else if ((e.metaKey || e.ctrlKey) && e.key === 'k') { e.preventDefault(); location.href = '/search'; }
    });
    qa('[data-dismiss]').forEach(function (b) { b.addEventListener('click', function () { var t = b.closest(b.getAttribute('data-dismiss')); if (t) { t.remove(); q('#main').focus({preventScroll: true}); } }); });
    /* a picture that does not load leaves its empty frame, not a broken-image sign */
    qa('[data-img] img, img[data-img]').forEach(function (i) {
      function h() { i.removeEventListener('error', h); i.removeAttribute('srcset'); i.src = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='; }
      i.addEventListener('error', h); if (i.complete && i.src && !i.naturalWidth) h();
    });
    drawSaved(); newsletter(); video(); housekeeping();
  }

  /* Newsletter: the existing endpoint and Turnstile check, unchanged. Turnstile's script loads only when the form is near. */
  function newsletter() {
    var forms = qa('form[data-newsletter]'); if (!forms.length) return;
    var loaded = false;
    function load() { if (loaded) return; loaded = true; var s = document.createElement('script'); s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js'; s.async = true; document.head.appendChild(s); }
    if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { load(); io.disconnect(); } }, {rootMargin: '200px'}); forms.forEach(function (f) { io.observe(f); }); } else load();
    forms.forEach(function (f) {
      f.addEventListener('focusin', load);
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var msg = q('[data-nl-msg]', f), b = q('button[type=submit]', f), tok = q('[name="cf-turnstile-response"]', f), box = q('.cf-turnstile', f);
        function say(t, kind) { msg.textContent = t; msg.setAttribute('data-kind', kind || ''); }
        if (!tok || !tok.value) { load(); say('One moment: the spam check has not finished. Please try again.', ''); return; }
        off(b, true); say('Subscribing\u2026');
        fetch('/api/newsletter/subscribe', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({email: f.elements.email.value, 'cf-turnstile-response': tok.value})})
          .then(function (r) { return r.json().catch(function () { return {}; }); })
          .then(function (d) { if (d.success) { say('You are subscribed. Check your inbox for a confirmation.', 'ok'); f.elements.email.value = ''; } else say(d.message || 'That did not work. Please try again.', /already/i.test(d.message || '') ? 'ok' : 'error'); })
          .catch(function () { say('We could not reach the server. Please try again.', 'error'); })
          .then(function () { off(b, false); try { window.turnstile.reset(box); } catch (x) { /* widget not ready */ } });
      });
    });
  }

  /* Click to load: nothing is requested from YouTube until the reader presses play. */
  function video() {
    document.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-play]'); if (!b) return;
      var box = b.closest('[data-video]'), id = box && box.getAttribute('data-video'); if (!box || !/^[A-Za-z0-9_-]{6,20}$/.test(id)) return;
      e.preventDefault();
      var f = document.createElement('iframe'); f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0';
      f.title = box.getAttribute('data-title') || 'Video'; f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true; f.referrerPolicy = 'strict-origin-when-cross-origin';
      f.className = 'vframe'; box.appendChild(f); box.setAttribute('data-playing', '1'); b.remove(); f.focus();
    });
  }

  function housekeeping() {
    /* the old site registered a service worker that caches nothing; remove it */
    if ('serviceWorker' in navigator) navigator.serviceWorker.getRegistrations().then(function (r) { r.forEach(function (x) { x.unregister(); }); }).catch(function () {});
    var send = function () { fetch('/api/track/pageview', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({path: location.pathname, title: document.title}), keepalive: true}).catch(function () {}); };
    if ('requestIdleCallback' in window) requestIdleCallback(send, {timeout: 4000}); else setTimeout(send, 1500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', chrome); else chrome();

  return {DEFS: DEFS, fmt: fmt, esc: esc, q: q, qa: qa, off: off, now: now, etTime: etTime, etTimeS: etTimeS, etDate: etDate, etStamp: etStamp, ago: ago, state: state, ageText: ageText,
    rec: function (id) { return recs[id]; }, on: on, GONE: GONE, start: start, panel: panel, counts: counts, spark: spark, saved: saved, lsGet: lsGet, lsSet: lsSet, toast: toast, theme: theme,
    getJSON: getJSON, tick: function (fn) { ticks.push(fn); }};
})();
