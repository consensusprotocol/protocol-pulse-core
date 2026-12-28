"""News list, topics, article and search pages. Laws followed: ARTICLE_PAGE_LAWS (cover_image_url only, slug addresses,
twenty per page, working topic filters, 720px body, no sidebar). No provider is called and nothing is written."""
import logging
import re
from urllib.parse import quote_plus

from flask import Response, abort, redirect, render_template, request, url_for
from markupsafe import Markup, escape
from sqlalchemy import func, text
from sqlalchemy.exc import DBAPIError

from . import covers
from .filters import article_path, card, plain

PER_PAGE = 20


def _page():
    return max(1, min(request.args.get('page', 1, type=int) or 1, 100000))


def _pager(page, total, per=PER_PAGE, **args):
    """Addresses for the pager; every other query value (topic, search words) is kept."""
    pages = max(1, -(-total // per))
    page = min(page, pages)

    def at(n):
        q = {k: v for k, v in {**args, 'page': n if n > 1 else None}.items() if v}
        return request.path + ('?' + '&'.join(f'{k}={quote_plus(str(v))}' for k, v in q.items()) if q else '')
    near = [n for n in range(page - 2, page + 3) if 1 <= n <= pages]
    return {'page': page, 'pages': pages, 'total': total, 'offset': (page - 1) * per, 'near': [(n, at(n)) for n in near],
            'first': at(1) if near[0] > 1 else '', 'last': (pages, at(pages)) if near[-1] < pages else None,
            'newer': at(page - 1) if page > 1 else '', 'older': at(page + 1) if page < pages else ''}


def topics():
    import models
    import routes_helpers
    rows = (models.db.session.query(models.Article.category, func.count()).filter(routes_helpers.public_article_filter())
            .group_by(models.Article.category).all())
    return sorted(((c, n) for c, n in rows if c), key=lambda x: -x[1])


def _listing(topic=''):
    import models
    import routes_helpers
    q = routes_helpers.public_articles()
    found = topics()
    if topic:
        topic = next((c for c, _ in found if c.lower() == topic.lower()), topic)
        q = q.filter(models.Article.category == topic)
    total = dict(found).get(topic, 0) if topic else sum(n for _, n in found)
    pager = _pager(_page(), total)
    rows = q.order_by(models.Article.created_at.desc()).offset(pager['offset']).limit(PER_PAGE).all()
    return render_template('articles.html', items=[card(a, 180) for a in rows], topic=topic, topics=found, pager=pager)


def articles():
    topic = (request.args.get('category') or '').strip()
    if topic:  # one address per topic
        return redirect(url_for('pages.category_articles', category=topic), code=302)
    return _listing()


def category(category):
    if len(category) > 60:
        abort(404)
    return _listing(category.strip())


# Some twenty stored texts still carry labels of the writing template ("[HOOK]", "[ANALYSIS \u2014 paragraph 1]"). They are no words of the article.
_LABEL = re.compile(r'(?<=>)\s*\[(?:hook|facts?|analysis|bitcoin lens|shareable line|close)\b[^\]<]{0,60}\]\s*', re.I)


def _body(html):
    html = re.sub(r'<(/?)h1\b', r'<\1h2', html)  # the page's own title is the h1
    if _LABEL.search(html):
        html = _LABEL.sub('', html)
        for tag in ('strong', 'p'):
            html = re.sub(rf'<{tag}\b[^>]*>\s*</{tag}>\s*', '', html)
    return html


def _description(article, body):
    """For search engines and shared links. Over a hundred stored descriptions only repeat the headline: then the text begins it."""
    first = re.search(r'<p\b[^>]*>(.*?)</p>', body, re.S)
    return next((t for t in (plain(x, 158) for x in (article.seo_description, article.summary, first and first[1])) if len(t) >= 50), plain(article.title, 158))


def article(article):
    import models
    import routes_helpers
    import routes_pages as pages
    a = card(article, 0)
    points = [p.strip().rstrip('.') + '.' for p in re.split(r'(?<=[a-z0-9%)"\u201d])\.\s+', plain(pages._article_key_takeaways(article))) if len(p.strip()) > 10]
    more = (routes_helpers.public_articles().filter(models.Article.category == article.category, models.Article.id != article.id)
            .order_by(models.Article.created_at.desc()).limit(8).all())
    words = len(plain(article.content).split())
    body = _body(pages._article_body_without_tldr(article.content or ''))
    return render_template('article_detail.html', article=article, a=a, points=points[:4],
                           body_html=body, desc=_description(article, body), more=[c for c in map(card, more) if c['eligible']][:3], minutes=max(1, round(words / 230)), words=words,
                           share_image=covers.share(article.cover_image_url), canonical=url_for('pages.article_detail_by_slug', slug=article.slug) if article.slug else request.path)


def _find(words, q, topic):
    import models
    run = models.db.session.execute
    where = 'FROM articles JOIN articles_fts ON articles.id = articles_fts.rowid WHERE articles_fts MATCH :w AND articles.published = 1'
    by_topic = run(text(f'SELECT articles.category, count(*) {where} GROUP BY 1 ORDER BY 2 DESC'), {'w': words}).fetchall()
    pager = _pager(_page(), sum(n for c, n in by_topic if not topic or c == topic), q=q, category=topic)
    hits = run(text(f"SELECT articles.id, highlight(articles_fts, 1, char(1), char(2)) {where} AND (:c = '' OR articles.category = :c) "
                    'ORDER BY rank LIMIT :n OFFSET :o'), {'w': words, 'c': topic, 'n': PER_PAGE, 'o': pager['offset']}).fetchall()
    rows = {a.id: a for a in models.Article.query.filter(models.Article.id.in_([h[0] for h in hits])).all()}
    items = []
    for i, marked in hits:
        if i in rows:
            c = card(rows[i])
            c['marked'] = Markup(str(escape(plain(marked, 260))).replace('\x01', '<mark>').replace('\x02', '</mark>'))
            if c['marked'].count('<mark>') != c['marked'].count('</mark>'):  # the cut fell inside a match
                c['marked'] += Markup('</mark>')
            items.append(c)
    return items, by_topic, pager


def search():
    q = ' '.join((request.args.get('q') or '').replace('\0', ' ').split())[:120]  # SQLite ends its text at a NUL
    topic = (request.args.get('category') or '').strip()[:60]
    words = ' '.join('"%s"' % w.replace('"', '""') for w in q.split() if re.search(r'\w', w))
    (items, by_topic, pager), down = ([], [], _pager(1, 0)), False
    if words:
        try:
            items, by_topic, pager = _find(words, q, topic)
        except DBAPIError as e:  # the index is missing or damaged: "nothing matches" would not be true
            logging.warning('search: %s', e.orig)
            down = True
    return render_template('search.html', q=q, topic=topic, items=items, topics=by_topic, pager=pager, down=down), 503 if down else 200


# The pages a search engine should know, each under the one address it calls itself by. /books is closed to search engines by
# routes_books.py for now, so it is not listed. tests/release/qa/seo_qa.py opens every address here.
_MAP = ('/ /articles /terminal /media /join /briefing /dossier /live /charts /mining /mining-risk /sentiment /nodes /whale-watcher /panopticon '
        '/intelligence-v2 /intelligence/alerts /intelligence/scenarios /intelligence/backtest /intelligence/stats /intelligence/api /ai-tracker '
        '/solo-slayers /sovereign-money /wall /hud /podcasts /bitcoin-music /bitcoin-artists /bitcoin-boomers /clips /events /cypherpunks /philosophy '
        '/nostr /faye /freedom-tech /map /meetup-map /sovereign-custody /drill /scorecard /operator-costs /commander /premium /api-access '
        '/sponsors /affiliates /newsletter /about /contact /donate /donate/bitcoin /privacy-policy').split()


def sitemap():
    """The old sitemap named reports by number, and each of those 500 addresses forwards. Here every address is the final one."""
    import models
    import routes_helpers
    A = models.Article
    rows = (models.db.session.query(A.id, A.slug, A.updated_at, A.created_at).filter(routes_helpers.public_article_filter())
            .order_by(A.created_at.desc()).limit(1000).all())
    out = [f'<url><loc>https://protocolpulse.io{p}</loc></url>' for p in _MAP]
    for a in rows:
        when = a.updated_at or a.created_at
        out.append(f'<url><loc>https://protocolpulse.io{article_path(a)}</loc>' + (f'<lastmod>{when:%Y-%m-%d}</lastmod>' if when else '') + '</url>')
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(out) + '\n</urlset>\n',
                    mimetype='application/xml')
