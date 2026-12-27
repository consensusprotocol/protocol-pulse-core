/* Copy buttons and QR codes: <button data-copy="TEXT" data-said="Address copied."> and <div data-qr="TEXT" data-alt="QR code of ...">.
   The code is drawn in the browser by vendor/qrcode-svg.min.js. Used by /faye and /nostr. */
(function () {
  'use strict';
  var PP = window.PP;
  PP.qa('[data-qr]').forEach(function (box) {
    if (!window.QRCode) return;
    box.innerHTML = new window.QRCode({content: box.getAttribute('data-qr'), padding: 0, ecl: 'M', color: '#141C18', background: '#fff', join: true, container: 'svg-viewbox'}).svg();
    var svg = PP.q('svg', box); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', box.getAttribute('data-alt'));
  });
  PP.qa('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      function fail() { PP.toast('Your browser did not allow copying. Please select the text instead.'); }
      if (!navigator.clipboard) return fail();
      navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function () { PP.toast(b.getAttribute('data-said')); }, fail);
    });
  });
})();
