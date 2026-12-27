/* Wall display: clock, time since the last block, halving, and a full-screen button that keeps the screen awake. */
(function () {
  'use strict';
  var P = window.PP, f = P.fmt, q = P.q, wall = q('.wall'), b = q('[data-full]'), lock;
  function put(sel, t) { var e = q(sel); if (e && e.textContent !== t) e.textContent = t; if (e) e.classList.remove('sk'); }
  function data(id) { var r = P.rec(id); return r && P.state(id) !== 'unavailable' ? r.data : null; }
  function draw() {
    var d = data('blocks'), fee = data('fees'), p = data('price'), diff = data('diff');
    if (d) {
      var s = Math.max(0, Math.floor((P.now() - d[0].t) / 1e3)), left = 210000 - d[0].height % 210000;
      put('[data-since]', (s >= 3600 ? Math.floor(s / 3600) + ' h ' : '') + Math.floor(s % 3600 / 60) + ' min ' + (s % 60 < 10 ? '0' : '') + s % 60 + ' s');
      put('[data-blockmeta]', 'found by ' + (d[0].pool || 'an unknown miner') + ', ' + f.int(d[0].tx) + ' transactions');
      put('[data-halving]', f.int(left)); put('[data-halving-sub]', 'blocks away, about ' + new Date(P.now() + left * 6e5).toLocaleDateString('en-US', {month: 'long', year: 'numeric', timeZone: 'America/New_York'}));
    }
    if (fee) put('[data-cost]', p ? 'about $' + (fee.fastestFee * 140 * p.USD / 1e8).toFixed(2) + ' for a simple payment' : 'for 140 vB, a simple payment');
    if (diff) put('[data-retarget]', 'estimate, around ' + P.etDate(diff.estimatedRetargetDate) + ', ' + f.int(diff.remainingBlocks) + ' blocks left');
  }
  P.tick(function () { put('[data-clock]', P.etTimeS(P.now())); draw(); });
  ['blocks', 'fees', 'price', 'diff'].forEach(function (id) { P.on(id, draw); });
  function awake() { if (document.fullscreenElement && navigator.wakeLock) navigator.wakeLock.request('screen').then(function (l) { lock = l; }).catch(function () { /* the device decides */ }); else if (lock) { lock.release(); lock = null; } }
  if (wall.requestFullscreen) {
    b.hidden = false; b.addEventListener('click', function () { if (document.fullscreenElement) document.exitFullscreen(); else wall.requestFullscreen().catch(function () {}); });
    document.addEventListener('fullscreenchange', function () { b.textContent = document.fullscreenElement ? 'Leave full screen' : 'Full screen'; awake(); });
    document.addEventListener('visibilitychange', function () { if (!document.hidden) awake(); });
  }
})();
