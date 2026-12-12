"""m1/shadow/report.py — shadow report generator (A6, A7).

Generates reports/SHADOW_<YYYYMMDD>.md from decision data.
"""
import json
import os
import datetime

from m1.shadow.decisions import load_decisions, AGREE, DISAGREE, UNMEASURED
from m1.shadow.stats import (
    binomial_upper_at_zero, binomial_upper, binomial_lower,
)

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
REPORTS_DIR = os.path.join(SHADOW_OUT, "reports")
BANK_JSON = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "m1", "bank", "BANK.json"
)

# Pair rule (A5): candidate families
PAIR_FAMILIES = {
    "gemma-4-31b-it": "gemma",
    "gpt-oss-20b": "gpt-oss",
    "mimo": "mimo",
    "nemotron": "nemotron",
}
# qwen and qwen-low are one family, diagnostic only
QWEN_FAMILY = "qwen"

# Failed builds for counterfactual (A7)
FAILED_BUILDS = [196, 201, 203, 204, 206, 207, 210]


def _today_str():
    utc = datetime.datetime.now(datetime.timezone.utc)
    et = utc - datetime.timedelta(hours=5)
    return et.strftime("%Y%m%d")


def _bound_str(k, n, alpha=0.05):
    """Format binomial bounds as a string."""
    if n == 0:
        return "n=0"
    rate = k / n
    if k == 0:
        upper = binomial_upper_at_zero(n, alpha)
        return f"{rate:.1%} (upper {upper:.4%})"
    lower = binomial_lower(k, n, alpha)
    upper = binomial_upper(k, n, alpha)
    return f"{rate:.1%} (lower {lower:.4%}, upper {upper:.4%})"


