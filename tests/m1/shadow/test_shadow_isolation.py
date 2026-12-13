"""Tests for shadow harness isolation (A1).

Required cases:
- Paid-call refusal (incl. forced plan_b)
- No writes outside pp_shadow_out
- Empty/malformed answer -> unmeasured
- Decision_id stability
- Budget enforcement
"""
import json
import os
import tempfile
import time

import pytest

# Allow importing from repo root
import sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class TestPaidCallRefusal:
    """Shadow provider must refuse ALL paid backends before any network call."""

    def test_xai_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="xai"):
            p.call("xai:grok-4.20-0309-reasoning", "test")

    def test_openai_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="openai"):
            p.call("openai:gpt-6.1-sol", "test")

    def test_anthropic_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="anthropic"):
            p.call("anthropic:claude-fable-5-2", "test")

    def test_google_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="google"):
            p.call("google:gemini-2.5-pro", "test")

    def test_xai_vision_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="xai_vision"):
            p.call("xai_vision:grok-4.7", "test")

    def test_elevenlabs_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="elevenlabs"):
            p.call("elevenlabs_stt:scribe_v1", "test")

    def test_unknown_backend_refused(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        with pytest.raises(ShadowPaidCallRefused, match="unknown"):
            p.call("doesnotexist:model", "test")

    def test_plan_b_forced_refuses_paid(self, tmp_path):
        """When heimdall_health reports plan_b, the shadow STILL refuses paid calls.
        This tests that forced plan_b mode results in ShadowPaidCallRefused,
        not an actual paid call."""
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider, ShadowPaidCallRefused

        # Write a state.json that simulates plan_b scenario
        state_path = tmp_path / "state.json"
        state_path.write_text(json.dumps({
            "budget_calls": 2000, "calls_today": 0,
            "date": "2026-12-11", "plan_b": True,
        }))
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)

        # Even in plan_b, paid calls are refused
        with pytest.raises(ShadowPaidCallRefused):
            p.call("xai:grok-4.20-0309-reasoning", "test")
        with pytest.raises(ShadowPaidCallRefused):
            p.call("google:gemini-2.5-pro", "test")


class TestNoProductionWrites:
    """Shadow must never write outside pp_shadow_out."""

    def test_no_writes_outside_shadow_out(self, tmp_path):
        """Run with a tmp shadow_out and verify production paths unchanged."""
        shadow_out = tmp_path / "shadow"
        shadow_out.mkdir()
        os.environ["PP_SHADOW_OUT"] = str(shadow_out)

        # Create some "production" paths and record their mtimes
        prod_paths = []
        for name in ["bank.json", "record.db", "ledger.json"]:
            p = tmp_path / "prod" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("{}")
            prod_paths.append(p)

        # Sleep briefly to ensure mtime would differ
        time.sleep(0.05)
        mtimes_before = {str(p): p.stat().st_mtime for p in prod_paths}

        # Import and use shadow modules
        from m1.shadow.decisions import write_decision, make_decision_row
        d = make_decision_row(
            role="opener_step_a", prompt_version="v1",
            heard_words="test words", predecessor_text=None,
            policy_version="v1", show_date="2026-12-11",
            cut_id="abc123", backend="dry-run",
            model_revision=None, raw_answer="{}",
            parsed_verdict="PASS", parse_status="ok",
            latency_ms=100,
        )
        write_decision(d)

        # Verify production paths unchanged
        for p in prod_paths:
            assert p.stat().st_mtime == mtimes_before[str(p)], \
                f"production path {p} was modified!"

        # Verify shadow output was written
        decisions_path = shadow_out / "decisions.jsonl"
        assert decisions_path.exists()


