/* Runs in the page (shoot.py): contrast, tap targets, overflow, headings, leftovers of the old identity. */
(opt) => {
  const vis = (e) => { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    if (e.checkVisibility && !e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false;
    for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); if (s.clip === 'rect(0px, 0px, 0px, 0px)') return false; } return true; };
  const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { cv.canvas.width = cv.canvas.height = 1; cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (f, b) => [0, 1, 2].map((i) => f[i] * f[3] + b[i] * (1 - f[3])).concat(1);
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  /* the painted background: every translucent layer up to the first opaque one; null over an image or gradient */
  const bg = (e) => { const L = []; for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); if (s.backgroundImage !== 'none' && !/^url\("data:image\/svg/.test(s.backgroundImage)) {
        const g = s.backgroundImage.match(/rgba?\([^)]+\)|#[0-9a-f]{3,8}/gi); if (!g || /url\(/.test(s.backgroundImage)) return null; L.push(...g.map(rgba).filter((c) => c[3] > .5).slice(0, 1)); if (L.length && L[L.length - 1][3] >= .99) break; }
      const c = rgba(s.backgroundColor); if (c[3] > 0) L.push(c); if (c[3] >= .99) break; }
    let base = [20, 28, 24, 1]; if (L.length && L[L.length - 1][3] >= .99) base = L.pop(); return L.reverse().reduce((b, f) => over(f, b), base); };
  const name = (e) => { const c = (typeof e.className === 'string' ? e.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 3).join('.'); return e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (c ? '.' + c : ''); };
  const out = {contrast: [], small: [], headings: [], legacy: []};
  const seen = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let checked = 0; out.tinyDisplay = []; out.monoText = [];
  while (w.nextNode() && checked < 6000) {
    const t = w.currentNode.nodeValue.trim(), e = w.currentNode.parentElement; if (!t || !e || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE)$/.test(e.tagName) || e.closest('svg,[aria-hidden="true"],.sk,.cf-turnstile,[disabled]') || !vis(e)) continue;
    checked++; const s = getComputedStyle(e), b = bg(e);
    if (/^["']?Space Grotesk/.test(s.fontFamily) && parseFloat(s.fontSize) < 17 && out.tinyDisplay.length < 10) out.tinyDisplay.push(name(e) + ' ' + s.fontSize + ' ' + t.slice(0, 30));
    if (/^["']?JetBrains/.test(s.fontFamily) && t.length > 45 && /\s/.test(t) && !e.closest('pre,code') && out.monoText.length < 10) out.monoText.push(name(e) + ' ' + t.slice(0, 40)); if (!b) continue;
    let op = 1; for (let p = e; p; p = p.parentElement) op *= +getComputedStyle(p).opacity;
    let f = rgba(s.webkitTextFillColor && s.webkitTextFillColor !== s.color ? s.webkitTextFillColor : s.color); f[3] *= op; const r = ratio(over(f, b), b), px = parseFloat(s.fontSize), big = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700);
    if (r < (big ? 3 : 4.5) - .02) { const k = name(e) + Math.round(r * 10); if (!seen.has(k)) { seen.add(k); if (out.contrast.length < 40) out.contrast.push([+r.toFixed(2), name(e), t.slice(0, 40), s.color, 'on ' + b.slice(0, 3).map(Math.round).join(',')]); } }
  }
  if (opt.mobile) document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button]').forEach((e) => {
    if (!vis(e) || e.closest('.skip,.cf-turnstile')) return; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (e.tagName === 'A' && s.display === 'inline' && e.parentElement.textContent.trim().length > e.textContent.trim().length + 8) return; /* a link inside a sentence (WCAG 2.5.8 exception) */
    if (e.matches('.ev a') && r.height >= 23.5) return; /* evidence links: 24 px minimum target with spacing */
    let h = r.height, wd = r.width; const lab = e.matches('input[type=checkbox],input[type=radio]') && e.closest('label'); if (lab) { const l = lab.getBoundingClientRect(); h = l.height; wd = l.width; }
    /* a link stretched over its card or row with ::after: the target is that card or row */
    const af = getComputedStyle(e, '::after'); if (s.position === 'static' && af.content !== 'none' && af.position === 'absolute' && ['top', 'right', 'bottom', 'left'].every((k) => af[k] === '0px')) { let p = e.parentElement; while (p && getComputedStyle(p).position === 'static') p = p.parentElement; if (p) { const l = p.getBoundingClientRect(); h = l.height; wd = l.width; } }
    /* a text link whose block is the target (cards, headlines): 24 px is enough when it has its own line */
    const headline = e.closest('h1,h2,h3,h4,p,li,td,dd') && h >= 20 && wd >= 44;
    if ((h < 43.5 || wd < 43.5) && !headline && out.small.length < 40) out.small.push([Math.round(wd), Math.round(h), name(e), (e.getAttribute('aria-label') || e.textContent || e.placeholder || '').trim().slice(0, 30)]); });
  let last = 0; document.querySelectorAll('h1,h2,h3,h4,h5,h6').forEach((h) => { if (!vis(h) && !h.closest('.sr-only')) return; const l = +(h.getAttribute('aria-level') || h.tagName[1]); if (last && l > last + 1) out.headings.push(`h${last}->h${l} ${h.textContent.trim().slice(0, 40)}`); last = l; });
  /* a tile that says LIVE or STALE while its value is empty or "n/a" */
  out.hollow = [...document.querySelectorAll('.is-live,.is-stale')].filter((e) => e.querySelector('.st-dot,[data-chip],.state')).flatMap((e) =>
    [...e.querySelectorAll('.val,.np__v,.w__v,.hd__v')].filter((v) => vis(v) && !v.querySelector('svg,img,i[style],.val') && v.tagName !== 'svg' && /^(n\/a|not available|unavailable|[\u2013\u2014-]|)$/i.test(v.textContent.trim())).map((v) => name(e) + ' ' + name(v) + ' "' + v.textContent.trim() + '"')).slice(0, 10);
  /* text printed over other text: the middle of two lines may never meet (fixed bars lie over the page on purpose) */
  const rows = [], tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); out.cut = [];
  while (tw.nextNode() && rows.length < 2500) { const n = tw.currentNode, e = n.parentElement; if (!n.nodeValue.trim() || !e || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE|OPTION)$/.test(e.tagName) || e.closest('.sr-only,.skip,.cf-turnstile,.leaflet-pane') || !vis(e)) continue;
    let clip = [-1e9, -1e9, 1e9, 1e9], free = false, shut = [-1e9, 1e9]; for (let p = e; p && p !== document.body; p = p.parentElement) { const s = getComputedStyle(p); if (/fixed|sticky/.test(s.position)) { free = true; break; }
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') { const c = p.getBoundingClientRect(); clip = [Math.max(clip[0], c.left), Math.max(clip[1], c.top), Math.min(clip[2], c.right), Math.min(clip[3], c.bottom)]; if (/hidden|clip/.test(s.overflowY)) shut = [Math.max(shut[0], c.top), Math.min(shut[1], c.bottom)]; } } if (free) continue;
    const g = document.createRange(); g.selectNodeContents(n); for (const r of g.getClientRects()) { const q = r.height / 4, part = Math.min(r.bottom, shut[1]) - Math.max(r.top, shut[0]); if (part > q / 2 && part < r.height - q && out.cut.length < 10) out.cut.push(name(e) + ' "' + n.nodeValue.trim().slice(0, 30) + '"'); const x = [Math.max(r.left, clip[0]), Math.max(r.top + q, clip[1]), Math.min(r.right, clip[2]), Math.min(r.bottom - q, clip[3])]; if (x[2] - x[0] > 2 && x[3] - x[1] > 2) rows.push([x, n, e]); } }
  rows.sort((a, b) => a[0][1] - b[0][1]); out.overlap = [];
  for (let i = 0; i < rows.length && out.overlap.length < 10; i++) for (let j = i + 1; j < rows.length && rows[j][0][1] < rows[i][0][3] - 2; j++) { const a = rows[i][0], b = rows[j][0]; if (rows[i][1] !== rows[j][1] && Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 3 && Math.min(a[3], b[3]) - b[1] > 2) { out.overlap.push(name(rows[i][2]) + ' "' + rows[i][1].nodeValue.trim().slice(0, 24) + '" over ' + name(rows[j][2]) + ' "' + rows[j][1].nodeValue.trim().slice(0, 24) + '"'); break; } }
  /* text that leaves the frame it stands in (a border on all sides or a background of its own): it lies on the frame, or the next box covers it */
  out.spill = []; const frames = new Map(), frame = (e) => { if (!frames.has(e)) { const s = getComputedStyle(e); frames.set(e, !/^inline$|contents/.test(s.display) && (['Top', 'Right', 'Bottom', 'Left'].every((k) => parseFloat(s['border' + k + 'Width']) > 0 && rgba(s['border' + k + 'Color'])[3] > .05) || rgba(s.backgroundColor)[3] > .05) ? e.getBoundingClientRect() : null); } return frames.get(e); };
  for (const [x, n, e] of rows) for (let p = e; p && p !== document.body && out.spill.length < 10; p = p.parentElement) { const r = frame(p); if (r && (x[3] > r.bottom + 1 || x[1] < r.top - 1 || x[2] > r.right + 2 || x[0] < r.left - 2)) { out.spill.push(name(p) + ' "' + n.nodeValue.trim().slice(0, 30) + '"'); break; } if (/absolute|fixed/.test(getComputedStyle(p).position)) break; }
  const h1 = document.querySelectorAll('h1:not([aria-level])').length; if (h1 !== 1) out.headings.push(`${h1} h1`);
  /* old identity: painted colours, not just source text */
  // the brand's own Signal Red on light surfaces (#C03130) is allowed; every other strong red is the old identity
  const red = (c) => c[3] > .3 && c[0] > 150 && c[1] < 62 && c[2] < 62 && !(c[0] === 192 && c[1] === 49 && c[2] === 48), cool = (c) => { const mx = Math.max(c[0], c[1], c[2]), mn = Math.min(c[0], c[1], c[2]); return c[3] > .3 && mx - mn > 60 && c[2] === mx; };
  const tally = {}; document.querySelectorAll('body *').forEach((e) => { if (!vis(e) || e.closest('.cf-turnstile')) return; const s = getComputedStyle(e);
    for (const p of ['color', 'backgroundColor', 'borderTopColor', 'fill', 'stroke']) { if (p === 'borderTopColor' && s.borderTopWidth === '0px') continue; if ((p === 'fill' || p === 'stroke') && !e.closest('svg')) continue; if (p === 'color' && ![...e.childNodes].some((n) => n.nodeType === 3 && n.nodeValue.trim())) continue;
      const v = s[p]; if (!v || v === 'none' || v.startsWith('url')) continue; const c = rgba(v), k = red(c) ? 'red' : cool(c) ? 'blue/purple' : null; if (k) { const id = `${k} ${p} ${v} ${name(e)}`; tally[id] = (tally[id] || 0) + 1; } } });
  out.legacy = Object.entries(tally).sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, n]) => `${n}x ${k}`);
  document.querySelectorAll('link[href],script[src]').forEach((e) => { const u = e.href || e.src; if (/bootstrap|font-?awesome|cdnjs|jsdelivr|unpkg|googleapis|gstatic/i.test(u)) out.legacy.push('loads ' + u.slice(0, 110)); });
  out.overflow = document.documentElement.scrollWidth > innerWidth + 1 ? document.documentElement.scrollWidth - innerWidth : 0;
  if (out.overflow) { out.wide = []; document.querySelectorAll('body *').forEach((e) => { const r = e.getBoundingClientRect(); if (r.right > innerWidth + 1 && vis(e) && out.wide.length < 8 && getComputedStyle(e).position !== 'fixed') out.wide.push(name(e) + ' ' + Math.round(r.right)); }); }
  const paint = performance.getEntriesByName('first-contentful-paint')[0]; out.fcp = paint ? Math.round(paint.startTime) : null; out.lcp = window.__v ? window.__v.lcp : null; out.cls = window.__v ? +window.__v.cls.toFixed(3) : null; out.moved = window.__v ? window.__v.moved || [] : []; /* what a page jump moved, from and to: x, y, width, height */
  /* a grid whose thin lines are its own background showing through the gaps: a last row that is not full becomes a painted block */
  out.hole = []; document.querySelectorAll('body *').forEach((e) => { const s = getComputedStyle(e); if (!/grid|flex/.test(s.display) || e.children.length < 2 || !vis(e)) return;
    const own = rgba(s.backgroundColor); if (!own || own[3] < .05 || Math.max(parseFloat(s.rowGap) || 0, parseFloat(s.columnGap) || 0) > 3) return;
    const kids = [...e.children].filter(vis), solid = (k) => { const c = rgba(getComputedStyle(k).backgroundColor); return c && c[3] > .9 && c.join() !== own.join(); }; if (kids.length < 2 || !kids.every(solid)) return;
    const box = e.getBoundingClientRect(), left = 1 - kids.reduce((a, k) => { const r = k.getBoundingClientRect(); return a + r.width * r.height; }, 0) / (box.width * box.height);
    if (left > .06) out.hole.push(`${name(e)}: ${Math.round(left * 100)}% of it is bare line colour`); });
  /* who speaks to the computer says the words they see: the spoken name must hold them */
  const words = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  out.label = [...document.querySelectorAll('a[href][aria-label],button[aria-label],summary[aria-label]')].filter((e) => vis(e)).map((e) => { let seen = ''; const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const p = w.currentNode.parentElement; if (!p.closest('.sr-only,[aria-hidden="true"],svg') && parseFloat(getComputedStyle(p).fontSize) > 1) seen += ' ' + w.currentNode.nodeValue; }
    return words(e.getAttribute('aria-label')).includes(words(seen)) ? 0 : `${name(e)}: shows "${words(seen).slice(0, 40)}", is called "${e.getAttribute('aria-label').slice(0, 60)}"`; }).filter(Boolean).slice(0, 10);
  out.textChecked = checked; out.noAlt = [...document.images].filter((i) => !i.hasAttribute('alt')).length; out.noName = [...document.querySelectorAll('button,a[href],input:not([type=hidden])')].filter((e) => vis(e) && !e.closest('[aria-hidden="true"]') && !(e.getAttribute('aria-label') || e.textContent.trim() || e.title || e.labels?.length || e.getAttribute('aria-labelledby') || e.placeholder || e.querySelector('img[alt]:not([alt=""])'))).map(name).slice(0, 10);
  return out;
}
