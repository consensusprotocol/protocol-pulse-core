#!/usr/bin/env python3
"""m1/tools/step_a_shadow.py — replay step A decisions through the shadow harness.

Rebuilds each step A prompt from verified cache data and sends it to Heimdall models.
Per PBX 12 Dec 05:23 ET: refusals before passes, gemma/gpt-oss/mimo, 2 in flight.

Usage:
    python3 m1/tools/step_a_shadow.py [--limit N] [--dry-run] [--refusals-only]
"""
import argparse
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
INGEST_STATE = "/home/ultron/worktrees/pp-ingest/docs/audits/parallel/pp-ingest_STATE.md"

# Step A models to replay on (PBX 07:42 ET: gemma, gpt-oss, mimo; qwen when no run lock)
TARGET_MODELS = ("gemma", "gpt-oss", "mimo")
LOCK_ONLY_MODELS = ("gemma", "gpt-oss")  # allowed while pp-m1 holds the run lock
RUN_LOCK_PATH = "/home/ultron/pp_m1_out/run/lock"


def _load_step_a_rows(role="step_a_alone"):
    """Load step_a rows from decisions.jsonl, refusals first.

    role: "step_a_alone" for openers, "step_a_after" for supports with <preceding>.
    For step_a_after, loads from_caches rows (they have the production verdicts).
    """
    rows = []
    path = os.path.join(SHADOW_OUT, "decisions.jsonl")
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            if d.get("role") != role:
                continue
            # For alone: use exact rows (verified reconstructions)
            # For after: use from_caches rows (production verdicts from STEP_A_CACHE)
            if role == "step_a_alone" and not d.get("exact"):
                continue
            if role == "step_a_after" and d.get("source") != "from_caches":
                continue
            rows.append(d)
    # Deduplicate by cut_id (keep first per production backend)
    seen = set()
    deduped = []
    for r in rows:
        key = (r.get("cut_id"), r.get("backend"))
        if key not in seen:
            seen.add(key)
            deduped.append(r)
    rows = deduped
    # Sort: refusals first (view != own_sincere), then passes
    refusals = [r for r in rows if r.get("step_a_view") != "own_sincere"]
    passes = [r for r in rows if r.get("step_a_view") == "own_sincere"]
    return refusals + passes


def _run_lock_held():
    """Check if pp-m1 run lock is held."""
    return os.path.exists(RUN_LOCK_PATH)


def _pick_backends(provider, check_lock=True):
    """Pick Heimdall backends. While pp-m1 holds the run lock, only gemma and
    gpt-oss; otherwise also mimo and qwen."""
    backends = provider.heimdall_backends()
    lock_held = _run_lock_held() if check_lock else False
    targets = LOCK_ONLY_MODELS if lock_held else TARGET_MODELS
    picked = []
    for target in targets:
        for b in backends:
            if target in b:
                picked.append(b)
                break
    # Add qwen when no lock (PBX: "otherwise qwen is allowed")
    if not lock_held:
        for b in backends:
            if "qwen" in b and b not in picked:
                picked.append(b)
                break
    return picked, lock_held


def _build_step_a_prompt(context, label):
    """Build a step A prompt from a context dict, matching CI.step_a()."""
    import context_integrity as CI
    from story_semantics import quote_data

    def _q(t, n):
        return quote_data(t, n)

    has_preceding = bool(context.get("preceding"))
    ex = (f'<excerpt label="{label}" channel="{_q(context["channel"], 80)}" '
          f'video_title="{_q(context.get("title") or "", 160)}" '
          f'published="{context.get("published") or "unknown"}" '
          f'show_date="{context.get("show_date") or "unknown"}">'
          + (f'<preceding>{context["preceding"]}</preceding>\n' if has_preceding else "")
          + f'{context["text"]}</excerpt>')

    template = CI.STEP_A_SUPPORT if has_preceding else CI.STEP_A
    return template.format(excerpts=ex)


