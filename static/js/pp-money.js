/* Sovereign money: what an amount of an earlier year is worth now. Index and yearly average prices come with the page, the price is live. */
(function () {
  'use strict';
  var P = window.PP, q = P.q, box = q('[data-money]'), d = JSON.parse(q('#c-calc').textContent);
  function money(v) { return '$' + v.toLocaleString('en-US', v < 1e4 ? {minimumFractionDigits: 2, maximumFractionDigits: 2} : {maximumFractionDigits: 0}); }
  function put(k, title, value) { q('[data-t="' + k + '"]').textContent = title; q('[data-r="' + k + '"]').textContent = value; }
  function draw() {
    var a = parseFloat(q('#mo-a').value), y = q('#mo-y').value, r = P.rec('price'), usd = r && P.state('price') !== 'unavailable' ? r.data.USD : 0, below = q('[data-below]'), sum;
    if (below) { var gap = (1 - usd / below.getAttribute('data-below')) * 100; below.textContent = !usd ? '' : gap > 0 ? '; it now stands ' + gap.toFixed(0) + '% lower' : '; it now stands higher'; }
    if (!(a > 0) || !d.cpi[y]) { put('same', 'Please enter an amount and a year from 1913 to 2025', 'n/a'); put('cash', 'Kept in cash', 'n/a'); put('btc', 'Put into bitcoin', 'n/a'); return; }
    sum = '$' + a.toLocaleString('en-US');
    put('same', 'What ' + sum + ' bought in ' + y + ' costs, in November 2026', money(a * d.now / d.cpi[y]));
    put('cash', sum + ' kept in cash since then buys what this much bought in ' + y, money(a * d.cpi[y] / d.now));
    if (d.btc[y]) put('btc', sum + ' put into bitcoin at the average price of ' + y + ' (' + money(d.btc[y]) + '), at the live price', usd ? money(a / d.btc[y] * usd) : 'no live price');
    else put('btc', 'Bitcoin', y < 2009 ? 'did not exist' : 'no price record');
  }
  box.addEventListener('input', draw); box.addEventListener('submit', function (e) { e.preventDefault(); });
  P.on('price', draw); draw();
})();
