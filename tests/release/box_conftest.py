"""Copied into the sandbox as tests/conftest.py.

PP_SHARE=i/n runs the i-th of n contiguous shares of the collected tests, so one long file can run as parallel parts,
each in its own sandbox and its own app process.
"""
import os


def pytest_collection_modifyitems(config, items):
    share = os.environ.get('PP_SHARE')
    if not share:
        return
    i, n = map(int, share.split('/'))
    first, last = len(items) * (i - 1) // n, len(items) * i // n
    config.hook.pytest_deselected(items=items[:first] + items[last:])
    items[:] = items[first:last]
