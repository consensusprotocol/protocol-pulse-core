"""m1/shadow/cache_ingest.py — build shadow decision rows from screen folder caches.

Reads /home/ultron/pp_m1_out/screen_*/ (read-only) and writes decisions
tagged source="from_caches" to decisions.jsonl.

Handles both shapes:
  Old: SCREEN.json + OUT_EDGE_CACHE.json + STEP_A_CACHE.json + VISUAL_CACHE.json
  New: HOOK_CACHE.json + M1_RECORD.json + OUT_EDGE_CACHE.json + VISUAL_CACHE.json
"""
import glob
import hashlib
import json
import os
import sys
import time

# Compute version hashes for step_a role identification
_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
if os.path.join(_ROOT, "pipeline") not in sys.path:
    sys.path.insert(0, os.path.join(_ROOT, "pipeline"))
try:
    import context_integrity as _CI
    _STEP_A_ALONE_VERSION = hashlib.sha256(_CI.STEP_A.encode()).hexdigest()[:12]
    _STEP_A_SUPPORT_VERSION = hashlib.sha256(_CI.STEP_A_SUPPORT.encode()).hexdigest()[:12]
except Exception:
    _STEP_A_ALONE_VERSION = "9d43580c729b"
    _STEP_A_SUPPORT_VERSION = "38cf040c1e78"

SCREEN_DIR = "/home/ultron/pp_m1_out"
SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")

# Roles we can ingest from caches
CACHE_ROLES = ("out_edge", "step_a_alone", "step_a_after", "hook")


def _decisions_path():
    shadow_out = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
    return os.path.join(shadow_out, "decisions.jsonl")


def _load_existing_ids():
    """Load set of existing (decision_id, source) pairs to avoid duplicates."""
    p = _decisions_path()
    ids = set()
    if not os.path.exists(p):
        return ids
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    d = json.loads(line)
                    ids.add(d.get("decision_id", ""))
                except json.JSONDecodeError:
                    pass
    return ids


def _cache_decision_id(role, prompt_version, heard_words, predecessor_text,
                        policy_version, cut_id, backend):
    """Decision id for cache-sourced rows. Includes backend in hash since
    the cache stores the actual answer from a specific model."""
    parts = [
        str(role), str(prompt_version), str(heard_words),
        str(predecessor_text) if predecessor_text is not None else "",
        str(policy_version), str(cut_id), str(backend),
    ]
    blob = "\n".join(parts).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _agreement(shadow_pass, recorded_pass, measured):
    """Compute agreement."""
    if not measured:
        return "unmeasured"
    if shadow_pass == recorded_pass:
        return "agree"
    return "disagree"


def ingest_out_edge(screen_dir):
    """Ingest OUT_EDGE_CACHE.json from a screen folder.

    Returns list of decision row dicts.
    """
    cache_path = os.path.join(screen_dir, "OUT_EDGE_CACHE.json")
    if not os.path.exists(cache_path):
        return []

    with open(cache_path) as f:
        data = json.load(f)

    rows = []
    for key, entry in data.items():
        # Key format: cut_id:time_range:hash:version
        parts = key.split(":")
        cut_id = parts[0] if parts else key

        backend = entry.get("backend", "unknown")
        complete = entry.get("complete")
        measured = entry.get("measured", True)
        version = entry.get("version", "")
        why = entry.get("why", "")
        next_sents = entry.get("next", [])

        if complete is None and not measured:
            parse_status = "empty"
            parsed_verdict = None
        elif complete is True:
            parse_status = "ok"
            parsed_verdict = "COMPLETE"
        elif complete is False:
            parse_status = "ok"
            parsed_verdict = "NOT_COMPLETE"
        else:
            parse_status = "empty"
            parsed_verdict = None

        did = _cache_decision_id(
            "out_edge", version, "(from_cache)", None,
            version, cut_id, backend,
        )

        rows.append({
            "decision_id": did,
            "source": "from_caches",
            "ts_et": "",
            "role": "out_edge",
            "prompt_version": version,
            "heard_words": "(from_cache)",
            "predecessor_text": None,
            "policy_version": version,
            "show_date": "",
            "cut_id": cut_id,
            "backend": backend,
            "model_revision": None,
            "raw_answer": json.dumps({"complete": complete, "why": why}),
            "parsed_verdict": parsed_verdict,
            "parse_status": parse_status,
            "latency_ms": 0,
            "recorded_paid_verdict": parsed_verdict,
            "agreement": "unmeasured",
            "reconstructed": False,
            "cache_key": key,
            "cache_complete": complete,
            "cache_why": why,
            "cache_next": next_sents[:3] if next_sents else [],
        })

    return rows


