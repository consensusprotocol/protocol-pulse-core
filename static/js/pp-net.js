/* Fills the live strip and any network tile a page has (design_f). Values and their states come from pp-system.js. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, q = P.q, qa = P.qa, esc = P.esc;
  function set(sel, html) { qa(sel).forEach(function (el) { if (el.innerHTML !== html) el.innerHTML = html; el.classList.remove('sk'); }); }
  var rail = q('[data-rail-src]'), list = q('.srcs--strip ul'); if (rail && list) rail.innerHTML = list.innerHTML;

  function price() {
    var r = P.rec('price'), r24 = P.rec('price24'), p0 = r24 && r24.data.prices && r24.data.prices[0]; if (!r || P.state('price') === 'unavailable') return;
    set('[data-v-price]', f.usd(r.data.USD));
    var ok = p0 && P.state('price24') !== 'unavailable';
    qa('[data-v-chg]').forEach(function (el) {
      el.classList.remove('sk'); el.textContent = ok ? f.arrow((r.data.USD - p0.USD) / p0.USD * 100) : '24 h n/a';
      el.title = ok ? 'vs ' + f.usd(p0.USD) + ' at ' + P.etStamp(p0.time * 1000) + ' (mempool.space historical price)' : '24 h change unavailable';
    });
  }
  P.on('price', price); P.on('price24', price);

  /* Network Instrument: minutes between the last 12 blocks against the protocol's 10-minute target. Freshness is shown twice
     and kept apart: the source's own block time ("mined ... ago") and our polling time ("checked ..."). */
  function instrument(d) {
    var svgs = qa('[data-ni-chart]'); if (!svgs.length) return;
    var n = Math.min(12, d.length - 1), iv = [], i;
    for (i = 0; i < n; i++) iv.push(Math.max(0, (d[i].t - d[i + 1].t) / 60e3));
    if (!iv.length) { svgs.forEach(function (svg) { svg.innerHTML = ''; }); set('[data-ni-cap]', 'Not enough blocks to measure an interval.'); return; }
    iv.reverse();
    var top = Math.max(20, Math.ceil(Math.max.apply(null, iv) / 10) * 10), w = 300 / 12, h = 96, y10 = (h - 1 - 10 / top * (h - 4)).toFixed(1);
    var html = '<line x1="0" x2="300" y1="' + y10 + '" y2="' + y10 + '"/>' + iv.map(function (m, k) {
      var bh = Math.max(2, m / top * (h - 4));
      return '<rect' + (k === n - 1 ? ' class="last"' : '') + ' x="' + ((12 - n + k) * w + 3).toFixed(1) + '" y="' + (h - 1 - bh).toFixed(1) + '" width="' + (w - 6).toFixed(1) + '" height="' + bh.toFixed(1) + '" rx="1.5"><title>' + m.toFixed(1) + ' min</title></rect>';
    }).join('');
    svgs.forEach(function (svg) { svg.innerHTML = html; });
    var so = iv.slice().sort(function (a, b) { return a - b; }), med = n % 2 ? so[(n - 1) / 2] : (so[n / 2 - 1] + so[n / 2]) / 2;
    set('[data-ni-cap]', 'Minutes between the last ' + n + ' blocks, oldest on the left \u00b7 median ' + med.toFixed(1) + ' \u00b7 longest ' + so[n - 1].toFixed(1) + ' \u00b7 dashed line: the 10-minute target \u00b7 scale 0\u2013' + top + ' min');
  }
  function fresh() {
    var r = P.rec('blocks'), st = P.state('blocks'), el = q('[data-ni-state]'); if (!el) return;
    if (el.textContent !== st.toUpperCase()) el.textContent = st.toUpperCase();
    if (r && st !== 'unavailable') set('[data-ni-fresh]', 'Newest block ' + f.int(r.data[0].height) + ', mined ' + P.ago(r.data[0].t) + ' (block time, mempool.space)');
  }
  P.on('blocks', function (st, d) {
    if (!d || !d.length) return;
    set('[data-v-block]', f.int(d[0].height));
    set('[data-n-blocks]', d.slice(0, 4).map(function (b) { return '<div class="blk"><b>' + f.int(b.height) + '</b><span title="block time, mempool.space">' + P.ago(b.t) + '</span><span>' + (b.fee != null ? '~' + f.fee(b.fee) + ' sat/vB' : 'fee unknown') + '</span><span>' + esc(b.pool || 'pool unknown') + '</span></div>'; }).join(''));
    instrument(d); fresh();
  });
  P.tick(fresh);
  P.on('fees', function (st, d) {
    if (!d) return; set('[data-v-fee]', f.fee(d.fastestFee) + ' sat/vB'); set('[data-n-fee]', f.fee(d.fastestFee) + '<small>sat/vB</small>');
    set('[data-n-ladder]', '<div>30 min<b>' + f.fee(d.halfHourFee) + '</b></div><div>1 h<b>' + f.fee(d.hourFee) + '</b></div><div>economy<b>' + f.fee(d.economyFee) + '</b></div>');
  });
  P.on('hash', function (st, d) {
    if (!d) return; set('[data-v-hash]', f.eh(d.currentHashrate) + ' EH/s'); set('[data-n-hash]', f.eh(d.currentHashrate) + '<small>EH/s</small>');
    var hs = d.hashrates || [], p = P.spark(hs.map(function (x) { return x.avgHashrate; }), 200, 34, 2); set('[data-n-spark]', p ? '<path d="' + p + '"/>' : '');
    set('[data-n-hash-sub]', hs.length ? '30-day daily series through ' + P.etDate(hs[hs.length - 1].timestamp * 1000) : 'no series');
  });
  P.on('diff', function (st, d) {
    if (!d) return; set('[data-v-diff],[data-n-diff]', f.pct(d.difficultyChange, 2));
    qa('[data-n-bar]').forEach(function (b) { b.style.width = Math.max(0, Math.min(100, d.progressPercent)).toFixed(1) + '%'; });
    set('[data-n-diff-sub]', 'estimated change \u00b7 ' + d.progressPercent.toFixed(1) + '% of epoch \u00b7 ' + f.int(d.remainingBlocks) + ' blocks left \u00b7 ~' + P.etDate(d.estimatedRetargetDate));
  });
  P.on('mempool', function (st, d) { if (!d) return; set('[data-v-mem]', f.int(d.count) + ' tx'); set('[data-n-mem]', f.int(d.count) + '<small>tx</small>'); set('[data-n-mem-sub]', f.vmb(d.vsize) + ' vMB waiting \u2248 ' + f.int(Math.ceil(d.vsize / 1e6)) + ' blocks'); });

  var STRIP = ['price', 'blocks', 'fees', 'hash', 'diff'], count = q('[data-strip-count]'), chk = q('[data-strip-checked]');
  P.tick(function () {
    if (!count) return; var c = P.counts(STRIP), t = c.live + ' live \u00b7 ' + c.stale + ' stale \u00b7 ' + c.unavailable + ' unavailable' + (c.loading ? ' \u00b7 ' + c.loading + ' loading' : '');
    if (count.textContent !== t) { count.textContent = t; count.classList.remove('sk'); }
    var k = c.checked ? 'checked ' + P.etTimeS(c.checked) : 'not checked yet'; if (chk && chk.textContent !== k) { chk.textContent = k; chk.classList.remove('sk'); }
  });
  /* start after the page's other scripts have subscribed */
  document.addEventListener('DOMContentLoaded', function () {
    var need = Object.keys(P.DEFS).filter(function (id) { return q('[data-state~="' + id + '"]') || (id === 'price24' && q('[data-v-chg],[data-chg="1"]')); });
    qa('[data-detail]').forEach(function (el) { el.hidden = need.indexOf(el.getAttribute('data-detail')) < 0; }); /* readings this page does not use */
    if (need.length) P.start(need);
  });
})();
