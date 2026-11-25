/* PP core JS for prototype F (fork of core_e.js at 8fcfa057c): E's data states, gates and theme unchanged; keeps 15 blocks so the Network Instrument can show 12 intervals. */
window.PP = (function () {
  'use strict';
  var SITE = 'https://protocolpulse.io', MP = 'https://mempool.space';
  var Q = new URLSearchParams(location.search);
  var DEMO = (Q.get('demo') || '').toLowerCase();
  var LSK = 'pp.hp.v2.', TZ = 'America/New_York';
  var fT = new Intl.DateTimeFormat('en-US', {timeZone: TZ, hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
  var fTs = new Intl.DateTimeFormat('en-US', {timeZone: TZ, hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'});
  var fD = new Intl.DateTimeFormat('en-US', {timeZone: TZ, month: 'short', day: 'numeric'});
  var fW = new Intl.DateTimeFormat('en-US', {timeZone: TZ, weekday: 'long', month: 'long', day: 'numeric'});
  var nf0 = new Intl.NumberFormat('en-US', {maximumFractionDigits: 0});

  function etTime(ms) { return fT.format(new Date(ms)) + ' ET'; }
  function etTimeS(ms) { return fTs.format(new Date(ms)) + ' ET'; }
  function etDate(ms) { return fD.format(new Date(ms)); }
  function etDay(ms) { return fW.format(new Date(ms)); }
  function etStamp(ms) { return (etDate(ms) === etDate(Date.now()) ? '' : etDate(ms) + ', ') + etTime(ms); }
  function parseUTC(s) { if (!s) return NaN; return Date.parse(/(Z|[+-]\d\d:?\d\d)$/.test(s) ? s : s + 'Z'); }
  function ago(ms) {
    var s = Math.max(0, Math.round((Date.now() - ms) / 1000));
    if (s < 60) return s + ' s ago';
    var m = Math.floor(s / 60); if (m < 60) return m + ' min ago';
    var h = Math.floor(m / 60); if (h < 48) return h + ' h ago';
    return Math.floor(h / 24) + ' d ago';
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  var fmt = {
    usd: function (v) { return '$' + nf0.format(v); },
    int: function (v) { return nf0.format(v); },
    pct: function (v, d) { d = d == null ? 1 : d; return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%'; },
    arrow: function (v, d) { d = d == null ? 1 : d; return (v >= 0 ? '▲ ' : '▼ ') + Math.abs(v).toFixed(d) + '%'; },
    eh: function (h) { return nf0.format(h / 1e18); },
    vmb: function (v) { return (v / 1e6).toFixed(1); },
    fee: function (v) { return v >= 10 ? nf0.format(v) : String(Math.round(v * 10) / 10); }
  };

  
  function normBlocks(arr) {
    return (arr || []).slice(0, 15).map(function (b) {
      var x = b.extras || {};
      return {height: b.height, t: b.timestamp * 1000, tx: b.tx_count, fee: x.medianFee != null ? x.medianFee : b.medianFee, pool: x.pool ? x.pool.name : (b.pool || null)};
    });
  }
  var MIN = 60e3, HR = 3600e3;
  var DEFS = {
    price:   {label: 'BTC / USD', src: MP + '/api/v1/prices', every: MIN, kind: 'source', asOf: function (j) { return j.time * 1000; }, staleAfter: 10 * MIN, expireAfter: 6 * HR},
    price24: {label: 'BTC price 24 h ago', src: function () { return MP + '/api/v1/historical-price?currency=USD&timestamp=' + Math.floor(Date.now() / 1000 - 86400); }, every: 30 * MIN, kind: 'ref', staleAfter: 3 * HR, expireAfter: 24 * HR},
    blocks:  {label: 'Latest blocks', src: MP + '/api/v1/blocks', every: 30e3, kind: 'block', norm: normBlocks, staleAfter: 5 * MIN, expireAfter: 6 * HR},
    fees:    {label: 'Next-block fees', src: MP + '/api/v1/fees/recommended', every: MIN, kind: 'none', staleAfter: 5 * MIN, expireAfter: HR},
    diff:    {label: 'Difficulty epoch', src: MP + '/api/v1/difficulty-adjustment', every: 5 * MIN, kind: 'none', staleAfter: 30 * MIN, expireAfter: 24 * HR},
    hash:    {label: 'Hashrate (estimate)', src: MP + '/api/v1/mining/hashrate/1m', every: 30 * MIN, kind: 'none', staleAfter: 3 * HR, expireAfter: 72 * HR},
    mempool: {label: 'Mempool backlog', src: MP + '/api/mempool', every: MIN, kind: 'none', norm: function (j) { return {count: j.count, vsize: j.vsize}; }, staleAfter: 5 * MIN, expireAfter: HR}
  };
  var recs = {}, attempts = {}, subs = {}, timers = {}, paused = {};

  function basis(id) {
    var r = recs[id], d = DEFS[id]; if (!r) return NaN;
    return (d.kind === 'source' && isFinite(r.sourceAsOf)) ? r.sourceAsOf : r.polledAt;
  }
  function state(id) {
    var r = recs[id], d = DEFS[id];
    if (!r) return attempts[id] ? 'unavailable' : 'loading';
    var age = Date.now() - basis(id);
    if (age > d.expireAfter) return 'unavailable';
    if (r.forcedStale || r.failed || age > d.staleAfter) return 'stale';
    return 'live';
  }
  function ageText(id) {
    var st = state(id), r = recs[id], d = DEFS[id];
    if (st === 'loading') return 'loading…';
    if (st === 'unavailable') return 'unavailable';
    if (st === 'stale') return 'stale · last update ' + etStamp(basis(id));
    if (d.kind === 'source' && isFinite(r.sourceAsOf)) return 'as of ' + etTimeS(r.sourceAsOf);
    return 'checked ' + etTimeS(r.polledAt);
  }
  function detailText(id) {
    var d = DEFS[id], r = recs[id], url = (typeof d.src === 'function' ? d.src() : d.src).replace(/\?.*$/, '');
    var src = d.kind === 'source' ? (r && isFinite(r.sourceAsOf) ? 'source time ' + etStamp(r.sourceAsOf) : 'source time not given')
      : d.kind === 'block' ? 'freshness judged on the check time (blocks arrive irregularly)' : d.kind === 'ref' ? 'a reference price from 24 h ago; freshness judged on the check time' : 'the source gives no timestamp for this value';
    return d.label + ' — ' + url + ' — ' + src + ' — ' + (r ? 'checked ' + etStamp(r.polledAt) + (r.source !== 'live' ? ' (' + r.source + ')' : '') : 'not yet fetched') +
      (r && r.err ? ' — last refresh failed: ' + r.err : '');
  }
  function on(id, fn) { (subs[id] = subs[id] || []).push(fn); }
  function emit(id) { applyState(id); (subs[id] || []).forEach(function (fn) { try { fn(state(id), recs[id] && state(id) !== 'unavailable' ? recs[id].data : null, recs[id]); } catch (e) { console.warn('render ' + id, e); } }); }

  function fetchJSON(url, ms) {
    var ctl = new AbortController(), to = setTimeout(function () { ctl.abort(); }, ms || 9000);
    return fetch(url, {signal: ctl.signal}).then(function (r) { clearTimeout(to); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }
  function refresh(id) {
    var d = DEFS[id]; attempts[id] = (attempts[id] || 0) + 1;
    var url = typeof d.src === 'function' ? d.src() : d.src, t0 = Date.now();
    return fetchJSON(url).then(function (j) {
      recs[id] = {data: d.norm ? d.norm(j) : j, sourceAsOf: d.asOf ? d.asOf(j) : NaN, polledAt: Date.now(), attemptedAt: t0, failed: false, source: 'live'};
    }).catch(function (e) {
      if (recs[id]) { recs[id].failed = true; recs[id].attemptedAt = t0; recs[id].err = String(e && e.message || e); }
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

  
  var snapP = null;
  function snap() { return snapP || (snapP = fetchJSON('../_data/snapshot.json', 8000)); }
  function fromSnap(id, S) {
    var m = S.mempool || {}, F = m.fetched_at_ms;
    switch (id) {
      case 'price': return m.prices && {data: m.prices, sourceAsOf: m.prices.time * 1000, polledAt: F};
      case 'price24': return m.price_24h && {data: m.price_24h, sourceAsOf: m.price_24h.prices && m.price_24h.prices[0] ? m.price_24h.prices[0].time * 1000 : NaN, polledAt: F};
      case 'blocks': return m.blocks && {data: normBlocks(m.blocks), sourceAsOf: NaN, polledAt: F};
      case 'fees': return m.fees && {data: m.fees, sourceAsOf: NaN, polledAt: F};
      case 'diff': return m.difficulty && {data: m.difficulty, sourceAsOf: NaN, polledAt: F};
      case 'hash': return m.hashrate_1m && {data: m.hashrate_1m, sourceAsOf: NaN, polledAt: F};
      case 'mempool': return m.mempool && {data: m.mempool, sourceAsOf: NaN, polledAt: F};
    }
    return null;
  }
  function useSnap(id, S) {
    var r = fromSnap(id, S); attempts[id] = 1;
    if (r) { r.source = 'snapshot ' + S.captured_at_et; r.forcedStale = true; r.attemptedAt = r.polledAt; r.failed = false; recs[id] = r; }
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
  function counts(ids) {
    var c = {live: 0, stale: 0, unavailable: 0, loading: 0}, newest = 0;
    (ids || Object.keys(DEFS)).forEach(function (id) { c[state(id)]++; var r = recs[id]; if (r && r.polledAt > newest && r.source === 'live') newest = r.polledAt; });
    c.checked = newest; return c;
  }

  
  function applyState(id) {
    var st = state(id), detail = detailText(id);
    document.querySelectorAll('[data-state="' + id + '"]').forEach(function (el) {
      el.classList.remove('is-live', 'is-stale', 'is-unavailable', 'is-loading');
      el.classList.add('is-' + st); el.setAttribute('data-st', st); el.title = detail;
    });
    document.querySelectorAll('[data-age="' + id + '"]').forEach(function (el) { el.textContent = ageText(id); });
    document.querySelectorAll('[data-detail="' + id + '"]').forEach(function (el) { el.textContent = detail; });
  }
  var tick = [];
  setInterval(function () { Object.keys(DEFS).forEach(function (id) { if (attempts[id] || recs[id]) applyState(id); }); tick.forEach(function (fn) { fn(); }); }, 1000);

  
  function site() {
    return Promise.all([snap(), fetchJSON('../_data/eligibility.json', 8000).catch(function () { return null; })]).then(function (res) {
      var S = res[0], E = res[1], s = S.site || {}, el = (E && E.items) || {};
      return {
        mode: 'snapshot', capturedAt: S.captured_at_unix * 1000, capturedEt: S.captured_at_et,
        eligibility: E,
        articles: (s.articles || []).map(function (a) {
          return {id: a.id, title: a.title, url: a.url, image: a.image, excerpt: a.excerpt, category: a.category || null, t: parseUTC(a.published_at_utc), elig: el[String(a.id)] || null};
        }),
        clips: (s.clips || []).map(function (c) { return {channel: c.channel, title: c.title, url: c.url, image: c.image, short: c.is_short, t: parseUTC(c.published_at_utc)}; }),
        clipsUpdated: parseUTC(s.clips_updated_at_utc),
        podcast: (s.podcast || []).map(function (p) { return {show: p.show, title: p.title, duration: p.duration, t: parseUTC(p.published_at_utc)}; }),
        pulseJson: s.pulse_check_json || null
      };
    });
  }

  
  var GATES = ['editorial_approval', 'telegram_review_approval', 'public_publication_authorization'];
  function publishable(a) {
    return !!a && a.schema_version === '1.0' && a.approval_status === 'approved' && !!a.youtube_video_id &&
      GATES.every(function (k) { return a[k] && a[k].granted === true && !!a[k].actor && !!a[k].at; });
  }
  function books() { return fetchJSON('../_data/books_placeholder.json', 8000).then(function (j) { return j.books || []; }); }

  
  function lsGet(k, dflt) { try { var v = JSON.parse(localStorage.getItem(LSK + k)); return v == null ? dflt : v; } catch (e) { return dflt; } }
  function lsSet(k, v) { try { localStorage.setItem(LSK + k, JSON.stringify(v)); } catch (e) {} }
  var saved = {
    all: function () { return lsGet('saved', []); },
    has: function (id) { return saved.all().indexOf(String(id)) >= 0; },
    toggle: function (id) { id = String(id); var a = saved.all(), i = a.indexOf(id); if (i >= 0) a.splice(i, 1); else a.unshift(id); lsSet('saved', a.slice(0, 50)); return i < 0; },
    clear: function () { lsSet('saved', []); }
  };

  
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
  function theme() { return document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }
  function setTheme(t, persist) {
    document.documentElement.setAttribute('data-theme', t);
    if (persist) lsSet('theme', t);
    var b = document.querySelector('[data-theme-toggle]'), u = b && b.querySelector('[data-theme-icon]');
    if (b) b.setAttribute('aria-label', t === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
    if (u) u.setAttribute('href', t === 'dark' ? '#i-sun' : '#i-moon');
    var m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute('content', t === 'dark' ? '#141C18' : '#F6F3EB');
  }
  function chrome() {
    setTheme(theme(), false);
    var tb = document.querySelector('[data-theme-toggle]');
    if (tb) tb.addEventListener('click', function () { setTheme(theme() === 'dark' ? 'light' : 'dark', true); toast(theme() === 'dark' ? 'Dark theme, saved on this device.' : 'Light theme, saved on this device.'); });
    try {
      var mq = matchMedia('(prefers-color-scheme: light)');
      mq.addEventListener('change', function (e) { if (!Q.get('theme') && !lsGet('theme', null)) setTheme(e.matches ? 'light' : 'dark', false); });
    } catch (e) {}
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
    var forced = ['demo', 'pulse', 'verify', 'qa', 'lead'].filter(function (k) { return Q.get(k); }).map(function (k) { return k + '=' + Q.get(k); });
    var dl = document.querySelector('[data-demo-label]');
    if (dl && forced.length) { dl.hidden = false; dl.textContent = 'QA STATE: ' + forced.join(' · ') + ' (forced)'; }
    snap().then(function (S) {
      document.querySelectorAll('[data-snap-et]').forEach(function (el) { el.textContent = 'snapshot ' + S.captured_at_et.replace(/^\d{4}-\d\d-\d\d /, '').replace(/:\d\d (E[SD]T)$/, ' ET'); });
    }).catch(function () {});
    document.querySelectorAll('form[data-newsletter]').forEach(function (f) {
      f.addEventListener('submit', function (e) { e.preventDefault(); toast('Prototype: no request sent. Integration waits for the Turnstile fix (SECURITY_FLAG_TURNSTILE.md).'); });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', chrome); else chrome();

  return {SITE: SITE, MP: MP, Q: Q, DEMO: DEMO, DEFS: DEFS, GATES: GATES, fmt: fmt, esc: esc, etTime: etTime, etTimeS: etTimeS, etDate: etDate,
    etDay: etDay, etStamp: etStamp, ago: ago, parseUTC: parseUTC, state: state, ageText: ageText, detailText: detailText,
    rec: function (id) { return recs[id]; }, on: on, start: start, counts: counts, snap: snap, site: site,
    publishable: publishable, books: books, saved: saved, lsGet: lsGet, lsSet: lsSet, spark: spark, toast: toast, theme: theme,
    tick: function (fn) { tick.push(fn); }};
})();
