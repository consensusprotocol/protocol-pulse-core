"""The daemon's X auto-posts honour the tweet kill switch (ENABLE_TWEETS).

master_automation.py loads .env at start, which in production sets AUTOPOST_X=true. The owner ordered no auto-posting
to X on 2026-11-16; ENABLE_TWEETS (off unless "true") is the switch that lifts it. Neither x_automation_service.post_tweet
nor XService.post_tweet checks that switch, so the daemon must: after a published article (post_to_x) and for the Pulse
hook post. Each test drives the daemon's own method and watches the poster; every outside module is a stub, nothing
touches the network, the database or a production file.
"""
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARTICLE_ID = 4242
VIDEO_URL = "https://www.youtube.com/watch?v=abc123"


@pytest.fixture
def daemon(tmp_path, monkeypatch):
    """master_automation loaded from this tree, inside a scratch cwd (it logs to logs/ and writes data/ there)."""
    (tmp_path / "logs").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(ROOT))
    import dotenv
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)  # no key file reaches the test process
    spec = importlib.util.spec_from_file_location("master_automation_under_test", ROOT / "master_automation.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("AUTOPOST_X", "true")  # what .env gives the daemon in production
    monkeypatch.delenv("ENABLE_TWEETS", raising=False)
    return module


def _stub(monkeypatch, name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    monkeypatch.setitem(sys.modules, name, module)
    return module


@pytest.fixture
def article_poster(monkeypatch):
    """A published article from the article cycle, and a spy on the X post it may lead to."""
    posted, contexts = [], []

    class _Context:
        def __enter__(self):
            contexts.append(1)
            return self

        def __exit__(self, *exc):
            return False

    article = types.SimpleNamespace(id=ARTICLE_ID, title="Open models against unlimited money", summary="A summary")
    _stub(monkeypatch, "services.article_automation",
          run_article_generation_cycle=lambda: {"success": True, "published": True, "article_id": ARTICLE_ID})
    _stub(monkeypatch, "app", app=types.SimpleNamespace(app_context=_Context))
    _stub(monkeypatch, "models",
          Article=types.SimpleNamespace(query=types.SimpleNamespace(get=lambda i: article if i == ARTICLE_ID else None)))
    _stub(monkeypatch, "services.post_quality_gate", post_quality_gate=types.SimpleNamespace(
        process_article_post=lambda **kw: {"approved": True, "tweet_text": f"tweet for article {kw['article_id']}"}))
    _stub(monkeypatch, "services.x_automation_service", x_automation_service=types.SimpleNamespace(
        post_tweet=lambda text, *a, **k: posted.append(text) or {"success": True}))
    return types.SimpleNamespace(posted=posted, contexts=contexts)


@pytest.fixture
def pulse_poster(monkeypatch):
    """A successful Pulse run with one hook to post, and a spy on XService."""
    posted = []

    class _XService:
        def post_tweet(self, text, *a, **k):
            posted.append(text)
            return {"success": True}

    _stub(monkeypatch, "services.pulse_intelligence", pulse_intelligence=types.SimpleNamespace(
        run_daily_pulse=lambda: {"status": "success", "videos_processed": 1,
                                 "x_posts": [{"hook": "worth a watch [LINK]", "video": {"url": VIDEO_URL}}]}))
    _stub(monkeypatch, "services.x_service", XService=_XService)
    _stub(monkeypatch, "services.human_voice_filter", humanize=lambda text: text)
    _stub(monkeypatch, "services.post_quality_gate",
          post_quality_gate=types.SimpleNamespace(verify_link=lambda url: {"valid": True}))
    return types.SimpleNamespace(posted=posted)


def test_published_article_is_not_posted_while_the_kill_switch_is_down(daemon, article_poster):
    daemon.MasterAutomation().run_article_generation()

    assert article_poster.posted == []
    assert article_poster.contexts == []  # it never even opened the website app to look the article up


def test_published_article_is_posted_once_the_kill_switch_is_lifted(daemon, article_poster, monkeypatch):
    monkeypatch.setenv("ENABLE_TWEETS", "true")

    daemon.MasterAutomation().run_article_generation()

    assert article_poster.posted == [f"tweet for article {ARTICLE_ID}"]


@pytest.mark.parametrize("switch", ["false", "", "yes", "1"])
def test_only_the_word_true_lifts_the_kill_switch(daemon, article_poster, monkeypatch, switch):
    monkeypatch.setenv("ENABLE_TWEETS", switch)

    daemon.MasterAutomation().post_to_x(ARTICLE_ID)

    assert article_poster.posted == []


def test_without_autopost_x_nothing_is_posted_even_with_the_switch_lifted(daemon, article_poster, monkeypatch):
    monkeypatch.delenv("AUTOPOST_X")
    monkeypatch.setenv("ENABLE_TWEETS", "true")

    daemon.MasterAutomation().run_article_generation()

    assert article_poster.posted == []


def test_pulse_hook_is_not_posted_while_the_kill_switch_is_down(daemon, pulse_poster, tmp_path):
    daemon.MasterAutomation().run_pulse_intelligence()

    assert pulse_poster.posted == []
    assert not (tmp_path / "data" / "posted_urls.json").exists()


def test_pulse_hook_is_posted_once_the_kill_switch_is_lifted(daemon, pulse_poster, monkeypatch, tmp_path):
    monkeypatch.setenv("ENABLE_TWEETS", "true")

    daemon.MasterAutomation().run_pulse_intelligence()

    assert pulse_poster.posted == [f"worth a watch {VIDEO_URL}"]
    assert VIDEO_URL in json.loads((tmp_path / "data" / "posted_urls.json").read_text())["urls"]


def test_x_service_fallbacks_take_the_real_arguments_when_the_bridge_is_missing(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.setitem(sys.modules, "services.nostr_radar_bridge", None)  # import now raises ImportError
    for name in ("TWITTER_API_KEY", "TWITTER_API_SECRET", "TWITTER_ACCESS_TOKEN",
                 "TWITTER_ACCESS_TOKEN_SECRET", "TWITTER_BEARER_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    spec = importlib.util.spec_from_file_location("x_automation_service_under_test",
                                                  ROOT / "services" / "x_automation_service.py")
    service = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(service)

    assert service.NOSTR_TWEETS_AVAILABLE is False
    assert service.get_daily_spotlight(hours=24, min_score=55.0, limit=5) == []
    assert service.get_daily_spotlight() == []
    assert service.generate_original_tweet_content() is None
