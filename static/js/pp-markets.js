/* Charts, mining, sentiment, nodes, large transactions, solo miners, sovereign money, wall (design_f). The lines are pp-chart.js.
   Dollars beside bitcoin amounts ([data-btc]), panel states ([data-panel data-at data-max]), waiting transactions by fee
   ([data-waiting]), supply figures ([data-supply]) and sections that are fetched again while the page stays open
   ([data-fresh="seconds"], sooner while [data-wait] says the first reading is on its way). */
(function () {
  'use strict';
  var P = window.PP, q = P.q, qa = P.qa;
  function num(v, dec) { return v.toLocaleString('en-US', {minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0}); }

  /* what the coins in an element are worth at the live price */
  function dollars() {
    var r = P.rec('price'), usd = r && P.state('price') !== 'unavailable' ? r.data.USD : 0;
    qa('[data-btc]').forEach(function (e) { var v = +e.getAttribute('data-btc') * usd; e.textContent = !usd ? (P.state('price') === 'unavailable' ? 'n/a' : '') : v >= 1e6 ? '$' + num(v / 1e6, 1) + ' million' : '$' + num(v); });
  }
  P.on('price', dollars);

  /* waiting transactions by fee rate: mempool.space's histogram, joined into steps that fit what is there */
  var wait = q('[data-waiting]'), STEPS = [0, .2, .5, 1, 2, 3, 5, 10, 20, 50, 100, 200, 500, Infinity];
  function waiting() {
    P.getJSON('https://mempool.space/api/mempool').then(function (d) {
      var sums = STEPS.slice(1).map(function (hi, i) { return {lo: STEPS[i], hi: hi, v: 0}; });
      d.fee_histogram.forEach(function (b) { sums.filter(function (s) { return b[0] < s.hi; })[0].v += b[1]; });
      while (sums.length && !sums[0].v) sums.shift(); while (sums.length && !sums[sums.length - 1].v) sums.pop();
      if (d.count && !sums.length) throw new Error('no fee rates in the answer');
      var top = Math.max.apply(null, sums.map(function (s) { return s.v; }));
      q('[data-waiting-rows]', wait).innerHTML = sums.reverse().map(function (s) {
        var n = s.v / 1e6; return '<li><span>' + (s.hi === Infinity ? 'over ' + s.lo : s.lo ? s.lo + ' to ' + s.hi : 'under ' + s.hi) + ' sat/vB</span><span><i style="width:' + (s.v / top * 100).toFixed(1) + '%"></i></span><b>' + (n < .05 ? 'under 0.1' : n.toFixed(1)) + '<small>vMB</small></b></li>';
      }).join('');
      q('[data-waiting-sum]', wait).textContent = num(d.count) + ' transactions wait, enough for about ' + num(Math.ceil(d.vsize / 1e6)) + ' blocks.';
      P.panel(wait, P.now(), 5 * 6e4);
    }).catch(function () { if (!wait.getAttribute('data-st')) P.panel(wait, 0); }).then(function () {
      setTimeout(function () { if (document.hidden) document.addEventListener('visibilitychange', waiting, {once: true}); else waiting(); }, 6e4);
    });
  }
  if (wait) waiting();

  /* supply, from the height of the newest block */
  function supply(st, d) {
    if (!d || !q('[data-supply]')) return; var h = d[0].height, era = Math.floor(h / 210000), n = 0, e, left = 210000 - h % 210000, reward = 50 / Math.pow(2, era);
    for (e = 0; e <= era; e++) n += (e < era ? 210000 : h % 210000 + 1) * 50 / Math.pow(2, e);
    var out = {issued: num(n), share: (n / 21e4).toFixed(2) + '% of 21 million', left: num(21e6 - n), reward: reward + ' BTC', rate: 'adds ' + (reward * 52560 / n * 100).toFixed(2) + '% to the supply in a year',
      halving: new Date(P.now() + left * 6e5).toLocaleDateString('en-US', {month: 'short', year: 'numeric', timeZone: 'America/New_York'}), toblock: 'in ' + num(left) + ' blocks, estimate'};
    qa('[data-supply]').forEach(function (x) { x.textContent = out[x.getAttribute('data-supply')]; });
  }
  P.on('blocks', supply);

  function boot() {
    if (P.charts) P.charts(); dollars();
    qa('[data-panel]').forEach(function (e) { P.panel(e, +e.getAttribute('data-at'), +e.getAttribute('data-max')); });
  }
  boot();

  var tries = 0;
  function swap(old, now) { /* the live header and the chosen range stay; a section in use is left alone */
    if (!now || old.contains(document.activeElement) || q('[open]', old)) return;
    var live = qa('[data-state]', old), on = q('[data-ranges] [aria-pressed="true"]', old);
    qa('[data-state]', now).forEach(function (n, i) { if (live[i]) n.replaceWith(live[i]); });
    if (on) qa('[data-ranges] button', now).forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-days') === on.getAttribute('data-days'))); });
    old.replaceWith(now);
  }
  function later() {
    var one = q('[data-fresh]'); if (!one) return;
    setTimeout(again, (q('[data-wait]') && tries < 6 ? Math.min(60, 8 * Math.pow(2, tries++)) : +one.getAttribute('data-fresh')) * 1e3);
  }
  function again() {
    if (document.hidden) return document.addEventListener('visibilitychange', again, {once: true});
    fetch(location.pathname + location.search).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); }).then(function (t) {
      var page = new DOMParser().parseFromString(t, 'text/html');
      qa('[data-fresh]').forEach(function (old) { swap(old, page.getElementById(old.id)); });
      boot();
    }).catch(function () { /* the time on the panel shows how old it is */ }).then(later);
  }
  later();
})();
