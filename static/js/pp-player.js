/* Listening and watching on the page. Nothing is requested from a podcast host or YouTube until the reader presses play.
   [data-listen="mp3"] plays in a bar that stays while the list is filtered; [data-watch="ID"] opens a video above the page. */
(function () {
  'use strict';
  var P = window.PP, q = P.q, qa = P.qa, audio = null, bar = null, cur = null, KEY = 'pp-listen', RATES = [1, 1.25, 1.5, 2], dragging = false;
  function icon(n) { return '<svg class="svg-i svg-i--f" aria-hidden="true" focusable="false"><use href="#i-' + n + '"/></svg>'; }
  function clock(s) { if (!isFinite(s)) return '--:--'; s = Math.max(0, Math.floor(s)); var h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s % 60; return (h ? h + ':' + (m < 10 ? '0' : '') : '') + m + ':' + (x < 10 ? '0' : '') + x; }
  function store() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function keep() {  /* where the reader stopped, in this browser only, for the last 50 episodes */
    if (!cur || !isFinite(audio.duration)) return; var s = store(), k;
    if (audio.currentTime > 30 && audio.duration - audio.currentTime > 60) s[cur.key] = Math.floor(audio.currentTime); else delete s[cur.key];
    k = Object.keys(s); while (k.length > 50) delete s[k.shift()];
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* private window: not kept */ }
  }
  function paint() {
    var on = !!cur && !audio.paused;
    qa('[data-listen]').forEach(function (b) { var me = !!cur && b.getAttribute('data-key') === cur.key; b.classList.toggle('is-on', me && on); b.setAttribute('aria-label', (me && on ? 'Pause: ' : 'Play audio: ') + b.getAttribute('data-title')); });
    if (!bar) return; var t = q('[data-p=toggle]', bar); t.innerHTML = icon(on ? 'pause' : 'play'); t.setAttribute('aria-label', on ? 'Pause' : 'Play');
  }
  function time() {
    if (dragging || !bar) return; var r = q('input', bar), d = audio.duration;
    r.max = isFinite(d) ? Math.floor(d) : 0; r.value = Math.floor(audio.currentTime); r.style.setProperty('--at', isFinite(d) && d ? audio.currentTime / d * 100 + '%' : '0%');
    r.setAttribute('aria-valuetext', clock(audio.currentTime) + ' of ' + clock(d)); q('[data-p=now]', bar).textContent = clock(audio.currentTime); q('[data-p=end]', bar).textContent = clock(d);
  }
  function say(text) { if (bar) q('[data-p=say]', bar).textContent = text; }
  function sound() {
    audio = new Audio(); audio.preload = 'none';
    ['play', 'pause', 'ended'].forEach(function (n) { audio.addEventListener(n, paint); });
    ['timeupdate', 'durationchange'].forEach(function (n) { audio.addEventListener(n, time); });
    audio.addEventListener('waiting', function () { say('Loading\u2026'); }); audio.addEventListener('playing', function () { say(''); }); audio.addEventListener('pause', keep); audio.addEventListener('ended', keep);
    audio.addEventListener('error', function () { if (!cur || !bar) return; paint(); say('This episode did not load.' + (cur.page ? '' : ' Please try again later.')); if (cur.page) { var a = document.createElement('a'); a.href = cur.page; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Open it at the publisher'; q('[data-p=say]', bar).append(' ', a); } });
    setInterval(function () { if (!audio.paused) keep(); }, 15000); addEventListener('pagehide', keep);
  }
  function build() {
    if (!audio) sound();
    bar = document.createElement('div'); bar.className = 'pbar'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', 'Audio player');
    bar.innerHTML = '<button class="pb" type="button" data-p="toggle" aria-label="Pause">' + icon('pause') + '</button><div class="pbar__t"><b data-p="title"></b><span data-p="show"></span> <span data-p="say" role="status"></span></div>' +
      '<div class="pbar__c"><button type="button" data-p="back" aria-label="Back 15 seconds">\u221215 s</button><span data-p="now">0:00</span><input type="range" min="0" max="0" value="0" step="1" aria-label="Position"><span data-p="end">--:--</span><button type="button" data-p="on" aria-label="Forward 30 seconds">+30 s</button><button type="button" data-p="rate" aria-label="Speed: 1 times">1\u00d7</button></div>' +
      '<button class="pbar__x" type="button" data-p="close" aria-label="Close the player"><svg class="svg-i" aria-hidden="true" focusable="false"><use href="#i-x"/></svg></button>';
    document.body.appendChild(bar); document.body.classList.add('has-pbar');
    var r = q('input', bar); r.addEventListener('input', function () { dragging = true; q('[data-p=now]', bar).textContent = clock(+r.value); }); r.addEventListener('change', function () { dragging = false; audio.currentTime = +r.value; });
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('button'), a = b && b.getAttribute('data-p'), i;
      if (a === 'toggle') { if (audio.paused) go(); else audio.pause(); }
      if (a === 'back') audio.currentTime = Math.max(0, audio.currentTime - 15);
      if (a === 'on') audio.currentTime = Math.min(audio.duration || 0, audio.currentTime + 30);
      if (a === 'rate') { i = (RATES.indexOf(audio.playbackRate) + 1) % RATES.length; audio.playbackRate = audio.defaultPlaybackRate = RATES[i]; b.textContent = RATES[i] + '\u00d7'; b.setAttribute('aria-label', 'Speed: ' + RATES[i] + ' times'); }
      if (a === 'close') { keep(); var from = cur && q('[data-listen][data-key="' + cur.key + '"]'); cur = null; audio.pause(); audio.removeAttribute('src'); audio.load(); bar.remove(); bar = null; document.body.classList.remove('has-pbar'); paint(); if (from) from.focus(); }
    });
  }
  function go() { var p = audio.play(); if (p) p.catch(function (e) { if (e.name === 'NotAllowedError') say('Press play to start.'); }); }
  function listen(b) {
    var key = b.getAttribute('data-key');
    if (cur && cur.key === key && bar) { if (audio.paused) go(); else audio.pause(); return; }
    if (!bar) build(); else keep();
    cur = {key: key, title: b.getAttribute('data-title'), show: b.getAttribute('data-show'), page: b.getAttribute('data-page')};
    audio.src = b.getAttribute('data-listen'); q('[data-p=title]', bar).textContent = cur.title; q('[data-p=show]', bar).textContent = cur.show; say('Loading\u2026');
    var at = store()[key]; if (at) audio.addEventListener('loadedmetadata', function () { audio.currentTime = at; }, {once: true});
    if ('mediaSession' in navigator && window.MediaMetadata) { navigator.mediaSession.metadata = new MediaMetadata({title: cur.title, artist: cur.show}); [['seekbackward', -15], ['seekforward', 30]].forEach(function (x) { try { navigator.mediaSession.setActionHandler(x[0], function () { audio.currentTime += x[1]; }); } catch (e) { /* not offered here */ } }); }
    go();
  }
  function watch(b) {
    var id = b.getAttribute('data-watch'), title = b.getAttribute('data-title') || 'Video'; if (!/^[\w-]{11}$/.test(id)) return;
    if (audio && !audio.paused) audio.pause();
    var d = document.createElement('dialog'); d.className = 'theatre'; d.setAttribute('aria-label', title);
    d.innerHTML = '<div class="theatre__h"><p></p><button type="button" aria-label="Close the video"><svg class="svg-i" aria-hidden="true" focusable="false"><use href="#i-x"/></svg></button></div><div class="theatre__v"></div><p class="theatre__f"><a target="_blank" rel="noopener">Open on YouTube</a></p>';
    q('.theatre__h p', d).textContent = title; q('.theatre__f a', d).href = 'https://www.youtube.com/watch?v=' + id;
    var f = document.createElement('iframe'); f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0'; f.title = title; f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true; f.referrerPolicy = 'strict-origin-when-cross-origin';
    q('.theatre__v', d).appendChild(f); document.body.appendChild(d);
    d.addEventListener('close', function () { d.remove(); b.focus(); }); d.addEventListener('click', function (e) { if (e.target === d || e.target.closest('.theatre__h button')) d.close(); });
    d.showModal(); q('.theatre__h button', d).focus();
  }
  /* While something plays, a filter or page link swaps the list instead of leaving the page, so the audio goes on. */
  function swap(url, push) {
    return fetch(url).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (html) {
      var doc = new DOMParser().parseFromString(html, 'text/html'), next = q('[data-hub]', doc), old = q('[data-hub]'); if (!next || !old) throw 0;
      old.replaceWith(document.adoptNode(next)); document.title = doc.title; if (push) history.pushState({hub: 1}, '', url); scrollTo(0, 0); paint(); var h = q('[data-hub] h1'); h.tabIndex = -1; h.focus({preventScroll: true});
    }).catch(function () { location.href = url; });
  }
  addEventListener('popstate', function () { if (cur && q('[data-hub]')) swap(location.href, false); else location.reload(); });
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-listen],[data-watch],[data-hub] a[href^="/media"]'); if (!t) return;
    if (t.hasAttribute('data-listen')) return listen(t); if (t.hasAttribute('data-watch')) return watch(t);
    if (cur && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); swap(t.href, true); }
  });
})();
