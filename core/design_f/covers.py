"""Article cover images at the size a page shows them.

Image rule (ARTICLE_PAGE_LAWS): cover_image_url only, else /static/images/default-covers/btc-{id % 10}.jpg.
Pexels resizes through its own URL parameters. Our own header files are 1200 x 630 (about 85 KB each), so a listing
of twenty would cost 1.7 MB, and our book covers are 50 to 165 KB each: serve() makes a small WebP once and keeps it
in data/cache/covers/.
"""
import os
import re
import tempfile
from urllib.parse import quote, unquote, urlsplit

from . import ROOT

WIDTHS = (200, 400, 800)
_SETS = {'headers': ROOT / 'static' / 'images' / 'headers', 'books': ROOT / 'static' / 'images' / 'books'}
_CACHE = ROOT / 'data' / 'cache' / 'covers'
_NAME = re.compile(r'^[\w.,()&\'-]{1,240}\.(jpe?g|png|webp)$', re.I)
_PEXELS = re.compile(r'^/photos/[0-9]+/[\w.-]+$')


def local(url, width):
    """The resized address of one of our own images, or None when it is not one."""
    m = re.match(r'^/static/images/(headers|books)/([^/]+)$', unquote(urlsplit(url or '').path))
    return f'/media/cover/{m[1]}/{width}/{quote(m[2])}' if m and _NAME.match(m[2]) else None


def book(slug, url, width=400):
    """A book's cover from our own copy (eight come from Open Library), else the registry's address."""
    own = f'/static/images/books/{slug}.jpg'
    return local(own if (_SETS['books'] / f'{slug}.jpg').is_file() else url, width) or url


def cover(article, ratio=1.6):
    """{'src', 'srcset', 'full'} for an article's cover. ratio is the box's width / height (Pexels crops to it)."""
    url = (getattr(article, 'cover_image_url', None) or '').strip()
    parts = urlsplit(url)
    if parts.scheme == 'https' and parts.hostname == 'images.pexels.com' and _PEXELS.match(parts.path):
        def at(w):
            return f'https://images.pexels.com{parts.path}?auto=compress&cs=tinysrgb&fit=crop&w={w}&h={round(w / ratio)}'
    elif local(url, 200):
        def at(w):
            return local(url, w)
    else:
        url = url if url.startswith(('/static/', 'https://')) else f'/static/images/default-covers/btc-{(getattr(article, "id", 0) or 0) % 10}.jpg'
        return {'src': url, 'srcset': '', 'full': url}
    return {'src': at(400), 'srcset': ', '.join(f'{at(w)} {w}w' for w in WIDTHS), 'full': at(800)}


def share(url):
    """The cover at 1200 x 630 for link previews, or None (the page then uses the site's own share image)."""
    parts = urlsplit(url or '')
    if parts.scheme == 'https' and parts.hostname == 'images.pexels.com' and _PEXELS.match(parts.path):
        return f'https://images.pexels.com{parts.path}?auto=compress&cs=tinysrgb&fit=crop&w=1200&h=630'
    return 'https://protocolpulse.io' + url if local(url, 200) else None


def serve(kind, width, name):
    from flask import abort, send_file
    if kind not in _SETS or width not in WIDTHS or not _NAME.match(name) or not (_SETS[kind] / name).is_file():
        abort(404)
    src = _SETS[kind] / name
    out = _CACHE / kind / str(width) / (name + '.webp')
    try:
        if not out.is_file() or out.stat().st_mtime < src.stat().st_mtime:
            from PIL import Image
            out.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(src) as im:
                im.draft('RGB', (width * 2, width * 2))
                im = im.convert('RGB')
                im.thumbnail((width, width))
                fd, tmp = tempfile.mkstemp(dir=out.parent, suffix='.tmp')
                try:
                    with os.fdopen(fd, 'wb') as f:
                        im.save(f, 'WEBP', quality=78, method=4)
                    os.replace(tmp, out)
                except BaseException:  # no half-written copies left behind on a full disk
                    os.unlink(tmp)
                    raise
        return send_file(out, mimetype='image/webp', max_age=31536000)
    except (ImportError, OSError, SyntaxError, ValueError):  # no Pillow, a damaged image, no space for the copy: the original still works
        return send_file(src, max_age=86400)
