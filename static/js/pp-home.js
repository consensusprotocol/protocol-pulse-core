/* Homepage (design_f): since you were here. Kept in this browser only; nothing is sent. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, KEY = 'pp.visit.1', MIN = 60e3, DAY = 864e5, box = P.q('[data-sywh]');
  var prev = P.lsGet(KEY, null), shown = P.now(), done = false, times = [];
  try { times = JSON.parse(document.getElementById('pp-fresh').textContent); } catch (e) { /* no list */ }
  var qualifies = !!prev && isFinite(prev.t) && P.now() - prev.t >= 30 * MIN && P.now() - prev.t <= 30 * DAY;
  if (prev && isFinite(prev.t)) P.qa('[data-new]').forEach(function (el) { el.hidden = !(Number(el.getAttribute('data-new')) > prev.t); });

  function line(last) {
    if (!box || done || !qualifies) return;
    var items = [], n = times.filter(function (t) { return t > prev.t; }).length, b = P.rec('blocks'), p = P.rec('price');
    if (n) items.push('<b>' + n + ' new report' + (n > 1 ? 's' : '') + '</b>');
    if (b && P.state('blocks') === 'live' && prev.height) items.push('<b>' + f.int(b.data[0].height - prev.height) + '</b> blocks found');
    if (p && P.state('price') === 'live' && prev.price) items.push('BTC ' + f.arrow((p.data.USD - prev.price) / prev.price * 100));
    if (items.length < 2 && !last) return;
    done = true; box.innerHTML = '<p class="sywh">Since ' + P.etStamp(prev.t) + ' \u00b7 ' + (items.length ? items.join(' \u00b7 ') : 'nothing new to report yet') + '</p>';
  }
  if (box && qualifies) box.innerHTML = '<p class="sywh sk">&nbsp;</p>';
  P.on('blocks', function () { line(); }); P.on('price', function () { line(); });
  setTimeout(function () { line(true); }, 6000);

  /* a visit counts after ten seconds, and at most every half hour */
  addEventListener('pagehide', function () {
    if (P.now() - shown < 10e3 || (prev && P.now() - prev.t < 30 * MIN)) return;
    var b = P.rec('blocks'), p = P.rec('price');
    P.lsSet(KEY, {t: P.now(), height: b && P.state('blocks') === 'live' ? b.data[0].height : null, price: p && P.state('price') === 'live' ? p.data.USD : null});
  });
})();
