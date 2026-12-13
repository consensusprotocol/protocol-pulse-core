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
    # --- Existing (builds 186, 211) ---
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
    # --- Build 220 PBX-approved openers (added 13 Dec 2026 18:40 ET) ---
    {
        "cut_id": "007c7c9ff3f17be36884",
        "channel": "Scott Melker",
        "build": 220,
        "text": "Google researchers model 21 -second quantum computer attack on Bitcoin keys. Machines don't exist.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "08f43452a490b0c78d4b",
        "channel": "Bitcoin Mechanic",
        "build": 220,
        "text": "If you are worried about quantum computers, you can't use the Satoshi curve anymore.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "16c571e227f9fa56ea41",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "AI hackers are breaking into more government systems every day, and yet nobody has cracked a single Bitcoin key.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "4aeb34b361b0f0b599c2",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "My flavor of paranoia is I just don't trust these institutions and therefore I am not giving up my keys. Again, not your keys, not your Bitcoin. If you hand over your seed phrase or further you hand over the coin to someone else, it's just by definition not your Bitcoin anymore.",
        "grok_scores": {"scroll": 3, "alone": 4, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "4e5a7150f2ed987b06c3",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "I truly believe that if we can't hold our own Bitcoin, then what is the point of all of this? So, yes, it's scary.",
        "grok_scores": {"scroll": 3, "alone": 4, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "51c83944545518dcba2c",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "Bitcoin's curve hasn't been broken, but the pressure to replace it has never been higher.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "6a88cc67fae01799f045",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "On December 3rd, nine of Bitcoin's most respected developers made post -Quantum signatures their top priority.",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
    },
    {
        "cut_id": "7ef827f3ac1f3c070b66",
        "channel": "Simply Bitcoin",
        "build": 220,
        "text": "I truly believe that if we can't hold our own Bitcoin, then what is the point of all of this?",
        "grok_scores": {"scroll": 3, "alone": 5, "setup": 4, "rating": 3},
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


def _load_unshadowed_hook_refusals():
    """Load unshadowed hook refusals from decisions.jsonl.

    Returns list of dicts with cut_id, text, grok_scores, channel.
    Gets text from M1_RECORD candidates or window_records_map.
    """
    import glob as _glob

    decisions_path = os.path.join(SHADOW_OUT, "decisions.jsonl")
    with open(decisions_path) as f:
        rows = [json.loads(l) for l in f]

    # Production hooks
    prod_hooks = {d["cut_id"]: d for d in rows
                  if d.get("role") == "hook" and d.get("source") == "from_caches"}
    # Already-replayed hooks
    replay_cuts = set(d["cut_id"] for d in rows
                      if d.get("role") == "hook" and d.get("source") == "replay")

    # Get unshadowed refusals
    targets = []
    for cid, d in prod_hooks.items():
        if cid in replay_cuts:
            continue
        if d.get("parsed_verdict") != "FAIL":
            continue
        targets.append(d)

    # Build cut_id -> text map
    cut_texts = {}
    cut_channels = {}
    for rf in sorted(_glob.glob("/home/ultron/pp_m1_out/screen_*/M1_RECORD.json")):
        try:
            with open(rf) as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        cands = data.get("run", {}).get("candidates", data.get("candidates", {}))
        for ck, cv in cands.items():
            mid = cv.get("moment_id", "")
            text = cv.get("text", "")
            ch = cv.get("channel", "") or cv.get("spec", {}).get("channel", "")
            if mid and text:
                cut_texts[mid] = text
            if mid and ch:
                cut_channels[mid] = ch
            spec = cv.get("spec", {})
            smid = spec.get("moment_id", "")
            stext = spec.get("text", "")
            sch = spec.get("channel", "")
            if smid and stext:
                cut_texts[smid] = stext
            if smid and sch:
                cut_channels[smid] = sch

    # Also try window_records_map for missing texts
    wmap_path = os.path.join(SHADOW_OUT, "window_records_map.json")
    if os.path.exists(wmap_path):
        sys.path.insert(0, os.path.join(ROOT, "pipeline"))
        try:
            import select_by_id as S
            import eligibility as E
            with open(wmap_path) as f:
                wmap = json.load(f)
            for mid, wm in wmap.items():
                if mid in cut_texts:
                    continue
                try:
                    with open(wm["path"]) as f:
                        rec = json.load(f)
                    _, toks = S.tokens_from_record(rec)
                    cut_texts[mid] = E.spoken(toks[wm["w0"]:wm["w1"] + 1])
                except (OSError, ValueError, KeyError, TypeError):
                    pass
        except ImportError:
            pass

    # Enrich targets with text
    result = []
    for d in targets:
        cid = d["cut_id"]
        base = cid.split("~")[0]
        text = cut_texts.get(cid) or cut_texts.get(base)
        if not text:
            continue
        # Parse grok scores from raw_answer
        try:
            raw = json.loads(d.get("raw_answer", "{}"))
        except (json.JSONDecodeError, TypeError):
            raw = {}
        grok_scores = {a: raw.get(a) for a in AXES if raw.get(a) is not None}

        result.append({
            "cut_id": cid,
            "text": text,
            "channel": cut_channels.get(cid, cut_channels.get(base, "")),
            "grok_scores": grok_scores,
        })

    # Sort: by cut_id for reproducibility
    result.sort(key=lambda x: x["cut_id"])
    return result


def run_hook_refusal_replay(dry_run=False):
    """Replay unshadowed hook refusals and write to decisions.jsonl."""
    import hashlib as _hashlib
    from m1.shadow.decisions import write_decision, attempt_id, _now_et, AGREE, DISAGREE, UNMEASURED
    from m1.shadow.provider import (
        ShadowProvider, ShadowBudgetExhausted, ShadowIngestYield,
        ShadowPaidCallRefused,
    )

    targets = _load_unshadowed_hook_refusals()
    print(f"Unshadowed hook refusals with text: {len(targets)}")
    if not targets:
        print("Nothing to replay.")
        return

    if dry_run:
        for t in targets:
            prompt = _build_hook_prompt(t["text"], t["cut_id"])
            print(f"  {t['cut_id'][:20]} ch={t['channel'][:20]} prompt={len(prompt)}ch "
                  f"grok={t['grok_scores']}")
        return

    provider = ShadowProvider(budget=2000)
    RUN_LOCK_PATH = "/home/ultron/pp_m1_out/run/lock"
    LOCK_ONLY = ("heimdall:google/gemma-4-31b-it", "heimdall:openai/gpt-oss-20b")

    all_backends = provider.heimdall_backends()
    full_backends = [b for b in all_backends
                     if any(m in b for m in ("gemma", "gpt-oss", "mimo"))]
    # Add qwen
    for b in all_backends:
        if "qwen" in b and b not in full_backends:
            full_backends.append(b)
            break

    count = 0
    agree_total = 0
    disagree_total = 0
    unmeasured_total = 0

    for target in targets:
        cid = target["cut_id"]
        text = target["text"]
        prompt = _build_hook_prompt(text, cid)

        lock_held = os.path.exists(RUN_LOCK_PATH)
        if lock_held:
            backends = [b for b in full_backends if b in LOCK_ONLY]
        else:
            backends = full_backends

        for backend in backends:
            try:
                raw, usage, latency_s, status = provider.call(
                    backend, prompt, max_tokens=500, seed=7, timeout=120,
                )
            except ShadowBudgetExhausted as e:
                print(f"\n  BUDGET: {e}")
                _hook_finish(count, agree_total, disagree_total, unmeasured_total)
                return
            except ShadowPaidCallRefused as e:
                print(f"\n  REFUSED: {e}")
                _hook_finish(count, agree_total, disagree_total, unmeasured_total)
                return
            except ShadowIngestYield:
                print("YIELD")
                time.sleep(60)
                continue

            scores = _parse_hook_answer(raw, cid)
            if scores:
                clears = _clears_floor(scores)
                # Production was FAIL — agreement if shadow also fails
                if not clears:
                    agreement = AGREE
                else:
                    agreement = DISAGREE
                verdict = "PASS" if clears else "FAIL"
                parse_status = "ok"
            else:
                agreement = UNMEASURED
                verdict = None
                parse_status = "empty" if not raw else "malformed"

            did = _hashlib.sha256(f"hook:{cid}:{backend}:replay".encode()).hexdigest()
            d = {
                "decision_id": did,
                "attempt_id": attempt_id(),
                "ts_et": _now_et(),
                "role": "hook",
                "prompt_version": "hook_shadow_replay",
                "heard_words": text[:200],
                "predecessor_text": None,
                "policy_version": "consensus-20261212",
                "show_date": "",
                "cut_id": cid,
                "backend": backend,
                "model_revision": None,
                "raw_answer": json.dumps(scores, default=str)[:2000] if scores else (raw or "")[:2000],
                "parsed_verdict": verdict,
                "parse_status": parse_status,
                "latency_ms": latency_s * 1000,
                "recorded_paid_verdict": "FAIL",
                "agreement": agreement,
                "reconstructed": True,
                "source": "replay",
                "exact": False,
            }
            write_decision(d)
            count += 1

            if agreement == AGREE:
                agree_total += 1
            elif agreement == DISAGREE:
                disagree_total += 1
            else:
                unmeasured_total += 1

            sc = "." if parse_status == "ok" else "E"
            ac = "=" if agreement == AGREE else "X" if agreement == DISAGREE else "?"
            sys.stdout.write(f"{sc}{ac}")
            sys.stdout.flush()

            if count % 50 == 0:
                sys.stdout.write(f"\n  [{count}] agree={agree_total} disagree={disagree_total} "
                                 f"unmeasured={unmeasured_total}\n")
                sys.stdout.flush()

            time.sleep(0.5)

    _hook_finish(count, agree_total, disagree_total, unmeasured_total)


def _hook_finish(count, agree, disagree, unmeasured):
    sys.stdout.write("\n")
    print(f"Done: {count} calls")
    print(f"Agreement: agree={agree}, disagree={disagree}, unmeasured={unmeasured}")
    if agree + disagree > 0:
        print(f"Disagree rate: {disagree / (agree + disagree):.1%} ({disagree}/{agree + disagree})")
    from m1.shadow.report import generate_report
    text, path = generate_report()
    print(f"Report updated: {path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backend", type=str, action="append", default=None)
    parser.add_argument("--replay-refusals", action="store_true",
                        help="Replay unshadowed hook refusals from decisions.jsonl")
    parser.add_argument("--mimo-only", action="store_true",
                        help="Test only mimo-v2.6-flash-rl (24 calls for 8 new openers)")
    args = parser.parse_args()

    if args.replay_refusals:
        run_hook_refusal_replay(dry_run=args.dry_run)
    else:
        backends = args.backend
        if args.mimo_only:
            backends = ["heimdall:xiaomi/mimo-v2.6-flash-rl"]
        results = run_hook_shadow(
            backends=backends,
            dry_run=args.dry_run,
        )
        if results and not args.dry_run:
            write_results(results)