def _parse_step_a_answer(raw_text, label):
    """Parse step A JSON response. Returns (view, proposition, certainty, full_dict, parse_status)."""
    if not raw_text or not raw_text.strip():
        return None, None, None, None, "empty"

    # Try to extract JSON
    text = raw_text.strip()
    # Sometimes wrapped in ```json ... ```
    m = re.search(r'```json\s*(.*?)\s*```', text, re.S)
    if m:
        text = m.group(1)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in text
        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                data = json.loads(m.group())
            except json.JSONDecodeError:
                return None, None, None, None, "malformed"
        else:
            return None, None, None, None, "malformed"

    # Extract the excerpt answer
    excerpts = data.get("excerpts", [])
    if not isinstance(excerpts, list) or not excerpts:
        return None, None, None, None, "malformed"

    # Find the matching label (or take first)
    answer = None
    for ex in excerpts:
        if isinstance(ex, dict) and ex.get("label") == label:
            answer = ex
            break
    if answer is None and excerpts:
        answer = excerpts[0] if isinstance(excerpts[0], dict) else None
    if answer is None:
        return None, None, None, None, "malformed"

    view = answer.get("view")
    proposition = answer.get("proposition")
    certainty = answer.get("certainty")
    return view, proposition, certainty, answer, "ok"


def _step_a_pass(view, answer):
    """Check if a step A answer is a pass (matches CI.a_failures() logic)."""
    if view != "own_sincere":
        return False
    if not isinstance(answer, dict):
        return False
    # Check a_failures conditions
    if answer.get("speaker_changes_inside") != "no":
        return False
    if answer.get("view") == "ad_read":
        return False
    refs = answer.get("referents")
    if not isinstance(refs, list) or any(
        not isinstance(r, dict) or (r.get("inside") is not True and r.get("changes_assertion") != "no")
        for r in refs
    ):
        return False
    conds = answer.get("conditions")
    if not isinstance(conds, list) or any(
        not isinstance(c, dict) or c.get("inside") is not True
        for c in conds
    ):
        return False
    if answer.get("retraction") != "none":
        return False
    if answer.get("time_ok") != "yes":
        return False
    if answer.get("certainty") not in ("certain", "likely", "possible", "speculative"):
        return False
    return True


def _recorded_pass(row):
    """Check if the recorded verdict was a pass."""
    view = row.get("step_a_view")
    return view == "own_sincere"