def generate_report(decisions=None, path=None):
    """Generate SHADOW_<YYYYMMDD>.md report.

    Returns the report text and the path it was written to.
    """
    if decisions is None:
        decisions = load_decisions()

    date_str = _today_str()
    if path is None:
        os.makedirs(REPORTS_DIR, exist_ok=True)
        path = os.path.join(REPORTS_DIR, f"SHADOW_{date_str}.md")

    lines = []
    lines.append(f"# Shadow Calibration Log — {date_str}")
    lines.append("")
    lines.append("**This is a calibration log, not a flip gate.**")
    lines.append("")
    lines.append("Flip bar: CONSENSUS.md section 2.3 — pilot of 100 per check; "
                 "integrity checks 0 false passes in 299 human refusals; "
                 "taste checks 2% bar and blind preference.")
    lines.append("")

    # Separate sources
    replay_decisions = [d for d in decisions if d.get("source") != "from_caches"]
    cache_decisions = [d for d in decisions if d.get("source") == "from_caches"]

    # Per role and per model stats (replay/reconstructed only)
    lines.append("## Per Role (replay)")
    lines.append("")

    by_role = {}
    for d in replay_decisions:
        role = d.get("role", "unknown")
        by_role.setdefault(role, []).append(d)

    for role in sorted(by_role.keys()):
        ds = by_role[role]
        lines.append(f"### {role}")
        lines.append("")
        n = len(ds)
        non_empty = sum(1 for d in ds if d.get("parse_status") == "ok")
        agree = sum(1 for d in ds if d.get("agreement") == AGREE)
        disagree = sum(1 for d in ds if d.get("agreement") == DISAGREE)
        unmeasured = sum(1 for d in ds if d.get("agreement") == UNMEASURED)
        reconstructed = sum(1 for d in ds if d.get("reconstructed"))
        parity = [d for d in ds if not d.get("reconstructed")]

        # Separate pass/refuse agreement (all measured, including reconstructed)
        _PASS_VERDICTS = ("PASS", "PASS_BY_RULING", "COMPLETE")
        _REFUSE_VERDICTS = ("FAIL", "REFUSE", "REFUSED", "HOLD", "NOT_COMPLETE")

        pass_agree = sum(1 for d in ds if d.get("agreement") == AGREE
                         and (d.get("recorded_paid_verdict") or "").upper()
                         in _PASS_VERDICTS)
        pass_total = sum(1 for d in ds if (d.get("recorded_paid_verdict") or "").upper()
                         in _PASS_VERDICTS
                         and d.get("agreement") != UNMEASURED)
        refuse_agree = sum(1 for d in ds if d.get("agreement") == AGREE
                           and (d.get("recorded_paid_verdict") or "").upper()
                           in _REFUSE_VERDICTS)
        refuse_total = sum(1 for d in ds if (d.get("recorded_paid_verdict") or "").upper()
                           in _REFUSE_VERDICTS
                           and d.get("agreement") != UNMEASURED)
        # False passes: shadow said PASS on a recorded REFUSE
        false_pass = sum(1 for d in ds if d.get("agreement") == DISAGREE
                         and (d.get("recorded_paid_verdict") or "").upper()
                         in _REFUSE_VERDICTS)

        latencies = [d.get("latency_ms", 0) for d in ds if d.get("latency_ms")]
        median_lat = sorted(latencies)[len(latencies) // 2] if latencies else 0

        channels = set(d.get("recorded_variant", "")[:8] for d in ds if d.get("recorded_variant"))

        lines.append(f"- n = {n}")
        lines.append(f"- non-empty rate = {non_empty}/{n} = {non_empty/n:.1%}" if n else "- n = 0")

        # Parity section (non-reconstructed only)
        if parity:
            p_agree = sum(1 for d in parity if d.get("agreement") == AGREE)
            p_disagree = sum(1 for d in parity if d.get("agreement") == DISAGREE)
            p_pass_agree = sum(1 for d in parity if d.get("agreement") == AGREE
                               and (d.get("recorded_paid_verdict") or "").upper()
                               in _PASS_VERDICTS)
            p_pass_total = sum(1 for d in parity if (d.get("recorded_paid_verdict") or "").upper()
                               in _PASS_VERDICTS
                               and d.get("agreement") != UNMEASURED)
            p_refuse_agree = sum(1 for d in parity if d.get("agreement") == AGREE
                                 and (d.get("recorded_paid_verdict") or "").upper()
                                 in _REFUSE_VERDICTS)
            p_refuse_total = sum(1 for d in parity if (d.get("recorded_paid_verdict") or "").upper()
                                 in _REFUSE_VERDICTS
                                 and d.get("agreement") != UNMEASURED)
            lines.append(f"- **parity** (non-reconstructed): n={len(parity)}, "
                         f"agree={p_agree}, disagree={p_disagree}")
            p_false_pass = sum(1 for d in parity if d.get("agreement") == DISAGREE
                               and (d.get("recorded_paid_verdict") or "").upper()
                               in _REFUSE_VERDICTS)
            lines.append(f"  - passes: {_bound_str(p_pass_agree, p_pass_total)}")
            lines.append(f"  - refusals: {_bound_str(p_refuse_agree, p_refuse_total)}")
            lines.append(f"  - false_pass = {p_false_pass} of {p_refuse_total} refusal(s)"
                         + (f" ({_bound_str(p_false_pass, p_refuse_total)})"
                            if p_refuse_total > 0 else ""))
        else:
            lines.append(f"- **parity**: none (all {reconstructed} rows are reconstructed — "
                         f"the model did not see what the recorded checker saw)")

        # Reconstructed inputs section
        if reconstructed:
            lines.append(f"- **reconstructed inputs** (not parity; the model did not see "
                         f"what the recorded checker saw): n={reconstructed}")
            lines.append(f"  - agreement on passes: {_bound_str(pass_agree, pass_total)}")
            lines.append(f"  - agreement on refusals: {_bound_str(refuse_agree, refuse_total)}")
            lines.append(f"  - false_pass = {false_pass} of {refuse_total} refusal(s)"
                         + (f" ({_bound_str(false_pass, refuse_total)})"
                            if refuse_total > 0 else ""))

        lines.append(f"- disagree = {disagree}, unmeasured = {unmeasured}")
        lines.append(f"- median latency: {median_lat:.0f} ms")
        lines.append(f"- channels: {len(channels)}")
        lines.append("")

    # Per model stats (replay only)
    lines.append("## Per Model (replay)")
    lines.append("")
    by_model = {}
    for d in replay_decisions:
        backend = d.get("backend", "unknown")
        by_model.setdefault(backend, []).append(d)

    for model in sorted(by_model.keys()):
        ds = by_model[model]
        n = len(ds)
        non_empty = sum(1 for d in ds if d.get("parse_status") == "ok")
        agree = sum(1 for d in ds if d.get("agreement") == AGREE)
        disagree = sum(1 for d in ds if d.get("agreement") == DISAGREE)
        lines.append(f"### {model}")
        lines.append(f"- n = {n}, non-empty = {non_empty}/{n}")
        lines.append(f"- agree = {agree}, disagree = {disagree}")
        lines.append("")

    # From-caches section
    if cache_decisions:
        lines.append("## From Caches (source=from_caches)")
        lines.append("")
        lines.append("Rows read from screen_*/caches. These are the production rater's "
                     "own answers, not shadow re-asks.")
        lines.append("")
        cache_by_role = {}
        for d in cache_decisions:
            cache_by_role.setdefault(d.get("role", "?"), []).append(d)
        for role in sorted(cache_by_role):
            ds = cache_by_role[role]
            n = len(ds)
            ok = sum(1 for d in ds if d.get("parse_status") == "ok")
            by_be = {}
            for d in ds:
                by_be.setdefault(d.get("backend", "?"), []).append(d)
            be_str = ", ".join(f"{b}: {len(v)}" for b, v in sorted(by_be.items()))
            lines.append(f"- **{role}**: n={n}, parsed={ok} ({be_str})")
        lines.append("")

    # Pair table (A5)
    lines.append("## Pair Table (A5)")
    lines.append("")
    lines.append("Note: pipeline/package.py second_pass_of rejects two Heimdall "
                 "models as one vendor — this rule is NOT changed here.")
    lines.append("")
    lines.append("| Family A | Family B | both_pass | both_refuse | split | unmeasured |")
    lines.append("|---|---|---|---|---|---|")
    _add_pair_table(lines, replay_decisions)
    lines.append("")

    # Hook bar shadow — approved openers
    _add_hook_shadow(lines)

    # Supply metrics (A6, section 2.4)
    lines.append("## Supply")
    lines.append("")
    _add_supply_metrics(lines)
    lines.append("")

    # Content signals (C3)
    lines.append("## Content Signals (C3)")
    lines.append("")
    lines.append("- Age of newest story file: (check on replay)")
    lines.append("- Median publish age of moments in BANK.json: (check on replay)")
    lines.append("- First funnel stage with zero count: (check on replay)")
    lines.append("")

    # Counterfactual stub (A7)
    lines.append("## Counterfactual Stub (A7)")
    lines.append("")
    lines.append("Failed builds and their refusing gates:")
    lines.append("")
    lines.append("| build | gate | cut_ids | codes |")
    lines.append("|---|---|---|---|")
    _add_counterfactual(lines)
    lines.append("")

    # Write
    text = "\n".join(lines)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return text, path


def _add_hook_shadow(lines):
    """Add hook bar shadow results for approved openers."""
    results_path = os.path.join(SHADOW_OUT, "hook_shadow_results.json")
    if not os.path.exists(results_path):
        return
    try:
        with open(results_path) as f:
            results = json.load(f)
    except (json.JSONDecodeError, OSError):
        return
    if not results:
        return

    lines.append("## Hook Bar Shadow — Approved Openers")
    lines.append("")
    lines.append("Floors: scroll >= 3, alone >= 4, setup >= 3 (hook_calibration.json)")
    lines.append("Three asks per model (seeds 7, 11, 13).")
    lines.append("")

    for opener in results:
        cut_id = opener.get("cut_id", "?")[:12]
        channel = opener.get("channel", "?")
        build = opener.get("build", "?")
        grok = opener.get("grok_scores", {})

        lines.append(f"### {channel} (build {build}) — {cut_id}...")
        lines.append("")
        grok_str = (f"scroll={grok.get('scroll')}, alone={grok.get('alone')}, "
                     f"setup={grok.get('setup')}")
        lines.append(f"**Grok (recorded):** {grok_str}")
        lines.append("")
        lines.append("| Model | scroll | alone | setup | pass | spread |")
        lines.append("|---|---|---|---|---|---|")

        for backend, model_data in opener.get("models", {}).items():
            model_short = backend.split("/")[-1] if "/" in backend else backend
            asks = model_data.get("asks", [])
            valid = [a for a in asks if a is not None]
            if not valid:
                lines.append(f"| {model_short} | — | — | — | 0/3 | — |")
                continue
            for axis in ("scroll", "alone", "setup"):
                vals = [a[axis] for a in valid if a.get(axis) is not None]
                if not vals:
                    continue
            # Compute per-axis stats
            s_vals = [a["scroll"] for a in valid if a.get("scroll") is not None]
            a_vals = [a["alone"] for a in valid if a.get("alone") is not None]
            u_vals = [a["setup"] for a in valid if a.get("setup") is not None]
            passes = sum(1 for a in valid if a.get("clears_floor"))
            s_mean = sum(s_vals) / len(s_vals) if s_vals else 0
            a_mean = sum(a_vals) / len(a_vals) if a_vals else 0
            u_mean = sum(u_vals) / len(u_vals) if u_vals else 0
            s_spread = max(s_vals) - min(s_vals) if s_vals else 0
            a_spread = max(a_vals) - min(a_vals) if a_vals else 0
            u_spread = max(u_vals) - min(u_vals) if u_vals else 0
            max_spread = max(s_spread, a_spread, u_spread)
            lines.append(f"| {model_short} | {s_mean:.1f}±{s_spread} | "
                         f"{a_mean:.1f}±{a_spread} | {u_mean:.1f}±{u_spread} | "
                         f"{passes}/{len(valid)} | {max_spread} |")

        lines.append("")


def _backend_to_family(backend):
    """Map a backend name to its pair-table family, or None."""
    # e.g. "heimdall:google/gemma-4-31b-it" -> check if "gemma-4-31b-it" is in PAIR_FAMILIES
    for key, family in PAIR_FAMILIES.items():
        if key in backend:
            return family
    # qwen family (diagnostic only, included in pairs)
    if "qwen" in backend:
        return QWEN_FAMILY
    return None


def _add_pair_table(lines, decisions):
    """Populate the A5 pair table from real replay data.

    For each pair of families, count how their verdicts align per cut_id:
    both_pass, both_refuse, split, unmeasured.
    """
    # Build family -> {cut_id: verdict} map
    family_verdicts = {}  # family -> {cut_id -> "pass"|"refuse"|None}
    _PASS_VERDICTS = ("PASS", "PASS_BY_RULING", "COMPLETE")
    _REFUSE_VERDICTS = ("FAIL", "REFUSE", "REFUSED", "HOLD", "NOT_COMPLETE")

    for d in decisions:
        backend = d.get("backend", "")
        family = _backend_to_family(backend)
        if family is None:
            continue
        cut_id = d.get("cut_id", "")
        pv = d.get("parsed_verdict")
        ps = d.get("parse_status")
        if ps != "ok" or pv is None:
            verdict = None  # unmeasured
        elif str(pv).upper() in _PASS_VERDICTS:
            verdict = "pass"
        elif str(pv).upper() in _REFUSE_VERDICTS:
            verdict = "refuse"
        else:
            verdict = None
        family_verdicts.setdefault(family, {})[cut_id] = verdict

    families = sorted(family_verdicts.keys())
    if len(families) < 2:
        lines.append("| (need >= 2 families with data) | | | | | |")
        return

    from itertools import combinations
    for fa, fb in combinations(families, 2):
        va = family_verdicts[fa]
        vb = family_verdicts[fb]
        shared = set(va.keys()) & set(vb.keys())
        both_pass = 0
        both_refuse = 0
        split = 0
        unmeasured = 0
        for cid in shared:
            a, b = va[cid], vb[cid]
            if a is None or b is None:
                unmeasured += 1
            elif a == "pass" and b == "pass":
                both_pass += 1
            elif a == "refuse" and b == "refuse":
                both_refuse += 1
            else:
                split += 1
        lines.append(f"| {fa} | {fb} | {both_pass} | {both_refuse} | "
                     f"{split} | {unmeasured} |")


def _add_supply_metrics(lines):
    """Add supply metrics from BANK.json (section 2.4)."""
    if not os.path.exists(BANK_JSON):
        lines.append("- BANK.json not found at expected path")
        return
    try:
        with open(BANK_JSON) as f:
            bank = json.load(f)
        banked = bank.get("banked", {})
        # Classify items by their roles
        openers = {}
        supports = {}
        for cid, item in banked.items():
            roles = item.get("roles", [])
            ch = item.get("channel", "?")
            if "hook" in roles:
                openers[cid] = item
            if "clip" in roles:
                supports[cid] = item
        lines.append(f"- Banked items: {len(banked)}")
        lines.append(f"- With hook role (potential openers): {len(openers)}")
        lines.append(f"- With clip role (potential supports): {len(supports)}")

        # Count openers refused SOLELY by the hook bar
        hook_only_refused = 0
        for cid, item in banked.items():
            checks = item.get("checks", {})
            if not checks:
                continue
            hook_result = checks.get("hook", checks.get("hook_bar"))
            if hook_result in ("FAIL", "fail"):
                # Check if every other check passed
                other_fails = [k for k, v in checks.items()
                               if k not in ("hook", "hook_bar")
                               and v in ("FAIL", "fail")]
                if not other_fails:
                    hook_only_refused += 1
        lines.append(f"- Openers refused SOLELY by hook bar: {hook_only_refused}")

        # Count distinct channels in openers
        opener_channels = set(item.get("channel", "?") for item in openers.values())
        lines.append(f"- Opener channels: {sorted(opener_channels)}")

        # Non-overlapping three-channel line-ups (simplified count)
        # A line-up needs 1 opener + 2 supports from 3 distinct channels
        support_channels = set(item.get("channel", "?") for item in supports.values())
        all_channels = opener_channels | support_channels
        if len(all_channels) >= 3 and openers and len(supports) >= 2:
            lines.append(f"- Three-channel line-ups possible: yes "
                         f"({len(all_channels)} channels, "
                         f"{len(openers)} openers, {len(supports)} supports)")
        else:
            lines.append(f"- Three-channel line-ups possible: no "
                         f"({len(all_channels)} channels)")
    except (json.JSONDecodeError, OSError, KeyError) as e:
        lines.append(f"- BANK.json could not be parsed: {e}")


def _add_counterfactual(lines):
    """A7: for each failed build, list the gates that refused."""
    seals_dir = os.path.join(SHADOW_OUT, "export_20261211", "export_20261211")
    # Try to find seal records in the export
    for build in FAILED_BUILDS:
        # Look for seal logs in the record
        lines.append(f"| {build} | (seal log not yet indexed) | | |")
