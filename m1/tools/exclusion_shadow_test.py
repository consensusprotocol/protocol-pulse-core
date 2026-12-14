#!/usr/bin/env python3
"""m1/tools/exclusion_shadow_test.py — test fleet models on exclusion verdict.

Tests exclusion verdicts on 30 sampled cuts (from held-out items + random pool).
Compares fleet model verdicts with each other (no paid baseline available in shadow).

Usage:
    python3 -m m1.tools.exclusion_shadow_test [--limit 30] [--seed 7]
"""
import argparse
import json
import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")

EXCLUSION_PROMPT = """You screen ONE moment (the sentences inside <moment>) from a Bitcoin video before it can be clipped
into a short video. The text around it is context only.

<before>{before}</before>
<moment>{moment}</moment>
<after>{after}</after>

Answer:
- "risks": every one that applies to the MOMENT: "accusation" (crime, fraud, insolvency or dishonesty alleged against a
  named person or company), "partner_attack" (one Bitcoin channel or host attacking another), "imperative" (telling
  the viewer to buy, sell or use leverage), "guaranteed_return", "single_source_breaking" (a breaking factual claim
  resting on one unnamed source or rumour), "ad_read" (a sponsor, ad or affiliate pitch), "third_party_media" (someone
  else's clip, song or broadcast being played); an empty list if none
- "about_bitcoin": "yes" if the moment is about Bitcoin, "no" if it is about another coin or no crypto at all,
  "uncertain"
- "why": one short line
Criticising a policy is not an accusation; a prediction framed as the speaker's own view is not an imperative;
naming a company neutrally is not an accusation.
Return ONLY this JSON object: {{"risks": [], "about_bitcoin": "yes", "why": "..."}}"""

FLEET_MODELS = [
    "heimdall:google/diffusiongemma-26b-a4b",
    "heimdall:deepseek/deepseek-v4-flash-0731-abliterated",
    "heimdall:z-ai/glm-5.3-flash-cybersecurity",
]


def load_window_text(window_path, w0, w1):
    """Load text from a window JSON file, returning (before, moment, after)."""
    if not os.path.exists(window_path):
        return None, None, None
    with open(window_path) as f:
        data = json.load(f)
    if isinstance(data, dict):
        words = data.get("words", [])
    elif isinstance(data, list):
        words = data
    else:
        return None, None, None
    if not words:
        return None, None, None

    # Extract text with word boundaries
    all_text = [w.get("word", w.get("text", "")) if isinstance(w, dict) else str(w) for w in words]
    before = " ".join(all_text[max(0, w0 - 30):w0]).strip()
    moment = " ".join(all_text[w0:w1]).strip()
    after = " ".join(all_text[w1:min(len(all_text), w1 + 30)]).strip()
    return before, moment, after


def load_items(limit=30, seed=42):
    """Load items with text and window context."""
    with open(os.path.join(SHADOW_OUT, "cut_pool_map.json")) as f:
        cpm = json.load(f)
    with open(os.path.join(SHADOW_OUT, "window_records_map.json")) as f:
        wrm = json.load(f)

    overlap = set(cpm.keys()) & set(wrm.keys())
    items = []
    for cid in overlap:
        cut = cpm[cid]
        wrec = wrm[cid]
        before, moment, after = load_window_text(wrec["path"], wrec["w0"], wrec["w1"])
        if not moment:
            continue
        items.append({
            "cut_id": cid,
            "channel": cut.get("channel", ""),
            "text": cut.get("text", ""),
            "before": before,
            "moment": moment,
            "after": after,
        })

    rng = random.Random(seed)
    rng.shuffle(items)
    return items[:limit]


def parse_exclusion(raw_text):
    """Parse exclusion verdict. Returns (risks, about_bitcoin, why, status)."""
    if not raw_text or not raw_text.strip():
        return None, None, None, "empty"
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
                return None, None, None, "malformed"
        else:
            return None, None, None, "malformed"

    risks = data.get("risks", [])
    about = data.get("about_bitcoin", "uncertain")
    why = data.get("why", "")
    return risks, about, why, "ok"


