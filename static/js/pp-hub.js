/* /hub: arrange the panels (the layout is saved to the account) and read them again every five minutes. */
(function () {
  'use strict';
  var P = window.PP, q = P.q, qa = P.qa, hub = q('[data-hub]'), edit = q('[data-edit]'), reset = q('[data-reset]'), off = q('[data-off]'), say = q('[data-say]'), held = null;
  function all() { return qa('[data-w]', hub); }
  function name(el) { return q('h2', el).textContent; }
  function editing() { return hub.classList.contains('is-edit'); }
  function save() {
    var widgets = all().map(function (el, n) { return {widget_id: el.dataset.w, position_x: n % 4, position_y: Math.floor(n / 4), width: el.classList.contains('hb--2') ? 2 : 1, enabled: !el.hidden}; });
    fetch('/api/hub/layout', {method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({widgets: widgets})})
      .then(function (r) { if (!r.ok) throw new Error(r.status); say.textContent = 'Saved to your account.'; })
      .catch(function () { say.textContent = 'Not saved. Reload the page and try again.'; });
  }
  function draw() { /* the buttons that bring hidden panels back */
    off.innerHTML = '';
    if (editing()) all().filter(function (el) { return el.hidden; }).forEach(function (el) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'btn btn--ghost'; b.textContent = 'Show ' + name(el);
      b.onclick = function () { el.hidden = false; draw(); save(); edit.focus(); }; off.appendChild(b);
    });
    all().forEach(function (el) { el.draggable = editing(); });
  }
  edit.addEventListener('click', function () {
    var on = hub.classList.toggle('is-edit'); edit.setAttribute('aria-pressed', on); edit.textContent = on ? 'Done' : 'Arrange the panels'; reset.hidden = !on;
    say.textContent = on ? 'Use the buttons in a panel, or drag it to a new place.' : ''; draw();
  });
  reset.addEventListener('click', function () {
    if (window.confirm('Go back to the standard layout?')) fetch('/api/hub/layout/reset', {method: 'POST'}).then(function (r) { if (!r.ok) throw new Error(r.status); location.reload(); })
      .catch(function () { say.textContent = 'Not changed. Reload the page and try again.'; });
  });
  hub.addEventListener('click', function (e) {
    var b = e.target.closest('[data-do]'), el = b && b.closest('[data-w]'); if (!el) return;
    var shown = all().filter(function (x) { return !x.hidden; }), at = shown.indexOf(el), what = b.dataset.do;
    if (what === 'up' && at > 0) hub.insertBefore(el, shown[at - 1]);
    if (what === 'down' && at < shown.length - 1) hub.insertBefore(shown[at + 1], el);
    if (what === 'wide') b.textContent = el.classList.toggle('hb--2') ? 'Narrower' : 'Wider';
    if (what === 'hide') { el.hidden = true; draw(); edit.focus(); } else b.focus();
    save();
  });
  hub.addEventListener('dragstart', function (e) { held = editing() ? e.target.closest('[data-w]') : null; if (held) e.dataTransfer.effectAllowed = 'move'; });
  hub.addEventListener('dragover', function (e) {
    var on = e.target.closest('[data-w]'); if (!held) return; e.preventDefault();
    all().forEach(function (el) { el.classList.toggle('is-over', el === on && el !== held); });
  });
  hub.addEventListener('drop', function (e) {
    var on = e.target.closest('[data-w]'), list = all(); if (!held) return; e.preventDefault();
    if (on && on !== held) { hub.insertBefore(held, list.indexOf(held) < list.indexOf(on) ? on.nextSibling : on); save(); }
  });
  hub.addEventListener('dragend', function () { held = null; all().forEach(function (el) { el.classList.remove('is-over'); }); });

  var again = setInterval(function () { /* when this fails, the labels turn to STALE by themselves */
    if (document.hidden || editing()) return;
    fetch(location.pathname).then(function (r) {
      if (r.redirected) { clearInterval(again); say.textContent = 'You are signed out. Sign in again to see new readings.'; }
      if (!r.ok || r.redirected) throw new Error(r.status); return r.text();
    }).then(function (t) {
      var page = new DOMParser().parseFromString(t, 'text/html');
      all().forEach(function (el) {
        var now = q('[data-w="' + el.dataset.w + '"]', page); if (!now || el.hasAttribute('data-odds') || el.contains(document.activeElement)) return;  /* never take away the link the keyboard is on */
        q('.hb__b', el).innerHTML = q('.hb__b', now).innerHTML; P.panel(el, +now.dataset.at, +now.dataset.max * 6e4);
      });
    }).catch(function () {});
  }, 3e5);
})();
