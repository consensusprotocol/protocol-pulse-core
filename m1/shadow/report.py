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
BANK_STATE = "/home/ultron/pp_m1_out/bank/BANKER_STATE.json"
SCREEN_DIR = "/home/ultron/pp_m1_out"

# Pair rule (A5): candidate families — substring match in backend name
PAIR_FAMILIES = {
    "gemma-4-31b-it": "gemma",
    "gpt-oss-20b": "gpt-oss",
    "mimo": "mimo",
    "nemotron": "nemotron",
    "deepseek": "deepseek",
    "minimax": "minimax",
    "glm": "glm",
}
# qwen and qwen-low are one family, diagnostic only
QWEN_FAMILY = "qwen"

# Failed builds for counterfactual (A7)
FAILED_BUILDS = [196, 201, 203, 204, 206, 207, 210]

# Standard pass/refuse verdicts for hook/out_edge roles
_PASS_VERDICTS = ("PASS", "PASS_BY_RULING", "COMPLETE")
_REFUSE_VERDICTS = ("FAIL", "REFUSE", "REFUSED", "HOLD", "NOT_COMPLETE")

# Step A: "own_sincere" is the only pass view; everything else is a refusal
_STEP_A_PASS_VIEWS = ("own_sincere",)


def _is_pass(role, verdict):
    """Is this verdict a pass for the given role?"""
    if verdict is None:
        return False
    if "step_a" in role:
        return verdict.lower() in _STEP_A_PASS_VIEWS
    return verdict.upper() in _PASS_VERDICTS


def _is_refuse(role, verdict):
    """Is this verdict a refusal for the given role?"""
    if verdict is None:
        return False
    if "step_a" in role:
        return verdict.lower() not in _STEP_A_PASS_VIEWS
    return verdict.upper() in _REFUSE_VERDICTS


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


