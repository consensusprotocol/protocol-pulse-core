/* Commander page: the button asks our server for a Stripe checkout page and opens it. */
(function () {
  'use strict';
  var b = document.getElementById('cmd-activate'), err = document.getElementById('cmd-error'); if (!b) return;
  b.addEventListener('click', function () {
    var label = b.textContent;
    function fail() { b.disabled = false; b.textContent = label; err.textContent = 'The checkout did not open. Please try again, or write to us through the contact page.'; err.hidden = false; }
    b.disabled = true; b.textContent = 'Opening the checkout\u2026'; err.hidden = true;
    fetch('/api/v1/checkout/create-session', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'})
      .then(function (r) { return r.json(); }).then(function (d) { if (d.url) location.href = d.url; else fail(); }).catch(fail);
  });
})();
