/* /live: the chain strip, the block table, who found the blocks, coins issued and the halving. Prices, blocks, fees, hashrate
   and difficulty come from the shared engine (pp-system.js, pp-net.js); only the waiting blocks are read here. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, q = P.q, esc = P.esc, HALF = 210000, MIN = 60e3, NAMES = ['Next block', 'Second', 'Third', 'Fourth'];
  function set(sel, html) { var el = q(sel); if (!el) return; if (el.innerHTML !== html) el.innerHTML = html; el.classList.remove('sk'); }
  function fee(v) { return v < 1 ? v.toFixed(2) : f.fee(v); }
  function rate(v, about) { return v > 0 ? (about || '') + fee(v) + ' sat/vB' : 'not given'; } /* the source writes 0 for some full blocks: a missing median, not a free block */
  function clock(ms) { return P.etTime(ms).replace(' ET', ''); }

  /* Coins created up to and including a height: 50 BTC a block, halved every 210,000 blocks (a consensus rule, so arithmetic). */
  function issued(height) {
    var left = height + 1, sats = 50e8, sum = 0;
    while (left > 0 && sats > 0) { sum += Math.min(left, HALF) * sats; left -= HALF; sats = Math.floor(sats / 2); }
    return sum / 1e8;
  }

  var last = [];
  P.on('blocks', function (st, d) {
    if (!d || !d.length) return;
    last = d;
    var tip = d[0], next = (Math.floor(tip.height / HALF) + 1) * HALF, left = next - tip.height, coins = issued(tip.height);
    set('[data-lv-coins]', (coins / 1e6).toFixed(3) + '<small>million</small>');
    set('[data-lv-coins-sub]', (coins / 21e6 * 100).toFixed(2) + '% of the 21 million there will ever be');
    set('[data-lv-half]', f.int(left));
    set('[data-lv-half-sub]', 'at block ' + f.int(next) + ', about ' + new Intl.DateTimeFormat('en-US', {month: 'long', year: 'numeric', timeZone: 'America/New_York'}).format(new Date(P.now() + left * 10 * MIN)));
    var by = {}, names;
    d.forEach(function (b) { var n = b.pool || 'Unknown'; by[n] = (by[n] || 0) + 1; });
    names = Object.keys(by).sort(function (a, b) { return by[b] - by[a] || (a < b ? -1 : 1); });
    set('[data-lv-pools]', names.map(function (n) {
      return '<li>' + esc(n) + '<b>' + by[n] + ' of ' + d.length + '</b><span class="bar"><i style="width:' + (by[n] / d.length * 100).toFixed(1) + '%"></i></span></li>';
    }).join(''));
    draw();
  });
  function draw() { /* everything that says "3 min ago": redrawn as time passes */
    if (!last.length || P.state('blocks') === 'unavailable') return;
    set('[data-lv-last]', 'mined ' + P.ago(last[0].t) + ' by ' + esc(last[0].pool || 'an unknown pool'));
    set('[data-lv-mined]', last.slice(0, 6).map(function (b, i) {
      return '<li class="cb' + (i ? '' : ' cb--new') + '"><b>' + f.int(b.height) + '</b><span>' + P.ago(b.t) + '</span><span>' + rate(b.fee, '~') + '</span><span>' + esc(b.pool || 'pool unknown') + '</span></li>';
    }).join(''));
    set('[data-lv-rows]', last.map(function (b) {
      return '<tr><td><a href="https://mempool.space/block/' + Number(b.height) + '" target="_blank" rel="noopener"><u>' + f.int(b.height) + '</u><span class="sr-only"> (opens mempool.space in a new tab)</span></a></td><td>' + clock(b.t) + '</td><td class="opt">' + f.int(b.tx) + '</td><td>' + rate(b.fee) + '</td><td>' + esc(b.pool || 'unknown') + '</td></tr>';
    }).join(''));
  }
  setInterval(draw, 15e3);

  P.on('diff', function (st, d) {
    if (!d) return;
    var s = Math.round(d.timeAvg / 1000), rows = [
      ['Blocks done', f.int(2016 - d.remainingBlocks) + ' of 2,016'],
      ['Average so far', Math.floor(s / 60) + ' min ' + String(s % 60).padStart(2, '0') + ' s a block'],
      ['Change expected', f.pct(d.difficultyChange, 2)],
      ['Previous change', f.pct(d.previousRetarget, 2)],
      ['Resets at block', f.int(d.nextRetargetHeight)],
      ['About', P.etStamp(d.estimatedRetargetDate)]];
    set('[data-lv-epoch]', rows.map(function (r) { return '<div><dt>' + r[0] + '</dt><dd>' + r[1] + '</dd></div>'; }).join(''));
  });

  /* The blocks waiting: read once a minute while the page is visible. */
  var panel = q('[data-lv-next-panel]'), box = q('[data-lv-chain]'), at = 0, moved = false;
  function waiting() {
    if (document.hidden) return;
    P.getJSON('https://mempool.space/api/v1/fees/mempool-blocks').then(function (a) {
      if (!Array.isArray(a) || !a.length) throw new Error('empty');
      at = P.now();
      set('[data-lv-next]', a.slice(0, 4).map(function (b, i) {
        return '<li class="cb cb--wait"><b>~' + fee(b.medianFee) + '</b><span>' + NAMES[i] + '</span><span>' + f.int(b.nTx) + ' tx</span><span>' + (b.totalFees / 1e8).toFixed(3) + ' BTC</span></li>';
      }).reverse().join(''));
      if (!moved && box.scrollWidth > box.clientWidth) { moved = true; box.scrollLeft = q('.chain__now').offsetLeft - box.offsetLeft - 130; }
    }).catch(function () { if (!at) set('[data-lv-next]', '<li class="cb cb--wait"><b>\u2014</b><span>no answer</span><span>from the</span><span>source</span></li>'); })
      .then(function () { P.panel(panel, at, 5 * MIN); });
  }
  waiting(); setInterval(waiting, MIN);
  document.addEventListener('visibilitychange', function () { if (!document.hidden && P.now() - at > MIN) waiting(); });
})();
