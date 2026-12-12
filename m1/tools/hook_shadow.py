#!/usr/bin/env python3
"""m1/tools/hook_shadow.py — shadow the hook bar on approved openers.

Calls gemma-4-31b-it and gpt-oss-20b (and mimo) THREE times each on each
approved opener, using the production hook prompt and axes (scroll/alone/setup,
floors 3/4/3 per hook_calibration.json).

Read-only on everything outside pp-shadow and pp_shadow_out.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")

# Production hook prompt (from package.py, unchanged)
HOOK_QUESTION = """THE HOOK is judged on its own job, NOT on the through-line. Rate each of its three parts 1-5 separately:
   "scroll": do its first 2-3 seconds stop a viewer from scrolling past? (5 = certainly, 1 = not at all)
   "alone": does it stand alone, so that a viewer needs nothing said before it? (5 = fully, 1 = not at all)
   "setup": does it set up what follows, so that a viewer who hears it wants the next clip? (5 = certainly, 1 = not
   at all)"""

HOOKS_PROMPT = """You judge OPENING clips for 60-second videos made of other channels' own words (each clip is a person's
own words from a show). Each candidate below would play FIRST, before anything else is said. Judge each one ALONE, as
the opener of a video; the candidates are not compared with each other and never play together.

{hooks}

