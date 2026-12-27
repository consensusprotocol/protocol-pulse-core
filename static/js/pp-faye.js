/* Faye: a photo, a voice or typed words go to POST /api/faye/analyze, and the answer comes back in plain words.
   The endpoint and its fields (kind = image | audio | text) are the old page's. */
(function () {
  'use strict';
  var q = window.PP.q, qa = window.PP.qa, box = q('[data-faye]'), ways = box && q('[data-ways]', box);
  if (!ways) return;  // the check is switched off

  var form = q('[data-form]', box), file = q('[data-file]', box), again = q('[data-again]', box), voice = q('[data-way=voice]', box), typed = q('[data-way=type]', box), why = q('[data-why]', box);
  var stop = null;  // set while listening
  var SAY = {
    idle: ['Not sure? Let me check it.', 'Show me a photo or a screenshot, read it to me, or type it in.'],
    listening: ['I am listening.', 'Read the message aloud, or play the call. Press the button again when you are done.'],
    looking: ['Let me look at it.', 'This can take up to a minute.'],
    error: ['I cannot check it right now.', 'Please try again in a few minutes. Until then, use the three rules.']
  };
  var CARE = {scam: 'Do not click, sign or send anything.', ok: 'I can be wrong. Check the sender yourself before you act.', warn: 'Do nothing until you have checked it yourself.'};

  function set(state, title, text, notes) {
    var done = /^(scam|ok|warn|error)$/.test(state);
    box.setAttribute('data-mood', state); q('[data-title]', box).textContent = title || (SAY[state] || SAY.error)[0]; q('[data-text]', box).textContent = text || (SAY[state] || SAY.error)[1];
    why.textContent = ''; (notes || []).forEach(function (n) { var li = document.createElement('li'); li.textContent = n; why.appendChild(li); }); why.hidden = !why.children.length;
    ways.hidden = done || state === 'looking'; again.hidden = !done;
    if (state !== 'idle') { form.hidden = true; typed.setAttribute('aria-expanded', 'false'); }
    qa('button', ways).forEach(function (b) { window.PP.off(b, state === 'listening' && b !== voice); });
    q('[data-voice]', voice).textContent = state === 'listening' ? 'Stop listening' : 'Read it aloud';
    if (done && document.activeElement === document.body) again.focus({preventScroll: true});
    if (state !== 'idle') box.scrollIntoView({block: 'nearest', behavior: 'smooth'});
  }

  function answer(a) {  // first what to do, then what was noticed
    var v = /^(scam|ok|warn)$/.test(a.verdict) ? a.verdict : 'warn';
    var seen = [a.reason].concat((a.signals || []).map(function (s) { return s.label; })).filter(function (l, i, all) { return l && all.indexOf(l) === i; });
    set(v, a.title, CARE[v], seen.slice(0, 4));
    if (v === 'scam' && navigator.vibrate) navigator.vibrate([40, 60, 200]);
  }

  function send(kind, field, value, name) {
    var body = new FormData(), stopper = new AbortController(), timer = setTimeout(function () { stopper.abort(); }, 60000);
    body.append('kind', kind); if (name) body.append(field, value, name); else body.append(field, value);
    set('looking');
    fetch('/api/faye/analyze', {method: 'POST', body: body, signal: stopper.signal, headers: {Accept: 'application/json'}}).then(function (r) {
      if (r.status === 429) return set('error', 'I have checked all I can for today.', 'Please come back tomorrow. Until then, use the three rules.');
      if (r.status === 413) return set('error', 'That picture is too large for me.', 'Please try a smaller one, or type in what it says.');
      if (!r.ok && r.status !== 400) return set('error');
      return r.json().then(answer);
    }).catch(function (e) { if (e.name === 'AbortError') set('warn', 'That took too long.', 'I could not finish. When in doubt, walk away.'); else set('error'); })
      .then(function () { clearTimeout(timer); });
  }

  function listen() {
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition, heard = '';
    function none(text) { set('idle', 'I did not hear anything.', text || 'Please try again, or type it in.'); }
    if (SR) {
      var r = new SR(); r.lang = 'en-US'; r.interimResults = true; r.continuous = true;
      r.onresult = function (e) { heard = Array.prototype.map.call(e.results, function (x) { return x[0].transcript; }).join(' ').replace(/\s+/g, ' ').trim(); q('[data-text]', box).textContent = '“' + heard.slice(-160) + '”'; };
      r.onerror = function (e) { if (/not-allowed/.test(e.error)) heard = ''; stop = null; if (!heard) none(/not-allowed/.test(e.error) ? 'Your browser did not let me use the microphone. You can type it in instead.' : ''); };
      r.onend = function () { var was = stop; stop = null; if (heard) send('text', 'transcript', heard.slice(0, 4000)); else if (was) none(); };
      stop = function () { r.stop(); }; set('listening');
      try { r.start(); } catch (e) { stop = null; none('Your browser did not let me listen. You can type it in instead.'); }
      return;
    }
    if (!navigator.mediaDevices || !window.MediaRecorder) return none('This browser cannot listen. Please type it in.');
    navigator.mediaDevices.getUserMedia({audio: true}).then(function (stream) {
      var rec = new MediaRecorder(stream), parts = [];
      rec.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
      rec.onstop = function () { stop = null; stream.getTracks().forEach(function (t) { t.stop(); }); if (parts.length) send('audio', 'file', new Blob(parts, {type: rec.mimeType}), 'capture.webm'); else none(); };
      stop = function () { if (rec.state !== 'inactive') rec.stop(); }; setTimeout(function () { if (stop) stop(); }, 30000);
      rec.start(); set('listening');
    }, function () { none('Your browser did not let me use the microphone. You can type it in instead.'); });
  }

  ways.addEventListener('click', function (e) {
    var b = e.target.closest('[data-way]'), way = b && b.getAttribute('data-way');
    if (way === 'photo') file.click();
    if (way === 'voice') { if (stop) stop(); else listen(); }
    if (way === 'type') { form.hidden = !form.hidden; b.setAttribute('aria-expanded', String(!form.hidden)); if (!form.hidden) q('textarea', form).focus(); }
  });
  file.addEventListener('change', function () { var f = file.files[0]; if (f) send('image', 'file', f, f.name || 'capture.jpg'); file.value = ''; });
  form.addEventListener('submit', function (e) { e.preventDefault(); var t = q('textarea', form).value.trim(); if (t) send('text', 'transcript', t); });
  again.addEventListener('click', function () { if (box.getAttribute('data-mood') !== 'error') form.reset(); set('idle'); q('[data-way=photo]', box).focus({preventScroll: true}); });
})();
