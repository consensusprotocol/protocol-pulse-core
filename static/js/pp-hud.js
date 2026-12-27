/* Network outlook: sums from the live readings (mempool.space). The formulas are printed on the page. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, q = P.q, qa = P.qa;
  function put(sel, text) { qa(sel).forEach(function (el) { if (el.textContent !== text) el.textContent = text; el.classList.remove('sk'); }); }
  function read(id) { var r = P.rec(id); return r && P.state(id) !== 'unavailable' ? r.data : null; }
  function draw() {
    var b = read('blocks'), d = read('diff'), fee = read('fees'), p = read('price'), pace = d && d.timeAvg ? d.timeAvg / 60e3 : 0;
    if (b) {
      var h = b[0].height, left = 210000 - h % 210000, era = Math.floor(h / 210000), wait = Math.max(0, Math.floor((P.now() - b[0].t) / 60e3));
      put('[data-since]', wait === 1 ? '1 minute' : wait + ' minutes'); put('[data-tip]', 'number ' + f.int(h));
      put('[data-halving]', new Date(P.now() + left * 6e5).toLocaleDateString('en-US', {month: 'long', year: 'numeric', timeZone: 'America/New_York'}));
      put('[data-halving-block]', f.int((era + 1) * 210000)); put('[data-halving-left]', f.int(left)); put('[data-reward]', String(50 / Math.pow(2, era)));
    }
    put('[data-pace]', pace ? pace.toFixed(1) + ' minutes' : 'not available');
    qa('[data-odds]').forEach(function (el) { var c = pace ? (1 - Math.exp(-el.getAttribute('data-odds') / pace)) * 100 : 0; el.textContent = !pace ? 'n/a' : c > 99 ? 'over 99%' : c.toFixed(0) + '%'; });
    if (d) { put('[data-retarget]', P.etDate(d.estimatedRetargetDate)); put('[data-left]', f.int(d.remainingBlocks)); put('[data-progress]', d.progressPercent.toFixed(1) + '% of this period is done. The last adjustment was ' + f.pct(d.previousRetarget, 2) + '.'); }
    if (fee) qa('[data-fee]').forEach(function (el) { el.textContent = f.fee(fee[el.getAttribute('data-fee')]); });
    if (fee) qa('[data-cost]').forEach(function (el) { el.textContent = p ? 'about $' + (fee[el.getAttribute('data-cost')] * 140 * p.USD / 1e8).toFixed(2) : ''; });
    var box = q('[data-low]');
    if (box && p) {
      var lo = +box.getAttribute('data-low'), hi = +box.getAttribute('data-high'), at = Math.max(0, Math.min(100, hi > lo ? -lo / (hi - lo) * 100 : 50)).toFixed(1) + '%';
      put('[data-low-usd]', f.usd(p.USD * (1 + lo / 100))); put('[data-high-usd]', f.usd(p.USD * (1 + hi / 100)));
      q('[data-dot]').style.left = at; q('[data-dot-label]').style.left = at; put('[data-dot-label]', 'now ' + f.usd(p.USD));
    }
  }
  ['blocks', 'diff', 'fees', 'price'].forEach(function (id) { P.on(id, draw); }); P.tick(draw);
})();
