/* Line charts (design_f). SVG drawn from JSON in the page; colours come from the theme's variables, so a theme change needs no redraw.
   <figure class="ch" data-chart="ID"><div class="ch__plot" tabindex="0" role="img" aria-label="what the chart shows"></div></figure>
   <script type="application/json" id="ID">{"x":"date|day","y":"usd|times","log":false,"area":true,"right":0,
     "series":[{"name":"Price","hue":"mark|data","end":"","p":[[x,y],...]}],"refs":[{"y":1,"label":"..."}]}</script>
   Optional buttons for the time range: <div data-ranges="ID"><button data-days="90" aria-pressed="true">, data-log for a log scale.
   x is days since 1970 (date) or a plain count (day). A readout follows the pointer, a finger or the arrow keys; every chart
   also has a table beside it, so nothing is only in the readout. */
(function () {
  'use strict';
  var P = window.PP, NS = 'http://www.w3.org/2000/svg', H = {top: 14, bottom: 24};
  var fD = new Intl.DateTimeFormat('en-US', {timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric'});
  var fM = new Intl.DateTimeFormat('en-US', {timeZone: 'UTC', month: 'short'});
  function el(n, a, t) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; }
  function money(v) { return v < 100 ? '$' + v.toFixed(2) : P.fmt.usd(v); }
  function short(v) { return v >= 1e6 ? '$' + +(v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? '$' + +(v / 1e3).toFixed(1) + 'K' : v >= 1 ? '$' + P.fmt.int(v) : '$' + v; }
  function times(v) { return (v >= 100 ? v.toFixed(0) : v >= 10 ? v.toFixed(1) : v.toFixed(2)) + '\u00d7'; }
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
  /* month starts between two days, every `step` months; a January carries its year */
  function dateTicks(a, b, room) {
    var steps = [1, 2, 3, 6, 12, 24, 48], months = (b - a) / 30.44, i = 0, out = [], d = new Date(a * 864e5), y, m, t, step;
    while (i < steps.length - 1 && months / steps[i] > room) i++;
    step = steps[i]; y = d.getUTCFullYear(); m = Math.ceil((d.getUTCMonth() + (d.getUTCDate() > 1 ? 1 : 0)) / Math.min(step, 12)) * Math.min(step, 12);
    for (; ; m += step) { t = Date.UTC(y, m, 1) / 864e5; if (t > b) return out; var x = new Date(t * 864e5); if (step < 24 || !(x.getUTCFullYear() % (step / 12))) out.push([t, step >= 12 || !x.getUTCMonth() ? String(x.getUTCFullYear()) : fM.format(x)]); if (step >= 24 && x.getUTCFullYear() % (step / 12)) m += 12 - step; }
  }
  function setup(fig) {
    var src = document.getElementById(fig.getAttribute('data-chart')), plot = P.q('.ch__plot', fig), d; if (!src || !plot) return;
    try { d = JSON.parse(src.textContent); } catch (e) { return; }
    var yText = d.y === 'usd' ? money : times, yTick = d.y === 'usd' ? short : function (v) { return +v.toPrecision(3) + '\u00d7'; }, xText = d.x === 'date' ? function (x) { return fD.format(new Date(x * 864e5)); } : function (x) { return 'Day ' + P.fmt.int(x); };
    var view = {days: 0, log: !!d.log}, s, X, Y, at = -1, tip, live, dots, hair;
    tip = document.createElement('div'); tip.className = 'ch__tip'; tip.hidden = true; fig.appendChild(tip);
    live = document.createElement('p'); live.className = 'sr-only'; live.setAttribute('aria-live', 'polite'); fig.appendChild(live);

    function draw() {
      var w = plot.clientWidth, h = plot.clientHeight, right = (d.right || 6), svg = el('svg', {viewBox: '0 0 ' + w + ' ' + h, 'aria-hidden': 'true'}), lo = Infinity, hi = -Infinity, x0 = Infinity, x1 = -Infinity;
      if (!w || !h) return; hide();
      d.series.forEach(function (r) { x1 = Math.max(x1, r.p[r.p.length - 1][0]); });
      s = d.series.map(function (r) { return {name: r.name, hue: r.hue, end: r.end, p: view.days ? r.p.filter(function (q) { return q[0] >= x1 - view.days; }) : r.p}; });
      s.forEach(function (r) { r.p.forEach(function (q) { x0 = Math.min(x0, q[0]); lo = Math.min(lo, q[1]); hi = Math.max(hi, q[1]); }); });
      (d.refs || []).forEach(function (r) { lo = Math.min(lo, r.y); hi = Math.max(hi, r.y); });
      var pad = view.log ? Math.pow(hi / lo, .06) : (hi - lo) * .08; if (view.log) { lo /= pad; hi *= pad; } else { lo = Math.max(0, lo - pad); hi += pad; }
      var top = H.top, bot = h - H.bottom, lg = Math.log;
      X = function (x) { return (x - x0) / (x1 - x0 || 1) * (w - right); };
      Y = function (v) { return bot - (view.log ? lg(v / lo) / lg(hi / lo) : (v - lo) / (hi - lo)) * (bot - top); };
      ticks(lo, hi, view.log, 4).forEach(function (v) { var y = Y(v); if (y < top + 8 || (d.refs || []).some(function (r) { return r.y === v; })) return; svg.appendChild(el('line', {'class': 'grid', x1: 0, x2: w - right, y1: y, y2: y})); svg.appendChild(el('text', {'class': 'tick', x: 0, y: y - 5}, yTick(v))); });
      var room = Math.max(3, Math.floor((w - right) / 74)), xt;
      if (d.x === 'date') xt = dateTicks(x0, x1, room); else xt = ticks(x0, x1, false, Math.min(room, 6)).map(function (v) { return [v, v ? P.fmt.int(v) : 'Day 0']; });
      xt.forEach(function (t) { var x = X(t[0]), a = x < 16 ? 'start' : x > w - right - 16 ? 'end' : 'middle'; svg.appendChild(el('text', {'class': 'tick', x: x, y: h - 6, 'text-anchor': a}, t[1])); });
      (d.refs || []).forEach(function (r) { var y = Y(r.y); svg.appendChild(el('line', {'class': 'ref', x1: 0, x2: w - right, y1: y, y2: y})); svg.appendChild(el('text', {'class': 'tick', x: w - right, y: y + 14, 'text-anchor': 'end'}, r.label)); });
      s.forEach(function (r) {
        if (r.p.length < 2) return; var path = 'M' + r.p.map(function (q) { return X(q[0]).toFixed(1) + ' ' + Y(q[1]).toFixed(1); }).join('L'), z = r.p[r.p.length - 1];
        if (d.area) svg.appendChild(el('path', {'class': 'area', d: path + 'V' + bot + 'H' + X(r.p[0][0]).toFixed(1) + 'Z'}));
        svg.appendChild(el('path', {'class': 'l l--' + r.hue, d: path}));
        svg.appendChild(el('circle', {'class': 'dot l--' + r.hue, cx: X(z[0]), cy: Y(z[1]), r: 4}));
        if (r.end) svg.appendChild(el('text', {'class': 'endl', x: X(z[0]) + 9, y: Y(z[1]) + 4}, r.end));
      });
      hair = el('line', {'class': 'hair', y1: top, y2: bot, x1: 0, x2: 0, visibility: 'hidden'}); svg.appendChild(hair);
      dots = s.map(function (r) { var c = el('circle', {'class': 'dot l--' + r.hue, r: 4.5, visibility: 'hidden'}); svg.appendChild(c); return c; });
      plot.replaceChildren(svg);
    }
    function long() { return s.reduce(function (a, r) { return r.p.length > a.p.length ? r : a; }, s[0]).p; }
    function nearest(p, x) { var a = 0, b = p.length - 1, m; while (b - a > 1) { m = a + b >> 1; if (p[m][0] < x) a = m; else b = m; } return x - p[a][0] < p[b][0] - x ? a : b; }
    function show(i, speak) {
      var p = long(); at = Math.max(0, Math.min(p.length - 1, i)); var x = p[at][0], px = X(x), rows = [], said = [xText(x)];
      hair.setAttribute('x1', px); hair.setAttribute('x2', px); hair.setAttribute('visibility', 'visible');
      s.forEach(function (r, k) {
        var j = nearest(r.p, x), q = r.p[j], on = Math.abs(q[0] - x) <= 4; dots[k].setAttribute('visibility', on ? 'visible' : 'hidden'); if (!on) return;
        dots[k].setAttribute('cx', X(q[0])); dots[k].setAttribute('cy', Y(q[1])); rows.push([r.hue, yText(q[1]), r.name]); said.push(r.name + ' ' + yText(q[1]));
      });
      tip.textContent = ''; var t = document.createElement('div'); t.className = 'ch__tt'; t.textContent = xText(x); tip.appendChild(t);
      rows.forEach(function (r) { var l = document.createElement('div'), k = document.createElement('i'), b = document.createElement('b'), n = document.createElement('span'); k.className = 'ch__k ch__k--' + r[0]; b.textContent = r[1]; n.textContent = r[2]; l.append(k, b, n); tip.appendChild(l); });
      tip.hidden = false; var W = plot.clientWidth, tw = tip.offsetWidth; tip.style.left = Math.max(0, Math.min(W - tw, px + (px > W / 2 ? -tw - 12 : 12))) + 'px'; tip.style.top = plot.offsetTop + 8 + 'px';
      if (speak) live.textContent = said.join(', ');
    }
    function hide() { at = -1; tip.hidden = true; if (hair) { hair.setAttribute('visibility', 'hidden'); dots.forEach(function (c) { c.setAttribute('visibility', 'hidden'); }); } }
    function move(e) { var b = plot.getBoundingClientRect(), p = long(), x0 = p[0][0], w = X(p[p.length - 1][0]) || 1; show(nearest(p, x0 + (e.clientX - b.left) / w * (p[p.length - 1][0] - x0))); }
    plot.addEventListener('pointermove', move); plot.addEventListener('pointerdown', move);
    plot.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hide(); }); plot.addEventListener('blur', hide);
    plot.addEventListener('keydown', function (e) {
      var k = e.key, n = long().length; if (k === 'Escape') return hide(); if (k !== 'ArrowLeft' && k !== 'ArrowRight' && k !== 'Home' && k !== 'End') return;
      e.preventDefault(); show(k === 'Home' ? 0 : k === 'End' ? n - 1 : (at < 0 ? n - 1 : at + (k === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 10 : 1)), true);
    });
    P.qa('[data-ranges="' + fig.getAttribute('data-chart') + '"] button').forEach(function (b, i, all) {
      function set() { all.forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); }); view = {days: +b.getAttribute('data-days'), log: b.hasAttribute('data-log')}; }
      if (b.getAttribute('aria-pressed') === 'true') set(); b.addEventListener('click', function () { set(); draw(); });
    });
    draw(); if (window.ResizeObserver) { var w0 = plot.clientWidth; new ResizeObserver(function () { if (plot.clientWidth !== w0) { w0 = plot.clientWidth; draw(); } }).observe(plot); }
  }
  P.qa('[data-chart]').forEach(setup);
})();
