"""Release feature flags for the web1 redesign. Every flag is OFF unless set.

Production enables a surface with PP_FEATURE_<NAME>=1 (after independent review + founder OK).
Staging previews keep the existing PP_STAGING=1 + preview-flag pair. Surfaces whose data rights
are unresolved (Library Pulse) can ONLY be enabled in staging: no production flag exists for them.
With every flag off the site renders exactly the pre-web1 pages (tests/test_web1.py, group I).
"""
import os

_PRODUCTION = {'media_v2', 'commander_v2', 'home_library', 'articles_v2',
               # Prototype F on every public page (core/design_f/). Production flag only: the staging preview flags
               # keep showing the pages web-rc9 was reviewed with.
               'design_f'}
_PREVIEW = {'media_v2': 'PP_READING_PREVIEW', 'commander_v2': 'PP_READING_PREVIEW',
            'home_library': 'PP_READING_PREVIEW', 'articles_v2': 'PP_READING_PREVIEW', 'library_pulse': 'PP_READING_PREVIEW'}


def on(name):
    if name in _PRODUCTION and os.environ.get('PP_FEATURE_' + name.upper()) == '1':
        return True
    flag = _PREVIEW.get(name)
    return bool(flag) and os.environ.get('PP_STAGING') == '1' and os.environ.get(flag) == '1'


def design(name, *fixed):
    """Route decorator: with design_f on, design_f.<module>.<function>(*fixed, ...) answers; off, the decorated handler does."""
    import functools
    import importlib

    def wrap(old):
        @functools.wraps(old)
        def view(*args, **kwargs):
            if not on('design_f'):
                return old(*args, **kwargs)
            module, fn = name.split('.')
            return getattr(importlib.import_module('design_f.' + module), fn)(*fixed, *args, **kwargs)
        return view
    return wrap
