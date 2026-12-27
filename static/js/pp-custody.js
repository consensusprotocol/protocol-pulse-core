/* Cold storage guide: remembers in this browser which steps are ticked. */
(function () {
  'use strict';
  var PP = window.PP, KEY = 'pp_custody', boxes = PP.qa('[data-step]'), done = PP.lsGet(KEY, []);
  if (!Array.isArray(done)) done = [];
  function show() {
    var n = boxes.filter(function (b) { return b.checked; }).length;
    PP.q('[data-progress]').textContent = n + ' of ' + boxes.length + ' steps done';
    PP.q('[data-clear]').hidden = !n;
  }
  function save() { PP.lsSet(KEY, boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-step'); })); show(); }
  boxes.forEach(function (b) { b.checked = done.indexOf(b.getAttribute('data-step')) >= 0; b.addEventListener('change', save); });
  PP.q('[data-clear]').addEventListener('click', function () { boxes.forEach(function (b) { b.checked = false; }); save(); boxes[0].focus(); });
  show();
})();
