"""web-rc8: the legacy /media page (all flags off) loads Chart.js from the release itself.

web-rc7's full-static qualification found /static/vendor/chart.umd.min.js requested by templates/media_hub.html
(inherited from trial5) but present in neither the release nor production static: a 404 that hid the book
rank chart on flags-off /media. rc8 ships the exact upstream Chart.js 4.4.7 UMD build (npm chart.js-4.4.7.tgz,
dist/chart.umd.js, integrity sha512 verified) at that path.
"""
import hashlib
import socket

assert sorted(n for _, n in socket.if_nameindex()) == ["lo"], "must run in the network-isolated box"

import test_phase0 as h  # noqa: E402,F401
from test_phase0 import app, HTTPS, _ip  # noqa: E402

CHART_SHA256 = "2812cb8825fdc57469eb2f7bb055e9429244e599920511ee477e828499b632cb"


def _get(path):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "127.0.0.1"
    c.environ_base["HTTP_CF_CONNECTING_IP"] = _ip()
    return c.get(path, base_url=HTTPS)


def test_vendored_chartjs_is_served_exactly():
    r = _get("/static/vendor/chart.umd.min.js")
    assert r.status_code == 200
    body = r.get_data()
    assert hashlib.sha256(body).hexdigest() == CHART_SHA256
    assert b"Chart.js v4.4.7" in body[:200] and b"Released under the MIT License" in body[:200]
    assert "javascript" in r.headers.get("Content-Type", "")


def test_flags_off_media_uses_the_vendored_copy(monkeypatch):
    for k in ("PP_READING_PREVIEW", "PP_FEATURE_MEDIA_V2", "PP_STAGING"):
        monkeypatch.delenv(k, raising=False)
    h.app_module.cache.clear()
    r = _get("/media")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert "/static/vendor/chart.umd.min.js" in html
    for ref in ("/static/vendor/chart.umd.min.js",):
        assert _get(ref).status_code == 200, ref
