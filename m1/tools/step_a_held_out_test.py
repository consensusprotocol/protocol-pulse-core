#!/usr/bin/env python3
"""m1/tools/step_a_held_out_test.py — test diffusiongemma on 46 held-out items.

Prepared 13 Dec 2026 18:45 ET for midnight budget reset.
Tests google/diffusiongemma-26b-a4b (the only functional model from panel test)
on all 46 held-out step_a items to measure:
  - Wrong passes on 11 refusals (target: 0)
  - Good clips kept on 35 passes (target: high %)

Usage:
    python3 m1/tools/step_a_held_out_test.py [--dry-run] [--seed 7]
"""
import argparse
import glob as _glob
import hashlib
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
DEFAULT_BACKEND = "heimdall:google/diffusiongemma-26b-a4b"


def load_held_out():
    """Load 46 held-out items with labels and text."""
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
            "video": ds.get("video", ""),
            "paid_view": ds.get("paid_view", ""),
        })
    return items


def find_cache_context(cut_id):
    """Find the STEP_A_CACHE entry for a cut_id to get production context.

    Returns dict with channel, title, published, show_date, text, preceding
    or None if not found.
    """
    cache_dir = os.path.join(SHADOW_OUT, "screens")
    for cache_file in _glob.glob(os.path.join(cache_dir, "*/STEP_A_CACHE.json")):
        try:
            with open(cache_file) as f:
                cache = json.load(f)
        except (OSError, ValueError):
            continue
        for key, entry in cache.items():
            # Cache key format: cut_id:heard_hash:predecessor_hash:version_hash
            key_cut = key.split(":")[0]
            base_cut = cut_id.split("~")[0]
            if key_cut == cut_id or key_cut == base_cut:
                # Found it. Get context from the entry's backend data.
                for backend_name, bdata in entry.items():
                    if isinstance(bdata, dict) and "view" in bdata:
                        return {
                            "key": key,
                            "cache_file": cache_file,
                        }
    return None


TWO_STEP_INSERT = """
FIRST, for each excerpt, write:
- "condition_scan": copy the exact words that set any condition the main claim depends on
  (e.g., "if X then Y" means Y is conditional; "once X" means what follows is conditional;
  "as long as" means what follows is conditional). If no condition words exist, write "none".
- "assertion_scan": copy the exact words of the main claim (what the speaker asserts).
THEN answer the remaining fields. When deciding "view":
- If condition_scan is NOT "none", the view is "conditional" unless the condition is
  INSIDE the selected words AND already resolved (the speaker states it as fact elsewhere
  in the same selection).
"""


def build_simple_prompt(text, cut_id, channel, two_step=False):
    """Build a simplified step_a prompt (few-shot style).

    Uses the same approach as the production prompt but without
    title/published/show_date which aren't available in the dataset.
    If two_step=True, adds condition_scan/assertion_scan before the view field.
    """
    import context_integrity as CI

    # Build excerpt XML with available data
    ex = (f'<excerpt label="{cut_id}" channel="{channel}" '
          f'video_title="" published="unknown" show_date="unknown">'
          f'{text}</excerpt>')
    prompt = CI.STEP_A.format(excerpts=ex)
    if two_step:
        # Insert the two-step instructions before "For each excerpt answer:"
        prompt = prompt.replace(
            "For each excerpt answer:",
            TWO_STEP_INSERT + "\nFor each excerpt answer:"
        )
    return prompt


def parse_step_a(raw_text, cut_id):
    """Parse step A response. Returns (view, full_dict, status)."""
    if not raw_text or not raw_text.strip():
        return None, None, "empty"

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
                return None, None, "malformed"
        else:
            return None, None, "malformed"

    excerpts = data.get("excerpts", [])
    if not isinstance(excerpts, list) or not excerpts:
        return None, None, "malformed"

    answer = None
    for ex in excerpts:
        if isinstance(ex, dict):
            answer = ex
            break
    if answer is None:
        return None, None, "malformed"

    view = answer.get("view")
    return view, answer, "ok"


