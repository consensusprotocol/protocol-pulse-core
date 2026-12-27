/* Sovereign Scorecard: adds up the points of the chosen answers, sorts the advice, and the inflation sum. Nothing is sent or stored. */
(function () {
  'use strict';
  var PP = window.PP, q = PP.q, form = q('[data-quiz]'), list = q('[data-todo]'), total = PP.qa('fieldset', form).length;
  var items = PP.qa('[data-advice]', list);
  function score() {
    var picked = PP.qa('input:checked', form), sum = 0, by = {};
    picked.forEach(function (i) { sum += Number(i.value); by[i.name] = Number(i.value); });
    q('[data-score]').textContent = sum;
    q('[data-bar]').style.width = sum / (total * 10) * 100 + '%';
    q('[data-left]').textContent = picked.length + ' of ' + total + ' questions answered';
    q('[data-reset]').hidden = !picked.length;
    var show = 0;
    items.slice().sort(function (a, b) { return (by[a.getAttribute('data-advice')] || 0) - (by[b.getAttribute('data-advice')] || 0); }).forEach(function (li) {
      var v = by[li.getAttribute('data-advice')], on = v != null && v < Number(li.getAttribute('data-below'));
      li.hidden = !on; if (on) show++;
      list.appendChild(li);
    });
    list.hidden = !show;
    q('[data-todo-note]').textContent = !picked.length ? 'Answer the questions above and your list appears here.'
      : picked.length < total ? 'So far, from ' + picked.length + ' of ' + total + ' answers:' + (show ? '' : ' nothing to improve.')
      : show ? 'In this order:' : 'Nothing on our list. Check your backup again once a year.';
  }
  form.addEventListener('change', score);
  form.addEventListener('submit', function (e) { e.preventDefault(); });
  q('[data-reset]').addEventListener('click', function () { form.reset(); score(); PP.q('input', form).focus(); });

  var usd = q('#usd'), rate = q('#rate'), years = q('#years'), price = 0;
  function sum() {
    var a = parseFloat(usd.value), r = parseFloat(rate.value), y = parseFloat(years.value), ok = a > 0 && r >= 0 && y > 0, left = a / Math.pow(1 + r / 100, y);
    q('[data-left-usd]').textContent = ok ? PP.fmt.usd(left) : '\u2014';
    q('[data-lost-usd]').textContent = ok ? PP.fmt.usd(a - left) : '\u2014';
    q('[data-lost-text]').textContent = 'less buying power' + (ok ? ', ' + ((1 - left / a) * 100).toFixed(1) + '% of it' : '');
    q('[data-sats]').textContent = a > 0 && price ? PP.fmt.int(a / price * 1e8) + ' sats' : '\u2014';
  }
  [usd, rate, years].forEach(function (i) { i.addEventListener('input', sum); });
  PP.on('price', function (st, d) { price = d ? d.USD : 0; q('[data-px]').textContent = d ? PP.fmt.usd(price) : ''; sum(); });
  PP.tick(function () { if (price && PP.state('price') === 'unavailable') { price = 0; sum(); } });  // the price on the page has expired
  sum(); PP.start(['price']);
})();
