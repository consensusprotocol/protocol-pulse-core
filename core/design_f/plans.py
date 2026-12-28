"""Sponsor and membership pages. Figures about us are counted in our own database, and no page waits for a network call."""
from datetime import datetime, timedelta

from flask import flash, redirect, render_template, request
from flask_login import current_user


def sponsors():
    """Reports published in all and in the last 30 days, for "What you would sponsor"."""
    import models
    import routes_helpers
    from . import culture
    published = routes_helpers.public_articles()
    first = published.order_by(models.Article.created_at).first()
    month = published.filter(models.Article.created_at >= datetime.utcnow() - timedelta(days=30)).count()
    return render_template('sponsors.html', reports=published.count(), since=first and first.created_at, month=month, naples=culture.naples(culture.upcoming()))


def commander():
    """The old handler computes a market score that the page no longer shows, and takes nearly ten seconds for it in the preview."""
    return render_template('commander.html')


# ---- the member pages /hub and /commander/dashboard ----
# Panels by their id in a saved layout (/api/hub/layout), and the readings (readings.py) in each. Not used from the old hub:
# pro_metrics (typed-in values), convergence (scores whose inputs partly stand still), dune_onchain and lunar_social (no feed), command_lanes (links).
_PANELS = {
    'intel_brief': ('Morning brief', ()), 'alerts': ('Unusual today', ()), 'exchange_flow': ('Network monitor', ()),
    'options': ('Options', ('dvol', 'pcr')), 'futures': ('Futures', ('funding', 'oi')), 'on_chain': ('On the chain', ('addr', 'cdd')), 'kol': ('Mood', ('fng',)),
    'macro': ('Outside Bitcoin', ('gold', 'sp500', 'us10y', 'dxy')), 'polymarket': ('Prediction markets', ()),
}
_WIDE = ('intel_brief', 'macro', 'polymarket')


def _brief():
    """The newest morning brief (services/morning_brief.py) without the parts it writes for our own staff."""
    from . import intel
    b, at = intel._file('intelligence/morning_intelligence_brief.json')
    if not b or not b.get('sentiment_reasoning'):
        return None
    count = b.get('key_stats_today') or {}
    return {'at': at, 'text': b['sentiment_reasoning'], 'topics': b.get('dominant_narratives') or [], 'phrases': b.get('trending_language') or [],
            'posts': count.get('tweets_analyzed'), 'accounts': count.get('unique_handles')}


def _alerts(n):
    from . import intel
    found = intel._part('alerts', intel._alerts, [])
    return {'alerts': found[:n], 'monitor_at': intel._monitor_at(found)}


def hub():
    """The panels in the order this account saved. Operator accounts pass the page's gate, but the hub comes with Commander."""
    import models
    from . import net, readings
    if not current_user.has_commander_tier():
        return render_template('premium_hub.html', panels=None)
    d = readings.desk()
    by = {r['key']: r for r in d['items']}
    saved = {w.widget_id: w for w in models.HubWidget.query.filter_by(user_id=current_user.id)}
    panels = [{'id': k, 'title': title, 'items': [by[x] for x in keys if x in by], 'keys': keys,
               'wide': (saved[k].width or 1) > 1 if k in saved else k in _WIDE, 'hidden': k in saved and not saved[k].enabled} for k, (title, keys) in _PANELS.items()]
    if saved:
        panels.sort(key=lambda p: (saved[p['id']].position_y or 0, saved[p['id']].position_x or 0) if p['id'] in saved else (99, 0))
    asks = models.PremiumAsk.query.filter_by(user_id=current_user.id).order_by(models.PremiumAsk.created_at.desc()).all()
    month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)  # one question a month, as /hub/ask counts it
    return render_template('premium_hub.html', panels=panels, d=d, brief=_brief(), asks=asks, asked=bool(asks) and asks[0].created_at >= month,
                           pp_net=net.seed(), **_alerts(5))


def after_checkout():
    """/intelligence is the address the checkout sends a new Commander back to. Everybody else there wanted the Terminal."""
    return redirect('/commander/welcome' if 'activated' in request.args else '/terminal')


def commander_dashboard():
    """Same gate as the old handler."""
    if current_user.subscription_tier not in ('commander', 'sovereign', 'admin'):
        flash('Commander tier required.', 'warning')
        return redirect('/commander')
    import models
    import routes_helpers
    from . import net, readings
    latest = routes_helpers.public_articles().order_by(models.Article.created_at.desc()).limit(4).all()
    return render_template('commander_dashboard.html', d=readings.desk(), brief=_brief(), latest=latest, pp_net=net.seed(), **_alerts(8))


# ---- /sponsor/dashboard/<token> ----
def sponsor_dashboard(token):
    """The figures of one campaign, for the sponsor who has its private address. A wrong address gets our 404 page."""
    import models
    from services.sponsor_outreach_service import get_campaign_metrics
    campaign = models.SponsorCampaign.query.filter_by(dashboard_token=token).first_or_404()
    metrics = get_campaign_metrics(campaign.id, days_back=30)
    seen, clicked = ({d['date']: d['count'] for d in metrics[k]} for k in ('daily_impressions', 'daily_clicks'))
    today = datetime.utcnow().date()
    days = [(d, seen.get(str(d), 0), clicked.get(str(d), 0)) for d in (today - timedelta(days=n) for n in range(29, -1, -1))]
    return render_template('sponsor_dashboard.html', campaign=campaign, metrics=metrics, days=days)
