"""Registry-only response while source and usage rights are pending verification."""
import affiliate
import books_registry


def book_rows():
    tag = affiliate.associate_tag()
    rows = []
    for book in books_registry.load_registry():
        rows.append({
            'slug': book['slug'],
            'title': book['title'],
            'author': book['author'],
            'asin': book['amazon_id'],
            'isbn13': book['isbn13'],
            'format': book.get('format'),
            'pp_series': bool(book.get('pp_series')),
            'cover_url': books_registry.cover_url(book),
            'amazon_url': books_registry.amazon_url(book, tag),
            'purchase_label': books_registry.purchase_label(book),
            'free_alt': books_registry.free_alt(book),
            'data_status': 'no_data',
            'bsr': None, 'bsr_previous': None, 'bsr_change': None,
            'rank_category': None, 'rank_score': None, 'velocity': None,
            'is_breakout': False, 'fetch_status': None, 'fetch_error': None,
            'last_successful_fetch': None,
        })
    return rows


def metrics_response():
    books = book_rows()
    return {
        'status': 'ok', 'source': 'registry_only', 'marketplace': None,
        'last_updated': None, 'stale': True, 'stale_after_hours': None,
        'fetch_health': {'last_run': None, 'books': len(books), 'ok': 0,
                         'stale': 0, 'no_data': len(books)},
        'featured': None, 'books': books,
    }, 200