For EACH candidate: """ + HOOK_QUESTION + """
Give "why": a few words on the candidate's weakest part.
Return ONLY this JSON object: {{"hooks": {{{keys}}}}}"""

# Floors from hook_calibration.json
FLOORS = {"scroll": 3, "alone": 4, "setup": 3}
AXES = ("scroll", "alone", "setup")
SEEDS = (7, 11, 13)  # Three distinct seeds for three asks

# Approved openers: (cut_id, channel, text, grok_scores_from_cache)
APPROVED_OPENERS = [
    {
        "cut_id": "3118591607b0b5f94036",
        "channel": "Simply Bitcoin",
        "build": 186,
        "text": "If someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "2ad871589a4c8177ff26",
        "channel": "Swan Bitcoin",
        "build": 211,
        "text": "I should be able to add quantum protection to my Bitcoin without setting an expiration date on your ability to spend yours.",
        "grok_scores": {"scroll": 3, "alone": 4, "setup": 3, "rating": 3},
    },
    {
        "cut_id": "63d4eb7f11877b23af1d",
        "channel": "Simply Bitcoin",
        "build": 211,
        "text": "In the face of maybe potentially one of Bitcoin's biggest tests, not only are we seeing that developers are taking very seriously the post quantum threat. There's been proposals already. There's been a conversation around the proposal. We're going to get an official one in about a month or so.",
        "grok_scores": {"scroll": 2, "alone": 4, "setup": 3, "rating": 2},
    },
    {
        "cut_id": "365a954321672117a850",
        "channel": "Bankless",
        "build": 211,
        "text": "If you don't want to use the new post-quantum signature scheme, you don't have to. That's the beautiful thing. We're just creating a new option for people. And I think that's important for people who",
        "grok_scores": {"scroll": 2, "alone": 4, "setup": 3, "rating": 2},
    },
]


def _build_hook_prompt(text, cut_id):
    """Build the hook prompt for a single opener (asking=alone)."""
    hook_block = f'"{cut_id}": "{text}"'
    keys = f'"{cut_id}": {{"scroll": N, "alone": N, "setup": N, "why": "..."}}'
    return HOOKS_PROMPT.format(hooks=hook_block, keys=keys)


def _parse_hook_answer(text, cut_id):
    """Parse the hook answer JSON. Returns dict with scroll/alone/setup/why or None."""
    if not text or not text.strip():
        return None
    # Try to find JSON with the cut_id key or hooks key
    for m in re.finditer(r"\{", text):
        try:
            dec = json.JSONDecoder()
            obj, _ = dec.raw_decode(text, m.start())
            if isinstance(obj, dict):
                # Might be {"hooks": {"cut_id": {...}}} or direct scores
                if "hooks" in obj and isinstance(obj["hooks"], dict):
                    inner = obj["hooks"]
                    # Get the first (only) value
                    for k, v in inner.items():
                        if isinstance(v, dict) and "scroll" in v:
                            return v
                if "scroll" in obj:
                    return obj
        except (json.JSONDecodeError, ValueError):
            continue
    return None


def _clears_floor(scores):
    """Check if scores clear all floors."""
    for axis in AXES:
        v = scores.get(axis)
        if v is None or not isinstance(v, (int, float)):
            return False
        if v < FLOORS[axis]:
            return False
    return True


def run_hook_shadow(backends=None, dry_run=False):
    """Run hook shadow on all approved openers.

    Returns list of result dicts.
    """
    from m1.shadow.provider import (
        ShadowProvider, ShadowBudgetExhausted, ShadowIngestYield,
        ShadowPaidCallRefused,
    )

    provider = ShadowProvider()
    if backends is None:
        backends = [
            "heimdall:google/gemma-4-31b-it",
            "heimdall:openai/gpt-oss-20b",
        ]
        # Add mimo if available
        all_backends = provider.heimdall_backends()
        if "heimdall:xiaomi/mimo-v2.6-flash-rl" in all_backends:
            backends.append("heimdall:xiaomi/mimo-v2.6-flash-rl")

    results = []

    for opener in APPROVED_OPENERS:
        cut_id = opener["cut_id"]
        text = opener["text"]
        channel = opener["channel"]
        build = opener["build"]
        prompt = _build_hook_prompt(text, cut_id)

        print(f"\n--- {channel} (build {build}) cut {cut_id[:12]}... ---")
        if dry_run:
            print(f"  prompt length: {len(prompt)} chars")
            print(f"  would call {len(backends)} backends x {len(SEEDS)} seeds")
            continue

        opener_results = {
            "cut_id": cut_id,
            "channel": channel,
            "build": build,
            "text": text[:100],
            "grok_scores": opener["grok_scores"],
            "models": {},
        }

        for backend in backends:
            model_name = backend.split(":")[-1] if ":" in backend else backend
            asks = []
            print(f"  {model_name}:", end=" ", flush=True)

            for seed in SEEDS:
                try:
                    raw, usage, latency_s, status = provider.call(
                        backend, prompt, max_tokens=500, seed=seed, timeout=120,
                    )
                except ShadowBudgetExhausted as e:
                    print(f"BUDGET: {e}")
                    return results
                except ShadowIngestYield:
                    print("YIELD (waiting 60s)")
                    time.sleep(60)
                    try:
                        raw, usage, latency_s, status = provider.call(
                            backend, prompt, max_tokens=500, seed=seed, timeout=120,
                        )
                    except Exception:
                        asks.append(None)
                        print("X", end="", flush=True)
                        continue
                except ShadowPaidCallRefused as e:
                    print(f"REFUSED: {e}")
                    break
                except Exception as e:
                    asks.append(None)
                    print("X", end="", flush=True)
                    continue

                scores = _parse_hook_answer(raw, cut_id)
                if scores:
                    clears = _clears_floor(scores)
                    asks.append({
                        "seed": seed,
                        "scroll": scores.get("scroll"),
                        "alone": scores.get("alone"),
                        "setup": scores.get("setup"),
                        "why": scores.get("why", ""),
                        "clears_floor": clears,
                        "latency_s": round(latency_s, 1),
                    })
                    c = "P" if clears else "F"
                    print(f"{c}", end="", flush=True)
                else:
                    asks.append(None)
                    print("E", end="", flush=True)

                time.sleep(0.5)

            # Compute summary
            valid = [a for a in asks if a is not None]
            if valid:
                for axis in AXES:
                    vals = [a[axis] for a in valid if a.get(axis) is not None]
                    mean_v = sum(vals) / len(vals) if vals else 0
                    spread = max(vals) - min(vals) if vals else 0
                    print(f" {axis}={mean_v:.1f}±{spread}", end="")
                passes = sum(1 for a in valid if a["clears_floor"])
                print(f" pass={passes}/{len(valid)}")
            else:
                print(" (all empty)")

            opener_results["models"][backend] = {
                "asks": asks,
                "valid_count": len([a for a in asks if a]),
            }

        results.append(opener_results)

    return results


def write_results(results):
    """Write hook shadow results to a JSON file."""
    path = os.path.join(SHADOW_OUT, "hook_shadow_results.json")
    os.makedirs(SHADOW_OUT, exist_ok=True)
    with open(path, "w") as f:
        json.dump(results, f, indent=1, default=str)
    print(f"\nResults written to: {path}")
    return path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backend", type=str, action="append", default=None)
    args = parser.parse_args()

    results = run_hook_shadow(
        backends=args.backend,
        dry_run=args.dry_run,
    )
    if results and not args.dry_run:
        write_results(results)
