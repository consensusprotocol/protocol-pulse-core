#!/usr/bin/env python3
"""m1/tools/step_a_panel_test.py — test panel (3 fleet models) on held-out items.

Tests deepseek-v4-flash, glm-5.3-flash, diffusiongemma on held-out items.
With json_mode fix applied, deepseek and glm should no longer return null.

Usage:
    python3 -m m1.tools.step_a_panel_test [--refusals-only] [--seed 7]
"""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")

PANEL_MODELS = [
    "heimdall:google/diffusiongemma-26b-a4b",
    "heimdall:deepseek/deepseek-v4-flash-0731-abliterated",
    "heimdall:z-ai/glm-5.3-flash-cybersecurity",
]


def load_held_out():
    with open(os.path.join(SHADOW_OUT, "step_a_splits.json")) as f:
        splits = json.load(f)
    with open(os.path.join(SHADOW_OUT, "step_a_full_dataset.json")) as f:
        dataset = json.load(f)
    ds_by_cut = {d["cut_id"]: d for d in dataset}
    ho = splits["held_out"]
    items = []
    for cut_id, info in ho.items():
        ds = ds_by_cut.get(cut_id, {})
        items.append({
            "cut_id": cut_id,
            "label": info["label"],
            "text": ds.get("text", ""),
            "channel": ds.get("channel", ""),
        })
    return items


def build_prompt(text, cut_id, channel):
    import context_integrity as CI
    ex = (f'<excerpt label="{cut_id}" channel="{channel}" '
          f'video_title="" published="unknown" show_date="unknown">'
          f'{text}</excerpt>')
    return CI.STEP_A.format(excerpts=ex)


def parse_step_a(raw_text):
    if not raw_text or not raw_text.strip():
        return None, "empty"
    text = raw_text.strip()
    m = re.search(r'```json\s*(.*?)\s*```', text, re.S)
    if m:
        text = m.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                data = json.loads(m.group())
            except json.JSONDecodeError:
                return None, "malformed"
        else:
            return None, "malformed"
    excerpts = data.get("excerpts", [])
    if not isinstance(excerpts, list) or not excerpts:
        return None, "malformed"
    for ex in excerpts:
        if isinstance(ex, dict):
            return ex.get("view"), "ok"
    return None, "malformed"


def run_panel(seed=7, refusals_only=False):
    items = load_held_out()
    if refusals_only:
        items = [i for i in items if i["label"] != "own_sincere"]
    passes = [i for i in items if i["label"] == "own_sincere"]
    refuses = [i for i in items if i["label"] != "own_sincere"]

    mode = "refusals-only" if refusals_only else "full"
    print(f"Panel test ({mode}): {len(items)} items, {len(PANEL_MODELS)} models")
    print(f"  Passes: {len(passes)}, Refuses: {len(refuses)}")
    print(f"  Seed: {seed}")
    calls_needed = len(items) * len(PANEL_MODELS)
    print(f"  Budget needed: {calls_needed} calls")

    from m1.shadow.provider import ShadowProvider, ShadowBudgetExhausted, _load_state
    provider = ShadowProvider()
    st = _load_state()
    remaining = st.get("budget_calls", 2000) - st.get("calls_today", 0)
    print(f"  Budget: remaining={remaining}", flush=True)

    results = {}
    # Test refusals first
    ordered = refuses + passes

    for idx, item in enumerate(ordered):
        cut_id = item["cut_id"]
        label = item["label"]
        is_pass = label == "own_sincere"
        prompt = build_prompt(item["text"], cut_id, item["channel"])

        result = {"true_label": label}
        views = []

        for model in PANEL_MODELS:
            model_short = model.split("/")[-1]
            try:
                raw, usage, latency_s, status = provider.call(
                    model, prompt, max_tokens=2000, seed=seed, timeout=120,
                )
            except ShadowBudgetExhausted as e:
                print(f"\n  BUDGET EXHAUSTED: {e}", flush=True)
                result[model] = None
                continue
            except Exception as e:
                result[model] = {"view": None, "error": str(e)}
                views.append(None)
                continue

            view, parse_status = parse_step_a(raw)
            result[model] = {"view": view, "parse_status": parse_status, "latency_s": round(latency_s, 1)}
            views.append(view)
            time.sleep(0.1)

        # Panel decision: unanimous own_sincere = PASS, any refusal = REFUSE
        non_null = [v for v in views if v is not None]
        if not non_null:
            panel_decision = None
            char = "E"
        elif all(v == "own_sincere" for v in non_null):
            panel_decision = "own_sincere"
            char = "P" if is_pass else "W"  # W = wrong pass
        else:
            panel_decision = "refuse"
            char = "." if not is_pass else "R"  # R = false refuse

        result["panel_decision"] = panel_decision
        result["null_count"] = len(views) - len(non_null)
        results[cut_id] = result

        if char == "W":
            print(f"\n  ** WRONG PASS ** {cut_id}: panel says own_sincere, true={label}", flush=True)
        sys.stdout.write(char)
        sys.stdout.flush()

    # Summary
    tested = len(results)
    refuse_items = {cid: r for cid, r in results.items() if r["true_label"] != "own_sincere"}
    pass_items = {cid: r for cid, r in results.items() if r["true_label"] == "own_sincere"}

    wrong_passes = [cid for cid, r in refuse_items.items() if r.get("panel_decision") == "own_sincere"]
    false_refuses = [cid for cid, r in pass_items.items() if r.get("panel_decision") == "refuse"]

    print(f"\n\n=== PANEL RESULTS (seed={seed}) ===")
    print(f"Tested: {tested}/{len(items)}")
    print(f"\nRefusals ({len(refuse_items)}):")
    print(f"  Wrong passes: {len(wrong_passes)}")
    for cid in wrong_passes:
        print(f"    {cid}")
    print(f"\nPasses ({len(pass_items)}):")
    print(f"  False refuses: {len(false_refuses)}")
    for cid in false_refuses:
        print(f"    {cid}")

    # Per-model null rates
    print(f"\nPer-model null rates:")
    for model in PANEL_MODELS:
        mshort = model.split("/")[-1]
        nulls = sum(1 for r in results.values()
                    if isinstance(r.get(model), dict) and r[model].get("view") is None)
        total = sum(1 for r in results.values() if model in r)
        print(f"  {mshort}: {nulls}/{total} null")

    # Per-model wrong-pass on refusals
    print(f"\nPer-model wrong passes on refusals:")
    for model in PANEL_MODELS:
        mshort = model.split("/")[-1]
        wp = sum(1 for cid, r in refuse_items.items()
                 if isinstance(r.get(model), dict) and r[model].get("view") == "own_sincere")
        total = sum(1 for cid, r in refuse_items.items()
                    if isinstance(r.get(model), dict) and r[model].get("view") is not None)
        print(f"  {mshort}: {wp}/{total} wrong passes")

    output = {
        "panel_models": PANEL_MODELS,
        "seed": seed,
        "refusals_only": refusals_only,
        "tested": tested,
        "wrong_passes": wrong_passes,
        "false_refuses": false_refuses,
        "results": results,
    }
    suffix = "_refusals" if refusals_only else ""
    outpath = os.path.join(SHADOW_OUT, f"step_a_panel_full_test{suffix}.json")
    with open(outpath, "w") as f:
        json.dump(output, f, indent=1, default=str)
    print(f"\nSaved to {outpath}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refusals-only", action="store_true")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    run_panel(seed=args.seed, refusals_only=args.refusals_only)
