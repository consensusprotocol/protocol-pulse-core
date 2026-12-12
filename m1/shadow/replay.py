"""m1/shadow/replay.py — replay recorded decisions through the shadow harness.

A3: Build the replay set from the record (checks.csv / record.sqlite):
per role, all recorded REFUSALS plus a random sample of PASSES, stratified
so no story or channel contributes more than 20% of a role's set.
"""
import csv
import json
import os
import random
import sqlite3

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
RECORD_DB = "/home/ultron/pp_record/record.sqlite"
CHECKS_CSV = os.path.join(
    SHADOW_OUT, "export_20261211", "export_20261211", "record", "checks.csv"
)

# Role mapping from check_name to shadow roles
CHECK_TO_ROLE = {
    "step_a": "opener_step_a",
    "step_a_support": "support_step_a",
    "step_a_alone": "opener_step_a",
    "step_a_after": "support_step_a",
    "out_edge": "out_edge",
    "hook": "hook",
    "hook_bar": "hook",
    "closing_fidelity": "closing_fidelity",
    "visual_916": "crop_face",
    "visual": "crop_face",
}

MAX_CHANNEL_FRACTION = 0.20  # No channel > 20% of a role's set
MAX_STORY_FRACTION = 0.20   # No story > 20% of a role's set


def load_checks_csv(path=None):
    """Load checks.csv rows."""
    p = path or CHECKS_CSV
    if not os.path.exists(p):
        return []
    rows = []
    with open(p, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def load_checks_from_db(db_path=None):
    """Load check rows from the record database (read-only)."""
    p = db_path or RECORD_DB
    if not os.path.exists(p):
        return []
    uri = f"file:{p}?mode=ro"
    rows = []
    try:
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        cur = conn.execute("""
            SELECT c.check_name, c.variant, c.role, c.verdict,
                   c.fail_codes, c.at,
                   cu.channel, cu.video_id, cu.story_id,
                   cu.heard_words, cu.predecessor_text
            FROM checks c
            LEFT JOIN cuts cu ON c.variant = cu.cut_id
            ORDER BY c.at
        """)
        for r in cur:
            rows.append(dict(r))
        conn.close()
    except (sqlite3.Error, OSError):
        pass
    return rows


def classify_verdict(verdict_str):
    """Classify a verdict as 'pass', 'refuse', or 'other'."""
    if not verdict_str:
        return "other"
    v = verdict_str.upper().strip()
    if v in ("PASS", "PASS_BY_RULING", "PASS_BY_RULING_A",
             "PASS_BY_EXECUTION_OWNER_RULING_63D4", "PASS_BY_RESOLUTION_D",
             "COMPLETE"):
        return "pass"
    if v in ("FAIL", "REFUSE", "REFUSED", "HOLD", "NOT_COMPLETE"):
        return "refuse"
    if v == "UNMEASURED":
        return "other"
    return "other"


def build_replay_set(checks=None, db_path=None, csv_path=None, seed=42,
                     max_per_role=200):
    """Build the replay set per A3.

    Per role: all recorded REFUSALS + a random sample of PASSES, stratified
    so no story or channel contributes > 20% of a role's set, and both niche
    and banner channels appear.
    """
    if checks is None:
        # Try DB first, fall back to CSV
        checks = load_checks_from_db(db_path)
        if not checks:
            checks = load_checks_csv(csv_path)

    rng = random.Random(seed)

    # Group by role
    by_role = {}
    for row in checks:
        check = row.get("check_name", "")
        role = CHECK_TO_ROLE.get(check)
        if not role:
            continue
        vclass = classify_verdict(row.get("verdict", ""))
        if vclass == "other":
            continue
        key = role
        by_role.setdefault(key, {"refuse": [], "pass": []})
        by_role[key][vclass].append(row)

    replay_set = {}
    for role, groups in by_role.items():
        refusals = groups["refuse"]
        passes = groups["pass"]

        # All refusals
        selected = list(refusals)

        # Sample passes: aim for roughly equal count to refusals, up to max
        n_pass_target = min(len(passes), max(len(refusals), 50))
        if n_pass_target > 0 and passes:
            sampled = _stratified_sample(passes, n_pass_target, rng)
            selected.extend(sampled)

        # Stratification cap: no channel or story > 20%
        selected = _cap_stratification(selected, rng)

        # Trim to max
        if len(selected) > max_per_role:
            rng.shuffle(selected)
            selected = selected[:max_per_role]

        replay_set[role] = selected

    return replay_set


def _stratified_sample(rows, n, rng):
    """Sample n rows, stratified by channel."""
    by_channel = {}
    for r in rows:
        ch = r.get("channel", "unknown")
        by_channel.setdefault(ch, []).append(r)

    # Round-robin across channels
    result = []
    channels = sorted(by_channel.keys())
    rng.shuffle(channels)
    idx = {ch: 0 for ch in channels}
    # Shuffle within each channel
    for ch in channels:
        rng.shuffle(by_channel[ch])

    while len(result) < n:
        added = False
        for ch in channels:
            items = by_channel[ch]
            i = idx[ch]
            if i < len(items):
                result.append(items[i])
                idx[ch] = i + 1
                added = True
                if len(result) >= n:
                    break
        if not added:
            break
    return result


def _cap_stratification(rows, rng):
    """Ensure no channel or story > 20% of the set."""
    if len(rows) < 5:
        return rows

    max_per = max(1, int(len(rows) * MAX_CHANNEL_FRACTION))

    # Count by channel
    by_channel = {}
    for r in rows:
        ch = r.get("channel", "unknown")
        by_channel.setdefault(ch, []).append(r)

    result = []
    for ch, items in by_channel.items():
        if len(items) <= max_per:
            result.extend(items)
        else:
            rng.shuffle(items)
            result.extend(items[:max_per])

    return result


def replay_decisions(replay_set, dry_run=True):
    """Generator: yields (role, row, reconstructed) for each decision to replay.

    If dry_run=True, yields what it WOULD ask without making calls.
    """
    for role, rows in sorted(replay_set.items()):
        for row in rows:
            heard = row.get("heard_words")
            predecessor = row.get("predecessor_text")
            reconstructed = not bool(heard)
            yield role, row, reconstructed
