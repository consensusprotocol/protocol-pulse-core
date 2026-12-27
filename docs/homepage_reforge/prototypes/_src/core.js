/* ==== PP CORE JS (shared by prototypes A/B/C; inlined by tools/build_prototypes.py) ====
   One honest data layer. Every metric is LIVE (value + "updated Xs ago"), STALE (greyed value +
   "stale · last update HH:MM ET") or UNAVAILABLE (no number). Never a plausible fallback.
   Query params (QA only): ?demo=stale | unavailable | mixed | returning   ?pulse=illustrative | absent */
window.PP = (function () {
  'use strict';
  var SITE = 'https://protocolpulse.io', MP = 'https://mempool.space';
  var Q = new URLSearchParams(location.search);
  var DEMO = (Q.get('demo') || '').toLowerCase();
  var PULSE = (Q.get('pulse') || 'illustrative').toLowerCase();
  var LSK = 'pp.hp.v1.', TZ = 'America/New_York';
  var fT = new Intl.DateTimeFormat('en-US', {timeZone: TZ, hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
  var fD = new Intl.DateTimeFormat('en-US', {timeZone: TZ, month: 'short', day: 'numeric'});
  var fW = new Intl.DateTimeFormat('en-US', {timeZone: TZ, weekday: 'long', month: 'long', day: 'numeric'});
  var nf0 = new Intl.NumberFormat('en-US', {maximumFractionDigits: 0});

  function etTime(ms) { return fT.format(new Date(ms)) + ' ET'; }
  function etDate(ms) { return fD.format(new Date(ms)); }
  function etDay(ms) { return fW.format(new Date(ms)); }
  function etStamp(ms) { return (etDate(ms) === etDate(Date.now()) ? '' : etDate(ms) + ', ') + etTime(ms); }
  function parseUTC(s) { if (!s) return NaN; return Date.parse(/(Z|[+-]\d\d:?\d\d)$/.test(s) ? s : s + 'Z'); }
  function ago(ms) {
    var s = Math.max(0, Math.round((Date.now() - ms) / 1000));
    if (s < 60) return s + 's ago';
    var m = Math.floor(s / 60); if (m < 60) return m + ' min ago';
    var h = Math.floor(m / 60); if (h < 48) return h + ' h ago';
    return Math.floor(h / 24) + ' d ago';
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  var fmt = {
    usd: function (v) { return '$' + nf0.format(v); },
    int: function (v) { return nf0.format(v); },
    pct: function (v, d) { d = d == null ? 1 : d; return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%'; },
    eh: function (h) { return nf0.format(h / 1e18); },
    T: function (d) { return (d / 1e12).toFixed(2); },
    vmb: function (v) { return (v / 1e6).toFixed(1); },
    btc: function (sats) { return nf0.format(sats / 1e8); },
    fee: function (v) { return v >= 10 ? nf0.format(v) : String(Math.round(v * 10) / 10); },
    dur: function (sec) { var m = Math.floor(sec / 60), s = Math.round(sec % 60); return m + ':' + String(s).padStart(2, '0'); }
  };

  /* ---------- metric registry: only what the APIs truly return ---------- */
  function normBlocks(arr) {
    return (arr || []).slice(0, 10).map(function (b) {
      var x = b.extras || {};
      return {height: b.height, t: b.timestamp * 1000, tx: b.tx_count, size: b.size,
        fee: x.medianFee != null ? x.medianFee : b.medianFee, pool: x.pool ? x.pool.name : (b.pool || null)};
    });
  }
  var DEFS = {
    price:   {label: 'BTC / USD', src: MP + '/api/v1/prices', every: 60e3, staleAfter: 10 * 60e3, ts: function (j) { return j.time * 1000; }},
    price24: {label: 'BTC price 24h ago', src: function () { return MP + '/api/v1/historical-price?currency=USD&timestamp=' + Math.floor(Date.now() / 1000 - 86400); }, every: 30 * 60e3, staleAfter: 3 * 3600e3},
    blocks:  {label: 'Latest blocks', src: MP + '/api/v1/blocks', every: 30e3, staleAfter: 5 * 60e3, norm: normBlocks},
    fees:    {label: 'Next-block fees', src: MP + '/api/v1/fees/recommended', every: 60e3, staleAfter: 5 * 60e3},
    diff:    {label: 'Difficulty epoch', src: MP + '/api/v1/difficulty-adjustment', every: 5 * 60e3, staleAfter: 30 * 60e3},
    hash:    {label: 'Hashrate', src: MP + '/api/v1/mining/hashrate/1m', every: 30 * 60e3, staleAfter: 3 * 3600e3},
    mempool: {label: 'Mempool', src: MP + '/api/mempool', every: 60e3, staleAfter: 5 * 60e3, norm: function (j) { return {count: j.count, vsize: j.vsize}; }},
    ln:      {label: 'Lightning capacity', src: MP + '/api/v1/lightning/statistics/latest', every: 3600e3, staleAfter: 48 * 3600e3, ts: function (j) { return Date.parse(j.latest.added); }}
  };
  var recs = {}, attempts = {}, subs = {}, timers = {}, paused = {};

  function state(id) {
    var r = recs[id], d = DEFS[id];
    if (!r) return attempts[id] ? 'unavailable' : 'loading';
    if (r.forcedStale || r.failed || Date.now() - dataTime(id) > d.staleAfter) return 'stale';
    return 'live';
  }
  function dataTime(id) { var r = recs[id]; if (!r) return NaN; return isFinite(r.t) ? r.t : r.fetchedAt; }
  function ageText(id) {
    var st = state(id);
    if (st === 'loading') return 'loading…';
    if (st === 'unavailable') return 'unavailable';
    if (st === 'stale') return 'stale · last update ' + etStamp(dataTime(id));
    return 'updated ' + ago(dataTime(id));
  }
  function sourceText(id) {
    var d = DEFS[id], r = recs[id], url = typeof d.src === 'function' ? d.src() : d.src;
    return d.label + ' — source: ' + url.replace(/\?.*$/, '') + (r ? ' — ' + (r.source === 'live' ? 'fetched ' + etTime(r.fetchedAt) : r.source) : '') + (r && r.err ? ' (last refresh failed: ' + r.err + ')' : '');
  }
  function on(id, fn) { (subs[id] = subs[id] || []).push(fn); }
  function emit(id) { applyState(id); (subs[id] || []).forEach(function (fn) { try { fn(state(id), recs[id] ? recs[id].data : null, recs[id]); } catch (e) { console.warn('render ' + id, e); } }); }

  function fetchJSON(url, ms) {
    var ctl = new AbortController(), to = setTimeout(function () { ctl.abort(); }, ms || 9000);
    return fetch(url, {signal: ctl.signal}).then(function (r) { clearTimeout(to); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }
  function readCache(id) { try { return JSON.parse(localStorage.getItem(LSK + 'm.' + id) || 'null'); } catch (e) { return null; } }
  function refresh(id) {
    var d = DEFS[id]; attempts[id] = (attempts[id] || 0) + 1;
    var url = typeof d.src === 'function' ? d.src() : d.src;
    return fetchJSON(url).then(function (j) {
      recs[id] = {data: d.norm ? d.norm(j) : j, t: d.ts ? d.ts(j) : NaN, fetchedAt: Date.now(), failed: false, source: 'live'};
      try { localStorage.setItem(LSK + 'm.' + id, JSON.stringify(recs[id])); } catch (e) {}
    }).catch(function (e) {
      if (recs[id]) { recs[id].failed = true; recs[id].err = String(e && e.message || e); }
      else { var c = readCache(id); if (c) { c.failed = true; c.source = 'browser cache'; recs[id] = c; } }
    }).then(function () { emit(id); });
  }
  function loop(id) {
    return refresh(id).then(function () {
      timers[id] = setTimeout(function () { if (document.hidden) { paused[id] = true; return; } loop(id); }, DEFS[id].every);
    });
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) return;
    Object.keys(paused).forEach(function (id) { if (paused[id]) { paused[id] = false; loop(id); } });
  });

  /* ---------- snapshot (site content + one mempool reading for the STALE demo) ---------- */
  var snapP = null;
  function snap() { return snapP || (snapP = fetchJSON('../_data/snapshot.json', 8000)); }
  function fromSnap(id, S) {
    var m = S.mempool || {}, F = m.fetched_at_ms;
    switch (id) {
      case 'price': return m.prices && {data: m.prices, t: m.prices.time * 1000};
      case 'price24': return m.price_24h && {data: m.price_24h, t: F};
      case 'blocks': return m.blocks && {data: normBlocks(m.blocks), t: F};
      case 'fees': return m.fees && {data: m.fees, t: F};
      case 'diff': return m.difficulty && {data: m.difficulty, t: F};
      case 'hash': return m.hashrate_1m && {data: m.hashrate_1m, t: F};
      case 'mempool': return m.mempool && {data: m.mempool, t: F};
      case 'ln': return m.lightning && {data: m.lightning, t: Date.parse(m.lightning.latest.added)};
    }
    return null;
  }
  function useSnap(id, S) {
    var r = fromSnap(id, S); attempts[id] = 1;
    if (r) { r.source = 'snapshot ' + S.captured_at_et; r.forcedStale = true; r.fetchedAt = S.captured_at_unix * 1000; recs[id] = r; }
    emit(id);
  }
  function makeUnavailable(id) { attempts[id] = 1; delete recs[id]; emit(id); }

  function start(ids) {
    ids = ids || Object.keys(DEFS);
    ids.forEach(function (id) { applyState(id); });
    if (DEMO === 'stale') return snap().then(function (S) { ids.forEach(function (id) { useSnap(id, S); }); });
    if (DEMO === 'unavailable') { ids.forEach(makeUnavailable); return Promise.resolve(); }
    if (DEMO === 'mixed') {
      return snap().then(function (S) {
        return Promise.all(ids.map(function (id) {
          if (id === 'diff' || id === 'mempool') { useSnap(id, S); return null; }
          if (id === 'hash') { makeUnavailable(id); return null; }
          return loop(id);
        }));
      });
    }
    return Promise.all(ids.map(loop));
  }
  function refreshAll() { return Promise.all(Object.keys(recs).concat(Object.keys(attempts)).filter(function (v, i, a) { return a.indexOf(v) === i; }).map(function (id) {
    if (DEMO && DEMO !== 'returning') return Promise.resolve();
    clearTimeout(timers[id]); return loop(id); })); }

  function counts() {
    var c = {live: 0, stale: 0, unavailable: 0, loading: 0};
    Object.keys(attempts).concat(Object.keys(recs)).filter(function (v, i, a) { return a.indexOf(v) === i; }).forEach(function (id) { c[state(id)]++; });
    return c;
  }

  /* ---------- generic bindings: [data-state="id"] gets is-live|is-stale|is-unavailable, [data-age="id"] gets age text ---------- */
  function applyState(id) {
    var st = state(id);
    document.querySelectorAll('[data-state="' + id + '"]').forEach(function (el) {
      el.classList.remove('is-live', 'is-stale', 'is-unavailable', 'is-loading');
      el.classList.add('is-' + st); el.setAttribute('data-st', st); el.title = sourceText(id);
    });
    document.querySelectorAll('[data-age="' + id + '"]').forEach(function (el) { el.textContent = ageText(id); });
  }
  var tick = [];
  setInterval(function () { Object.keys(DEFS).forEach(function (id) { if (attempts[id] || recs[id]) applyState(id); }); tick.forEach(function (fn) { fn(); }); }, 1000);

  /* ---------- site content (preview = snapshot; protocolpulse.io sends no CORS headers) ---------- */
  function site() {
    return snap().then(function (S) {
      var s = S.site || {};
      return {
        mode: 'snapshot', capturedAt: S.captured_at_unix * 1000, capturedEt: S.captured_at_et,
        articles: (s.articles || []).map(function (a) { return {id: a.id, title: a.title, url: a.url, image: a.image, excerpt: a.excerpt, category: a.category || null, t: parseUTC(a.published_at_utc)}; }),
        count: s.article_count,
        signal: s.signal ? Object.assign({}, s.signal, {t: parseUTC(s.signal.computed_at_utc)}) : null,
        clips: (s.clips || []).map(function (c) { return {channel: c.channel, title: c.title, url: c.url, image: c.image, short: c.is_short, t: parseUTC(c.published_at_utc)}; }),
        podcast: (s.podcast || []).map(function (p) { return {show: p.show, title: p.title, duration: p.duration, t: parseUTC(p.published_at_utc)}; }),
        nodes: s.nodes ? {count: s.nodes.count, t: s.nodes.timestamp_unix * 1000} : null,
        pulseJson: s.pulse_check_json || null
      };
    });
  }

  /* ---------- Pulse Check: renders an episode only when all three gates are granted (07_PULSE_CHECK_CONTRACT.md) ---------- */
  var GATES = ['editorial_approval', 'telegram_review_approval', 'public_publication_authorization'];
  function publishable(a) {
    return !!a && !!a.schema_version && !!a.youtube_video_id && GATES.every(function (k) { return a[k] && a[k].granted === true && !!a[k].actor && !!a[k].at; });
  }
  function pulse(siteData) {
    var a = siteData && siteData.pulseJson;
    if (publishable(a)) return {mode: 'approved', ep: a};
    return {mode: PULSE === 'absent' ? 'absent' : 'illustrative', legacy: a};
  }
  function books() { return fetchJSON('../_data/books_placeholder.json', 8000).then(function (j) { return j.books || []; }); }

  /* ---------- device-local memory (no account, no tracking) ---------- */
  function lsGet(k, dflt) { try { var v = JSON.parse(localStorage.getItem(LSK + k)); return v == null ? dflt : v; } catch (e) { return dflt; } }
  function lsSet(k, v) { try { localStorage.setItem(LSK + k, JSON.stringify(v)); } catch (e) {} }
  var saved = {
    all: function () { return lsGet('saved', []); },
    has: function (id) { return saved.all().indexOf(id) >= 0; },
    toggle: function (id) { var a = saved.all(), i = a.indexOf(id); if (i >= 0) a.splice(i, 1); else a.unshift(id); lsSet('saved', a.slice(0, 50)); return i < 0; }
  };

  /* ---------- small UI helpers ---------- */
  function spark(vals, w, h, pad) {
    pad = pad == null ? 2 : pad; if (!vals || vals.length < 2) return '';
    var mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals), rg = (mx - mn) || 1;
    return vals.map(function (v, i) { var x = pad + i * (w - 2 * pad) / (vals.length - 1), y = h - pad - (v - mn) / rg * (h - 2 * pad); return (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); }).join('');
  }
  var toastT;
  function toast(msg) {
    var el = document.querySelector('[data-toast]'); if (!el) return;
    el.textContent = msg; el.setAttribute('data-show', '1'); clearTimeout(toastT);
    toastT = setTimeout(function () { el.removeAttribute('data-show'); }, 3200);
  }
  function chrome() {
    var more = document.querySelector('[data-more]'), btn = document.querySelector('[data-more-btn]');
    if (more && btn) {
      btn.addEventListener('click', function (e) { e.stopPropagation(); var o = more.getAttribute('data-open') === '1'; more.setAttribute('data-open', o ? '0' : '1'); btn.setAttribute('aria-expanded', String(!o)); });
      document.addEventListener('click', function (e) { if (!more.contains(e.target)) { more.setAttribute('data-open', '0'); btn.setAttribute('aria-expanded', 'false'); } });
    }
    var sheet = document.getElementById('sheet'), opener = document.querySelector('[data-sheet-open]');
    function setSheet(open) {
      if (!sheet) return; sheet.setAttribute('data-open', open ? '1' : '0'); if (opener) opener.setAttribute('aria-expanded', String(open));
      document.body.style.overflow = open ? 'hidden' : '';
      if (open) { var f = sheet.querySelector('a'); if (f) f.focus(); } else if (opener) opener.focus();
    }
    if (opener) opener.addEventListener('click', function () { setSheet(true); });
    document.querySelectorAll('[data-sheet-close]').forEach(function (el) { el.addEventListener('click', function () { setSheet(false); }); });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (sheet && sheet.getAttribute('data-open') === '1') setSheet(false);
      if (more && more.getAttribute('data-open') === '1') { more.setAttribute('data-open', '0'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
    });
    var dl = document.querySelector('[data-demo-label]');
    if (dl && (DEMO || PULSE === 'absent')) { dl.hidden = false; dl.textContent = 'QA STATE: ' + [DEMO && ('demo=' + DEMO), PULSE === 'absent' && 'pulse=absent'].filter(Boolean).join(' · ') + ' (forced)'; }
    snap().then(function (S) {
      document.querySelectorAll('[data-snap-et]').forEach(function (el) { el.textContent = 'snapshot ' + S.captured_at_et.replace(/^\d{4}-\d\d-\d\d /, '').replace(/:\d\d (E[SD]T)$/, ' ET'); });
    }).catch(function () {});
    document.querySelectorAll('form[data-newsletter]').forEach(function (f) {
      f.addEventListener('submit', function (e) { e.preventDefault(); toast('Prototype: no request sent. Integration posts to /api/newsletter/subscribe with Turnstile.'); });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', chrome); else chrome();

  return {SITE: SITE, MP: MP, DEMO: DEMO, PULSE: PULSE, DEFS: DEFS, GATES: GATES, fmt: fmt, esc: esc, etTime: etTime, etDate: etDate,
    etDay: etDay, etStamp: etStamp, ago: ago, parseUTC: parseUTC, state: state, ageText: ageText, dataTime: dataTime,
    rec: function (id) { return recs[id]; }, on: on, start: start, refreshAll: refreshAll, counts: counts, snap: snap, site: site,
    pulse: pulse, publishable: publishable, books: books, saved: saved, lsGet: lsGet, lsSet: lsSet, spark: spark, toast: toast,
    tick: function (fn) { tick.push(fn); }};
})();
