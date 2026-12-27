/* Forms (design_f): show or hide a password, and the account form (existing endpoint /api/auth/register). */
(function () {
  'use strict';
  document.querySelectorAll('[data-pwd]').forEach(function (b) {
    b.addEventListener('click', function () {
      var i = document.getElementById(b.getAttribute('data-pwd')), show = i.type === 'password';
      i.type = show ? 'text' : 'password'; b.textContent = show ? 'Hide' : 'Show'; b.setAttribute('aria-pressed', String(show)); i.focus();
    });
  });
  var f = document.querySelector('form[data-register]'); if (!f) return;
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var err = f.querySelector('[data-err]'), b = f.querySelector('button[type=submit]'), mail = f.elements.email, pw = f.elements.password;
    function fail(t, field) { err.textContent = t; err.hidden = false; b.disabled = false; if (field) { field.setAttribute('aria-invalid', 'true'); field.focus(); } }
    err.hidden = true; mail.removeAttribute('aria-invalid'); pw.removeAttribute('aria-invalid');
    if (!mail.checkValidity()) return fail('Please enter a valid email address.', mail);
    if (pw.value.length < 8) return fail('Please use at least 8 characters.', pw);
    b.disabled = true;
    fetch('/api/auth/register', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({email: mail.value, password: pw.value})})
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (r.ok && d.success) location.href = d.redirect || '/login'; else fail(d.error || 'That did not work. Please try again.', r.status === 409 ? mail : null); }); })
      .catch(function () { fail('We could not reach the server. Please try again.'); });
  });
})();
