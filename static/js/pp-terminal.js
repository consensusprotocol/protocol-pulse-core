/* The Terminal's own sums: changes against past prices, supply from the block height, the halving count. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, q = P.q, qa = P.qa, ago = {}, src = document.getElementById('pp-ago');
  try { ago = src ? JSON.parse(src.textContent) : {}; } catch (e) { /* no history yet: only the 24-hour change */ }
  function put(sel, text) { qa(sel).forEach(function (el) { if (el.textContent !== text) el.textContent = text; el.classList.remove('sk'); }); }
  function change(days, now, then) {
    var el = q('[data-chg="' + days + '"]'); if (!el) return; var v = then ? (now - then) / then * 100 : NaN;
    el.textContent = isFinite(v) ? f.arrow(v) : 'n/a'; el.className = isFinite(v) ? v >= 0 ? 'up' : 'dn' : ''; if (then) el.title = 'from ' + f.usd(then);
  }
  /* every block so far: 50 BTC each for the first 210,000, then half as much after each halving */
  function issued(height) { var left = height + 1, reward = 50, sum = 0, n; while (left > 0) { n = Math.min(left, 210000); sum += n * reward; left -= n; reward /= 2; } return sum; }
  function draw() {
    var p = P.rec('price'), old = P.rec('price24'), b = P.rec('blocks'), fee = P.rec('fees'), usd = p && P.state('price') !== 'unavailable' ? p.data.USD : 0, height = b && P.state('blocks') !== 'unavailable' ? b.data[0].height : 0, left, day, hi;
    if (usd) {
      change('1', usd, old && old.data.prices && old.data.prices[0] && old.data.prices[0].USD); ['7', '30', '365'].forEach(function (n) { change(n, usd, ago[n]); });
      put('[data-sats]', f.int(1e8 / usd)); hi = q('[data-high]'); if (hi) hi.textContent = f.pct((usd / hi.getAttribute('data-high') - 1) * 100, 0);
      if (height) put('[data-cap]', '$' + (usd * issued(height) / 1e12).toFixed(2) + ' trillion');
    }
    qa('[data-mult]').forEach(function (e) { e.textContent = usd ? (usd / e.getAttribute('data-mult')).toFixed(2) : 'n/a'; });
    if (height) {
      put('[data-issued]', f.int(Math.floor(issued(height)))); put('[data-issued-sub]', (issued(height) / 21e4).toFixed(1) + '% of 21 million');
      left = 210000 - height % 210000; day = new Date(P.now() + left * 6e5);
      put('[data-halving]', f.int(left) + ' blocks'); put('[data-halving-sub]', 'about ' + day.toLocaleDateString('en-US', {month: 'long', year: 'numeric', timeZone: 'America/New_York'}) + ' at ten minutes a block');
      put('[data-block-sub]', 'mined ' + P.ago(b.data[0].t) + ' \u00b7 ' + f.int(b.data[0].tx) + ' transactions' + (b.data[0].pool ? ' \u00b7 ' + b.data[0].pool : ''));
    }
    if (usd && fee && P.state('fees') !== 'unavailable') put('[data-pay]', 'A simple payment (140 vB) costs about $' + (fee.data.fastestFee * 140 * usd / 1e8).toFixed(2));
  }
  ['price', 'price24', 'blocks', 'fees'].forEach(function (id) { P.on(id, draw); }); P.tick(draw);
  qa('[data-panel]').forEach(function (el) { P.panel(el, +el.getAttribute('data-at'), +el.getAttribute('data-max')); });
})();