def _plain_summary(decisions):
    """One-page plain summary for PBX: per check and per model, false-pass
    rate on recorded refusals with upper bound, false-refuse rate on recorded
    passes, unmeasured %, and closest model by false-pass rule."""
    from scipy.stats import beta as beta_dist
    from collections import defaultdict

    replay = [d for d in decisions if d.get("source") != "from_caches"]
    MODEL_SHORT = {
        "heimdall:xiaomi/mimo-v2.6-flash-rl": "mimo",
        "heimdall:google/gemma-4-31b-it": "gemma",
        "heimdall:openai/gpt-oss-20b": "gpt-oss",
        "heimdall:qwen/qwen3.8-27b@low": "qwen",
        "heimdall:qwen/qwen3.8-27b": "qwen",
    }
    MODEL_ORDER = ["gemma", "gpt-oss", "mimo", "qwen"]

    def _ub(k, n):
        if n == 0:
            return 1.0
        return beta_dist.ppf(0.95, k + 1, n - k)

    lines = []
    lines.append("## Plain summary")
    lines.append("")

    for role in ("step_a_alone", "step_a_after", "out_edge", "hook"):
        role_rows = [r for r in replay if r.get("role") == role]
        label = role.replace("_", " ")
        lines.append(f"**{label}**")
        lines.append("")

        # Per model stats
        by_m = defaultdict(lambda: {"total": 0, "measured": 0, "ref": 0,
                                     "fp": 0, "passes": 0, "fr": 0})
        for r in role_rows:
            be = MODEL_SHORT.get(r.get("backend", ""), "?")
            by_m[be]["total"] += 1
            agr = r.get("agreement", "unmeasured")
            if agr in ("agree", "disagree"):
                by_m[be]["measured"] += 1
                rec_refuse = _is_refuse(role, r.get("recorded_paid_verdict"))
                rec_pass = _is_pass(role, r.get("recorded_paid_verdict"))
                shadow_pass = _is_pass(role, r.get("parsed_verdict"))
                shadow_refuse = _is_refuse(role, r.get("parsed_verdict"))
                if rec_refuse:
                    by_m[be]["ref"] += 1
                    if shadow_pass:
                        by_m[be]["fp"] += 1
                if rec_pass:
                    by_m[be]["passes"] += 1
                    if shadow_refuse:
                        by_m[be]["fr"] += 1

        # Closest model: lowest FP rate on refusals among models answering
        # >= 90% of asks. Human-labelled refusals is currently 0 for all.
        closest = None
        closest_fp_rate = 1.0
        for m in MODEL_ORDER:
            s = by_m.get(m)
            if not s or s["total"] == 0:
                continue
            answer_rate = s["measured"] / s["total"]
            if answer_rate < 0.90:
                continue
            fp_rate = s["fp"] / s["ref"] if s["ref"] > 0 else 0.0
            if fp_rate < closest_fp_rate:
                closest_fp_rate = fp_rate
                closest = m

        for m in MODEL_ORDER:
            s = by_m.get(m)
            if not s or s["total"] == 0:
                continue
            unmeas_pct = (1 - s["measured"] / s["total"]) * 100 if s["total"] > 0 else 100
            fp_ub = _ub(s["fp"], s["ref"]) if s["ref"] > 0 else 1.0
            tag = " **<- closest**" if m == closest else ""
            lines.append(
                f"- {m}: FP {s['fp']}/{s['ref']} refusals "
                f"(upper 95% {fp_ub:.0%}), "
                f"false-refuse {s['fr']}/{s['passes']} passes, "
                f"unmeasured {unmeas_pct:.0f}%{tag}"
            )

        lines.append("")
        lines.append(
            f"Human-labelled refusals: 0 for all models. "
            f"The 299 bar requires 0 false passes in 299 "
            f"human-labelled refusals; "
            f"{'no model has started' if True else ''}."
        )
        if closest:
            lines.append(f"Closest: {closest} (lowest FP rate among "
                         f"models answering >= 90% of asks).")
        else:
            lines.append("Closest: none meets the >= 90% answer-rate "
                         "threshold or all models false-pass most refusals.")
        lines.append("")

    lines.append("**Render gates (outside text scope)** — "
                 "Build 219 held by G3b (last word of clip_02 cut: "
                 "'more secure than bit', truncating 'bitcoin'). "
                 "G4 faces: clip_02 drops to 0 faces in some frames. "
                 "G10 text_crop: clip_01 max_edge 0.126 > 0.08 threshold. "
                 "No text model can judge these; they require rendered video.")
    lines.append("")
    lines.append("No flip proposal until the bar is met. "
                 "Flip proposals land through the main chat.")
    lines.append("")
    return lines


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
    lines.append(f"# Shadow Calibration Report — {date_str}")
    lines.append("")

    # One-page plain summary at the top
    lines.extend(_plain_summary(decisions))

    lines.append("## What the shadow can and cannot say")
    lines.append("")
    lines.append("This is a **calibration pilot**, not a flip gate. The shadow harness replays "
                 "production decisions through 4 Heimdall models (gemma-4-31b-it, gpt-oss-20b, "
                 "mimo-v2.6-flash-rl, qwen3.8-27b) on the same prompt text the production rater saw. "
                 "It measures agreement rates and false-pass rates per role and per model, with "
                 "exact (Clopper-Pearson) 95% binomial confidence intervals. "
                 "Only step_a_alone (n=457 measured) crosses the 299-sample bar; every other role "
                 "is a pilot (n < 299) whose intervals are wide enough that the true rate may "
                 "differ materially from the point estimate. No production verdict is changed by "
                 "anything in this report. The flip bar remains CONSENSUS.md section 2.3: "
                 "integrity checks require 0 false passes in 299 human refusals; "
                 "taste checks require a 2% bar and blind preference.")
    lines.append("")

    # Separate sources
    replay_decisions = [d for d in decisions if d.get("source") != "from_caches"]
    cache_decisions = [d for d in decisions if d.get("source") == "from_caches"]

    # Per role and per model stats (replay/reconstructed only)
    by_role = {}
    for d in replay_decisions:
        role = d.get("role", "unknown")
        by_role.setdefault(role, []).append(d)

    # Summary table
    lines.append("## Per-Role Summary")
    lines.append("")
    lines.append("| Role | n | Measured | Agree | Disagree | Rate | 95% CI | FP | FP/meas | 299 bar |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    sum_n = sum_meas = sum_a = sum_d = sum_fp = 0
    for role in sorted(by_role.keys()):
        ds = by_role[role]
        n = len(ds)
        a = sum(1 for d in ds if d.get("agreement") == AGREE)
        di = sum(1 for d in ds if d.get("agreement") == DISAGREE)
        meas = a + di
        fp = sum(1 for d in ds if d.get("agreement") == DISAGREE
                 and _is_refuse(role, d.get("recorded_paid_verdict")))
        if meas > 0:
            rate = di / meas
            lo = binomial_lower(di, meas)
            hi = binomial_upper(di, meas)
            fp_rate = fp / meas
            fp_hi = binomial_upper(fp, meas)
        else:
            rate = lo = hi = fp_rate = fp_hi = 0
        bar = "" if meas >= 299 else "PILOT"
        lines.append(f"| {role} | {n} | {meas} | {a} | {di} | "
                     f"{rate:.1%} | [{lo:.1%}, {hi:.1%}] | "
                     f"{fp} | {fp_rate:.1%} | {bar} |")
        sum_n += n; sum_meas += meas; sum_a += a; sum_d += di; sum_fp += fp
    if sum_meas > 0:
        t_rate = sum_d / sum_meas
        t_lo = binomial_lower(sum_d, sum_meas)
        t_hi = binomial_upper(sum_d, sum_meas)
        t_fp = sum_fp / sum_meas
        t_fp_hi = binomial_upper(sum_fp, sum_meas)
    else:
        t_rate = t_lo = t_hi = t_fp = t_fp_hi = 0
    lines.append(f"| **ALL** | **{sum_n}** | **{sum_meas}** | **{sum_a}** | **{sum_d}** | "
                 f"**{t_rate:.1%}** | **[{t_lo:.1%}, {t_hi:.1%}]** | "
                 f"**{sum_fp}** | **{t_fp:.1%}** | |")
    lines.append("")

    lines.append("## Per-Role Detail")
    lines.append("")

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
        pass_agree = sum(1 for d in ds if d.get("agreement") == AGREE
                         and _is_pass(role, d.get("recorded_paid_verdict")))
        pass_total = sum(1 for d in ds if _is_pass(role, d.get("recorded_paid_verdict"))
                         and d.get("agreement") != UNMEASURED)
        refuse_agree = sum(1 for d in ds if d.get("agreement") == AGREE
                           and _is_refuse(role, d.get("recorded_paid_verdict")))
        refuse_total = sum(1 for d in ds if _is_refuse(role, d.get("recorded_paid_verdict"))
                           and d.get("agreement") != UNMEASURED)
        # False passes: shadow said PASS on a recorded REFUSE
        false_pass = sum(1 for d in ds if d.get("agreement") == DISAGREE
                         and _is_refuse(role, d.get("recorded_paid_verdict")))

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
                               and _is_pass(role, d.get("recorded_paid_verdict")))
            p_pass_total = sum(1 for d in parity if _is_pass(role, d.get("recorded_paid_verdict"))
                               and d.get("agreement") != UNMEASURED)
            p_refuse_agree = sum(1 for d in parity if d.get("agreement") == AGREE
                                 and _is_refuse(role, d.get("recorded_paid_verdict")))
            p_refuse_total = sum(1 for d in parity if _is_refuse(role, d.get("recorded_paid_verdict"))
                                 and d.get("agreement") != UNMEASURED)
            lines.append(f"- **parity** (non-reconstructed): n={len(parity)}, "
                         f"agree={p_agree}, disagree={p_disagree}")
            p_false_pass = sum(1 for d in parity if d.get("agreement") == DISAGREE
                               and _is_refuse(role, d.get("recorded_paid_verdict")))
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

    # False-pass summary table (all roles, replay only)
    lines.append("## False-Pass Summary (replay, all roles)")
    lines.append("")
    lines.append("| Role | measured refusals | false passes | false-pass rate | 95% upper bound |")
    lines.append("|---|---|---|---|---|")
    total_ref = 0
    total_fp = 0
    for role in sorted(by_role.keys()):
        ds = by_role[role]
        ref_total = sum(1 for d in ds if _is_refuse(role, d.get("recorded_paid_verdict"))
                        and d.get("agreement") != UNMEASURED)
        fp = sum(1 for d in ds if d.get("agreement") == DISAGREE
                 and _is_refuse(role, d.get("recorded_paid_verdict")))
        total_ref += ref_total
        total_fp += fp
        if ref_total > 0:
            rate = fp / ref_total
            upper = binomial_upper(fp, ref_total)
            lines.append(f"| {role} | {ref_total} | {fp} | {rate:.1%} | {upper:.1%} |")
        else:
            lines.append(f"| {role} | 0 | 0 | — | — |")
    if total_ref > 0:
        total_rate = total_fp / total_ref
        total_upper = binomial_upper(total_fp, total_ref)
        lines.append(f"| **all roles** | **{total_ref}** | **{total_fp}** | "
                     f"**{total_rate:.1%}** | **{total_upper:.1%}** |")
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
    _add_content_signals(lines)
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

    for d in decisions:
        backend = d.get("backend", "")
        family = _backend_to_family(backend)
        if family is None:
            continue
        cut_id = d.get("cut_id", "")
        role = d.get("role", "")
        pv = d.get("parsed_verdict")
        ps = d.get("parse_status")
        if ps != "ok" or pv is None:
            verdict = None  # unmeasured
        elif _is_pass(role, pv):
            verdict = "pass"
        elif _is_refuse(role, pv):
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
    """Add supply metrics from BANKER_STATE.json (read-only)."""
    if not os.path.exists(BANK_STATE):
        lines.append("- BANKER_STATE.json not found")
        return
    try:
        with open(BANK_STATE) as f:
            state = json.load(f)
        stock = state.get("stock") or {}
        openers = stock.get("openers", 0)
        supports = stock.get("supports", 0)
        channels = stock.get("channels", [])
        cuts = stock.get("cuts", [])
        lines.append(f"- Banked items: {len(cuts)}")
        lines.append(f"- Openers: {openers}")
        lines.append(f"- Supports: {supports}")
        lines.append(f"- Channels ({len(channels)}): {sorted(channels)}")
        if len(channels) >= 3 and openers >= 1 and supports >= 2:
            lines.append(f"- Three-channel line-ups possible: yes "
                         f"({len(channels)} channels, "
                         f"{openers} openers, {supports} supports)")
        else:
            lines.append(f"- Three-channel line-ups possible: no "
                         f"({len(channels)} channels)")
        # Last pass info
        last = state.get("last", {})
        if last:
            lines.append(f"- Last bank pass: {last.get('at', '?')}")
            lines.append(f"  outcome: {last.get('outcome', '?')[:120]}")
    except (json.JSONDecodeError, OSError, KeyError, AttributeError) as e:
        lines.append(f"- BANKER_STATE.json could not be parsed: {e}")


