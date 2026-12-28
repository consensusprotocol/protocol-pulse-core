/* Exchange fee calculator: two rates over a year, and the real cost of one purchase at the live price. */
(function () {
  'use strict';
  var PP = window.PP, q = PP.q, price = 0, DASH = '\u2014';
  function num(id) { var v = parseFloat(q(id).value); return v >= 0 ? v : NaN; }
  function cents(v) { return v.toLocaleString('en-US', { style: 'currency', currency: 'USD' }); }
  function show() {
    var year = num('#amount') * 12, a = year * num('#rate-a') / 100, b = year * num('#rate-b') / 100, d = Math.abs(a - b), ok = !isNaN(a) && !isNaN(b);
    q('[data-a]').textContent = isNaN(a) ? DASH : PP.fmt.usd(a);
    q('[data-b]').textContent = isNaN(b) ? DASH : PP.fmt.usd(b);
    q('[data-diff]').textContent = ok ? PP.fmt.usd(d) : DASH;
    q('[data-diff-sats]').textContent = ok && price ? PP.fmt.int(d / price * 1e8) + ' sats today' : '\u00a0'; /* a line of its own: nothing moves when the price arrives */
    var paid = num('#paid'), got = num('#got'), can = paid > 0 && got > 0 && price > 0, value = got / 1e8 * price, cost = 1 - value / paid;
    q('[data-real]').textContent = can && cost >= 0 ? (cost * 100).toFixed(2) + '%' : DASH;
    q('[data-real-text]').textContent = !can ? 'total cost, as a share of what you paid'
      : cost < 0 ? 'The sats are worth ' + cents(value) + ' now, more than you paid. The price has risen since, or a number is wrong.'
      : 'total cost: ' + cents(paid - value) + ' of the ' + cents(paid) + ' you paid';
  }
  PP.qa('input').forEach(function (i) { i.addEventListener('input', show); });
  PP.on('price', function (st, d) { price = d ? d.USD : 0; q('[data-px]').textContent = d ? PP.fmt.usd(price) : ''; show(); });
  PP.tick(function () { if (price && PP.state('price') === 'unavailable') { price = 0; show(); } });  // the price on the page has expired
  show(); PP.start(['price']);
})();