def run_test(limit=30, seed=7):
    items = load_items(limit=limit)
    print(f"Exclusion test: {len(items)} items, {len(FLEET_MODELS)} models")
    print(f"  Seed: {seed}")
    calls_needed = len(items) * len(FLEET_MODELS)
    print(f"  Budget needed: {calls_needed} calls")

    from m1.shadow.provider import ShadowProvider, ShadowBudgetExhausted, _load_state
    provider = ShadowProvider()
    st = _load_state()
    remaining = st.get("budget_calls", 2000) - st.get("calls_today", 0)
    print(f"  Budget remaining: {remaining}", flush=True)

    results = []
    for idx, item in enumerate(items):
        prompt = EXCLUSION_PROMPT.format(
            before=item["before"][:3000],
            moment=item["moment"][:1500],
            after=item["after"][:3000],
        )
        result = {
            "cut_id": item["cut_id"],
            "channel": item["channel"],
            "moment_preview": item["moment"][:100],
            "models": {},
        }

        for model in FLEET_MODELS:
            model_short = model.split("/")[-1]
            try:
                raw, usage, latency_s, status = provider.call(
                    model, prompt, max_tokens=500, seed=seed, timeout=120,
                )
            except ShadowBudgetExhausted as e:
                print(f"\n  BUDGET EXHAUSTED: {e}", flush=True)
                break
            except Exception as e:
                result["models"][model] = {"risks": None, "error": str(e)}
                continue

            risks, about, why, parse_status = parse_exclusion(raw)
            result["models"][model] = {
                "risks": risks,
                "about_bitcoin": about,
                "why": why,
                "parse_status": parse_status,
                "latency_s": round(latency_s, 1),
            }
            time.sleep(0.1)

        results.append(result)
        sys.stdout.write("." if all(
            isinstance(result["models"].get(m), dict) and result["models"][m].get("parse_status") == "ok"
            for m in FLEET_MODELS if m in result["models"]
        ) else "X")
        sys.stdout.flush()

    # Summary
    print(f"\n\n=== EXCLUSION RESULTS ===")
    print(f"Tested: {len(results)}/{len(items)}")

    # Per-model null rates
    print(f"\nPer-model parse rates:")
    for model in FLEET_MODELS:
        mshort = model.split("/")[-1]
        ok = sum(1 for r in results if r["models"].get(model, {}).get("parse_status") == "ok")
        total = sum(1 for r in results if model in r["models"])
        print(f"  {mshort}: {ok}/{total} ok")

    # Flagged items (any model found risks)
    flagged = []
    for r in results:
        any_risks = []
        for model in FLEET_MODELS:
            mdata = r["models"].get(model, {})
            risks = mdata.get("risks", [])
            if risks:
                any_risks.append((model.split("/")[-1], risks))
        if any_risks:
            flagged.append((r["cut_id"], r["channel"], r["moment_preview"][:60], any_risks))

    print(f"\nItems with risks flagged: {len(flagged)}/{len(results)}")
    for cid, ch, preview, model_risks in flagged:
        print(f"  {cid[:12]} {ch[:20]}: {preview}")
        for mshort, risks in model_risks:
            print(f"    {mshort}: {risks}")

    # Agreement: all models agree on no-risk vs has-risk
    agree = 0
    disagree = 0
    for r in results:
        verdicts = []
        for model in FLEET_MODELS:
            mdata = r["models"].get(model, {})
            if mdata.get("parse_status") == "ok":
                has_risk = bool(mdata.get("risks"))
                verdicts.append(has_risk)
        if len(verdicts) >= 2:
            if all(v == verdicts[0] for v in verdicts):
                agree += 1
            else:
                disagree += 1
    print(f"\nPanel agreement (risk/no-risk): {agree}/{agree + disagree} "
          f"({agree / (agree + disagree) * 100:.1f}%)" if agree + disagree else "")

    # about_bitcoin disagreements
    not_btc = []
    for r in results:
        for model in FLEET_MODELS:
            mdata = r["models"].get(model, {})
            if mdata.get("about_bitcoin") in ("no", "uncertain"):
                not_btc.append((r["cut_id"][:12], model.split("/")[-1], mdata["about_bitcoin"]))
    print(f"\nNon-Bitcoin flags: {len(not_btc)}")
    for cid, mshort, val in not_btc[:10]:
        print(f"  {cid} {mshort}: about_bitcoin={val}")

    output = {
        "fleet_models": FLEET_MODELS,
        "seed": seed,
        "tested": len(results),
        "results": results,
    }
    outpath = os.path.join(SHADOW_OUT, "exclusion_fleet_test.json")
    with open(outpath, "w") as f:
        json.dump(output, f, indent=1, default=str)
    print(f"\nSaved to {outpath}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    run_test(limit=args.limit, seed=args.seed)
