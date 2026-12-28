"""Partner links, and the maps of places and communities that use bitcoin.

The map data is our own copy of BTC Map's lists (btcmap.org; places come from OpenStreetMap contributors, ODbL). Places and
communities are read once a day, events every six hours, always in the background (net.cached), so a visitor never waits for
btcmap.org. A map view asks for a range of map tiles and gets either every place in it or groups with a count.
"""
import json
import math
from datetime import datetime, timedelta
from functools import lru_cache

from flask import jsonify, redirect, render_template, request

from . import ROOT, net
from .filters import ET

_MORE = {'rns': 'https://rns.id/?ref=protocol-pulse'}  # not in referrals.json


def go(partner_key):
    """/go/<partner>: on to the partner's address in data/referrals.json. Nothing about the visitor is recorded."""
    try:
        groups = json.loads((ROOT / 'data' / 'referrals.json').read_text()).values()
    except (OSError, ValueError):  # no file: the page that lists the partners is still an answer
        groups = ()
    url = _MORE.get(partner_key) or next((g[partner_key]['url'] for g in groups if partner_key in g), '')
    answer = redirect(url if url.startswith('https://') else '/logistics')
    answer.headers['Cache-Control'] = 'no-store'
    return answer


# ---- BTC Map -------------------------------------------------------------------------------------------------------------
_API = 'https://api.btcmap.org/v4/'
_DAY = 86400
_TAGS = ('osm:amenity', 'osm:shop', 'osm:tourism')
_FIELDS = ('id', 'lat', 'lon', 'name', 'address', 'opening_hours', 'website', 'verified_at', 'osm:payment:lightning', *_TAGS)
_FOOD = {'restaurant', 'cafe', 'fast_food', 'bar', 'pub', 'ice_cream', 'biergarten', 'food_court', 'bakery'}
_CASH = {'atm', 'bureau_de_change', 'bank', 'money_transfer'}
_STAY = {'hotel', 'guest_house', 'apartment', 'hostel', 'chalet', 'camp_site', 'motel', 'alpine_hut', 'caravan_site'}
KINDS = (('', 'All'), ('food', 'Food and drink'), ('shop', 'Shops'), ('stay', 'Places to stay'), ('cash', 'ATMs and exchange'), ('other', 'Services'))
ALONE = 60   # up to this many are sent one by one; more are grouped
_CELL = 72   # pixels: at most one marker for each square of this size
LISTED = 40  # in a view with groups, the list beside the map names this many places, the last checked first (communities: all of them)


def _spot(lat, lon):
    """Position on the web map: 0..1 from west to east and from north to south."""
    s = math.sin(math.radians(max(-85.0, min(85.0, lat))))
    return round((lon + 180) / 360, 8), round(0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi), 8)


def _place(x, y):
    """The way back: latitude and longitude."""
    return round(math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y)))), 6), round(x * 360 - 180, 6)


def _full(r):
    lat, lon = _place(r[1], r[2])
    return {'id': r[0], 'lat': lat, 'lon': lon, 'name': r[3], 'type': r[5], 'address': r[6], 'hours': r[7], 'website': r[8], 'lightning': bool(r[9]), 'checked': r[10]}


def _row(id, lat, lon, name, kind='', type='', address='', hours='', website='', lightning=0, checked=''):
    if not name:
        raise ValueError('no name')
    website = website if str(website).startswith(('https://', 'http://')) else ''
    return [id, *_spot(lat, lon), name, kind, type.replace('_', ' '), address, hours, website, lightning, checked]


def _usable(entries, read, least):
    """Every entry that can be shown. One that lacks something is left out; a list that is too short is refused, so the last good copy stays."""
    rows = []
    for e in entries:
        try:
            rows.append(read(e))
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            continue
    if len(rows) < least:
        raise ValueError(f'only {len(rows)} usable entries')
    return rows


def _read_places():
    today = datetime.utcnow().date().isoformat()

    def place(p):
        tag = next((p[k] for k in _TAGS if p.get(k) not in (None, '', 'yes')), '').split(';')[0]
        kind = 'food' if tag in _FOOD else 'cash' if tag in _CASH else 'stay' if tag in _STAY else 'shop' if p.get('osm:shop') else 'other'
        checked = p.get('verified_at') or ''  # a few carry a date in the future: a typing error, so no date
        return _row(p['id'], p['lat'], p['lon'], p['name'], kind, tag, p.get('address') or '', p.get('opening_hours') or '',
                    p.get('website') or '', int(str(p.get('osm:payment:lightning')).lower() == 'yes'), checked if checked <= today else '')
    return _usable(net.fetch(_API + 'places?fields=' + ','.join(_FIELDS), limit=60_000_000, timeout=180), place, 1000)


