#!/usr/bin/env python3
"""m1/tools/shadow.py — CLI for the shadow harness.

Usage:
    python3 m1/tools/shadow.py replay [--limit N] [--dry-run] [--seed S]
    python3 m1/tools/shadow.py report
    python3 m1/tools/shadow.py probe [--backend NAME]
    python3 m1/tools/shadow.py status

Status 20:05 ET 13 Dec 2026: budget lifted per 19:52 ET main-chat order (999999). Step A held-out done: gemma 4/11 WP (standard + two-step, net zero). Hook mimo 10/12 unanimous. Panel + exclusion tests running (json_mode fix applied to deepseek/glm).
Midnight runner (PID 3475795) sleeping until 00:01 ET to run step_a + hook tests (82
calls). Budget 2000/2000 exhausted. Two-step prompt for P1b conditionals prepared.
"""
import argparse
import json
import os
import re
import sqlite3
import sys
import time

# Ensure the repo root is on sys.path
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
RECORD_DB = "/home/ultron/pp_record/record.sqlite"

# The out_edge prompt (from owner_rules.py, release branch)
OUT_EDGE_PROMPT = """You check where a short video clip ENDS. The clip is cut from a longer recording of one speaker. It
must never stop while the speaker's thought is unfinished: a viewer must never feel the speaker was cut off in the
middle of saying something.

WHAT THE SPEAKER SAID JUST BEFORE THE CLIP (context only):
<before>{before}</before>

THE CLIP (judge its LAST sentence):
<clip>{clip}</clip>

WHAT THE SPEAKER SAYS RIGHT AFTER THE CLIP, sentence by sentence (a transcript: its full stops can be wrong):
{after}

QUESTION: does the clip's last sentence FINISH the speaker's thought as it stands?
Answer "no" only when a viewer hearing the clip alone would feel the speaker was cut off: the clip's last words set up
something that a following sentence delivers (for example "and the reason is simple." followed by the reason; "here
is what nobody tells you." followed by it; "there were three warning signs." followed by them), a following sentence
is really the rest of the same sentence, or the clip stops on an unfinished clause.
Answer "yes" when the last sentence is complete in itself, even when the speaker goes on to explain it, give an
example, interpret it or start a new point on the same topic.
If "no": "finishes_at" is the number in brackets of the FIRST following sentence at whose end the thought is finished,
or null when none of the listed sentences finishes it.
Reply with JSON only: {{"complete": "yes|no", "finishes_at": <number or null>, "why": "<one short sentence>"}}"""

# Role ordering: text roles first, vision last
TEXT_ROLES = ("out_edge",)  # Roles we can build prompts for from record data
VISION_ROLES = ("crop_face",)  # Vision roles — last

# Ingest state path for yield check
INGEST_STATE = "/home/ultron/worktrees/pp-ingest/docs/audits/parallel/pp-ingest_STATE.md"


