/* Sponsor page: the form fills in an email in the visitor's own mail program. Nothing is sent from here. A sponsor's own figures: print. */
(function () {
  'use strict';
  var print = document.querySelector('[data-print]'); if (print) print.addEventListener('click', function () { window.print(); });
  var f = document.getElementById('sponsorForm'); if (!f) return;
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var d = new FormData(f), v = function (k) { return String(d.get(k) || '').trim(); };
    location.href = 'mailto:sponsors@protocolpulse.io?subject=' + encodeURIComponent('Sponsorship Inquiry \u2014 ' + v('company') + (v('tier') ? ' (' + v('tier') + ')' : '')) +
      '&body=' + encodeURIComponent('Name: ' + v('name') + '\nCompany: ' + v('company') + '\nEmail: ' + v('email') + '\nTier: ' + v('tier') + '\n\n' + v('message'));
    document.getElementById('sp_success').hidden = false;
  });
})();
