/* Article page (design_f): reading progress and copy link. */
(function () {
  'use strict';
  var bar = document.querySelector('[data-readbar]'), body = document.querySelector('.prose'), wait = false;
  function draw() {
    wait = false; var r = body.getBoundingClientRect(), done = (innerHeight * .6 - r.top) / Math.max(1, r.height);
    bar.style.transform = 'scaleX(' + Math.max(0, Math.min(1, done)).toFixed(3) + ')';
  }
  if (bar && body) { addEventListener('scroll', function () { if (!wait) { wait = true; requestAnimationFrame(draw); } }, {passive: true}); draw(); }
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var fail = function () { window.PP.toast('Your browser did not allow copying.'); };
      if (!navigator.clipboard) return fail();
      navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function () { window.PP.toast('Link copied.'); }, fail);
    });
  });
})();
