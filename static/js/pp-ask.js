/* Member page: one short answer from the site's AI model for each question. Nothing is asked before the member presses the button. */
(function () {
  'use strict';
  var P = window.PP, form = P.q('#ask'), list = P.q('[data-answers]'); if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault(); var box = P.q('#ask-q'), b = P.q('button', form), text = box.value.trim(); if (!text) return;
    function show(answer) { list.hidden = false; list.insertAdjacentHTML('afterbegin', '<div><dt>' + P.esc(text) + '</dt><dd>' + P.esc(answer) + '</dd></div>'); if (list.children.length > 3) list.lastElementChild.remove(); }
    b.disabled = true; b.textContent = 'Asking\u2026';
    fetch('/api/oracle/query', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({query: text, context: 'Bitcoin'})})
      .then(function (r) { return r.json(); }).then(function (d) {
        /* "Signal unclear" is what the server says when the model gave no answer */
        if (!d.response || /^Signal unclear/.test(d.response)) throw 0; show(d.response); box.value = '';
      }).catch(function () { show('No answer right now. Please try again later.'); }).then(function () { b.disabled = false; b.textContent = 'Ask'; });
  });
})();
