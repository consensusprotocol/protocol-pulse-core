/* Shop: one item goes to POST /api/merch/checkout, which answers with the address of Stripe's payment page. Same call as the old page. */
(function () {
  'use strict';
  window.PP.qa('form[data-buy]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var o = form.elements.variant.selectedOptions[0], b = form.querySelector('button'), err = form.querySelector('[data-err]');
      function fail(text) { err.textContent = text; err.hidden = false; b.disabled = false; b.textContent = 'Buy now'; }
      if (!o || o.disabled) return fail('Please choose a size that is available.');
      err.hidden = true; b.disabled = true; b.textContent = 'Opening the payment page\u2026';
      var item = {variant_id: +o.value, quantity: 1, name: form.getAttribute('data-buy'), price: parseFloat(o.getAttribute('data-price')), size: o.getAttribute('data-size')};
      fetch('/api/merch/checkout', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({items: [item]})})
        .then(function (r) { return r.json(); })
        .then(function (d) { if (d.success && d.checkout_url) location.href = d.checkout_url; else fail('The payment page did not open. Nothing was charged. Please try again later.'); })
        .catch(function () { fail('We could not reach the server. Nothing was charged. Please try again.'); });
    });
  });
})();
