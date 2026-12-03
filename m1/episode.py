#!/usr/bin/env python3
"""m1/episode.py: THE EPISODE's records and words (helpers of `m1/launch.py episode`; this module launches nothing).
The owner (PBX, 3 Dec 2026 00:59 ET): "The system must independently select a compelling story, construct a coherent
editorial sequence, acquire its sources, verify the content, generate my cloned voice where editorially valuable,
render both formats and deliver them to Telegram." The execution owner's acceptance assignment (3 Dec 01:00 ET): the
live pool's line-ups at 12/24/48/72 h (m1/lineups.py), never a delivered clip; the editor's choice by a model call with
alternates for every slot (m1/editor.py); then the proven path unchanged; outcomes are exactly three: DELIVERED,
EDITORIAL ABSTENTION, INFRASTRUCTURE FAILURE (stage, cause, what was preserved, the resume command)."""
import fcntl
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
EP_ROOT = "/home/ultron/pp_m1_out/episodes"
DELIVERED_FILE = os.path.join(EP_ROOT, "DELIVERED.json")
M1_DELIVERED = ("/home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json",)   # build 186 and 186b (one pin)
WINDOWS = (12, 24, 48, 72)
DELIVERED, ABSTENTION, INFRA = "DELIVERED", "EDITORIAL ABSTENTION", "INFRASTRUCTURE FAILURE"
ACCEPTANCE_ORDER = ("PBX 3 Dec 2026 00:59 ET (acceptance, the execution owner's assignment 01:00 ET): produce three "
                    "consecutive fresh, usable episodes without my intervention in routine editorial or engineering "
                    "decisions; $5 per spend day inclusive of retries; deliver to Telegram for review; do not "
                    "automatically publish")
ACCEPTANCE_MAX_ATTEMPTS = 9       # the acceptance's own attempts (the m1 campaign had its 14 by 2 Dec 23:55 ET)
ACCEPTANCE_DAY_USD = 5.00         # the owner: "$5 per day, inclusive of retries"
MAX_SEALS = 4                     # seal attempts inside one episode (each line-up a seal; recorded answers reused)
SEAL_NEED_S = 900                 # a seal's share: the 2 Dec seals took 62-712 s (builds 176-183)
CLOSE_AS = {DELIVERED: "DELIVERED", ABSTENTION: "EDITORIAL_ABSTENTION"}    # the campaign's words (never a failure)
ORANGE_HEART = "\U0001F9E1"


def delivered_pins(lean_delivered, repo):
    """Every delivered pin whose clips are never used again: lean_ops.DELIVERED, build 186/186b's, and every episode
    delivered since (DELIVERED_FILE). -> [absolute path], in that order, without repeats."""
    out = [p if os.path.isabs(p) else os.path.join(repo, p) for p in lean_delivered] + list(M1_DELIVERED)
    out += [e["pin"] for e in read_delivered() if e.get("pin")]
    seen, keep = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            keep.append(p)
    return keep


def read_delivered(path=None):
    path = path or DELIVERED_FILE                   # read at call time (a default argument would bind the real file)
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def record_delivered(entry, path=None):
    """Appends one delivered episode ({build_no, episode_no, pin, story, run_dir, messages, at}) under a lock; atomic."""
    path = path or DELIVERED_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = read_delivered(path)
        rows.append(entry)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(rows, f, indent=1, ensure_ascii=False)
        os.replace(tmp, path)
    return rows


def seal_result(d):
    """The seal folder's M1_RECORD.json result {outcome, stage, why}, or None (no folder, no record: a crash)."""
    try:
        with open(os.path.join(d, "M1_RECORD.json")) as f:
            return json.load(f).get("result")
    except (OSError, TypeError, ValueError, AttributeError):
        return None


def classify_seal(result):
    """-> "sealed" | "refused" (an answered refusal: the line-up is not usable, the next one is tried) |
    "infrastructure" (unanswered, a spend stop, a crash: the same manifest is resumed, its paid answers reused)."""
    o = (result or {}).get("outcome")
    if o == "SEALED":
        return "sealed"
    if o == "HARD_REJECTED":
        return "refused"
    return "infrastructure"


