import os
import json
import hashlib
from pathlib import Path
import unicodedata

from flask import abort, make_response, Blueprint, render_template, request

import affiliate
import books_registry

books_bp = Blueprint('books', __name__)
ASSET_VERSION = '20261125r3'


def _tag():
    return affiliate.associate_tag()  # founder-supplied ID (0022); '' when disabled


@books_bp.app_context_processor
def _amazon_disclosure():
    """Amazon's required Associate statement, shown wherever tagged links render."""
    return {'amazon_disclosure': affiliate.DISCLOSURE if affiliate.associate_tag() else ''}


def fold(text):
    """Lowercase without accents: 'Wírdum' -> 'wirdum'. books.js does the same with NFD."""
    return ''.join(c for c in unicodedata.normalize('NFD', text or '').lower()
                   if unicodedata.category(c) != 'Mn')


def search_text(entry):
    """What the search box matches: title, subtitle, author, description, categories."""
    return fold(' '.join([entry['title'], entry.get('subtitle') or '', entry['author'],
                          entry['description'], ' '.join(entry['categories'])]))


def matches(entry, q, cat):
    """Every word of q appears in the book's search text, and the book is in cat (if any)."""
    haystack = search_text(entry)
    return (not cat or cat in entry['categories']) and all(term in haystack for term in fold(q).split())


@books_bp.after_request
def _noindex(response):
    response.headers['X-Robots-Tag'] = 'noindex'
    return response


@books_bp.route('/books')
def library():
    lib = books_registry.library(_tag())
    q = (request.args.get('q') or '').strip()[:100]
    # The form sends the current category as a hidden field and a chip's value after it:
    # the last value wins. Unknown categories mean "all".
    cats = request.args.getlist('cat')
    cat = cats[-1] if cats and cats[-1] in lib['categories'] else ''
    view = 'list' if request.args.get('view') == 'list' else 'grid'
    shown = 0
    for entry in lib['series'] + lib['essential']:
        entry['search'] = search_text(entry)
        entry['match'] = matches(entry, q, cat)
        shown += entry['match']
    return render_template('books/library.html', lib=lib, q=q, cat=cat, view=view, shown=shown,
                           asset_version=ASSET_VERSION, pulse_preview=_private_preview())



def _private_preview():
    return os.environ.get('PP_STAGING') == '1' and os.environ.get('PP_READING_PREVIEW') == '1'


@books_bp.route('/books/market', methods=['GET'])
def reading_archive():
    """Private rehearsal. The digest pins a single reviewed staging fixture."""
    if not _private_preview():
        abort(404)
    snapshot = None
    try:
        path = Path(__file__).resolve().parents[1] / 'data/books/pulse_archive_private.json'
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() == '61442e42adc291f843299be6e22da34f04e2571839264d6740ddab0e9e2b1e9f':
            snapshot = json.loads(raw)
    except (OSError, ValueError):
        pass
    response = make_response(render_template('books/pulse.html', snapshot=snapshot),
                             200 if snapshot else 503)
    response.headers['Cache-Control'] = 'private, no-store'
    return response
