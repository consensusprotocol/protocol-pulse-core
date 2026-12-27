/* The server-rendered intelligence pages: LIVE, STALE or UNAVAILABLE for each section from the time its values were read, and
   the two Commander tools on /panopticon (nothing is requested for other visitors). */
(function () {
  'use strict';
  var P = window.PP, q = P.q, esc = P.esc, MIN = 60e3;
  function age(el) { P.panel(el, +el.dataset.at, +el.dataset.max * MIN); }
  P.qa('[data-at]').forEach(age);

  /* /briefing: the server answers at once with its last readings and fetches new ones behind the visit. Were the last ones old or
     incomplete, ask for the page once more and take the newer lines. */
  var today = q('[data-again]');
  if (today && (today.dataset.again || today.dataset.st !== 'live')) setTimeout(function () {
    fetch(location.pathname).then(function (r) { return r.text(); }).then(function (t) {
      var now = new DOMParser().parseFromString(t, 'text/html').querySelector('[data-again]');
      if (!now || !(+now.dataset.at > +today.dataset.at || !now.dataset.again)) return;
      today.innerHTML = now.innerHTML; today.dataset.at = now.dataset.at; age(today);
    }).catch(function () { /* the lines on the page keep their date */ });
  }, 6e3);

  var odds = q('[data-odds]');
  if (odds) P.getJSON('/api/panopticon/polymarket?limit=30', 40e3).then(function (d) {
    var live = (d.markets || []).filter(function (m) { return m.is_live === true && m.yes_price != null && /^https:\/\/polymarket\.com\//.test(m.source_url); }).slice(0, 8);
    if (!live.length) throw new Error('no open market');
    q('[data-odds-list]').innerHTML = live.map(function (m) {
      return '<li><a href="' + esc(m.source_url) + '" target="_blank" rel="noopener">' + esc(m.question) + '<span class="sr-only"> (opens in a new tab)</span><small>yes ' + Number(m.yes_price).toFixed(0) + '%</small></a></li>';
    }).join('');
    P.panel(odds, P.now(), 15 * MIN);
  }).catch(function () { P.panel(odds, 0, 15 * MIN); });

  var form = q('[data-case]'), out = q('[data-case-out]');
  if (form) form.addEventListener('submit', function (e) {
    e.preventDefault();
    var b = q('button', form); b.disabled = true; b.textContent = 'Writing…'; out.hidden = false; out.textContent = '';
    fetch('/api/panopticon/make-bitcoin-case', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({event_summary: form.event_summary.value})})
      .then(function (r) { return r.json(); })
      .then(function (d) { /* without its model the service answers with a fixed text: that is not an answer to the question asked */
        out.textContent = d.case_text && d.model && d.model !== 'fallback' ? d.case_text + '\n\nWritten by an AI model.' : 'The writing service is not available right now.';
      }).catch(function () { out.textContent = 'The writing service did not answer. Try again in a minute.'; })
      .then(function () { b.disabled = false; b.textContent = 'Write it'; });
  });
})();
