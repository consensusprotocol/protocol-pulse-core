/* Line charts (design_f). SVG drawn from JSON in the page; colours come from the theme's variables, so a theme change needs no redraw.
   <figure class="ch" data-chart="ID"><div class="ch__plot" tabindex="0" role="img" aria-label="what the chart shows"></div></figure>
   <script type="application/json" id="ID">{"x":"date|day","y":"usd|times|num","unit":"","dec":0,"log":false,"area":true,"right":0,
     "series":[{"name":"Price","hue":"mark|data","end":"","p":[[x,y],...]}],"refs":[{"y":1,"label":"..."}]}</script>
   x is days since 1970 (date; a whole number is a day, a fraction a moment, shown in ET) or a plain count (day). Also: "lo" and "hi" fix the scale; "gap" is the number of
   days without a value after which the line breaks; "live":"price" adds a last point that follows the live price.
   Optional: <div data-ranges="ID"><button data-days="90" aria-pressed="true">, data-log for a log scale, and [data-stats="ID"] with
   [data-s="chg|high|low|since|until|highat|lowat"], the figures of the chosen range. A readout follows the pointer, a finger or the arrow
   keys; every chart also has a table beside it, so nothing is only in the readout. PP.charts() draws charts added later. */
(function () {
  'use strict';
  var P = window.PP, q = P.q, qa = P.qa, NS = 'http://www.w3.org/2000/svg', TOP = 14, BOTTOM = 24, DAY = 864e5;
  function dtf(zone, o) { o.timeZone = zone; return new Intl.DateTimeFormat('en-US', o); }
  var DATE = {month: 'short', day: 'numeric', year: 'numeric'}, fDay = dtf('UTC', DATE), fMoment = dtf('America/New_York', DATE), fMonth = dtf('UTC', {month: 'short'});
  function el(n, a, t) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; }
  function num(v, dec) { return v.toLocaleString('en-US', {minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0}); }
  function money(v) { return v < 100 ? '$' + v.toFixed(2) : P.fmt.usd(v); }
  function brief(v) { return v >= 1e6 ? +(v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? +(v / 1e3).toFixed(1) + 'K' : v >= 1e3 ? num(v) : String(+v.toPrecision(3)); }
  function units(d) {
    var u = d.unit ? ' ' + d.unit : '';
    if (d.y === 'usd') return [money, function (v) { return '$' + brief(v); }];
    if (d.y === 'num') return [function (v) { return num(v, d.dec) + u; }, function (v) { return (v < 1e5 ? num(v, v % 1 ? 1 : 0) : brief(v)) + u; }];
    return [function (v) { return (v >= 100 ? v.toFixed(0) : v >= 10 ? v.toFixed(1) : v.toFixed(2)) + '\u00d7'; }, function (v) { return +v.toPrecision(3) + '\u00d7'; }];
  }
  function ticks(lo, hi, log, n) {
    var out = [], s, v, m, k;
    if (log) {
      var dec = Math.log(hi / lo) / Math.LN10; m = dec > 3 ? [1] : dec > 1.6 ? [1, 3] : [1, 2, 5];
      for (k = Math.floor(Math.log(lo) / Math.LN10); k <= Math.ceil(Math.log(hi) / Math.LN10); k++) m.forEach(function (x) { v = x * Math.pow(10, k); if (v >= lo * .999 && v <= hi * 1.001) out.push(+v.toPrecision(3)); });
      return out;
    }
    s = (hi - lo) / n; k = Math.pow(10, Math.floor(Math.log(s) / Math.LN10)); m = s / k; s = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * k;
    for (v = Math.ceil(lo / s) * s; v <= hi + s * 1e-6; v += s) out.push(+v.toPrecision(6));
    return out;
  }
  function step(list, span, room) { return list.filter(function (s) { return span / s <= room; })[0] || list[list.length - 1]; }
  function night(day) { var t = day * DAY + 5 * 36e5; return t - parseInt(P.etTime(t), 10) * 36e5; } /* midnight in New York: 05:00 UTC, in summer 04:00 */
  function dateTicks(a, b, room) {
    var out = [], span = b - a, s, t, y, m, last;
    if (span <= 3) { /* hours, on the ET clock; midnight carries the date */
      s = step([1, 3, 6, 12], span * 24, room);
      for (t = Math.ceil(a * 24); t <= b * 24; t++) { var ms = t * 36e5, h = parseInt(P.etTime(ms), 10); if (h % s === 0) out.push([t / 24, h ? P.etTime(ms).slice(0, 5) : P.etDate(ms)]); }
      return out;
    }
    if (span <= 100) {
      s = step([1, 2, 3, 5, 7, 14, 21], span, room); y = Math.floor(b); if (night(y) > b * DAY) y--;
      for (; (t = night(y)) >= a * DAY; y -= s) out.push([t / DAY, P.etDate(t)]);
      return out;
    }
    s = step([1, 2, 3, 6, 12, 24, 48, 120, 240], span / 30.44, room); last = new Date(b * DAY); y = last.getUTCFullYear(); m = last.getUTCMonth();
    m = (y * 12 + m) - (y * 12 + m) % s;
    for (t = Date.UTC(0, m, 1) / DAY; ; m -= s) { var d = new Date(Date.UTC(2000, 0, 1)); d.setUTCFullYear(Math.floor(m / 12), m % 12, 1); t = d / DAY; if (t < a) return out; out.push([t, s >= 12 || m % 12 === 0 ? String(Math.floor(m / 12)) : fMonth.format(d)]); }
  }

  function chart(fig) {
    var id = fig.getAttribute('data-chart'), src = document.getElementById(id), plot = q('.ch__plot', fig), d; if (!src || !plot || plot.firstChild) return;
    try { d = JSON.parse(src.textContent); } catch (e) { return; }
    var fmt = units(d), view = {days: d.days || 0, log: !!d.log}, box = q('[data-stats="' + id + '"]'), s, X, Y, at = -1, tip, said, dots, hair;
    tip = document.createElement('div'); tip.className = 'ch__tip'; tip.hidden = true; fig.appendChild(tip);
    said = document.createElement('p'); said.className = 'sr-only'; said.setAttribute('aria-live', 'polite'); fig.appendChild(said);
    function when(x, close) { return d.x !== 'date' ? 'Day ' + num(x) : close ? P.etDate(x * DAY) + ', ' + P.etTime(x * DAY) : (x % 1 ? fMoment : fDay).format(new Date(x * DAY)); }
    function end() { return Math.max.apply(null, d.series.map(function (r) { return r.p[r.p.length - 1][0]; })); }
    function cut(p) { var from = view.days ? end() - view.days : -Infinity; return p.filter(function (v) { return v[0] >= from; }); }
    function thin(p, w) { /* at most one point for each pixel and a half; the live price, over more than a month, one a day */
      var a = p[0][0], day = d.live && !(view.days && view.days <= 31), out = [], b = -1, wide = Math.max(p.length < w / 1.5 ? 0 : (p[p.length - 1][0] - a) / (w / 1.5), day ? 1 : 0);
      if (!wide) return p;
      p.forEach(function (v) { var c = Math.floor((v[0] - a) / wide); if (c === b) out[out.length - 1] = v; else out.push(v); b = c; }); return out;
    }
    function stats() {
      if (!box) return; var p = cut(d.series[0].p), a = p[0], z = p[p.length - 1], hi = a, lo = a, out;
      p.forEach(function (v) { if (v[1] > hi[1]) hi = v; if (v[1] < lo[1]) lo = v; }); var times = z[1] / a[1], close = view.days && view.days <= 31;
      out = {chg: times > 20 ? num(times) + '\u00d7' : P.fmt.arrow((times - 1) * 100), high: fmt[0](hi[1]), low: fmt[0](lo[1]), since: when(a[0], close), until: when(z[0], close), highat: when(hi[0], close), lowat: when(lo[0], close)};
      Object.keys(out).forEach(function (k) { qa('[data-s="' + k + '"]', box).forEach(function (e) { e.textContent = out[k]; }); });
    }
    function draw() {
      var w = plot.clientWidth, h = plot.clientHeight, right = d.right || 6, svg = el('svg', {viewBox: '0 0 ' + w + ' ' + h, 'aria-hidden': 'true'}), lo = Infinity, hi = -Infinity, x0 = Infinity, x1 = end(), lg = Math.log;
      if (!w || !h) return; hide(); stats();
      s = d.series.map(function (r) { return {name: r.name, hue: r.hue, end: r.end, p: thin(cut(r.p), w)}; });
      s.forEach(function (r) { r.p.forEach(function (v) { x0 = Math.min(x0, v[0]); lo = Math.min(lo, v[1]); hi = Math.max(hi, v[1]); }); });
      if (d.hi != null) { lo = d.lo; hi = d.hi; } else {
        (d.refs || []).forEach(function (r) { lo = Math.min(lo, r.y); hi = Math.max(hi, r.y); });
        var pad = view.log ? Math.pow(hi / lo, .06) : (hi - lo) * .08 || 1; if (view.log) { lo /= pad; hi *= pad; } else { lo = Math.max(0, lo - pad); hi += pad; }
      }
      var bot = h - BOTTOM, wide = w - right, room = Math.max(3, Math.floor(wide / 74)), xt;
      X = function (x) { return (x - x0) / (x1 - x0 || 1) * wide; };
      Y = function (v) { return bot - (view.log ? lg(v / lo) / lg(hi / lo) : (v - lo) / (hi - lo)) * (bot - TOP); };
      var names = []; /* drawn after the lines, so that a line never crosses a figure */
      ticks(lo, hi, view.log, 4).forEach(function (v) { var y = Y(v); if (y < TOP + 8 && d.hi == null || (d.refs || []).some(function (r) { return r.y === v; })) return; svg.appendChild(el('line', {'class': 'grid', x1: 0, x2: wide, y1: y, y2: y})); if (v || d.y !== 'num') names.push(el('text', {'class': 'tick', x: 0, y: y - 5}, fmt[1](v))); });
      xt = d.x === 'date' ? dateTicks(x0, x1, room) : ticks(x0, x1, false, Math.min(room, 6)).map(function (v) { return [v, v ? num(v) : 'Day 0']; });
      var set = []; /* inside the plot, and never so close that two labels touch */
      xt.forEach(function (t) { var half = t[1].length * 3.7, x = Math.max(half, Math.min(wide - half, X(t[0])));
        if (set.some(function (o) { return Math.abs(o[0] - x) < o[1] + half + 6; })) return; set.push([x, half]);
        svg.appendChild(el('text', {'class': 'tick', x: x, y: h - 6, 'text-anchor': 'middle'}, t[1])); });
      (d.refs || []).forEach(function (r) { var y = Y(r.y); svg.appendChild(el('line', {'class': 'ref', x1: 0, x2: wide, y1: y, y2: y})); names.push(el('text', {'class': 'tick', x: wide, y: y - 6, 'text-anchor': 'end'}, r.label)); });
      s.forEach(function (r) {
        if (r.p.length < 2) return; var path = r.p.map(function (v, i) { return (i && !(d.gap && v[0] - r.p[i - 1][0] > d.gap) ? 'L' : 'M') + X(v[0]).toFixed(1) + ' ' + Y(v[1]).toFixed(1); }).join(''), z = r.p[r.p.length - 1];
        if (d.area) svg.appendChild(el('path', {'class': 'area', d: path + 'V' + bot + 'H' + X(r.p[0][0]).toFixed(1) + 'Z'}));
        svg.appendChild(el('path', {'class': 'l l--' + r.hue, d: path})); svg.appendChild(el('circle', {'class': 'dot l--' + r.hue, cx: X(z[0]), cy: Y(z[1]), r: 4}));
        if (r.end) svg.appendChild(el('text', {'class': 'endl', x: X(z[0]) + 9, y: Y(z[1]) + 4}, r.end));
      });
      names.forEach(function (t) { svg.appendChild(t); });
      hair = el('line', {'class': 'hair', y1: TOP, y2: bot, x1: 0, x2: 0, visibility: 'hidden'}); svg.appendChild(hair);
      dots = s.map(function (r) { var c = el('circle', {'class': 'dot l--' + r.hue, r: 4.5, visibility: 'hidden'}); svg.appendChild(c); return c; });
      plot.replaceChildren(svg);
    }
    function long() { return s.reduce(function (a, r) { return r.p.length > a.p.length ? r : a; }, s[0]).p; }
    function nearest(p, x) { var a = 0, b = p.length - 1, m; while (b - a > 1) { m = a + b >> 1; if (p[m][0] < x) a = m; else b = m; } return x - p[a][0] < p[b][0] - x ? a : b; }
    function show(i, speak) {
      var p = long(); at = Math.max(0, Math.min(p.length - 1, i)); var x = p[at][0], near = p[at ? at - 1 : 1], close = d.x === 'date' && near && Math.abs(near[0] - x) < .9 && view.days && view.days <= 31, px = X(x), words = [when(x, close)], W = plot.clientWidth;
      hair.setAttribute('x1', px); hair.setAttribute('x2', px); hair.setAttribute('visibility', 'visible');
      tip.textContent = ''; var t = document.createElement('div'); t.className = 'ch__tt'; t.textContent = words[0]; tip.appendChild(t);
      s.forEach(function (r, k) {
        var v = r.p === p ? p[at] : r.p[nearest(r.p, x)], on = Math.abs(v[0] - x) <= 8; dots[k].setAttribute('visibility', on ? 'visible' : 'hidden'); if (!on) return;
        dots[k].setAttribute('cx', X(v[0])); dots[k].setAttribute('cy', Y(v[1])); words.push(r.name + ' ' + fmt[0](v[1]));
        var l = document.createElement('div'), key = document.createElement('i'), b = document.createElement('b'), n = document.createElement('span'); key.className = 'ch__k ch__k--' + r.hue; b.textContent = fmt[0](v[1]); n.textContent = r.name; l.append(key, b, n); tip.appendChild(l);
      });
      tip.hidden = false; var tw = tip.offsetWidth; tip.style.left = Math.max(0, Math.min(W - tw, px + (px > W / 2 ? -tw - 12 : 12))) + 'px'; tip.style.top = plot.offsetTop + 8 + 'px';
      if (speak) said.textContent = words.join(', ');
    }
    function hide() { at = -1; tip.hidden = true; if (hair) { hair.setAttribute('visibility', 'hidden'); dots.forEach(function (c) { c.setAttribute('visibility', 'hidden'); }); } }
    function move(e) { var p = long(), b = plot.getBoundingClientRect(), a = p[0][0], z = p[p.length - 1][0]; show(nearest(p, a + (e.clientX - b.left - X(a)) / (X(z) - X(a) || 1) * (z - a))); }
    plot.addEventListener('pointermove', move); plot.addEventListener('pointerdown', move); plot.addEventListener('blur', hide);
    plot.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hide(); });
    plot.addEventListener('keydown', function (e) {
      var k = e.key, n = long().length; if (k === 'Escape') return hide(); if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].indexOf(k) < 0) return;
      e.preventDefault(); show(k === 'Home' ? 0 : k === 'End' ? n - 1 : at < 0 ? n - 1 : at + (k === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 10 : 1), true);
    });
    qa('[data-ranges="' + id + '"] button').forEach(function (b, i, all) {
      function set() { all.forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); }); view = {days: +b.getAttribute('data-days'), log: b.hasAttribute('data-log')}; }
      if (b.getAttribute('aria-pressed') === 'true') set(); b.addEventListener('click', function () { set(); draw(); });
    });
    function follow(st, r) { if (!plot.isConnected) return P.GONE; if (!r) return; var p = d.series[0].p, x = r.time / 86400; if (d.tail) p.pop(); d.tail = x > p[p.length - 1][0]; if (d.tail) p.push([x, r.USD]); if (at < 0) draw(); }
    if (d.live === 'price') { P.on('price', follow); if (P.rec('price')) follow('', P.rec('price').data); }
    draw(); if (window.ResizeObserver) { var was = ''; new ResizeObserver(function () { var is = plot.clientWidth + 'x' + plot.clientHeight; if (is !== was) { was = is; draw(); } }).observe(plot); }
  }

  P.charts = function () { qa('[data-chart]').forEach(chart); };
  P.charts();
})();