def _read_communities():
    def community(a):
        w, s, e, n = a['bbox']
        return _row(a['url_alias'], (s + n) / 2, (w + e) / 2, a['name'], type='community', website='https://btcmap.org/community/' + a['url_alias'])
    areas = net.fetch(_API + 'areas?fields=id,name,type,url_alias,bbox&updated_since=2020-01-01T00:00:00Z&limit=5000', limit=20_000_000, timeout=60)
    return _usable([a for a in areas if a.get('type') == 'community'], community, 100)


def _places():
    return net.cached('btcmap_places', _read_places, _DAY, 14 * _DAY)


def _communities():
    return net.cached('btcmap_communities', _read_communities, _DAY, 14 * _DAY)


@lru_cache(maxsize=256)
def _view(what, at, z, x0, x1, y0, y1, kind, lightning):
    """What lies in the map tiles x0..x1, y0..y1 of zoom level z. `at` is the age of the copy: a new copy, a new answer."""
    n = 2 ** z
    rows = [r for r in (_places if what == 'places' else _communities)()['value']
            if x0 <= r[1] * n < x1 + 1 and y0 <= r[2] * n < y1 + 1 and (not kind or r[4] == kind) and (not lightning or r[9])]
    cells = {}
    for r in rows:
        cells.setdefault(r[0] if len(rows) <= ALONE else (int(r[1] * n * 256 / _CELL), int(r[2] * n * 256 / _CELL)), []).append(r)
    out = {'at': at, 'n': len(rows), 'groups': [], 'places': []}
    if len(rows) > ALONE:
        out['list'] = [_full(r) for r in (sorted(rows, key=lambda r: r[10], reverse=True)[:LISTED] if what == 'places' else sorted(rows, key=lambda r: r[3].lower()))]
    for c in cells.values():
        if len(c) > 1:
            out['groups'].append([*_place(sum(r[1] for r in c) / len(c), sum(r[2] for r in c) / len(c)), len(c)])
        else:
            out['places'].append(_full(c[0]))
    return out


def btcmap():
    """GET /api/map/btcmap?z=&x0=&x1=&y0=&y1=[&what=communities][&kind=food][&lightning=1]"""
    a = request.args
    try:
        z, x0, x1, y0, y1 = (int(a[k]) for k in ('z', 'x0', 'x1', 'y0', 'y1'))
        what, kind = a.get('what', 'places'), a.get('kind', '')
        if not (0 <= z <= 19 and 0 <= x0 <= x1 < 2 ** z and 0 <= y0 <= y1 < 2 ** z and what in ('places', 'communities') and kind in dict(KINDS)):
            raise ValueError
    except (KeyError, ValueError):
        return jsonify({'error': 'This part of the map does not exist.'}), 400
    copy = _places() if what == 'places' else _communities()
    answer = jsonify(_view(what, copy['at'], z, x0, x1, y0, y1, kind, a.get('lightning') == '1') if copy else {'at': 0})  # 0: no list to show
    answer.headers['Cache-Control'] = 'public, max-age=600' if copy else 'no-store'
    return answer


@lru_cache(maxsize=2)
def _totals(at):
    rows, year = _places()['value'], (datetime.utcnow() - timedelta(days=365)).date().isoformat()
    return {'at': datetime.utcfromtimestamp(at), 'n': len(rows), 'lightning': sum(r[9] for r in rows), 'checked': sum(r[10] >= year for r in rows)}


def merchants():
    """/map"""
    copy = _places()
    return render_template('merchant_map.html', what='places', kinds=KINDS, totals=_totals(copy['at']) if copy else None)


def _days(e):
    """First and last day of an event. One that ends at 01:00 ends on the evening before."""
    start, end = (datetime.fromisoformat(t.replace('Z', '+00:00')) for t in (e['starts_at'], e['ends_at'] or e['starts_at']))
    return start.date(), max(start.date(), (end - timedelta(hours=6)).date())


def _read_events():
    def event(e):
        e = {k: e.get(k) for k in ('name', 'website', 'type', 'starts_at', 'ends_at', 'lat', 'lon')}
        _days(e), _spot(e['lat'], e['lon'])  # an entry without a date or a position fails here
        if not e['name'] or not e['website'].startswith(('https://', 'http://')):
            raise ValueError('no name or address')
        return e
    return _usable(net.fetch(_API + 'events'), event, 1)


def _events(copy, today):
    """Events that are not over, in order. A meetup that repeats is one entry with its later dates."""
    out = {}
    for e in sorted(copy['value'], key=lambda e: e['starts_at']):
        first, last = _days(e)
        if last < today:
            continue
        seen = out.setdefault((e['name'], e['type']), {**e, 'first': first, 'last': last, 'later': []})
        if seen['first'] != first:
            seen['later'].append(first)
    return list(out.values())


def meetups():
    """/meetup-map"""
    copy, groups = net.cached('btcmap_events', _read_events, _DAY / 4, 7 * _DAY), _communities()
    return render_template('meetup_map.html', what='communities', events=_events(copy, datetime.now(ET).date()) if copy else None, read=datetime.utcfromtimestamp(copy['at']) if copy else None,
                           groups=len(groups['value']) if groups else 0)
