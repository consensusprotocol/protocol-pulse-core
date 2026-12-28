/* /curated-mining: choosing a machine fills in its hashrate and power; pp-mining.js does the sums. */
(function () {
  'use strict';
  var q = window.PP.q, model = q('#ca-model'), th = q('#ca-th'), w = q('#ca-w'); if (!model) return;
  model.addEventListener('change', function () {
    var v = model.value.split(' '); if (v.length < 2) { th.focus(); return; }
    th.value = v[0]; w.value = v[1]; th.dispatchEvent(new Event('input', {bubbles: true}));
  });
  [th, w].forEach(function (e) { e.addEventListener('input', function () {
    var now = th.value + ' ' + w.value; model.value = [].some.call(model.options, function (o) { return o.value === now; }) ? now : '';
  }); });
})();
