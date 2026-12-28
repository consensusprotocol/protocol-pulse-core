"""Prototype F and the canonical brand as the site's look (feature flag design_f, off by default).

install(app) is called once from app.py when the flag is on. It
  * looks for every template in templates/f/ first and in templates/ second. templates/f/ holds the public pages
    only, so admin pages (which are not there) keep their templates and their old base.html;
  * gives templates the section, the server's clock and the small helpers they need;
  * serves cover thumbnails and the root icon files, and caches the design's own static files for a year.
With the flag off nothing here is imported and the site renders exactly the pages it rendered before.
No provider is called and nothing is written outside data/cache/.
"""
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / 'templates' / 'f'

# First path segment -> the section shown as current in the header and the tab bar.
_SECTIONS = {
    'news': ('articles', 'article', 'category', 'bitcoin', 'defi', 'innovation', 'privacy', 'regulation', 'search', 'newsletter'),
    'intel': ('terminal', 'signal-terminal', 'intelligence', 'intelligence-terminal', 'intelligence-v2', 'panopticon', 'charts', 'sentiment',
              'dossier', 'live', 'mining', 'mining-risk', 'nodes', 'whale-watcher', 'hud', 'solo-slayers', 'briefing',
              'sarah-briefing', 'ai-tracker', 'disruption-tracker', 'kill-list'),
    'media': ('media', 'media-hub', 'podcasts', 'podcast', 'bitcoin-music', 'bitcoin-artists', 'bitcoin-boomers', 'events', 'series', 'clips'),
    'books': ('books', 'sovereign-money'),
}
# The pages shown in the bar under the header on every page of a section.
_SUBNAV = {
    'intel': ('Intelligence', (('/terminal', 'Terminal'), ('/live', 'Live network'), ('/charts', 'Charts'), ('/mining', 'Mining'), ('/sentiment', 'Sentiment'),
                               ('/panopticon', 'Panopticon'), ('/dossier', 'Dossier'), ('/briefing', 'Briefings'))),
    'media': ('Media', (('/media', 'Media Hub'), ('/podcasts', 'Our Shows'), ('/bitcoin-music', 'Bitcoin Music'), ('/bitcoin-artists', 'Artists'),
                        ('/bitcoin-boomers', 'Bitcoin Boomers'), ('/clips', 'Short Clips'), ('/events', 'Events'))),
}
_BY_SEGMENT = {seg: name for name, segs in _SECTIONS.items() for seg in segs}

# Files that never change under one name (fonts), or whose URL carries their content hash.
_HASHED = re.compile(r'^/static/(css/pp-(system|pages|books)\.css|js/pp-[a-z-]+\.js|(brand|vendor)/[\w.-]+)$')


def section(path):
    return 'home' if path == '/' else _BY_SEGMENT.get(path.strip('/').split('/', 1)[0], '')


def install(app):
    from flask import g, render_template, request, send_from_directory
    from flask_login import current_user
    from jinja2 import ChoiceLoader, FileSystemLoader
    from sqlalchemy.exc import SQLAlchemyError

    from . import covers, filters

    app.jinja_loader = ChoiceLoader([FileSystemLoader(str(TEMPLATES)), app.jinja_loader])
    filters.install(app)

    def visitor_while_database_is_down():
        """Every template asks who is signed in, also 404 and 500. If the database cannot say, draw the page a visitor gets: never the other way."""
        try:
            current_user.is_anonymous
        except SQLAlchemyError:
            g._login_user = app.login_manager.anonymous_user()
        return {}
    app.template_context_processors[None].insert(0, visitor_while_database_is_down)  # before the login's own, which would fail

    @app.context_processor
    def design_context():
        now = section(request.path)
        return {'pp_section': now, 'pp_subnav': _SUBNAV.get(now), 'pp_now_ms': int(time.time() * 1000)}

    @app.after_request
    def design_cache_headers(response):
        # Registered before add_static_cache_headers, so it runs after it and has the last word on these files only.
        path = request.path
        if response.status_code in (200, 206, 304) and (
                path.startswith('/static/fonts/')
                or (_HASHED.match(path) and request.args.get('v') == app.jinja_env.globals['asset_version_of'](path[len('/static/'):]))):
            response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        elif request.endpoint == 'premium_api.terminal_subscribe_success':  # it shows a new API key
            response.headers['Cache-Control'] = 'private, no-store'
        elif g.get('pp_own_page'):  # it holds a form token
            response.headers['Cache-Control'] = 'private, no-cache, must-revalidate'
        return response

    app.add_url_rule('/media/cover/<kind>/<int:width>/<name>', 'design_cover', covers.serve)
    app.add_url_rule('/favicon.ico', 'design_favicon', lambda: send_from_directory(ROOT / 'static' / 'brand', 'favicon.ico', max_age=604800))
    app.add_url_rule('/site.webmanifest', 'design_manifest',
                     lambda: send_from_directory(ROOT / 'static' / 'brand', 'site.webmanifest', mimetype='application/manifest+json', max_age=86400))

    @app.errorhandler(429)
    def too_many(error):
        """The limits are web-rc9's. Pages get a readable answer; API callers get the answer they always got."""
        if request.path.startswith('/api/') or not request.accept_mimetypes.accept_html:
            return error
        return render_template('429.html'), 429

    app.extensions['design_f'] = True
