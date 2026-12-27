"""The Terminal: price and network from the browser's own mempool.space readings, market readings from readings.py, the
newest reports. Nothing here waits for a network call or runs a model."""
from datetime import date, timedelta

from flask import render_template

from . import net, readings
from .filters import card


def _tables(p):
    """The same numbers as the two charts, for the tables beside them."""
    if not p:
        return None
    day = {d: usd for d, usd in p['line']}
    first = date(1970, 1, 1)
    last = max(day)
    ends, d = [], (first + timedelta(days=last)).replace(day=1)
    for _ in range(12):  # the first day of each of the last twelve months
        usd = day.get((d - first).days)
        if usd:
            ends.append((f'{d:%b} {d.day}, {d.year}', usd))
        d = (d - timedelta(days=1)).replace(day=1)
    rows = []
    for n in range(0, 1401, 100):
        rows.append((n, [min(((abs(x - n), v) for x, v in c['points']), default=(99, None)) for c in p['cycles']]))
    return {'months': ends, 'cycles': [(n, [v if gap <= 4 else None for gap, v in cells]) for n, cells in rows]}


def _charts(p):
    if not p:
        return None, None
    price = {'x': 'date', 'y': 'usd', 'area': True, 'series': [{'name': 'Bitcoin price', 'hue': 'mark', 'p': p['line']}]}
    names = [(c, c is p['cycles'][-1]) for c in p['cycles']]
    cycles = {'x': 'day', 'y': 'times', 'log': True, 'right': 62, 'refs': [{'y': 1, 'label': '1× = price on halving day'}],
              'series': [{'name': f"{c['year']} halving", 'hue': 'mark' if now else 'data', 'end': str(c['year']), 'p': c['points']} for c, now in names]}
    return price, cycles


def desk():
    import models
    import routes_helpers
    p = readings.prices()
    price, cycles = _charts(p)
    latest = routes_helpers.public_articles().order_by(models.Article.created_at.desc()).limit(4).all()
    return render_template('signal_terminal.html', d=readings.desk(), p=p, tables=_tables(p), price_chart=price, cycle_chart=cycles,
                           lightning=readings.lightning(), latest=[card(a, 160) for a in latest], pp_net=net.seed())