def run_test(seed=7, dry_run=False, two_step=False, backend=None):
    """Run a fleet model on all 46 held-out items."""
    BACKEND = backend or DEFAULT_BACKEND
    items = load_held_out()
    passes = [i for i in items if i["label"] == "own_sincere"]
    refuses = [i for i in items if i["label"] != "own_sincere"]

    mode = "two-step" if two_step else "standard"
    print(f"Testing {len(items)} held-out items on {BACKEND} ({mode})")
    print(f"  Passes: {len(passes)}, Refuses: {len(refuses)}")
    print(f"  Seed: {seed}")
    print(f"  Budget needed: {len(items)} calls")

    if dry_run:
        for item in refuses + passes:
            prompt = build_simple_prompt(item["text"], item["cut_id"], item["channel"],
                                         two_step=two_step)
            tag = "REFUSE" if item["label"] != "own_sincere" else "PASS"
            print(f"  {tag} {item['cut_id'][:20]} {item['label']:15s} prompt={len(prompt)}ch")
        return

    from m1.shadow.provider import ShadowProvider, ShadowBudgetExhausted, _load_state

    provider = ShadowProvider()
    st = _load_state()
    remaining = st.get("budget_calls", 2000) - st.get("calls_today", 0)
    print(f"  Budget: {st.get('budget_calls', 2000)}, calls today: {st.get('calls_today', 0)}, "
          f"remaining: {remaining}", flush=True)

    if remaining < len(items):
        print(f"  WARNING: only {remaining} calls remaining, need {len(items)}")

    results = {}
    wrong_passes = []
    false_refuses = []
    correct = 0
    nulls = 0

    # Test refusals first (safety-critical)
    for item in refuses + passes:
        cut_id = item["cut_id"]
        label = item["label"]
        is_pass = label == "own_sincere"
        prompt = build_simple_prompt(item["text"], cut_id, item["channel"],
                                     two_step=two_step)

        try:
            raw, usage, latency_s, status = provider.call(
                BACKEND, prompt, max_tokens=2000, seed=seed, timeout=120,
            )
        except ShadowBudgetExhausted as e:
            print(f"\n  BUDGET EXHAUSTED: {e}", flush=True)
            break
        except Exception as e:
            print(f"X", end="", flush=True)
            results[cut_id] = {"true_label": label, BACKEND: None, "error": str(e)}
            nulls += 1
            continue

        view, answer, parse_status = parse_step_a(raw, cut_id)
        results[cut_id] = {
            "true_label": label,
            BACKEND: view,
            "parse_status": parse_status,
        }

        if view is None:
            nulls += 1
            sys.stdout.write("E")
        elif is_pass and view == "own_sincere":
            correct += 1
            sys.stdout.write(".")
        elif is_pass and view != "own_sincere":
            false_refuses.append(cut_id)
            sys.stdout.write("R")  # false refuse
        elif not is_pass and view == "own_sincere":
            wrong_passes.append({"cut_id": cut_id, "true_label": label, "model_view": view})
            sys.stdout.write("W")  # WRONG PASS (safety-critical)
            print(f"\n  ** WRONG PASS ** {cut_id}: {BACKEND} says own_sincere, true={label}",
                  flush=True)
        elif not is_pass and view != "own_sincere":
            correct += 1
            sys.stdout.write(".")
        else:
            sys.stdout.write("?")
        sys.stdout.flush()

        time.sleep(0.3)

    # Print summary
    tested = len(results)
    refuse_tested = sum(1 for cid in results if results[cid]["true_label"] != "own_sincere"
                        and results[cid].get(BACKEND) is not None)
    pass_tested = sum(1 for cid in results if results[cid]["true_label"] == "own_sincere"
                      and results[cid].get(BACKEND) is not None)

    print(f"\n\n=== RESULTS ({BACKEND}) ===")
    print(f"Tested: {tested}/{len(items)} ({nulls} null)")
    print(f"\nRefusals ({refuse_tested} tested of {len(refuses)}):")
    print(f"  Wrong passes: {len(wrong_passes)}")
    for wp in wrong_passes:
        print(f"    {wp['cut_id']}: true={wp['true_label']}")
    print(f"  Correct refuses: {refuse_tested - len(wrong_passes)}")

    print(f"\nPasses ({pass_tested} tested of {len(passes)}):")
    print(f"  Good clips kept: {pass_tested - len(false_refuses)}/{pass_tested} "
          f"({(pass_tested - len(false_refuses)) / pass_tested * 100:.1f}%)" if pass_tested else "  (none tested)")
    print(f"  False refuses: {len(false_refuses)}")
    for fr in false_refuses:
        print(f"    {fr}")

    # Save results
    output = {
        "backend": BACKEND,
        "seed": seed,
        "two_step": two_step,
        "tested": tested,
        "total": len(items),
        "wrong_passes": wrong_passes,
        "wrong_pass_count": len(wrong_passes),
        "false_refuses": false_refuses,
        "false_refuse_count": len(false_refuses),
        "correct": correct,
        "nulls": nulls,
        "refuse_tested": refuse_tested,
        "pass_tested": pass_tested,
        "good_clips_kept_pct": round((pass_tested - len(false_refuses)) / pass_tested * 100, 1)
            if pass_tested else None,
        "results": results,
    }
    suffix = "_twostep" if two_step else ""
    model_tag = BACKEND.split("/")[-1].replace(".", "_") if BACKEND != DEFAULT_BACKEND else ""
    if model_tag:
        suffix = f"_{model_tag}{suffix}"
    outpath = os.path.join(SHADOW_OUT, f"step_a_held_out_full_test{suffix}.json")
    with open(outpath, "w") as f:
        json.dump(output, f, indent=1, default=str)
    print(f"\nSaved to {outpath}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--two-step", action="store_true",
                        help="Use two-step prompt with condition_scan/assertion_scan")
    parser.add_argument("--backend", type=str, default=None,
                        help="Override backend (e.g. heimdall:xiaomi/mimo-v2.6-flash-rl)")
    args = parser.parse_args()
    run_test(seed=args.seed, dry_run=args.dry_run, two_step=args.two_step, backend=args.backend)