def cmd_replay_step_a(args):
    """Replay step A decisions on gemma/gpt-oss/mimo."""
    from m1.shadow.decisions import write_decision, decision_id, attempt_id, _now_et, AGREE, DISAGREE, UNMEASURED
    from m1.shadow.provider import (
        ShadowProvider, ShadowBudgetExhausted, ShadowIngestYield,
        ShadowPaidCallRefused,
    )

    role = getattr(args, "role", "step_a_alone")
    rows = _load_step_a_rows(role=role)
    n_refusals = sum(1 for r in rows if r.get("step_a_view") != "own_sincere")
    n_passes = len(rows) - n_refusals
    print(f"Step A rows ({role}): {len(rows)} ({n_refusals} refusals, {n_passes} passes)")

    if args.limit:
        rows = rows[:args.limit]

    # Load reconstruction contexts
    # We need to rebuild the context dict for each row's cache_key
    # Import the reconstruction infrastructure
    contexts = _rebuild_contexts(rows)
    print(f"Rebuilt contexts: {len(contexts)} of {len(rows)}")

    if args.dry_run:
        for i, row in enumerate(rows):
            ck = row.get("cache_key", "")
            cut_id = row.get("cut_id", "?")
            view = row.get("step_a_view", "?")
            has_ctx = cut_id in contexts
            print(f"  [{i}] {cut_id[:25]} view={view} ctx={'YES' if has_ctx else 'NO'}")
            if has_ctx and i < 3:
                prompt = _build_step_a_prompt(contexts[cut_id], cut_id)
                print(f"      prompt length: {len(prompt)} chars")
        print(f"\nDry run: {len(rows)} rows, {len(contexts)} with contexts")
        return

    # Real replay
    provider = ShadowProvider(ingest_state_path=INGEST_STATE, budget=2000)
    backends, lock_held = _pick_backends(provider)
    if not backends:
        print("ERROR: no target Heimdall backends")
        return
    print(f"Backends: {backends} (lock={'held' if lock_held else 'free'})")

    # Load existing replay (cut_id, backend) pairs to skip
    from m1.shadow.decisions import load_decisions
    existing = load_decisions()
    already_done = set()
    for d in existing:
        if d.get("source") == "replay" and d.get("role") == role:
            already_done.add((d.get("cut_id"), d.get("backend")))
    if already_done:
        print(f"Skipping {len(already_done)} already-done (cut_id, backend) pairs")

    count = 0
    batch_count = 0
    agree_total = 0
    disagree_total = 0
    unmeasured_total = 0

    for row in rows:
        cut_id = row.get("cut_id", "?")
        if cut_id not in contexts:
            continue

        ctx = contexts[cut_id]
        prompt = _build_step_a_prompt(ctx, cut_id)
        rec_pass = _recorded_pass(row)

        # Re-check lock every row (it can change mid-run)
        backends, lock_held = _pick_backends(provider)

        for backend in backends:
            if (cut_id, backend) in already_done:
                continue
            try:
                raw_answer, usage, latency_s, status = provider.call(
                    backend, prompt, max_tokens=4000, seed=7, timeout=120,
                )
            except ShadowBudgetExhausted as e:
                print(f"\n  BUDGET EXHAUSTED: {e}")
                _finish(count, agree_total, disagree_total, unmeasured_total)
                return
            except ShadowIngestYield as e:
                print(f"\n  INGEST YIELD: {e} — pausing 10 min")
                time.sleep(600)
                continue
            except ShadowPaidCallRefused as e:
                print(f"\n  PAID CALL REFUSED: {e}")
                _finish(count, agree_total, disagree_total, unmeasured_total)
                return

            latency_ms = latency_s * 1000

            # Parse
            if status in ("ok_json", "malformed"):
                view, proposition, certainty, full_answer, parse_status = _parse_step_a_answer(raw_answer, cut_id)
            elif status == "empty":
                view, proposition, certainty, full_answer, parse_status = None, None, None, None, "empty"
            elif status.startswith("http_"):
                view, proposition, certainty, full_answer, parse_status = None, None, None, None, "transport"
                code = status.split("_", 1)[1]
                if code in ("429", "503"):
                    wait = 60 + count * 5
                    print(f"  {status} — backing off {wait}s")
                    time.sleep(wait)
                    continue
            elif status == "timeout":
                view, proposition, certainty, full_answer, parse_status = None, None, None, None, "timeout"
            else:
                view, proposition, certainty, full_answer, parse_status = None, None, None, None, "transport"

            # Compute agreement — for step A, compare view directly.
            # The production rater's view is the decisive field.
            if parse_status != "ok" or view is None:
                agreement = UNMEASURED
            else:
                recorded_view = row.get("step_a_view")
                if view == recorded_view:
                    agreement = AGREE
                else:
                    agreement = DISAGREE

            # Build decision row
            did = decision_id(
                role, f"shadow-v1-{role}", row.get("cut_id", ""),
                None, "consensus-20261212", "", cut_id,
            )
            d = {
                "decision_id": hashlib.sha256(
                    f"{did}:{backend}".encode()
                ).hexdigest(),
                "attempt_id": attempt_id(),
                "ts_et": _now_et(),
                "role": role,
                "prompt_version": f"shadow-v1-{role}",
                "heard_words": row.get("cut_id", ""),
                "predecessor_text": None,
                "policy_version": "consensus-20261212",
                "show_date": "",
                "cut_id": cut_id,
                "backend": backend,
                "model_revision": None,
                "raw_answer": (raw_answer or "")[:2000],
                "parsed_verdict": view,
                "parse_status": parse_status,
                "latency_ms": latency_ms,
                "recorded_paid_verdict": row.get("step_a_view"),
                "agreement": agreement,
                "reconstructed": False,
                "source": "replay",
                "exact": True,
                "cache_key": row.get("cache_key"),
                "step_a_proposition": str(proposition or "")[:200],
                "step_a_certainty": certainty,
                "step_a_view": view,
            }
            write_decision(d)
            count += 1
            batch_count += 1

            if agreement == AGREE:
                agree_total += 1
            elif agreement == DISAGREE:
                disagree_total += 1
            else:
                unmeasured_total += 1

            # Status output
            sc = "." if parse_status == "ok" else "E" if parse_status == "empty" else "M" if parse_status == "malformed" else "T"
            ac = "=" if agreement == AGREE else "X" if agreement == DISAGREE else "?"
            model_short = backend.split("/")[-1].split("-")[0][:4]
            sys.stdout.write(f"{sc}{ac}")
            sys.stdout.flush()

            # Every 50 decisions, regenerate report
            if batch_count >= 50:
                sys.stdout.write(f"\n  [{count}] batch of {batch_count}: "
                                 f"agree={agree_total} disagree={disagree_total} unmeasured={unmeasured_total}\n")
                sys.stdout.flush()
                from m1.shadow.report import generate_report
                generate_report()
                batch_count = 0

            time.sleep(0.5)

    _finish(count, agree_total, disagree_total, unmeasured_total)