def refusal_note(choice, result):
    """One line for the editor's next call: the refused line-up and the check's own words."""
    ids = [s["pick"] for s in choice["slots"]]
    return (f"story '{choice.get('headline') or choice['story']}', opener {ids[0]} then {', '.join(ids[1:])}: "
            f"refused at {result.get('stage')}: {str(result.get('why'))[:300]}")


def exclude_key(choice):
    ids = [s["pick"] for s in choice["slots"]]
    return [choice["story"], ids[0], sorted(ids[1:])]


def first_comment(kit):
    """The publishing kit's FIRST COMMENT block (the release's telegram.publish_kit: "credits:" and every handle, then
    the orange heart) -> its text, or None."""
    if not kit or "FIRST COMMENT:" not in kit:
        return None
    return kit.split("FIRST COMMENT:", 1)[1].strip()


def meaningful_flags(att):
    """The review flags the owner reads (rulings 136-138: each one plain sentence): the attestation's review_flags.
    MONITORING rows (reported, never release-deciding) are left out."""
    return [str(x) for x in (att or {}).get("review_flags") or []]


def sources(pin):
    """-> [{role, channel, link, age_h_at_seal, speaker}] in play order, from the sealed pin."""
    out = []
    for s in pin.get("segments") or []:
        t = int(float(s.get("start") or 0))
        out.append({"role": s.get("role"), "channel": s.get("channel"),
                    "link": f"https://www.youtube.com/watch?v={s.get('video_id')}&t={t}s",
                    "age_h_at_seal": s.get("age_h_at_seal"), "speaker": (s.get("speaker") or {}).get("name")
                    if isinstance(s.get("speaker"), dict) else s.get("speaker")})
    return out


def hm(seconds):
    m = int(round(float(seconds) / 60.0))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def et(ts):
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ET).strftime("%H:%M ET")


def end_card(ep):
    """The END message of one episode: the outcome (exactly one of three) and, by outcome, what the owner needs."""
    head = f"PULSE CHECK episode{' ' + str(ep['episode_no']) if ep.get('episode_no') else ''} (build {ep['build_no']})" \
           f": {ep['outcome']}"
    lines = [head]
    if ep.get("story"):
        lines.append(f"Story: {ep['story']}")
    if ep.get("channels"):
        lines.append(f"Channels: {', '.join(ep['channels'])}")
    if ep.get("editor_note"):
        lines.append(f"Editor: {ep['editor_note']}")
    lines.append(f"Elapsed: {hm(ep['elapsed_s'])} ({et(ep['t0'])} to {et(ep['t0'] + ep['elapsed_s'])})")
    sp = ep.get("spend") or {}
    lines.append(f"Spend: capped ledger ${float(sp.get('capped_episode') or 0):.4f} this episode (the spend day "
                 f"${float(sp.get('capped_day') or 0):.4f} of ${float(sp.get('ceiling') or 0):.2f}); outside the cap, "
                 f"in-house ${float(sp.get('inhouse_episode') or 0):.4f}")
    if ep["outcome"] == DELIVERED:
        lines.append("Sources:")
        for i, s in enumerate(ep.get("sources") or []):
            lab = "Opener" if i == 0 else f"Clip {i}"
            age = s.get("age_h_at_seal")
            lines.append(f"{lab}: {s['channel']}, {s['link']}" + (f", {float(age):.1f} h old at the seal"
                                                                   if age is not None else ""))
        flags = ep.get("flags") or []
        lines.append("Review flags: " + ("none" if not flags else ""))
        lines += [f"- {x}" for x in flags]
        lines.append(f"Telegram: the two finals and the review messages {', '.join(ep.get('messages') or [])}; the "
                     f"paste-ready caption and the first comment are the two messages above this one.")
        lines.append("Not published anywhere.")
    elif ep["outcome"] == ABSTENTION:
        lines.append(f"Why: {ep.get('why')}")
        lines.append("Not a delivery. Nothing was rendered or sent.")
    else:
        lines += [f"Stage: {ep.get('stage')}", f"Cause: {ep.get('why')}", f"Preserved: {ep.get('preserved')}",
                  f"Resume: {ep.get('resume')}"]
    return "\n".join(lines)


def write(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, default=str)
    os.replace(tmp, path)