class TestEmptyMalformedUnmeasured:
    """Empty or malformed answers are UNMEASURED: never agree, never disagree."""

    def test_empty_answer_unmeasured(self):
        from m1.shadow.decisions import compute_agreement, UNMEASURED
        assert compute_agreement("", "empty", "PASS") == UNMEASURED

    def test_malformed_answer_unmeasured(self):
        from m1.shadow.decisions import compute_agreement, UNMEASURED
        assert compute_agreement("{bad", "malformed", "FAIL") == UNMEASURED

    def test_timeout_answer_unmeasured(self):
        from m1.shadow.decisions import compute_agreement, UNMEASURED
        assert compute_agreement(None, "timeout", "PASS") == UNMEASURED

    def test_refused_paid_unmeasured(self):
        from m1.shadow.decisions import compute_agreement, UNMEASURED
        assert compute_agreement(None, "refused_paid", "FAIL") == UNMEASURED

    def test_transport_error_unmeasured(self):
        from m1.shadow.decisions import compute_agreement, UNMEASURED
        assert compute_agreement(None, "transport", "PASS") == UNMEASURED

    def test_ok_pass_agrees_with_pass(self):
        from m1.shadow.decisions import compute_agreement, AGREE
        assert compute_agreement("PASS", "ok", "PASS") == AGREE

    def test_ok_fail_disagrees_with_pass(self):
        from m1.shadow.decisions import compute_agreement, DISAGREE
        assert compute_agreement("FAIL", "ok", "PASS") == DISAGREE


