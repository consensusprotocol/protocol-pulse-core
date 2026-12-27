/* API keys: show, copy, create, replace and turn off. Used by the member page, the API dashboard and the new-key page.
   <div data-apikey="KEY"><code data-key>..</code><button data-show><button data-copy><p data-msg></div> */
(function () {
  'use strict';
  var P = window.PP, q = P.q;
  function say(box, text, bad) { var m = q('[data-msg]', box); if (m) { m.textContent = text; m.className = bad ? 'ferr' : 'hint'; } }
  function send(url, opt) {
    return fetch(url, opt).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(j.error || 'That did not work. Please try again.'); return j; }); });
  }
  function on(sel, fn) { P.qa(sel).forEach(function (b) { b.addEventListener('click', function () { fn(b, b.closest('[data-apikey]')); }); }); }
  function post(key, body) { var h = {'Content-Type': 'application/json'}; if (key) h['X-API-Key'] = key; return {method: 'POST', headers: h, body: JSON.stringify(body || {})}; }
  function open(box, key) { box.setAttribute('data-apikey', key); var c = q('[data-key]', box); c.textContent = key; c.hidden = false; }

  on('[data-show]', function (b, box) {
    var c = q('[data-key]', box), key = box.getAttribute('data-apikey'), hide = c.textContent === key;
    c.textContent = hide ? key.slice(0, 12) + '\u2026' : key; b.textContent = hide ? 'Show' : 'Hide';
  });
  on('[data-copy]', function (b, box) {
    var c = q('[data-key]', box), key = box.getAttribute('data-apikey');
    function byHand() { c.textContent = key; var r = document.createRange(), s = getSelection(); r.selectNodeContents(c); s.removeAllRanges(); s.addRange(r); say(box, 'Your browser does not let us copy. The key is selected: copy it by hand.', true); }
    if (navigator.clipboard) navigator.clipboard.writeText(key).then(function () { say(box, 'Copied.'); }, byHand); else byHand();
  });

  /* API dashboard */
  on('[data-replace]', function (b, box) {
    if (!b.hasAttribute('data-sure')) { b.setAttribute('data-sure', ''); b.textContent = 'Yes, replace it'; say(box, 'You get a new key. The old one keeps working for one more hour.'); return; }
    b.disabled = true;
    send('/api/dashboard/rotate-key', post(box.getAttribute('data-apikey'))).then(function (j) {
      open(box, j.new_api_key); b.hidden = true; say(box, 'This is your new key. The old one stops working in one hour.');
      return send('/api/dashboard/auth', post('', {api_key: j.new_api_key}));
    }).catch(function (e) { b.disabled = false; say(box, e.message, true); });
  });
  on('[data-billing]', function (b) {
    var box = b.parentNode; b.disabled = true;
    send('/api/dashboard/billing-portal', post(q('[data-apikey]').getAttribute('data-apikey'))).then(function (j) { location.href = j.portal_url; }).catch(function (e) { b.disabled = false; say(box, e.message, true); });
  });
  var enter = q('#key-form');
  if (enter) enter.addEventListener('submit', function (e) {
    e.preventDefault(); var b = q('[type=submit]', enter); b.disabled = true;
    send('/api/dashboard/auth', post('', {api_key: q('#key').value.trim()})).then(function () { location.href = '/api/dashboard'; })
      .catch(function (x) { b.disabled = false; say(enter, x.message + (x.message === 'Invalid API key' ? '. Please check it and try again.' : ''), true); });
  });
  var bars = q('[data-usage]');
  if (bars) {
    var v = JSON.parse(q('#usage').textContent).map(function (x) { return x.count; }), top = Math.max.apply(null, v), sum = v.reduce(function (a, b) { return a + b; }, 0);
    bars.innerHTML = v.map(function (n) { return '<i style="height:' + (top ? Math.max(n ? 4 : 0, n / top * 100) : 0) + '%"></i>'; }).join('');
    q('[data-usage-text]').textContent = sum ? P.fmt.int(sum) + ' requests in the last 24 hours, at most ' + P.fmt.int(top) + ' in one hour. The current hour is on the right.' : 'No requests in the last 24 hours.';
  }

  /* Member page: one key for each account */
  var mine = q('[data-mykey]');
  if (mine) {
    var make = q('[data-create]', mine), off = q('[data-off]', mine), url = '/api/v2/terminal/keys', now;
    var draw = function (key) {
      now = key; q('[data-state-text]', mine).textContent = key ? 'Your key starts with ' + key.key_prefix.replace('...', '') + ' and is on.' : 'You have no key that is on.';
      make.textContent = key ? 'Replace it' : 'Create a key'; make.hidden = false; off.hidden = !key;
    };
    var read = function () { return send(url).then(function (j) { draw(j.keys.filter(function (k) { return k.active; })[0]); }).catch(function () { q('[data-state-text]', mine).textContent = 'We could not look up your key. Please load the page again.'; }); };
    make.addEventListener('click', function () {
      if (now && !make.hasAttribute('data-sure')) { make.setAttribute('data-sure', ''); make.textContent = 'Yes, replace it'; say(mine, 'The key you use now stops working at once.'); return; }
      make.disabled = true;
      send(url, post('')).then(function (j) { open(mine, j.api_key); q('[data-copy]', mine).hidden = false; say(mine, 'Copy it now. We show it only this once.'); make.removeAttribute('data-sure'); return read(); })
        .catch(function (e) { say(mine, e.message, true); }).then(function () { make.disabled = false; });
    });
    off.addEventListener('click', function () {
      off.disabled = true;
      send(url + '/' + encodeURIComponent(now.key_prefix), {method: 'DELETE'}).then(function () { q('[data-key]', mine).hidden = true; q('[data-copy]', mine).hidden = true; say(mine, 'The key is off.'); return read(); })
        .catch(function (e) { say(mine, e.message, true); }).then(function () { off.disabled = false; });
    });
    read();
  }
})();
