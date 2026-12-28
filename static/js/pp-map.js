/* The maps at /map and /meetup-map: OpenStreetMap tiles, and places or communities from our own copy of BTC Map's lists.
   The server groups what lies close together; a small number comes one by one, with a list beside the map. A visitor's
   position stays in the browser. Only a search goes to an outside service, when the visitor sends it. */
(function () {
  'use strict';
  var PP = window.PP, L = window.L, q = PP.q, esc = PP.esc, box = q('[data-map]'); if (!L) return;
  var what = box.getAttribute('data-map'), many = what === 'places' ? 'places' : 'communities', one = what === 'places' ? 'place' : 'community';
  var panel = q('[data-side]'), list = q('[data-list]', panel), note = q('[data-note]', panel), more = q('[data-showall]', panel);
  var kind = '', lightning = '', last = '', asked = 0, marks = {}, fixed = {}, open = null, drawing = false, data = null, hand = false, from = null;

  function where() { var m = /^#(\d{1,2})\/(-?[\d.]+)\/(-?[\d.]+)$/.exec(location.hash); return m && Math.abs(m[2]) <= 85 ? {at: [+m[2], +m[3]], z: Math.min(+m[1], 19)} : null; }
  var start = where() || {at: [28, 8], z: 2};
  var map = L.map(box, {minZoom: 2, maxZoom: 19, worldCopyJump: true, scrollWheelZoom: false, zoomControl: false}).setView(start.at, start.z);
  L.control.zoom({zoomInTitle: 'Zoom in', zoomOutTitle: 'Zoom out'}).addTo(map);
  map.attributionControl.setPrefix('');
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap contributors</a>, ' + many + ' from <a href="https://btcmap.org/" rel="noopener">BTC Map</a>'}).addTo(map);
  map.on('click focus', function () { map.scrollWheelZoom.enable(); }).on('blur mouseout', function () { map.scrollWheelZoom.disable(); });
  var layer = L.layerGroup().addTo(map);

  function pin(at, cls, text, label, tab) {
    return L.marker(at, {title: label, alt: label, keyboard: tab, autoPanOnFocus: false, icon: L.divIcon({className: 'mk ' + cls, html: '<span>' + text + '</span>', iconSize: [44, 44], popupAnchor: [0, -10]})});
  }
  function press(e) { var k = e.originalEvent.key; if (k === ' ') L.DomEvent.preventDefault(e.originalEvent); return k === ' ' || k === 'Enter'; }
  /* The keyboard's place: a popup opened from a list or by key takes it (`hand`) and gives it back when it closes. A marker
     that a list on the page also names is no tab stop of its own: there can be hundreds. */
  function mark(id, at, cls, name, html, group, tab) {
    return marks[id] = pin(at, cls, '', name, tab).on('keypress', function (e) { hand = press(e); if (e.originalEvent.key === ' ') marks[id].openPopup(); }).addTo(group)
      .bindPopup('<h3 tabindex="-1">' + esc(name) + '</h3>' + html, {maxWidth: 260, minWidth: 200})
      .on('popupopen', function (e) { open = String(id); if (hand) q('h3', e.popup.getElement()).focus({preventScroll: true}); hand = false; })
      .on('popupclose', function (e) {
        if (drawing) return;
        open = null; if (!e.popup.getElement().contains(document.activeElement)) return;
        var b = from && from.isConnected ? from : q('[data-id="' + id + '"]', list); (b && b.offsetParent ? b : box).focus({preventScroll: true});
      });
  }
  function line(p) { return [p.type, p.address].filter(Boolean).join(', '); }
  function day(iso) { return iso ? 'Checked ' + new Date(iso + 'T12:00:00Z').toLocaleDateString('en-US', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'}) : 'Not checked by anyone yet'; }
  function card(p) {
    if (what !== 'places') return '<p><a href="' + esc(p.website) + '" rel="noopener">About this community</a></p>';
    return '<p>' + esc(line(p)) + '</p>' + (p.hours ? '<p>Open: ' + esc(p.hours) + '</p>' : '') +
      (p.lightning ? '<p>Takes Lightning</p>' : '') + '<p>' + day(p.checked) + '</p><p>' +
      (p.website ? '<a href="' + esc(p.website) + '" rel="nofollow noopener">Website</a>' : '') + '<a href="https://btcmap.org/merchant/' + encodeURIComponent(p.id) + '" rel="noopener">BTC Map</a></p>';
  }
  /* Tab goes through the markers one can see and never moves the map: a map that moves fetches what lies further on, and so on
     around the world. The arrow keys move it. */
  function stops() {
    var b = map.getBounds(), o = box.getBoundingClientRect(), over = PP.qa('.leaflet-control', box).map(function (c) { return c.getBoundingClientRect(); });
    layer.eachLayer(function (m) {
      if (!m.options.keyboard) return;
      var p = map.latLngToContainerPoint(m.getLatLng()), x = o.left + p.x, y = o.top + p.y;
      m.getElement().tabIndex = b.contains(m.getLatLng()) && !over.some(function (r) { return x > r.left && x < r.right && y > r.top && y < r.bottom; }) ? 0 : -1;
    });
  }
  function plural(n) { return PP.fmt.int(n) + ' ' + (n === 1 ? one : many); }

  function side() {
    var b = map.getBounds(), some = data.list && what === 'places', seen = (data.list || data.places).filter(function (p) { return b.contains([p.lat, p.lon]); });
    var n = !some ? seen.length : data.groups.concat(data.places.map(function (p) { return [p.lat, p.lon, 1]; })).reduce(function (sum, g) { return sum + (b.contains([g[0], g[1]]) ? g[2] : 0); }, 0);
    note.textContent = !n ? 'Nothing here. Move the map or zoom out.' : plural(n) + '.' + (some && seen.length ? ' Checked most recently:' : '');
    var held = list.contains(document.activeElement);
    list.innerHTML = seen.map(function (p) {
      return '<li><button type="button" data-id="' + esc(p.id) + '" data-to="' + p.lat + ',' + p.lon + '"><b>' + esc(p.name) + '</b>' + (what === 'places' ? '<span>' + esc(line(p)) + '</span><span>' + day(p.checked) + '</span>' : '') + '</button></li>';
    }).join('');
    list.className = ''; list.scrollTop = 0; list.removeAttribute('data-all'); list.toggleAttribute('data-many', seen.length > 40);
    more.hidden = seen.length <= 8; more.textContent = 'Show all ' + PP.fmt.int(seen.length);
    if (held) box.focus({preventScroll: true});
    stops();
  }
  function draw() {
    var keep = open, was = document.activeElement, there = q('.leaflet-marker-pane', box).contains(was);
    hand = hand || q('.leaflet-popup-pane', box).contains(was); drawing = true; layer.clearLayers(); marks = Object.assign({}, fixed); drawing = false;
    data.groups.concat(data.places).map(function (m) {
      var at = m.id ? [m.lat, m.lon] : [m[0], m[1]], px = map.project(at); return {at: at, m: m, row: Math.floor(px.y / 72), x: px.x};
    }).sort(function (a, b) { return a.row - b.row || a.x - b.x; }).forEach(function (o) { /* in reading order, for the keyboard */
      var g = o.m; if (g.id) return mark(g.id, o.at, 'mk--p', g.name, card(g), layer, !!data.list && what === 'places');
      function closer() { map.setView(o.at, Math.min(map.getZoom() + (map.getZoom() < 5 ? 2 : 3), 19)); }
      pin(o.at, 'mk--g' + (g[2] > 99 ? ' mk--l' : ''), g[2] > 9999 ? Math.round(g[2] / 1000) + 'k' : g[2], plural(g[2]) + ', zoom in', true).addTo(layer)
        .on('click', closer).on('keypress', function (e) { if (press(e)) closer(); });
    });
    if (marks[keep] && !marks[keep].isPopupOpen()) marks[keep].openPopup();  // Leaflet writes an open popup's text anew
    if (there && !box.contains(document.activeElement)) box.focus({preventScroll: true});
    side(); PP.panel(box.parentNode, data.at, 36 * 3600e3);
  }
  function load() {
    var z = map.getZoom(), n = Math.pow(2, z), b = map.getPixelBounds(), c = map.getCenter().wrap(), turn = ++asked;
    function tile(v) { return Math.max(0, Math.min(n - 1, Math.floor(v / 256))); }
    if (turn > 1) history.replaceState(null, '', '#' + z + '/' + c.lat.toFixed(4) + '/' + c.lng.toFixed(4));
    var url = '/api/map/btcmap?z=' + z + '&x0=' + tile(b.min.x) + '&x1=' + tile(b.max.x) + '&y0=' + tile(b.min.y) + '&y1=' + tile(b.max.y) +
      (what === 'places' ? '' : '&what=' + what) + (kind && '&kind=' + kind) + lightning;
    if (url === last) return side();
    PP.getJSON(url, 20000).then(function (d) { if (turn !== asked) return; if (!d.at) throw 0; last = url; data = d; draw(); }).catch(function () {
      if (turn !== asked) return;
      last = ''; layer.clearLayers(); list.className = list.innerHTML = ''; more.hidden = true; PP.panel(box.parentNode, 0);
      note.innerHTML = 'The list of ' + many + ' did not load. <button class="link" type="button" data-again>Try again</button>';
    });
  }
  map.on('moveend', load);
  box.addEventListener('keydown', function (e) { if (e.key === 'Escape') map.closePopup(); });
  addEventListener('hashchange', function () { var w = where(); if (w) { map.setView(w.at, w.z); box.scrollIntoView({block: 'center'}); } });

  function show(to, id, button) {
    map.closePopup(); open = id; hand = true; from = button; map.setView(to.split(','), Math.max(map.getZoom(), what === 'places' ? 17 : 9)); if (marks[id]) marks[id].openPopup();
    box.scrollIntoView({block: 'nearest'});
  }
  panel.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.hasAttribute('data-again')) return load();
    if (b === more) {
      var next = [].filter.call(list.children, function (li) { return !li.offsetParent; })[0];
      list.setAttribute('data-all', ''); more.hidden = true; if (next) q('button', next).focus(); return;
    }
    show(b.getAttribute('data-to'), b.getAttribute('data-id'), b);
  });
  PP.qa('[data-kind]').forEach(function (b, i, all) {
    b.addEventListener('click', function () { kind = b.getAttribute('data-kind'); all.forEach(function (x) { x.setAttribute('aria-pressed', x === b); }); load(); });
  });
  if (q('[data-lightning]')) q('[data-lightning]').addEventListener('click', function () {
    lightning = lightning ? '' : '&lightning=1'; this.setAttribute('aria-pressed', !!lightning); load();
  });

  /* events with a date: from the list on the page */
  PP.qa('[data-event]').forEach(function (li) {
    var link = q('h3 a', li), at = li.getAttribute('data-event'), id = 'e' + at;
    fixed[id] = mark(id, at.split(','), 'mk--e', link.textContent, '<p>' + esc(q('time', li).textContent) + '</p><p><a href="' + esc(link.href) + '" rel="noopener">The organizer\u2019s page</a></p>', map, false);
    q('button', li).addEventListener('click', function () { show(at, id, this); });
  });

  var form = q('[data-find]'), said = q('[data-said]');
  form.addEventListener('submit', function (e) {
    e.preventDefault(); var text = q('input', form).value.trim(); if (!text) return;
    said.textContent = 'Searching\u2026';
    PP.getJSON('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=' + encodeURIComponent(text)).then(function (r) {
      if (!r.length) { said.textContent = 'Nothing found for \u201c' + text + '\u201d.'; return; }
      var b = r[0].boundingbox; said.textContent = r[0].display_name; map.fitBounds([[b[0], b[2]], [b[1], b[3]]], {maxZoom: 16});
    }).catch(function () { said.textContent = 'The search did not answer. Try again in a moment.'; });
  });
  q('[data-near]').addEventListener('click', function () {
    if (!navigator.geolocation) { said.textContent = 'This browser cannot tell your position.'; return; }
    said.textContent = 'Asking your browser\u2026';
    navigator.geolocation.getCurrentPosition(function (p) { said.textContent = ''; map.setView([p.coords.latitude, p.coords.longitude], 13); },
      function () { said.textContent = 'Your browser did not share your position. Search for a town instead.'; }, {maximumAge: 6e5, timeout: 1e4});
  });
  load();
})();