def ingest_step_a(screen_dir):
    """Ingest STEP_A_CACHE.json from a screen folder.

    Returns list of decision row dicts. Each entry has the full step A analysis.
    """
    cache_path = os.path.join(screen_dir, "STEP_A_CACHE.json")
    if not os.path.exists(cache_path):
        return []

    with open(cache_path) as f:
        data = json.load(f)

    rows = []
    for key, entry in data.items():
        # Key format: cut_id:heard_hash:predecessor_hash:version
        parts = key.split(":")
        cut_id = parts[0] if parts else key

        for backend, analysis in entry.items():
            if not isinstance(analysis, dict):
                continue

            label = analysis.get("label", cut_id)
            proposition = analysis.get("proposition", "")
            certainty = analysis.get("certainty", "")
            view = analysis.get("view", "")
            replayed = analysis.get("replayed", False)

            # Determine role: alone vs after based on version hash in the key
            version_hash = parts[-1] if len(parts) >= 4 else ""
            if version_hash == _STEP_A_SUPPORT_VERSION:
                role = "step_a_after"
            else:
                role = "step_a_alone"

            did = _cache_decision_id(
                role, "step_a_cache", str(proposition)[:200], None,
                "from_cache", cut_id, backend,
            )

            rows.append({
                "decision_id": did,
                "source": "from_caches",
                "ts_et": "",
                "role": role,
                "prompt_version": "step_a_cache",
                "heard_words": "(from_cache)",
                "predecessor_text": None,
                "policy_version": "from_cache",
                "show_date": "",
                "cut_id": cut_id,
                "backend": backend,
                "model_revision": None,
                "raw_answer": json.dumps({
                    "proposition": proposition,
                    "certainty": certainty,
                    "view": view,
                    "label": label,
                }, default=str)[:2000],
                "parsed_verdict": view,
                "parse_status": "ok" if proposition else "empty",
                "latency_ms": 0,
                "recorded_paid_verdict": view if proposition else None,
                "agreement": "unmeasured",
                "reconstructed": False,
                "cache_key": key,
                "step_a_proposition": str(proposition)[:200],
                "step_a_certainty": certainty,
                "step_a_view": view,
            })

    return rows


def ingest_hook(screen_dir):
    """Ingest HOOK_CACHE.json from a screen folder.

    Returns list of decision row dicts with hook scores.
    """
    cache_path = os.path.join(screen_dir, "HOOK_CACHE.json")
    if not os.path.exists(cache_path):
        return []

    with open(cache_path) as f:
        data = json.load(f)

    rows = []
    for key, entry in data.items():
        # Key format: cut_id:hash:version  or  cut_id~heard:hash:version
        cut_part = key.split(":")[0]
        cut_id = cut_part.split("~")[0]

        for backend, scores in entry.items():
            if not isinstance(scores, dict):
                continue

            scroll = scores.get("scroll")
            alone = scores.get("alone")
            setup = scores.get("setup")
            rating = scores.get("rating")
            why = scores.get("why", "")

            has_scores = scroll is not None and alone is not None and setup is not None
            parse_status = "ok" if has_scores else "empty"

            # Verdict: passes if all axes >= floors (3/4/3)
            if has_scores:
                passes = (scroll >= 3 and alone >= 4 and setup >= 3)
                parsed_verdict = "PASS" if passes else "FAIL"
            else:
                parsed_verdict = None

            did = _cache_decision_id(
                "hook", "hook_cache", "(from_cache)", None,
                "from_cache", cut_id, backend,
            )

            rows.append({
                "decision_id": did,
                "source": "from_caches",
                "ts_et": "",
                "role": "hook",
                "prompt_version": "hook_cache",
                "heard_words": "(from_cache)",
                "predecessor_text": None,
                "policy_version": "from_cache",
                "show_date": "",
                "cut_id": cut_id,
                "backend": backend,
                "model_revision": None,
                "raw_answer": json.dumps(scores, default=str),
                "parsed_verdict": parsed_verdict,
                "parse_status": parse_status,
                "latency_ms": 0,
                "recorded_paid_verdict": parsed_verdict,
                "agreement": "unmeasured",
                "reconstructed": False,
                "cache_key": key,
                "hook_scroll": scroll,
                "hook_alone": alone,
                "hook_setup": setup,
                "hook_rating": rating,
                "hook_why": why,
            })

    return rows


def ingest_screen_folder(screen_dir):
    """Ingest all caches from one screen folder.

    Returns list of decision rows (not yet written).
    """
    all_rows = []
    all_rows.extend(ingest_out_edge(screen_dir))
    all_rows.extend(ingest_step_a(screen_dir))
    all_rows.extend(ingest_hook(screen_dir))
    return all_rows


def ingest_all(watermark_ts=0):
    """Ingest all screen and seal folders newer than watermark_ts.

    Returns (new_rows, new_watermark, scanned_counts) where scanned_counts
    is a list of (folder_basename, total_rows, new_rows) for each scanned folder.
    """
    from m1.shadow.decisions import write_decision

    existing = _load_existing_ids()
    all_dirs = sorted(
        glob.glob(os.path.join(SCREEN_DIR, "screen_*"))
        + glob.glob(os.path.join(SCREEN_DIR, "seal_*"))
    )
    new_rows = []
    max_mtime = watermark_ts
    scanned_counts = []

    for sd in all_dirs:
        mtime = os.path.getmtime(sd)
        if mtime <= watermark_ts:
            continue
        max_mtime = max(max_mtime, mtime)

        rows = ingest_screen_folder(sd)
        folder_new = 0
        for row in rows:
            if row["decision_id"] not in existing:
                write_decision(row)
                new_rows.append(row)
                existing.add(row["decision_id"])
                folder_new += 1
        scanned_counts.append((os.path.basename(sd), len(rows), folder_new))

    return new_rows, max_mtime, scanned_counts


def load_watermark():
    """Load the watermark from state.json."""
    state_path = os.path.join(
        os.environ.get("PP_SHADOW_OUT", SHADOW_OUT), "state.json"
    )
    if os.path.exists(state_path):
        with open(state_path) as f:
            st = json.load(f)
        return st.get("cache_watermark", 0)
    return 0


def save_watermark(ts):
    """Save the watermark to state.json."""
    state_path = os.path.join(
        os.environ.get("PP_SHADOW_OUT", SHADOW_OUT), "state.json"
    )
    if os.path.exists(state_path):
        with open(state_path) as f:
            st = json.load(f)
    else:
        st = {}
    st["cache_watermark"] = ts
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    with open(state_path, "w") as f:
        json.dump(st, f, indent=1)
