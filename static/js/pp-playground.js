/* API playground: sends one request with the demo key and shows the answer and example code for it. */
(function () {
  'use strict';
  var q = window.PP.q, qa = window.PP.qa, box = q('.pg'), ep = q('#ep'); if (!box) return;
  var key = box.getAttribute('data-key'), lang = 'curl', out = q('[data-out]'), st = q('[data-status]');
  function path() { return '/api/v2/terminal/' + ep.value; }
  function code() {
    var u = location.origin + path();
    return {curl: 'curl ' + u + ' \\\n  -H "X-API-Key: ' + key + '"',
      python: 'import requests\n\nr = requests.get(\n    "' + u + '",\n    headers={"X-API-Key": "' + key + '"},\n)\nprint(r.json())',
      node: 'const r = await fetch("' + u + '", {\n  headers: { "X-API-Key": "' + key + '" }\n});\nconsole.log(await r.json());'}[lang];
  }
  function draw() { q('[data-path]').textContent = path(); q('[data-code]').textContent = code(); }
  ep.addEventListener('change', draw);
  qa('[data-lang]').forEach(function (b) { b.addEventListener('click', function () {
    lang = b.getAttribute('data-lang'); qa('[data-lang]').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); draw();
  }); });
  q('#pg-form').addEventListener('submit', function (e) {
    e.preventDefault(); var b = q('[type=submit]', this), t = performance.now(); b.disabled = true; st.textContent = 'Sending\u2026';
    fetch(path(), {headers: {'X-API-Key': key}}).then(function (r) {
      var ms = Math.round(performance.now() - t);
      return r.json().then(function (j) {
        out.textContent = JSON.stringify(j, null, 2);
        st.textContent = (r.status === 429 ? 'The demo key has reached its limit. Try again later. ' : '') + 'Code ' + r.status + ', ' + ms + ' ms';
      });
    }).catch(function () { out.textContent = 'No answer.'; st.textContent = 'The request failed. Please try again.'; }).then(function () { b.disabled = false; });
  });
  draw();
})();
