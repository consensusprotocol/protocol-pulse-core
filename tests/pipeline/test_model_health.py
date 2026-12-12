"""Tests for pipeline/model_health.py (C1-C2)."""
import json
import os
import sys

import pytest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.model_health import (
    record_call, non_empty_json_rate, unhealthy, backend_stats,
    all_backend_stats, WINDOW_SIZE,
)


class TestNonEmptyRate:
    """C1: non-empty JSON rate over rolling window."""

    def test_all_ok(self, tmp_path):
        p = tmp_path / "health.jsonl"
        for _ in range(20):
            record_call("test-backend", "ok_json", 100, str(p))
        rate, n = non_empty_json_rate("test-backend", str(p))
        assert rate == 1.0
        assert n == 20

    def test_half_empty(self, tmp_path):
        p = tmp_path / "health.jsonl"
        for i in range(20):
            status = "ok_json" if i % 2 == 0 else "empty"
            record_call("test-backend", status, 100, str(p))
        rate, n = non_empty_json_rate("test-backend", str(p))
        assert rate == 0.5
        assert n == 20

    def test_rolling_window(self, tmp_path):
        """Only last WINDOW_SIZE calls matter."""
        p = tmp_path / "health.jsonl"
        # 30 bad calls
        for _ in range(30):
            record_call("test-backend", "empty", 100, str(p))
        # 20 good calls
        for _ in range(20):
            record_call("test-backend", "ok_json", 100, str(p))
        rate, n = non_empty_json_rate("test-backend", str(p))
        assert rate == 1.0
        assert n == WINDOW_SIZE

    def test_no_data(self, tmp_path):
        p = tmp_path / "health.jsonl"
        rate, n = non_empty_json_rate("test-backend", str(p))
        assert rate == 1.0
        assert n == 0


class TestUnhealthy:
    """unhealthy() flips at <0.80 with n>=10 and not before."""

    def test_not_unhealthy_below_min_n(self, tmp_path):
        """With fewer than 10 calls, never unhealthy even at 0% rate."""
        p = tmp_path / "health.jsonl"
        for _ in range(9):
            record_call("test-backend", "empty", 100, str(p))
        assert unhealthy("test-backend", str(p)) is False

    def test_unhealthy_at_10_with_low_rate(self, tmp_path):
        """At exactly 10 calls with rate < 0.80, unhealthy."""
        p = tmp_path / "health.jsonl"
        # 7 empty, 3 ok -> 30% rate
        for _ in range(7):
            record_call("test-backend", "empty", 100, str(p))
        for _ in range(3):
            record_call("test-backend", "ok_json", 100, str(p))
        assert unhealthy("test-backend", str(p)) is True

    def test_healthy_at_10_with_good_rate(self, tmp_path):
        """At 10 calls with rate >= 0.80, healthy."""
        p = tmp_path / "health.jsonl"
        # 2 empty, 8 ok -> 80% rate
        for _ in range(2):
            record_call("test-backend", "empty", 100, str(p))
        for _ in range(8):
            record_call("test-backend", "ok_json", 100, str(p))
        assert unhealthy("test-backend", str(p)) is False

    def test_unhealthy_at_exactly_80_percent(self, tmp_path):
        """Rate == 0.80 is NOT unhealthy (threshold is strictly <0.80)."""
        p = tmp_path / "health.jsonl"
        for _ in range(4):
            record_call("test-backend", "empty", 100, str(p))
        for _ in range(16):
            record_call("test-backend", "ok_json", 100, str(p))
        # rate = 16/20 = 0.80
        assert unhealthy("test-backend", str(p)) is False

    def test_unhealthy_at_79_percent(self, tmp_path):
        """Rate 0.79 IS unhealthy (< 0.80 with n >= 10)."""
        p = tmp_path / "health.jsonl"
        # Need n=20 with 15 ok, 5 bad -> 75% (< 80%)
        for _ in range(5):
            record_call("test-backend", "empty", 100, str(p))
        for _ in range(15):
            record_call("test-backend", "ok_json", 100, str(p))
        assert unhealthy("test-backend", str(p)) is True


class TestBackendStats:
    """Test stats aggregation."""

    def test_median_latency(self, tmp_path):
        p = tmp_path / "health.jsonl"
        for lat in [100, 200, 300, 400, 500]:
            record_call("test-backend", "ok_json", lat, str(p))
        s = backend_stats("test-backend", str(p))
        assert s["median_latency_ms"] == 300

    def test_all_backend_stats(self, tmp_path):
        p = tmp_path / "health.jsonl"
        record_call("backend-a", "ok_json", 100, str(p))
        record_call("backend-b", "empty", 200, str(p))
        stats = all_backend_stats(str(p))
        assert "backend-a" in stats
        assert "backend-b" in stats


class TestBinomialBounds:
    """Verify binomial bounds reproduce the required values."""

    def test_0_of_40(self):
        from m1.shadow.stats import binomial_upper_at_zero
        result = binomial_upper_at_zero(40)
        assert abs(result - 0.072158) < 0.0005, f"0/40 upper: {result}"

    def test_0_of_149(self):
        from m1.shadow.stats import binomial_upper_at_zero
        result = binomial_upper_at_zero(149)
        assert abs(result - 0.019905) < 0.0005, f"0/149 upper: {result}"

    def test_0_of_299(self):
        from m1.shadow.stats import binomial_upper_at_zero
        result = binomial_upper_at_zero(299)
        assert abs(result - 0.009969) < 0.0005, f"0/299 upper: {result}"

    def test_7_of_150_lower(self):
        from m1.shadow.stats import binomial_lower
        # 143/150 agreement -> lower bound on agreement rate
        # 7/150 disagreement -> computing lower bound on agreement = 143/150
        result = binomial_lower(143, 150)
        assert abs(result - 0.914137) < 0.005, f"143/150 lower: {result}"
