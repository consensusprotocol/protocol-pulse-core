"""STEP 2, FRESHNESS (the owner, 2 Dec 2026: clips up to 72 h, each shipped clip's age recorded). ONE setting, PP_WINDOW_H
(default 12 h, at most 72 h), read by package_pin.window_h() for the seal's window_problems, the builder's pool rule
(package.expired) and, through the same module, the render's check_pin_only / run_fresh admissions.
Must-fail: a 73 h clip refuses at 72 h. Must-pass: a 71 h clip at 72 h. The default stays 12 h."""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import package
import package_pin as PP
import ledger_build as LB

NOW = datetime(2026, 12, 2, 18, 0, 0, tzinfo=timezone.utc)


def seg(age_h, vid="aaaaaaaaaaa"):
    return {"video_id": vid, "source_published_at": (NOW - timedelta(hours=age_h)).strftime("%Y-%m-%dT%H:%M:%SZ")}


class TheOneSetting(unittest.TestCase):
    def test_unset_or_empty_is_the_default_12h(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(PP.WINDOW_ENV, None)
            self.assertEqual(PP.window_h(), 12.0)
            os.environ[PP.WINDOW_ENV] = "  "
            self.assertEqual(PP.window_h(), 12.0)

    def test_a_value_inside_the_bound_is_used(self):
        for v, want in (("72", 72.0), ("24", 24.0), ("0.5", 0.5)):
            with mock.patch.dict(os.environ, {PP.WINDOW_ENV: v}):
                self.assertEqual(PP.window_h(), want)

    def test_anything_else_fails_closed(self):
        for v in ("72.01", "73", "0", "-1", "abc", "nan", "inf"):
            with mock.patch.dict(os.environ, {PP.WINDOW_ENV: v}), self.assertRaises(ValueError, msg=v):
                PP.window_h()

    def test_the_bound_is_the_owners_72h_and_the_adapters_too(self):
        self.assertEqual(PP.WINDOW_MAX_H, 72.0)
        self.assertEqual(LB.EXPIRY_MAX_H, PP.WINDOW_MAX_H)


class TheSealsWindow(unittest.TestCase):
    def test_must_fail_a_73h_clip_refuses_at_72h(self):
        with mock.patch.dict(os.environ, {PP.WINDOW_ENV: "72"}):
            p = PP.window_problems([seg(73.0)], NOW)
        self.assertEqual(len(p), 1)
        self.assertIn("73.0 h before the render clock (over 72 h): expired", p[0])

    def test_must_pass_a_71h_clip_at_72h(self):
        with mock.patch.dict(os.environ, {PP.WINDOW_ENV: "72"}):
            self.assertEqual(PP.window_problems([seg(71.0), seg(0.2)], NOW), [])

    def test_the_default_still_refuses_13h(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(PP.WINDOW_ENV, None)
            p = PP.window_problems([seg(13.0)], NOW)
        self.assertEqual(len(p), 1)
        self.assertIn("(over 12 h): expired", p[0])

    def test_an_unreadable_setting_raises_at_the_check(self):
        with mock.patch.dict(os.environ, {PP.WINDOW_ENV: "96"}), self.assertRaises(ValueError):
            PP.window_problems([seg(1.0)], NOW)

    def test_age_hours(self):
        self.assertAlmostEqual(PP.age_hours(seg(30.0), NOW), 30.0, places=3)
        self.assertIsNone(PP.age_hours({"source_published_at": "2026-12-01T10:00:00"}, NOW))   # no zone
        self.assertIsNone(PP.age_hours({"source_published_at": None}, NOW))


class TheBuildersPoolRule(unittest.TestCase):
    def test_expired_follows_the_setting(self):
        m = {"published_at": (NOW - timedelta(hours=50)).isoformat()}
        with mock.patch.dict(os.environ, {PP.WINDOW_ENV: "72"}):
            self.assertFalse(package.expired(m, NOW))
        with mock.patch.dict(os.environ, {PP.WINDOW_ENV: "48"}):
            self.assertTrue(package.expired(m, NOW))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(PP.WINDOW_ENV, None)
            self.assertTrue(package.expired(m, NOW))


class TheAgeIsSealed(unittest.TestCase):
    """The age of each shipped clip rides on its segment as age_h_at_seal, inside the seal (SEALED_LATER): changing it
    changes package_sha256; a pin without it seals exactly as before."""

    def base(self):
        segs = [{"video_id": "aaaaaaaaaaa", "start": 1.0, "end": 9.0, "approved_text": "one two three.",
                 "transcript_sha256": "x" * 64}]
        return segs, {"intro": None, "bridges": []}

    def test_age_enters_the_seal_only_when_present(self):
        segs, vo = self.base()
        before = PP.seal(segs, vo, "s", "t", "c", {})
        aged = [dict(segs[0], age_h_at_seal=30.12)]
        self.assertNotEqual(PP.seal(aged, vo, "s", "t", "c", {}), before)
        self.assertNotEqual(PP.seal(aged, vo, "s", "t", "c", {}),
                            PP.seal([dict(segs[0], age_h_at_seal=31.0)], vo, "s", "t", "c", {}))
        self.assertEqual(PP.seal(segs, vo, "s", "t", "c", {}), before)
        self.assertIn("age_h_at_seal", PP.SEALED_LATER)


STUB_LEDGER = '''
from datetime import datetime, timedelta, timezone

def _aware(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else None
    except (TypeError, ValueError):
        return None

def expiry(l):                                    # the adapter's own rule: publish time + 12 h
    t = _aware(l.get("published_at"))
    return None if t is None else t + timedelta(hours=12)

def best_unused_moments(path, since, now=None, delivered_ids=(), store_root=None, horizon_h=12, limit=None):
    out, rep = [], {"excluded": {}}
    for age in (5, 30, 71, 73):
        l = {"moment_id": f"m{age}", "published_at": (now - timedelta(hours=age)).isoformat()}
        if now >= expiry(l):
            rep["excluded"]["expired"] = rep["excluded"].get("expired", 0) + 1
        else:
            out.append(l)
    return out, rep
'''


class TheAdaptersExpiry(unittest.TestCase):
    """ledger_build.rows(expiry_h=...) replaces ONLY the adapter's expiry(), inside its own process; a stub adapter
    (its real 12 h rule, four moments 5 / 30 / 71 / 73 h old) shows the effect without touching pp-ingest."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="m1_ingest_")
        d = os.path.join(self.root, "pipeline", "ingest")
        os.makedirs(d)
        for p in (os.path.join(self.root, "pipeline", "__init__.py"), os.path.join(d, "__init__.py")):
            open(p, "w").close()
        with open(os.path.join(d, "ledger.py"), "w") as f:
            f.write(textwrap.dedent(STUB_LEDGER))

    def ids(self, **kw):
        rows, rep = LB.rows(NOW - timedelta(days=5), NOW, ingest_root=self.root, horizon_h=72, **kw)
        return sorted(r["moment_id"] for r in rows), rep

    def test_without_it_the_adapter_keeps_its_12h(self):
        ids, rep = self.ids()
        self.assertEqual(ids, ["m5"])
        self.assertNotIn("expiry_h_in_force", rep)

    def test_with_72h_the_73h_moment_is_still_expired(self):
        ids, rep = self.ids(expiry_h=72.0)
        self.assertEqual(ids, ["m30", "m5", "m71"])
        self.assertEqual(rep["expiry_h_in_force"], 72.0)

    def test_a_value_outside_the_bound_is_refused_before_any_read(self):
        for bad in (0, 72.5, 96, -1, True, "72"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.ids(expiry_h=bad)


if __name__ == "__main__":
    unittest.main()
