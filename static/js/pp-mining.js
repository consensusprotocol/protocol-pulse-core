/* Two calculators: what a mining machine earns (/mining) and the odds of finding a block alone (/solo-slayers).
   Price and hashrate are the live readings of pp-net.js; the formulas are printed on the pages. */
(function () {
  'use strict';
  var P = window.PP, q = P.q, qa = P.qa;
  function live(id) { var r = P.rec(id); return r && P.state(id) !== 'unavailable' ? r.data : null; }
  function put(k, text) { qa('[data-out="' + k + '"]').forEach(function (e) { e.textContent = text; e.classList.remove('sk'); }); }
  function num(id) { var v = parseFloat(q(id).value); return v > 0 && isFinite(v) ? v : 0; }
  function sats(v) { return P.fmt.int(v * 1e8) + ' sats'; }
  function usd(v) { return (v < 0 ? '\u2212' : '') + '$' + Math.abs(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}); }

  var earn = q('[data-earn]');
  function machine() {
    var h = live('hash'), p = live('price'), paid = +earn.getAttribute('data-reward');
    if (!h || !p || !paid) { ['in', 'cost', 'left'].forEach(function (k) { put(k, 'n/a'); }); put('ph', 'n/a'); put('in-sub', 'a reading this needs is not available right now'); return; }
    var each = paid / h.currentHashrate, th = num('#ca-th'), w = num('#ca-w'), btc = each * th * 1e12 * (1 - Math.min(100, num('#ca-fee')) / 100), kwh = w * 24 / 1000, got = btc * p.USD, cost = kwh * num('#ca-kwh'), left = got - cost;
    put('ph', usd(each * 1e15 * p.USD)); put('ph-sub', 'a day, before electricity: ' + sats(each * 1e12).replace(' sats', '') + ' sats per TH/s');
    put('in', usd(got)); put('in-sub', sats(btc)); put('cost', usd(cost)); put('cost-sub', kwh.toFixed(0) + ' kWh'); put('left', usd(left)); put('left-sub', usd(left * 30.4) + ' a month');
    qa('[data-out="left"]').forEach(function (e) { e.classList.toggle('neg', left < 0); });
    var even = kwh ? got / kwh : 0; q('[data-out="even"]').innerHTML = even ? 'This machine covers its electricity as long as a kilowatt-hour costs less than <b>' + (even * 100).toFixed(1) + ' cents</b>.' : '';
  }

  var odds = q('[data-odds-of]');
  function every(years) { return years >= 10 ? P.fmt.int(+years.toPrecision(2)) + ' years' : years >= 2 ? years.toFixed(1) + ' years' : years * 365 >= 2 ? (years * 365).toFixed(0) + ' days' : years * 8760 >= 1.5 ? (years * 8760).toFixed(0) + ' hours' : 'an hour or less'; }
  function chance(p) { return p > .99 ? 'over 99%' : p >= .1 ? (p * 100).toFixed(0) + '%' : p >= .001 ? (p * 100).toFixed(2) + '%' : p > 0 ? '1 in ' + P.fmt.int(+(1 / p).toPrecision(3)) : 'none'; }
  function alone() {
    var h = live('hash'), b = live('blocks'), p = live('price'), own = num('#so-h') * +q('#so-u').value;
    if (!h) { ['block', 'year', 'wait'].forEach(function (k) { put(k, 'n/a'); }); put('net', 'not available'); put('prize', 'not available'); return; }
    var share = own / (h.currentHashrate + own), year = share * 52560, reward = b ? 50 / Math.pow(2, Math.floor(b[0].height / 210000)) : 0;
    put('block', own ? '1 in ' + P.fmt.int(+(1 / share).toPrecision(3)) : 'none'); put('year', chance(1 - Math.exp(-year))); put('wait', own ? every(1 / year) : 'for ever');
    put('prize', reward ? reward + ' BTC and the fees' + (p ? ', about ' + P.fmt.usd(reward * p.USD) : '') : ''); put('net', P.fmt.eh(h.currentHashrate) + ' EH/s');
  }
  [[earn, machine], [odds, alone]].forEach(function (c) {
    if (!c[0]) return; c[0].addEventListener('input', c[1]); c[0].addEventListener('submit', function (e) { e.preventDefault(); });
    ['price', 'hash', 'blocks'].forEach(function (id) { P.on(id, c[1]); });
  });
})();
