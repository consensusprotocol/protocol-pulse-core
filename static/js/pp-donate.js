/* Donation pages: fill in an amount, copy the Lightning address, turn dollars into sats at the live price. */
(function () {
  'use strict';
  var PP = window.PP, amount = PP.q('#amount'), usd = PP.q('#usd');
  PP.qa('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var fail = function () { PP.toast('Your browser did not allow copying. Select the address instead.'); };
      if (!navigator.clipboard) return fail();
      navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function () { PP.toast('Address copied.'); }, fail);
    });
  });
  if (amount) {
    var mark = function () { PP.qa('[data-amount]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-amount') === amount.value)); }); };
    PP.qa('[data-amount]').forEach(function (b) { b.addEventListener('click', function () { amount.value = b.getAttribute('data-amount'); mark(); }); });
    amount.addEventListener('input', mark);
  }
  if (usd) {
    var price = 0, out = PP.q('[data-sats]');
    var draw = function () { var v = parseFloat(usd.value); out.textContent = price && v > 0 ? PP.fmt.int(v / price * 1e8) + ' sats' : '\u2014'; };
    PP.on('price', function (st, d) { price = d ? d.USD : 0; PP.q('[data-px]').textContent = d ? PP.fmt.usd(price) : ''; draw(); });
    PP.tick(function () { if (price && PP.state('price') === 'unavailable') { price = 0; draw(); } });  // the price on the page has expired
    usd.addEventListener('input', draw);
    PP.start(['price']);
  }
})();
