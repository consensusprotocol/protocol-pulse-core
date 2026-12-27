"""Import guard for staging: stub background schedulers BEFORE app import so the
staging process can never send newsletters, sync feeds or run onboarding mail."""
import sys, types

class _NoopScheduler:
    def __init__(self, *a, **k): pass
    def add_job(self, *a, **k): return None
    def start(self, *a, **k): return None
    def shutdown(self, *a, **k): return None

_bg = types.ModuleType("apscheduler.schedulers.background")
_bg.BackgroundScheduler = _NoopScheduler
sys.modules["apscheduler.schedulers.background"] = _bg

# Sentiment batch classify thread: replace analyzer with a no-op.
_sa = types.ModuleType("services.sentiment_analyzer")
_sa.classify_article = lambda *a, **k: None
_sa.batch_classify = lambda *a, **k: {"stubbed": True}
sys.modules["services.sentiment_analyzer"] = _sa

def load_app():
    import app as app_module
    return app_module