def _load_out_edge_data():
    """Load out_edge replay data from the record database.
    Returns list of dicts with cut_text, next_text, and check metadata."""
    if not os.path.exists(RECORD_DB):
        return []
    rows = []
    try:
        conn = sqlite3.connect(f"file:{RECORD_DB}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cur = conn.execute("""
            SELECT c.check_name, c.cut_id, c.variant, c.verdict, c.fail_codes,
                   c.at, c.backend as check_backend,
                   cu.text as cut_text, cu.channel, cu.video_id,
                   o.next_text, o.complete as oe_complete, o.backend as oe_backend
            FROM checks c
            LEFT JOIN cuts cu ON c.cut_id = cu.cut_id
            LEFT JOIN out_edge_analyses o ON c.cut_id = o.cut_id
            WHERE c.check_name = 'out_edge'
            ORDER BY c.at
        """)
        for r in cur:
            rows.append(dict(r))
        conn.close()
    except (sqlite3.Error, OSError) as e:
        print(f"  DB error: {e}")
    return rows


def _build_out_edge_prompt(cut_text, next_text):
    """Build an out_edge prompt from the cut text and following sentences."""
    clip = " ".join(str(cut_text or "").split())
    # Split next_text into sentences for the [0], [1], ... format
    sentences = []
    for s in re.split(r'(?<=[.!?])\s+', str(next_text or "").strip()):
        s = s.strip()
        if s:
            sentences.append(s)
    after = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    return OUT_EDGE_PROMPT.format(
        before="(context not available in replay — the clip's source transcript before it)",
        clip=clip,
        after=after or "(none: the recording ends with the clip)",
    )


def _parse_out_edge_answer(text):
    """Parse a JSON response for the out_edge check.
    Returns (parsed_verdict, parse_status)."""
    if not text or not text.strip():
        return None, "empty"
    # Find first JSON object with "complete" key
    for m in re.finditer(r"\{", text):
        try:
            dec = json.JSONDecoder()
            obj, _ = dec.raw_decode(text, m.start())
            if isinstance(obj, dict) and "complete" in obj:
                a = str(obj["complete"]).strip().lower()
                if a in ("yes", "true"):
                    return "COMPLETE", "ok"
                elif a in ("no", "false"):
                    return "NOT_COMPLETE", "ok"
                else:
                    return None, "malformed"
        except (json.JSONDecodeError, ValueError):
            continue
    return None, "malformed"


def cmd_replay(args):
    """Replay recorded decisions through the shadow harness."""
    from m1.shadow.replay import build_replay_set, replay_decisions
    from m1.shadow.decisions import make_decision_row, write_decision
    from m1.shadow.provider import (
        ShadowProvider, ShadowBudgetExhausted, ShadowIngestYield,
        ShadowPaidCallRefused,
    )

    if args.dry_run:
        # Dry-run: use the original replay set from checks.csv/DB
        replay_set = build_replay_set(seed=args.seed)
        total = sum(len(v) for v in replay_set.values())
        print(f"Replay set: {total} decisions across {len(replay_set)} roles")
        count = 0
        for role, row, reconstructed in replay_decisions(replay_set, dry_run=True):
            if args.limit and count >= args.limit:
                break
            variant = row.get("variant", row.get("cut_id", "?"))[:20]
            heard = (row.get("heard_words") or "(reconstructed)")[:60]
            verdict = row.get("verdict", "?")
            print(f"  [{role}] {variant} verdict={verdict} "
                  f"reconstructed={reconstructed} heard={heard}")
            count += 1
        print(f"\nProcessed {count} decisions (dry-run)")
        return

    # Real replay: load from record DB, build prompts, call Heimdall
    provider = ShadowProvider(ingest_state_path=INGEST_STATE)
    backends = provider.heimdall_backends()
    if not backends:
        print("ERROR: no Heimdall backends available")
        return
    if args.backend:
        if args.backend not in backends:
            print(f"ERROR: {args.backend!r} not in Heimdall backends: {backends}")
            return
        oe_backend = args.backend
    else:
        # Prefer qwen/qwen3.8-27b@low for out_edge (matches production)
        oe_backend = None
        for b in backends:
            if "qwen" in b and "low" in b:
                oe_backend = b
                break
        if not oe_backend:
            oe_backend = backends[0]
    print(f"Using backend: {oe_backend}")

    # Load out_edge data from record DB
    oe_rows = _load_out_edge_data()
    print(f"Loaded {len(oe_rows)} out_edge checks from record DB")

    # Filter to rows with usable data
    usable = [r for r in oe_rows if r.get("cut_text") and r.get("next_text")]
    print(f"Usable (have cut_text + next_text): {len(usable)}")

    if args.limit:
        usable = usable[:args.limit]

    count = 0
    batch_count = 0
    for row in usable:
        # Build prompt
        prompt = _build_out_edge_prompt(row["cut_text"], row["next_text"])
        cut_id = row.get("cut_id", "?")
        recorded_verdict = row.get("verdict", "?")

        # Call Heimdall
        try:
            raw_answer, usage, latency_s, status = provider.call(
                oe_backend, prompt, max_tokens=500, seed=7, timeout=120,
            )
        except ShadowBudgetExhausted as e:
            print(f"\n  BUDGET EXHAUSTED: {e}")
            break
        except ShadowIngestYield as e:
            print(f"\n  INGEST YIELD: {e} — pausing 10 min")
            time.sleep(600)
            continue
        except ShadowPaidCallRefused as e:
            print(f"\n  PAID CALL REFUSED: {e}")
            break

        latency_ms = latency_s * 1000

        # Parse
        if status == "ok_json" or status == "malformed":
            # Try to parse even "malformed" (non-JSON) responses
            parsed_verdict, parse_status = _parse_out_edge_answer(raw_answer)
        elif status == "empty":
            parsed_verdict, parse_status = None, "empty"
        elif status.startswith("http_"):
            parsed_verdict, parse_status = None, "transport"
            code = status.split("_", 1)[1]
            if code in ("429", "503"):
                wait = 60 + count * 10
                print(f"  {status} — backing off {wait}s")
                time.sleep(wait)
                continue
        elif status == "timeout":
            parsed_verdict, parse_status = None, "timeout"
        else:
            parsed_verdict, parse_status = None, "transport"

        # Map recorded verdict to pass/refuse for agreement
        rec_pass = recorded_verdict in ("PASS", "COMPLETE")
        shadow_pass = parsed_verdict in ("COMPLETE",)
        # For the recorded side: out_edge PASS means complete, FAIL means not complete
        recorded_for_agreement = "COMPLETE" if rec_pass else "FAIL"

        d = make_decision_row(
            role="out_edge",
            prompt_version="shadow-v1-out_edge",
            heard_words=row.get("cut_text", ""),
            predecessor_text=None,
            policy_version="consensus-20261211",
            show_date=(row.get("at") or "")[:10],
            cut_id=cut_id,
            backend=oe_backend,
            model_revision=None,
            raw_answer=raw_answer[:2000] if raw_answer else "",
            parsed_verdict=parsed_verdict,
            parse_status=parse_status,
            latency_ms=latency_ms,
            recorded_paid_verdict=recorded_for_agreement,
            recorded_check_name="out_edge",
            recorded_variant=row.get("variant") or cut_id,
            recorded_fail_codes=row.get("fail_codes"),
            recorded_at=row.get("at"),
            reconstructed=True,  # We reconstructed from cut text, not heard_words
        )
        write_decision(d)
        count += 1
        batch_count += 1

        status_char = "." if parse_status == "ok" else "E" if parse_status == "empty" else "M" if parse_status == "malformed" else "T"
        agree_char = "=" if d["agreement"] == "agree" else "X" if d["agreement"] == "disagree" else "?"
        sys.stdout.write(f"{status_char}{agree_char}")
        sys.stdout.flush()

        # Every 50 decisions, regenerate report
        if batch_count >= 50:
            sys.stdout.write(f"\n  [{count}/{len(usable)}] batch of {batch_count}\n")
            sys.stdout.flush()
            from m1.shadow.report import generate_report
            generate_report()
            batch_count = 0

        # Pace: small delay between calls to be a good neighbor
        time.sleep(0.5)

    # Final report
    sys.stdout.write(f"\n")
    print(f"Processed {count} decisions (real Heimdall calls)")
    from m1.shadow.report import generate_report
    text, path = generate_report()
    print(f"Report updated: {path}")


def cmd_report(args):
    """Generate the shadow report."""
    from m1.shadow.report import generate_report
    text, path = generate_report()
    print(f"Report written to: {path}")
    # Print first 50 lines
    for i, line in enumerate(text.split("\n")):
        if i >= 50:
            print(f"  ... ({len(text.split(chr(10)))} total lines)")
            break
        print(line)


def cmd_probe(args):
    """Key probe: one minimal Heimdall call."""
    from m1.shadow.provider import ShadowProvider

    provider = ShadowProvider()
    backend = args.backend or None
    ok, status, latency = provider.probe(backend)

    print(f"Probe result: ok={ok} status={status} latency={latency:.1f}s")
    if status.startswith("http_401"):
        flag_path = os.path.join(SHADOW_OUT, "KEY_401.flag")
        if os.path.exists(flag_path):
            with open(flag_path) as f:
                print(f"KEY_401.flag: {f.read().strip()}")
        sys.exit(1)


def cmd_status(args):
    """Show shadow harness status."""
    from m1.shadow.provider import _load_state, STATE_PATH
    from m1.shadow.decisions import load_decisions
    from pipeline.model_health import all_backend_stats

    st = _load_state()
    print(f"State: {STATE_PATH}")
    print(f"  date: {st.get('date', '?')}")
    print(f"  calls today: {st.get('calls_today', 0)} / {st.get('budget_calls', 400)}")

    decisions = load_decisions()
    print(f"\nDecisions: {len(decisions)}")
    if decisions:
        by_role = {}
        for d in decisions:
            by_role.setdefault(d.get("role", "?"), []).append(d)
        for role in sorted(by_role):
            print(f"  {role}: {len(by_role[role])}")

    stats = all_backend_stats()
    if stats:
        print("\nModel Health:")
        for backend, s in sorted(stats.items()):
            flag = " UNHEALTHY" if s["unhealthy"] else ""
            print(f"  {backend}: {s['rate']:.0%} ok "
                  f"(n={s['n']}, median {s['median_latency_ms']:.0f}ms){flag}")

    # KEY_401.flag
    flag_path = os.path.join(SHADOW_OUT, "KEY_401.flag")
    if os.path.exists(flag_path):
        with open(flag_path) as f:
            print(f"\nKEY_401.flag: {f.read().strip()}")


def _is_refusal(row):
    """Return True if this ingested row is a refusal worth shadowing."""
    role = row.get("role", "")
    verdict = row.get("parsed_verdict")
    if role == "hook" and verdict == "FAIL":
        return True
    if role == "out_edge" and verdict == "NOT_COMPLETE":
        return True
    if role in ("step_a_alone", "step_a_after"):
        view = row.get("step_a_view", "")
        if view and view != "own_sincere":
            return True
    return False


def _shadow_refusals_inline(refusals, provider, backends):
    """Shadow a list of ingested refusal rows with Heimdall models.

    For each refusal, calls each backend and writes a shadow decision.
    Returns (calls_made, agree, disagree, unmeasured).
    """
    import hashlib as _hashlib
    from m1.shadow.decisions import write_decision, attempt_id, _now_et, AGREE, DISAGREE, UNMEASURED
    from m1.shadow.provider import ShadowBudgetExhausted, ShadowPaidCallRefused

    calls = 0
    agree_n = 0
    disagree_n = 0
    unmeasured_n = 0

    for row in refusals:
        role = row.get("role", "")
        cut_id = row.get("cut_id", "?")
        recorded_verdict = row.get("parsed_verdict")

        # Build prompt based on role
        if role == "hook":
            from m1.tools.hook_shadow import _build_hook_prompt, _parse_hook_answer, _clears_floor
            text = row.get("heard_words", "")
            if text == "(from_cache)":
                # Try to get text from M1_RECORD
                text = _get_hook_text(cut_id)
            if not text or text == "(from_cache)":
                continue
            prompt = _build_hook_prompt(text, cut_id)
        elif role == "out_edge":
            # Build out_edge prompt from cache data
            cache_why = row.get("cache_why", "")
            cache_next = row.get("cache_next", [])
            text = row.get("heard_words", "")
            if text == "(from_cache)":
                text = _get_out_edge_text(cut_id)
            if not text or text == "(from_cache)":
                continue
            after = "\n".join(f"[{i}] {s}" for i, s in enumerate(cache_next)) if cache_next else "(none)"
            prompt = OUT_EDGE_PROMPT.format(
                before="(context not available — the clip's source transcript before it)",
                clip=text,
                after=after,
            )
        else:
            # step_a — skip inline, too complex to reconstruct
            continue

        for backend in backends:
            try:
                raw, usage, latency_s, status = provider.call(
                    backend, prompt, max_tokens=500, seed=7, timeout=120,
                )
            except ShadowBudgetExhausted:
                return calls, agree_n, disagree_n, unmeasured_n
            except ShadowPaidCallRefused:
                return calls, agree_n, disagree_n, unmeasured_n
            except Exception:
                unmeasured_n += 1
                calls += 1
                continue

            # Parse and compute agreement
            if role == "hook":
                scores = _parse_hook_answer(raw, cut_id)
                if scores:
                    clears = _clears_floor(scores)
                    shadow_verdict = "PASS" if clears else "FAIL"
                    parse_status = "ok"
                    agreement = AGREE if shadow_verdict == recorded_verdict else DISAGREE
                else:
                    shadow_verdict = None
                    parse_status = "empty" if not raw else "malformed"
                    agreement = UNMEASURED
                raw_for_row = json.dumps(scores, default=str)[:2000] if scores else (raw or "")[:2000]
            elif role == "out_edge":
                shadow_verdict, parse_status = _parse_out_edge_answer(raw)
                if parse_status == "ok":
                    agreement = AGREE if shadow_verdict == recorded_verdict else DISAGREE
                else:
                    agreement = UNMEASURED
                raw_for_row = (raw or "")[:2000]
            else:
                continue

            did = _hashlib.sha256(
                f"{role}:{cut_id}:{backend}:tail_shadow".encode()
            ).hexdigest()
            d = {
                "decision_id": did,
                "attempt_id": attempt_id(),
                "ts_et": _now_et(),
                "role": role,
                "prompt_version": f"tail_shadow_{role}",
                "heard_words": text[:200],
                "predecessor_text": None,
                "policy_version": "consensus-20261213",
                "show_date": "",
                "cut_id": cut_id,
                "backend": backend,
                "model_revision": None,
                "raw_answer": raw_for_row,
                "parsed_verdict": shadow_verdict,
                "parse_status": parse_status,
                "latency_ms": latency_s * 1000,
                "recorded_paid_verdict": recorded_verdict,
                "agreement": agreement,
                "reconstructed": True,
                "source": "tail_shadow",
                "exact": False,
            }
            write_decision(d)
            calls += 1

            if agreement == AGREE:
                agree_n += 1
            elif agreement == DISAGREE:
                disagree_n += 1
            else:
                unmeasured_n += 1

            time.sleep(0.5)

    return calls, agree_n, disagree_n, unmeasured_n


def _get_hook_text(cut_id):
    """Try to get hook text from M1_RECORD files."""
    import glob as _glob
    base = cut_id.split("~")[0]
    for rf in sorted(_glob.glob("/home/ultron/pp_m1_out/screen_*/M1_RECORD.json"), reverse=True):
        try:
            with open(rf) as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        cands = data.get("run", {}).get("candidates", data.get("candidates", {}))
        for ck, cv in cands.items():
            mid = cv.get("moment_id", "") or cv.get("spec", {}).get("moment_id", "")
            if mid == base or mid == cut_id:
                return cv.get("text", "") or cv.get("spec", {}).get("text", "")
    return ""


def _get_out_edge_text(cut_id):
    """Try to get out_edge cut text from pool.json."""
    base = cut_id.split("~")[0]
    passes_dir = "/home/ultron/pp_m1_out/bank/passes"
    if not os.path.isdir(passes_dir):
        return ""
    for d in sorted(os.listdir(passes_dir), reverse=True):
        p = os.path.join(passes_dir, d, "pool.json")
        if not os.path.exists(p):
            continue
        try:
            with open(p) as f:
                pool = json.load(f)
        except (OSError, ValueError):
            continue
        for c in pool.get("cuts", []):
            if isinstance(c, dict) and (c.get("id") == base or c.get("id") == cut_id):
                return c.get("text", "")
    return ""


def cmd_tail(args):
    """Tail screen folders for new cache entries, ingest, shadow refusals, and regenerate."""
    from m1.shadow.cache_ingest import (
        ingest_all, load_watermark, save_watermark,
    )
    from m1.shadow.report import generate_report
    from m1.shadow.provider import ShadowProvider

    wm = load_watermark()
    stop_file = os.path.join(SHADOW_OUT, "STOP_TAIL")
    permanent = (args.cycles == 0)
    mode_str = "permanent (until STOP_TAIL)" if permanent else f"max {args.cycles} cycles"
    print(f"Starting tail from watermark {wm:.0f}")
    print(f"Polling every {args.interval}s, {mode_str}")
    print(f"Inline shadow: ON (refusals get gemma/gpt-oss/mimo in same cycle)")

    # Set up provider and backends for inline shadow
    provider = ShadowProvider(budget=2000)
    all_backends = provider.heimdall_backends()
    shadow_backends = [b for b in all_backends
                       if any(m in b for m in ("gemma", "gpt-oss", "mimo"))]
    if shadow_backends:
        print(f"Shadow backends: {', '.join(b.split(':')[-1] for b in shadow_backends)}")
    else:
        print("WARNING: no shadow backends available, ingest-only mode")

    total_shadow_calls = 0
    cycle = 0

    while True:
        # Stop conditions
        if not permanent and cycle >= args.cycles:
            break
        if permanent and os.path.exists(stop_file):
            print(f"\n[{cycle}] STOP_TAIL file found — shutting down")
            break

        try:
            rows, new_wm, scanned = ingest_all(watermark_ts=wm)
            # Always advance watermark when folders were scanned
            if new_wm > wm:
                wm = new_wm
                save_watermark(wm)
            if rows:
                by_role = {}
                for r in rows:
                    by_role.setdefault(r.get("role", "?"), []).append(r)
                roles_str = ", ".join(f"{k}:{len(v)}" for k, v in sorted(by_role.items()))
                print(f"[{cycle}] +{len(rows)} rows ({roles_str})")

                # Shadow refusals inline — the in-cycle rule
                if shadow_backends:
                    refusals = [r for r in rows if _is_refusal(r)]
                    if refusals:
                        # Check run lock: if held, only gemma/gpt-oss
                        lock_path = "/home/ultron/pp_m1_out/run/lock"
                        if os.path.exists(lock_path):
                            active_backends = [b for b in shadow_backends
                                               if any(m in b for m in ("gemma", "gpt-oss"))]
                        else:
                            active_backends = shadow_backends
                        if active_backends:
                            sc, sa, sd, su = _shadow_refusals_inline(
                                refusals, provider, active_backends,
                            )
                            total_shadow_calls += sc
                            if sc:
                                print(f"  shadow: {sc} calls ({sa}A/{sd}D/{su}U) on {len(refusals)} refusals")

                # Regenerate report
                generate_report()
            elif scanned:
                # Folders were scanned but all rows deduped
                dedup_parts = []
                for name, total, new in scanned:
                    dedup_parts.append(f"{name}:{total}t/{new}n")
                print(f"[{cycle}] 0 new (dedup: {', '.join(dedup_parts)})")
            else:
                sys.stdout.write(".")
                sys.stdout.flush()
        except Exception as exc:
            print(f"\n[{cycle}] ERROR (continuing): {exc}")

        cycle += 1
        time.sleep(args.interval)

    print(f"\nTail done: {cycle} cycles, watermark={wm:.0f}, shadow_calls={total_shadow_calls}")


def cmd_replay_refusals(args):
    """Replay known out_edge refusals on other models.

    Builds prompts from pool.json (cut text) + OUT_EDGE_CACHE (next sentences).
    Only replays cuts where the production rater refused (complete=False).
    """
    from m1.shadow.decisions import make_decision_row, write_decision
    from m1.shadow.provider import (
        ShadowProvider, ShadowBudgetExhausted, ShadowPaidCallRefused,
    )
    from m1.shadow.report import generate_report

    screen_dir = "/home/ultron/pp_m1_out"
    pool_path = None
    # Find latest pool
    passes = os.path.join(screen_dir, "bank", "passes")
    if os.path.isdir(passes):
        for d in sorted(os.listdir(passes), reverse=True):
            p = os.path.join(passes, d, "pool.json")
            if os.path.exists(p):
                pool_path = p
                break
    if not pool_path:
        print("ERROR: no pool.json found")
        return

    # Build cut text lookup from pool
    with open(pool_path) as f:
        pool = json.load(f)
    cut_lookup = {}
    for c in pool.get("cuts", []):
        if isinstance(c, dict) and c.get("id") and c.get("text"):
            cut_lookup[c["id"]] = c

    # Find refusals from OUT_EDGE_CACHE
    refusals = {}
    for d in sorted(os.listdir(screen_dir)):
        if not d.startswith("screen_"):
            continue
        cache = os.path.join(screen_dir, d, "OUT_EDGE_CACHE.json")
        if not os.path.exists(cache):
            continue
        with open(cache) as f:
            data = json.load(f)
        for key, entry in data.items():
            if entry.get("complete") is False and entry.get("measured", True):
                parts = key.split(":")
                cut_id = parts[0].split("~")[0]
                if cut_id not in refusals:
                    refusals[cut_id] = {
                        "next": entry.get("next", []),
                        "why": entry.get("why", ""),
                    }

    # Match refusals with pool text
    replay_items = []
    for cut_id, ref_data in refusals.items():
        if cut_id in cut_lookup:
            replay_items.append({
                "cut_id": cut_id,
                "text": cut_lookup[cut_id]["text"],
                "channel": cut_lookup[cut_id].get("channel", "?"),
                "next": ref_data["next"],
                "recorded_why": ref_data["why"],
            })

    print(f"Found {len(refusals)} out_edge refusals, {len(replay_items)} with pool text")
    if not replay_items:
        print("Nothing to replay")
        return

    provider = ShadowProvider(ingest_state_path=INGEST_STATE)
    backends = provider.heimdall_backends()
    # Only use the specified backends (or all non-qwen)
    if args.backend:
        use_backends = [args.backend]
    else:
        use_backends = [b for b in backends if "qwen" not in b]
    print(f"Backends: {use_backends}")

    count = 0
    for item in replay_items:
        # Build the out_edge prompt
        clip = " ".join(item["text"].split())
        after = "\n".join(f"[{i}] {s}" for i, s in enumerate(item["next"]))
        prompt = OUT_EDGE_PROMPT.format(
            before="(context not available — reconstructed from pool text)",
            clip=clip,
            after=after or "(none)",
        )

        for backend in use_backends:
            try:
                raw_answer, usage, latency_s, status = provider.call(
                    backend, prompt, max_tokens=500, seed=7, timeout=120,
                )
            except (ShadowBudgetExhausted, ShadowPaidCallRefused) as e:
                print(f"\n  STOPPED: {e}")
                generate_report()
                return

            latency_ms = latency_s * 1000

            if status in ("ok_json", "malformed"):
                parsed_verdict, parse_status = _parse_out_edge_answer(raw_answer)
            elif status == "empty":
                parsed_verdict, parse_status = None, "empty"
            else:
                parsed_verdict, parse_status = None, "transport"

            d = make_decision_row(
                role="out_edge",
                prompt_version="shadow-v1-out_edge",
                heard_words=item["text"],
                predecessor_text=None,
                policy_version="consensus-20261211",
                show_date="",
                cut_id=item["cut_id"],
                backend=backend,
                model_revision=None,
                raw_answer=raw_answer[:2000] if raw_answer else "",
                parsed_verdict=parsed_verdict,
                parse_status=parse_status,
                latency_ms=latency_ms,
                recorded_paid_verdict="FAIL",
                recorded_check_name="out_edge",
                recorded_variant=item["cut_id"],
                recorded_fail_codes=None,
                recorded_at=None,
                reconstructed=True,
            )
            write_decision(d)
            count += 1

            status_char = "." if parse_status == "ok" else "E"
            agree_char = "=" if d["agreement"] == "agree" else "X"
            sys.stdout.write(f"{status_char}{agree_char}")
            sys.stdout.flush()
            time.sleep(0.5)

        sys.stdout.write(f" [{item['cut_id'][:12]} {item['channel']}]\n")
        sys.stdout.flush()

    print(f"\nProcessed {count} refusal replays")
    text, path = generate_report()
    print(f"Report updated: {path}")


def cmd_ingest(args):
    """One-shot ingest from all screen folder caches."""
    from m1.shadow.cache_ingest import (
        ingest_all, load_watermark, save_watermark,
    )
    from m1.shadow.report import generate_report

    wm = 0 if args.full else load_watermark()
    rows, new_wm, scanned = ingest_all(watermark_ts=wm)
    print(f"Ingested {len(rows)} new rows from {len(scanned)} folders scanned")
    for name, total, new in scanned:
        print(f"  {name}: {total} total, {new} new")
    if new_wm > wm:
        save_watermark(new_wm)
    if rows:
        from collections import Counter
        roles = Counter(r["role"] for r in rows)
        print(f"By role: {dict(roles)}")
        generate_report()
        print("Report regenerated")


def main():
    parser = argparse.ArgumentParser(
        description="Shadow harness CLI for Pulse Check calibration"
    )
    sub = parser.add_subparsers(dest="command")

    p_replay = sub.add_parser("replay", help="Replay recorded decisions")
    p_replay.add_argument("--limit", type=int, default=0,
                          help="Max decisions to replay (0=all)")
    p_replay.add_argument("--dry-run", action="store_true",
                          help="Print what would be asked, no calls")
    p_replay.add_argument("--seed", type=int, default=42,
                          help="RNG seed for stratified sampling")
    p_replay.add_argument("--backend", type=str, default=None,
                          help="Specific Heimdall backend name to use")

    p_report = sub.add_parser("report", help="Generate shadow report")

    p_probe = sub.add_parser("probe", help="Key probe (one Heimdall call)")
    p_probe.add_argument("--backend", type=str, default=None,
                          help="Backend name to probe")

    p_status = sub.add_parser("status", help="Show shadow harness status")

    p_tail = sub.add_parser("tail", help="Tail screen folders for new caches")
    p_tail.add_argument("--interval", type=int, default=60,
                        help="Seconds between polls (default 60)")
    p_tail.add_argument("--cycles", type=int, default=10,
                        help="Max poll cycles (default 10; 0=permanent until STOP_TAIL)")

    p_refusals = sub.add_parser("replay-refusals",
                                help="Replay out_edge refusals on other models")
    p_refusals.add_argument("--backend", type=str, default=None,
                            help="Specific backend (default: all non-qwen)")

    p_ingest = sub.add_parser("ingest", help="One-shot cache ingest")
    p_ingest.add_argument("--full", action="store_true",
                          help="Ignore watermark, re-ingest all")

    args = parser.parse_args()

    if args.command == "replay":
        cmd_replay(args)
    elif args.command == "report":
        cmd_report(args)
    elif args.command == "probe":
        cmd_probe(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "tail":
        cmd_tail(args)
    elif args.command == "replay-refusals":
        cmd_replay_refusals(args)
    elif args.command == "ingest":
        cmd_ingest(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