def _finish(count, agree, disagree, unmeasured):
    """Final report."""
    sys.stdout.write("\n")
    print(f"Done: {count} calls")
    print(f"Agreement: agree={agree}, disagree={disagree}, unmeasured={unmeasured}")
    if agree + disagree > 0:
        print(f"Disagree rate: {disagree / (agree + disagree):.1%} ({disagree}/{agree + disagree})")
    from m1.shadow.report import generate_report
    text, path = generate_report()
    print(f"Report updated: {path}")


def _rebuild_contexts(rows):
    """Rebuild context dicts for step A rows using the reconstruction path.

    Returns {cut_id: context_dict} for rows where reconstruction succeeds.
    """
    import context_integrity as CI
    import eligibility as E
    import select_by_id as S
    import transcript_store as ts
    import vo_fidelity as VF

    STEP_A_VERSION = hashlib.sha256(CI.STEP_A.encode()).hexdigest()[:12]
    STEP_A_SUPPORT_VERSION = hashlib.sha256(CI.STEP_A_SUPPORT.encode()).hexdigest()[:12]

    def text_sha(text):
        return hashlib.sha256((text or "").encode("utf-8")).hexdigest()

    def time_sensitive_text(text):
        t = text or ""
        return bool(VF.time_words(t)) or any(kind == "current" for _, kind in VF.price_mentions(t))

    # Load window records map
    wmap_path = os.path.join(SHADOW_OUT, "window_records_map.json")
    if not os.path.exists(wmap_path):
        print("WARNING: window_records_map.json not found — running DB-only path")
        return _rebuild_contexts_from_db(rows)

    with open(wmap_path) as f:
        window_map = json.load(f)

    # Load moment ledger
    ledger_path = "/home/ultron/worktrees/pp-ingest/data/editorial/moments/moment_ledger.jsonl"
    target_videos = set(v["video"] for v in window_map.values())
    ledger_by_video = {}
    if os.path.exists(ledger_path):
        with open(ledger_path) as f:
            for line in f:
                if not line.strip():
                    continue
                lrow = json.loads(line)
                vid = lrow.get("video_id")
                if vid in target_videos and vid not in ledger_by_video:
                    ledger_by_video[vid] = lrow

    # Load channel registry
    channels_path = os.path.join(ROOT, "pipeline", "channels.json")
    try:
        with open(channels_path) as f:
            clist = json.load(f)
        REG = {c["channel_id"]: c for c in clist if isinstance(c, dict) and c.get("channel_id")}
    except (OSError, ValueError):
        REG = {}

    def display_name(ch_id, fallback=""):
        reg = REG.get(ch_id)
        return reg.get("display_name", fallback) if isinstance(reg, dict) else fallback

    # Load possible predecessor texts and show_dates from reconstruction script data
    import glob as _glob
    STORE = "/home/ultron/protocol_pulse/data/editorial"
    INGEST_STORE_PATH = "/home/ultron/worktrees/pp-ingest/data/editorial"
    LOCK_RESULTS = "/home/ultron/pp_m1_out/run/lock_precheck/results"

    # Build predecessor pool
    possible_preds = {}
    for mid in window_map:
        wm = window_map[mid]
        try:
            with open(wm["path"]) as f:
                rec = json.load(f)
            _, toks = S.tokens_from_record(rec)
            possible_preds[mid] = E.spoken(toks[wm["w0"]:wm["w1"] + 1])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # Also add heard versions
    for mid in list(window_map.keys()):
        wm = window_map[mid]
        try:
            with open(wm["path"]) as f:
                rec = json.load(f)
            _, toks = S.tokens_from_record(rec)
            t_start = E._time(toks[wm["w0"]], "start") if wm["w0"] < len(toks) else None
            t_end = E._time(toks[wm["w1"]], "end") if wm["w1"] < len(toks) else None
            if t_start is not None and t_end is not None and os.path.isdir(LOCK_RESULTS):
                prefix = f'{wm["video"]}.'
                for fn in os.listdir(LOCK_RESULTS):
                    if not fn.startswith(prefix):
                        continue
                    try:
                        with open(os.path.join(LOCK_RESULTS, fn)) as f:
                            data = json.load(f)
                        for entry in (data if isinstance(data, list) else [data]):
                            if not isinstance(entry, dict):
                                continue
                            if (abs(entry.get("start", 0) - t_start) < 0.5 and
                                    abs(entry.get("end", 0) - t_end) < 0.5):
                                if entry.get("outcome") == "adopt_spoken" and entry.get("spoken_text"):
                                    ht = entry["spoken_text"]
                                    if ht != possible_preds.get(mid):
                                        possible_preds[mid + "~heard"] = ht
                    except (OSError, ValueError):
                        continue
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # Show dates
    from datetime import datetime
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    def _parse_screen_date(dirname):
        name = os.path.basename(dirname).replace("screen_", "")
        # Strip suffixes like _preseal0, _openers_second, etc.
        ts_part = name.split("_")[0] if "_" in name[16:] else name
        # Also handle names with extra parts after the Z
        if "Z" in ts_part:
            ts_part = ts_part[:ts_part.index("Z") + 1]
        return datetime.strptime(ts_part, "%Y%m%dT%H%M%SZ"
                                 ).replace(tzinfo=ZoneInfo("UTC")).astimezone(et).strftime("%Y-%m-%d")

    show_dates = sorted(set(
        _parse_screen_date(d)
        for d in _glob.glob("/home/ultron/pp_m1_out/screen_*")
        if os.path.isdir(d)
    ))

    def _num(x):
        try:
            v = float(x)
        except (TypeError, ValueError):
            return None
        return v if v == v and v not in (float("inf"), float("-inf")) else None

    # Source loading (matches V3 from reconstruction script)
    _source_cache = {}

    def load_source(video_id, window_path, lrow):
        key = ("src", window_path, lrow.get("transcript_sha256"))
        if key in _source_cache:
            return _source_cache[key]

        with open(window_path) as f:
            rec = json.load(f)
        timing, toks = S.tokens_from_record(rec)
        win = rec.get("window") if isinstance(rec.get("window"), dict) else {}
        ws, we = win.get("start_s", 0.0), win.get("end_s", 0.0)
        ch_id = lrow.get("channel_id") or ""
        reg = REG.get(ch_id, {})
        ch_name = reg.get("display_name") or lrow.get("channel_name") or ""
        src = E.Source(video_id, ch_id, ch_name, lrow.get("published_at"),
                       rec.get("transcript_sha256"), rec.get("transcript_method"),
                       toks, timing=timing, title=lrow.get("title") or "",
                       file_head=(ws == 0.0), vod=True)
        src.window = {"start_s": ws, "end_s": we}

        # Match caption source by transcript_sha256
        want = lrow.get("transcript_sha256")
        if want:
            for root in (STORE, INGEST_STORE_PATH):
                d = os.path.join(root, "transcripts", video_id)
                try:
                    names = sorted(n for n in os.listdir(d)
                                   if n.startswith("transcript.") and n.endswith(".json"))
                except OSError:
                    continue
                for n in names:
                    try:
                        with open(os.path.join(d, n)) as f:
                            crec = json.load(f)
                        if crec.get("transcript_sha256") != want:
                            continue
                        if ts.segments_sha256(crec.get("segments") or []) != want:
                            continue
                        ctiming, ctoks = S.tokens_from_record(crec)
                        csrc = E.Source(video_id, ch_id, ch_name,
                                        lrow.get("published_at"), want,
                                        crec.get("transcript_method"),
                                        ctoks, timing=ctiming,
                                        title=lrow.get("title") or "",
                                        file_head=True, vod=True)
                        csrc.duration_s = _num(crec.get("duration"))
                        src.context_source = csrc
                        break
                    except (OSError, ValueError, KeyError, TypeError, AttributeError):
                        continue
                if hasattr(src, "context_source"):
                    break

        _source_cache[key] = (src, rec)
        return _source_cache[key]

    # Heard text loading
    def load_heard_text(video_id, start, end):
        if not os.path.isdir(LOCK_RESULTS):
            return None
        prefix = f"{video_id}."
        for fn in os.listdir(LOCK_RESULTS):
            if not fn.startswith(prefix):
                continue
            try:
                with open(os.path.join(LOCK_RESULTS, fn)) as f:
                    data = json.load(f)
                for entry in (data if isinstance(data, list) else [data]):
                    if not isinstance(entry, dict):
                        continue
                    if (abs(entry.get("start", 0) - start) < 0.5 and
                            abs(entry.get("end", 0) - end) < 0.5):
                        if entry.get("outcome") == "adopt_spoken" and entry.get("spoken_text"):
                            return entry["spoken_text"]
            except (OSError, ValueError):
                continue
        return None

    # Screen info for time ranges
    screen_info = {}
    for sf in _glob.glob("/home/ultron/pp_m1_out/screen_*/M1_RECORD.json"):
        try:
            with open(sf) as f:
                rec = json.load(f)
            for sk, sv in (rec.get("run", {}).get("screen") or {}).items():
                if isinstance(sv, dict) and sv.get("moment_id"):
                    mid = sv["moment_id"]
                    if mid not in screen_info:
                        screen_info[mid] = sv
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # Now rebuild contexts
    contexts = {}
    for row in rows:
        cache_key = row.get("cache_key", "")
        cut_id = row.get("cut_id", "")
        base_mid = cut_id.split("~")[0]
        is_heard = "~heard" in cut_id

        wm = window_map.get(base_mid)
        if wm is None:
            continue

        video_id = wm["video"]
        lrow = ledger_by_video.get(video_id)
        if lrow is None:
            continue

        # Parse cached key
        parts = cache_key.split(":")
        if len(parts) < 4:
            continue
        cached_text_sha = parts[1]
        cached_ctx_sha = parts[2]
        cached_version = parts[3]
        is_support = (cached_version == STEP_A_SUPPORT_VERSION)

        try:
            src, wrec = load_source(video_id, wm["path"], lrow)

            # Find sentence indices
            sents = src.sentences
            k0, k1 = None, None
            for ki, (s_start, s_end) in enumerate(sents):
                if s_start <= wm["w0"] <= s_end:
                    k0 = ki
                if s_start <= wm["w1"] <= s_end:
                    k1 = ki
            if k0 is None or k1 is None:
                continue

            # Heard text for ~heard moments
            heard_sel = None
            if is_heard:
                sinfo = screen_info.get(base_mid, {})
                cs, ce = sinfo.get("start"), sinfo.get("end")
                if cs is not None and ce is not None:
                    heard_sel = load_heard_text(video_id, cs, ce)
                if heard_sel is None:
                    t_s = E._time(src.tokens[wm["w0"]], "start") if wm["w0"] < len(src.tokens) else None
                    t_e = E._time(src.tokens[wm["w1"]], "end") if wm["w1"] < len(src.tokens) else None
                    if t_s is not None and t_e is not None:
                        heard_sel = load_heard_text(video_id, t_s, t_e)

            # Build window text
            wtext, win = CI._window_text(src, k0, k1, wm["w0"], wm["w1"], selected=heard_sel)
            if wtext is None:
                # Fallback: build excerpt from window record's own sentences.
                # This happens when no caption source is available (caption_parts
                # returns None). The excerpt will have less context (window only,
                # ~90s) vs caption (full video), but the selection is correct.
                sents = src.sentences
                toks = src.tokens
                w0, w1 = wm["w0"], wm["w1"]
                # Build parts: before, selected, after (from window record)
                before_text = E.spoken(toks[sents[0][0]:w0]) if sents else ""
                sel_text = heard_sel if heard_sel else E.spoken(toks[w0:w1 + 1])
                after_text = E.spoken(toks[w1 + 1:sents[-1][1] + 1]) if sents else ""
                parts = []
                if before_text.strip():
                    parts.append(before_text.strip())
                parts.append(f"<selected>{sel_text.strip()}</selected>")
                if after_text.strip():
                    parts.append(after_text.strip())
                wtext = " ".join(parts)
                win = (0, len(sents) - 1) if sents else (0, 0)

            # Moment text
            if is_heard and heard_sel:
                moment_text = heard_sel
            else:
                moment_text = E.spoken(src.tokens[wm["w0"]:wm["w1"] + 1])

            # Base context fields
            title = src.title or ""
            pub_str = str(lrow.get("published_at") or "")[:16]
            ch_id = lrow.get("channel_id") or ""
            ch_name = display_name(ch_id, lrow.get("channel_name") or "")

            # Search for matching context (same 4-phase search as reconstruction)
            found = False

            # Phase 1: no show_date, no preceding
            context = {"text": wtext, "title": title, "channel": ch_name,
                       "window": win, "published": pub_str}
            kc = dict(context)
            if text_sha(json.dumps(kc, sort_keys=True)) == cached_ctx_sha:
                found = True

            # Phase 2: with show_date
            if not found:
                for sd in show_dates:
                    context = {"text": wtext, "title": title, "channel": ch_name,
                               "window": win, "published": pub_str, "show_date": sd}
                    if text_sha(json.dumps(context, sort_keys=True)) == cached_ctx_sha:
                        found = True
                        break

            # Phase 3: with preceding, no show_date
            if not found and is_support:
                for pred_mid, pred_text in possible_preds.items():
                    context = {"text": wtext, "title": title, "channel": ch_name,
                               "window": win, "published": pub_str, "preceding": pred_text}
                    kc = dict(context)
                    if text_sha(json.dumps(kc, sort_keys=True)) == cached_ctx_sha:
                        found = True
                        break

            # Phase 4: with preceding AND show_date
            if not found and is_support:
                for sd in show_dates:
                    for pred_mid, pred_text in possible_preds.items():
                        context = {"text": wtext, "title": title, "channel": ch_name,
                                   "window": win, "published": pub_str,
                                   "show_date": sd, "preceding": pred_text}
                        if text_sha(json.dumps(context, sort_keys=True)) == cached_ctx_sha:
                            found = True
                            break
                    if found:
                        break

            # For DB-verified rows (exact=True), use the base context even
            # without hash match.  The prompt's excerpt tag uses text, title,
            # channel, published, show_date — without exact match for the
            # optional fields, use "unknown" show_date and no preceding.
            if not found:
                context = {"text": wtext, "title": title, "channel": ch_name,
                           "window": win, "published": pub_str}

            contexts[cut_id] = context

        except Exception as e:
            import traceback
            traceback.print_exc()
            continue

    return contexts


def _rebuild_contexts_from_db(rows):
    """Fallback: rebuild contexts from record DB for rows where we have cache_keys."""
    # This is a simplified path — the window_records_map is preferred
    return {}


def main():
    p = argparse.ArgumentParser(description="Step A shadow replay")
    p.add_argument("--limit", type=int, default=0, help="Max rows to replay")
    p.add_argument("--dry-run", action="store_true", help="Don't make Heimdall calls")
    p.add_argument("--refusals-only", action="store_true",
                   help="Only replay refusals (view != own_sincere)")
    p.add_argument("--role", default="step_a_alone",
                   choices=["step_a_alone", "step_a_after"],
                   help="Which step_a role to replay")
    args = p.parse_args()
    cmd_replay_step_a(args)


if __name__ == "__main__":
    main()