def _add_content_signals(lines):
    """C3: content freshness and funnel metrics (read-only)."""
    import re as _re
    import time as _time
    import glob as _glob

    # Story file age
    story_files = _glob.glob("/home/ultron/pp_m1_out/inputs/*/stories_72.json")
    if story_files:
        newest = max(story_files, key=os.path.getmtime)
        age_h = (_time.time() - os.path.getmtime(newest)) / 3600
        lines.append(f"- Age of newest story file: {age_h:.1f}h")
    else:
        lines.append("- Age of newest story file: (not found)")

    # Pool publish ages from latest pass
    passes_dir = "/home/ultron/pp_m1_out/bank/passes"
    if os.path.isdir(passes_dir):
        for d in sorted(os.listdir(passes_dir), reverse=True):
            pool_path = os.path.join(passes_dir, d, "pool.json")
            if os.path.exists(pool_path):
                try:
                    with open(pool_path) as f:
                        pool = json.load(f)
                    cuts = pool.get("cuts", [])
                    if cuts and isinstance(cuts[0], dict):
                        ages = [c["age_h"] for c in cuts
                                if isinstance(c, dict) and c.get("age_h") is not None]
                        if ages:
                            ages.sort()
                            median = ages[len(ages) // 2]
                            lines.append(f"- Median publish age of pool moments: {median:.1f}h "
                                         f"(range {min(ages):.0f}–{max(ages):.0f}h, n={len(ages)})")
                except (json.JSONDecodeError, OSError, KeyError):
                    pass
                break

    # Funnel from seal logs
    if os.path.isdir(SCREEN_DIR):
        pass_n = fail_n = unmeasured_n = 0
        for d in os.listdir(SCREEN_DIR):
            if not d.startswith("screen_"):
                continue
            seal = os.path.join(SCREEN_DIR, d, "m1_seal.log")
            if not os.path.exists(seal):
                continue
            with open(seal) as f:
                text = f.read()
            m = _re.search(r"'PASS': (\d+), 'FAIL': (\d+), 'UNMEASURED': (\d+)", text)
            if m:
                pass_n += int(m.group(1))
                fail_n += int(m.group(2))
                unmeasured_n += int(m.group(3))
        total = pass_n + fail_n + unmeasured_n
        if total:
            lines.append(f"- Funnel (all screens): PASS={pass_n}, FAIL={fail_n}, "
                         f"UNMEASURED={unmeasured_n} (pass rate {pass_n/total:.1%})")
        else:
            lines.append("- Funnel: no seal logs found")


def _add_counterfactual(lines):
    """A7: extract failing gates from real seal logs (read-only)."""
    import re
    if not os.path.exists(SCREEN_DIR):
        for build in FAILED_BUILDS:
            lines.append(f"| {build} | (seal log not yet indexed) | | |")
        return

    # Collect FAIL entries from all seal logs
    gate_rows = []  # (screen, channel, cut_id, gate)
    for d in sorted(os.listdir(SCREEN_DIR)):
        if not d.startswith("screen_"):
            continue
        seal = os.path.join(SCREEN_DIR, d, "m1_seal.log")
        if not os.path.exists(seal):
            continue
        with open(seal) as f:
            text = f.read()
        for m in re.finditer(
            r'(\d+\.\d+)\s+(.+?)\s+([0-9a-f]{8,}):\s+FAIL at (.+?)(?:\s*\(the bank|$)',
            text, re.MULTILINE
        ):
            _rank, channel, cut_id, gate = m.groups()
            gate_rows.append((d, channel.strip(), cut_id[:16], gate.strip()))

    if not gate_rows:
        lines.append("| (no FAIL entries found in seal logs) | | | |")
        return

    # Group by gate
    from collections import Counter
    gate_counts = Counter(r[3] for r in gate_rows)
    for gate, count in gate_counts.most_common(10):
        gate_short = gate[:80]
        cuts = [r[2] for r in gate_rows if r[3] == gate]
        cuts_str = ", ".join(sorted(set(cuts))[:5])
        if len(set(cuts)) > 5:
            cuts_str += f" (+{len(set(cuts))-5})"
        lines.append(f"| — | {gate_short} | {cuts_str} | {count} |")
