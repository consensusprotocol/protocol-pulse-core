/* Recovery drill: 12 practice words, a paper copy, and the words again in order. No text field, no request, no storage. */
(function () {
  'use strict';
  /* None of these is a BIP-39 word, nor starts with the same four letters as one: no wallet takes them for a seed. */
  var LIST = ('teapot lantern pebble acorn bramble cobweb ember fiddle igloo jigsaw kettle lagoon mitten nutmeg parsnip quilt ' +
    'yarn zipper goblet oatmeal rowboat tulip vinegar yogurt easel ferry haystack inkwell jasmine keyhole clover').split(' ');
  var PP = window.PP, q = PP.q, box = q('[data-drill]'), words = [], pool = [], slots = [];
  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  function item(i, html, bad) { return '<li' + (bad ? ' class="bad"' : '') + '>' + html.replace('#', '<i>' + (i + 1) + '</i>') + '</li>'; }
  function draw() {
    var full = slots.every(Boolean);
    q('[data-slots]', box).innerHTML = slots.map(function (w, i) {
      return item(i, w ? '<button type="button" data-slot="' + i + '" aria-label="Place ' + (i + 1) + ', ' + w + ': press to remove">#' + w + '</button>' : '<span>#</span>');
    }).join('');
    PP.qa('[data-word]', box).forEach(function (b) { PP.off(b, full || slots.indexOf(b.getAttribute('data-word')) >= 0); });
    q('[data-step="2"] [data-go="3"]', box).disabled = !full;
    q('[data-count]', box).textContent = slots.filter(Boolean).length + ' of 12 places filled';
  }
  function step(n) {
    if (n === 1) {
      var mix = shuffle(LIST); words = mix.slice(0, 12); pool = shuffle(mix.slice(0, 18));
      q('[data-shown]', box).innerHTML = words.map(function (w, i) { return item(i, '<span>#' + w + '</span>'); }).join('');
    }
    if (n === 2) {
      slots = words.map(function () { return ''; });
      q('[data-pool]', box).innerHTML = pool.map(function (w) { return '<button class="btn btn--ghost" type="button" data-word="' + w + '">' + w + '</button>'; }).join('');
      draw();
    }
    if (n === 3) {
      var right = slots.filter(function (w, i) { return w === words[i]; }).length;
      q('[data-verdict]', box).textContent = right === 12 ? 'All 12 words are right' : right + ' of 12 words are right';
      q('[data-why]', box).textContent = right === 12 ? 'Your paper copy is complete and in order. This was only practice: a real backup is tested when the wallet itself, restored from your words, shows your coins again.'
        : 'With one wrong word, or two in the wrong order, a real wallet would not open your coins. Compare the marked places with your paper: was a word misread, skipped or swapped?';
      q('[data-result]', box).innerHTML = words.map(function (w, i) {
        return slots[i] === w ? item(i, '<span>#' + w + '</span>') : item(i, '<span>#<b>' + slots[i] + '</b><small>should be ' + w + '</small></span>', true);
      }).join('');
      q('[data-again]', box).hidden = right === 12;
    }
    PP.qa('[data-step]', box).forEach(function (s) { s.hidden = Number(s.getAttribute('data-step')) !== n; });
    q('[data-step="' + n + '"] h2', box).focus();
  }
  box.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b || b.disabled) return;
    if (b.hasAttribute('data-go')) return step(Number(b.getAttribute('data-go')));
    if (b.hasAttribute('data-slot')) {
      var i = Number(b.getAttribute('data-slot')), w = slots[i];
      slots[i] = ''; draw(); q('[data-word="' + w + '"]', box).focus(); return;
    }
    slots[slots.indexOf('')] = b.getAttribute('data-word'); draw();
  });
})();