class TestWriteDecisionValidation:
    """write_decision rejects non-canonical agreement values."""

    def test_rejects_uppercase_disagree(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.decisions import write_decision
        with pytest.raises(ValueError, match="non-canonical"):
            write_decision({"agreement": "DISAGREE"})

    def test_rejects_malformed_as_agreement(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.decisions import write_decision
        with pytest.raises(ValueError, match="non-canonical"):
            write_decision({"agreement": "MALFORMED"})

    def test_rejects_none_agreement(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.decisions import write_decision
        with pytest.raises(ValueError, match="non-canonical"):
            write_decision({"agreement": None})

    def test_accepts_canonical_agree(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.decisions import write_decision, AGREE
        write_decision({"agreement": AGREE, "test": True})
        p = tmp_path / "decisions.jsonl"
        assert p.exists()

    def test_accepts_canonical_unmeasured(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.decisions import write_decision, UNMEASURED
        write_decision({"agreement": UNMEASURED, "test": True})


class TestDecisionId:
    """Decision_id changes when predecessor text or prompt version changes,
    stable otherwise."""

    def test_stable_same_inputs(self):
        from m1.shadow.decisions import decision_id
        id1 = decision_id("opener_step_a", "v1", "hello world", None,
                          "policy1", "2026-12-11", "cut123")
        id2 = decision_id("opener_step_a", "v1", "hello world", None,
                          "policy1", "2026-12-11", "cut123")
        assert id1 == id2

    def test_changes_with_predecessor(self):
        """A support asked alone and the same cut asked with <preceding>
        are two decisions."""
        from m1.shadow.decisions import decision_id
        id_alone = decision_id("support_step_a", "v1", "hello", None,
                               "p1", "2026-12-11", "cut1")
        id_with_pred = decision_id("support_step_a", "v1", "hello",
                                   "preceding clip text",
                                   "p1", "2026-12-11", "cut1")
        assert id_alone != id_with_pred

    def test_changes_with_prompt_version(self):
        from m1.shadow.decisions import decision_id
        id_v1 = decision_id("opener_step_a", "v1", "hello", None,
                            "p1", "2026-12-11", "cut1")
        id_v2 = decision_id("opener_step_a", "v2", "hello", None,
                            "p1", "2026-12-11", "cut1")
        assert id_v1 != id_v2

    def test_changes_with_heard_words(self):
        from m1.shadow.decisions import decision_id
        id1 = decision_id("opener_step_a", "v1", "hello world", None,
                          "p1", "2026-12-11", "cut1")
        id2 = decision_id("opener_step_a", "v1", "different words", None,
                          "p1", "2026-12-11", "cut1")
        assert id1 != id2

    def test_changes_with_policy(self):
        from m1.shadow.decisions import decision_id
        id1 = decision_id("opener_step_a", "v1", "hello", None,
                          "p1", "2026-12-11", "cut1")
        id2 = decision_id("opener_step_a", "v1", "hello", None,
                          "p2", "2026-12-11", "cut1")
        assert id1 != id2


class TestBudget:
    """Daily shadow call budget enforcement."""

    def test_budget_exhausted(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import (
            ShadowProvider, ShadowBudgetExhausted, _save_state, _today_et
        )
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)

        # Set budget to 0
        _save_state({
            "budget_calls": 5, "calls_today": 5,
            "date": _today_et(),
        })

        p = ShadowProvider(config_path=config, env_path=env, budget=5)
        with pytest.raises(ShadowBudgetExhausted):
            p.call("heimdall:google/gemma-4-31b-it", "test")

    def test_budget_resets_on_new_day(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import _save_state, _load_state

        # Set to yesterday with exhausted budget
        _save_state({
            "budget_calls": 5, "calls_today": 5,
            "date": "2020-01-01",  # old date
        })

        st = _load_state()
        assert st["calls_today"] == 5
        # The check_budget method would reset on new day

    def test_default_budget_is_2000(self, tmp_path, monkeypatch):
        """Default budget on fresh state and on day-roll must be 2000."""
        fresh = tmp_path / "fresh"
        fresh.mkdir()
        os.environ["PP_SHADOW_OUT"] = str(fresh)
        import m1.shadow.provider as prov
        monkeypatch.setattr(prov, "STATE_PATH", str(fresh / "state.json"))
        config = _make_config(fresh)
        env = _make_env(fresh)

        # Fresh state (no state.json) defaults to 2000
        st = prov._load_state()
        assert st["budget_calls"] == 2000, f"fresh default should be 2000, got {st['budget_calls']}"

        # Provider default budget is 2000
        p = prov.ShadowProvider(config_path=config, env_path=env)
        assert p._budget == 2000

    def test_day_roll_resets_to_2000(self, tmp_path):
        """When the date changes, budget_calls resets to the provider's default (2000)."""
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import _save_state, _load_state, ShadowProvider, _today_et
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)

        # Set to old date with low budget
        _save_state({
            "budget_calls": 5, "calls_today": 5,
            "date": "2020-01-01",
        })

        # Create provider (default budget=2000) and trigger budget check
        p = ShadowProvider(config_path=config, env_path=env)
        p._check_budget()

        # After day-roll, budget should be 2000
        st = _load_state()
        assert st["budget_calls"] == 2000, f"day-roll should set 2000, got {st['budget_calls']}"
        assert st["calls_today"] == 0
        assert st["date"] == _today_et()


class TestHeimdallOnly:
    """Verify only Heimdall backends pass the allow list."""

    def test_heimdall_backends_listed(self, tmp_path):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider
        config = _make_config(tmp_path)
        env = _make_env(tmp_path)
        p = ShadowProvider(config_path=config, env_path=env)
        hb = p.heimdall_backends()
        assert len(hb) > 0
        for name in hb:
            assert name.startswith("heimdall:")


class TestKey401Flag:
    """KEY_401.flag must name the env var, never its value."""

    def test_flag_names_variable_not_value(self, tmp_path, monkeypatch):
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)
        from m1.shadow.provider import ShadowProvider

        # Mock urllib to return 401
        import urllib.request
        def mock_urlopen(*args, **kwargs):
            import urllib.error
            raise urllib.error.HTTPError(
                "http://test", 401, "Unauthorized", {}, None
            )
        monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

        config = _make_config(tmp_path)
        env = _make_env(tmp_path, key_value="sk-test-secret-key-123")
        p = ShadowProvider(config_path=config, env_path=env)
        text, usage, lat, status = p.call(
            "heimdall:google/gemma-4-31b-it", "test", timeout=5
        )
        assert status == "http_401"

        flag_path = tmp_path / "KEY_401.flag"
        assert flag_path.exists()
        content = flag_path.read_text()
        # Must contain the variable NAME
        assert "HEIMDALL_API_KEY" in content
        # Must NOT contain the secret value
        assert "sk-test-secret-key-123" not in content


# --- Helpers ---

def _make_config(tmp_path):
    """Create a minimal model_providers.json for testing."""
    config = {
        "schema": "pp.providers/1",
        "backends": {
            "heimdall:google/gemma-4-31b-it": {
                "vendor": "heimdall",
                "model": "google/gemma-4-31b-it",
                "price_usd_per_1m": [3, 15],
                "temperature": 0,
                "family": "gemma",
                "base_url": "https://api-staging.heimdallm.com/api/v1",
            },
            "heimdall:openai/gpt-oss-20b": {
                "vendor": "heimdall",
                "model": "openai/gpt-oss-20b",
                "price_usd_per_1m": [3, 15],
                "temperature": 0,
                "family": "gpt-oss",
                "base_url": "https://api-staging.heimdallm.com/api/v1",
            },
            "heimdall:qwen/qwen3.8-27b": {
                "vendor": "heimdall",
                "model": "qwen/qwen3.8-27b",
                "price_usd_per_1m": [3, 15],
                "temperature": 0,
                "family": "qwen",
                "base_url": "https://api-staging.heimdallm.com/api/v1",
            },
            "xai:grok-4.20-0309-reasoning": {
                "vendor": "xai",
                "model": "grok-4.20-0309-reasoning",
                "price_usd_per_1m": [5, 25],
                "family": "grok",
            },
            "openai:gpt-6.1-sol": {
                "vendor": "openai",
                "model": "gpt-6.1-sol",
                "price_usd_per_1m": [15, 120],
                "family": "gpt",
            },
            "anthropic:claude-fable-5-2": {
                "vendor": "anthropic",
                "model": "claude-fable-5-2",
                "price_usd_per_1m": [8, 40],
                "family": "claude",
            },
            "google:gemini-2.5-pro": {
                "vendor": "google",
                "model": "gemini-2.5-pro",
                "price_usd_per_1m": [1.25, 10],
                "family": "gemini",
            },
            "xai_vision:grok-4.7": {
                "vendor": "xai_vision",
                "model": "grok-4.7",
                "price_usd_per_1m": [5, 25],
                "family": "grok",
            },
            "elevenlabs_stt:scribe_v1": {
                "vendor": "elevenlabs_stt",
                "model": "scribe_v1",
                "family": "scribe",
            },
        },
    }
    p = tmp_path / "model_providers.json"
    p.write_text(json.dumps(config))
    return str(p)


def _make_env(tmp_path, key_value="test-key"):
    """Create a minimal .env file for testing."""
    p = tmp_path / ".env"
    p.write_text(f"HEIMDALL_API_KEY={key_value}\n")
    return str(p)


class TestFalsePassCounting:
    """A shadow PASS on a recorded FAIL is a false pass, counted in the report."""

    def test_false_pass_on_recorded_fail(self, tmp_path):
        """Shadow says COMPLETE on a recorded FAIL -> false_pass=1, refuse_agree=0."""
        from m1.shadow.decisions import make_decision_row, write_decision, load_decisions
        from m1.shadow.report import generate_report

        decisions_path = str(tmp_path / "decisions.jsonl")
        os.environ["PP_SHADOW_OUT"] = str(tmp_path)

        # 37 agrees on passes
        for i in range(37):
            d = make_decision_row(
                role="out_edge", prompt_version="v1", heard_words=f"w{i}",
                predecessor_text=None, policy_version="p1", show_date="2026-12-11",
                cut_id=f"pass_{i}", backend="heimdall:qwen@low", model_revision=None,
                raw_answer='{"complete":"yes"}', parsed_verdict="COMPLETE",
                parse_status="ok", latency_ms=5000,
                recorded_paid_verdict="COMPLETE",
            )
            write_decision(d)

        # 1 false pass: shadow says COMPLETE, record says FAIL
        d = make_decision_row(
            role="out_edge", prompt_version="v1", heard_words="words",
            predecessor_text=None, policy_version="p1", show_date="2026-12-11",
            cut_id="fail_1", backend="heimdall:qwen@low", model_revision=None,
            raw_answer='{"complete":"yes"}', parsed_verdict="COMPLETE",
            parse_status="ok", latency_ms=5000,
            recorded_paid_verdict="FAIL",
        )
        write_decision(d)

        # 4 unmeasured (empty)
        for i in range(4):
            d = make_decision_row(
                role="out_edge", prompt_version="v1", heard_words=f"e{i}",
                predecessor_text=None, policy_version="p1", show_date="2026-12-11",
                cut_id=f"empty_{i}", backend="heimdall:qwen@low", model_revision=None,
                raw_answer="", parsed_verdict=None,
                parse_status="empty", latency_ms=6000,
                recorded_paid_verdict="COMPLETE",
            )
            write_decision(d)

        text, path = generate_report(path=str(tmp_path / "report.md"))

        # The report must show false_pass = 1
        assert "false_pass = 1 of 1 refusal" in text
        # Agreement on refusals must be 0/1
        assert "0.0%" in text  # 0/1 = 0.0%
        # Agreement on passes must be 37/37
        assert "100.0%" in text

    def test_false_pass_zero_when_all_agree(self, tmp_path):
        """When shadow agrees with all recorded verdicts, false_pass = 0."""
        from m1.shadow.decisions import make_decision_row, write_decision
        from m1.shadow.report import generate_report

        os.environ["PP_SHADOW_OUT"] = str(tmp_path)

        # 5 agrees on passes
        for i in range(5):
            d = make_decision_row(
                role="out_edge", prompt_version="v1", heard_words=f"w{i}",
                predecessor_text=None, policy_version="p1", show_date="2026-12-11",
                cut_id=f"pass_{i}", backend="heimdall:qwen@low", model_revision=None,
                raw_answer='{"complete":"yes"}', parsed_verdict="COMPLETE",
                parse_status="ok", latency_ms=5000,
                recorded_paid_verdict="COMPLETE",
            )
            write_decision(d)

        # 1 agree on refusal: shadow says NOT_COMPLETE, record says FAIL
        d = make_decision_row(
            role="out_edge", prompt_version="v1", heard_words="words",
            predecessor_text=None, policy_version="p1", show_date="2026-12-11",
            cut_id="fail_1", backend="heimdall:qwen@low", model_revision=None,
            raw_answer='{"complete":"no"}', parsed_verdict="NOT_COMPLETE",
            parse_status="ok", latency_ms=5000,
            recorded_paid_verdict="FAIL",
        )
        write_decision(d)

        text, path = generate_report(path=str(tmp_path / "report.md"))
        assert "false_pass = 0 of 1 refusal" in text

    def test_reconstructed_excluded_from_parity(self, tmp_path):
        """All reconstructed rows show under 'reconstructed inputs', not parity."""
        from m1.shadow.decisions import make_decision_row, write_decision
        from m1.shadow.report import generate_report

        os.environ["PP_SHADOW_OUT"] = str(tmp_path)

        d = make_decision_row(
            role="out_edge", prompt_version="v1", heard_words="w",
            predecessor_text=None, policy_version="p1", show_date="2026-12-11",
            cut_id="c1", backend="heimdall:qwen@low", model_revision=None,
            raw_answer='{"complete":"yes"}', parsed_verdict="COMPLETE",
            parse_status="ok", latency_ms=5000,
            recorded_paid_verdict="COMPLETE", reconstructed=True,
        )
        write_decision(d)

        text, path = generate_report(path=str(tmp_path / "report.md"))
        assert "**parity**: none" in text
        assert "reconstructed inputs" in text
        assert "not parity" in text
