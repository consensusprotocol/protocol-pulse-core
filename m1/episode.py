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
ACCEPTANCE_MAX_ATTEMPTS = 30      # the acceptance's own attempts (the m1 campaign had its 14 by 2 Dec 23:55 ET). 30
#   since the execution owner's order of 11 Dec 2026 12:55 ET, R5: "the limit of 15 was mine; it is now 30". 9 until
#   the execution owner, 9 Dec 2026 20:40 ET (12: 8 of 9 used with none delivered, the last two lost to the mode's own
#   defects and the spend path); 15 since the execution owner, 10 Dec 2026 02:05 ET, his decision, the owner told:
#   "since the order of paid steps changed, the failures are the mode's own defects surfacing one stage further each
#   time (199 at the screen, $0.21; 200 at the editor, $0.51), each corrected and proven, none an editorial refusal;
#   the $5.00 day and rule G are the real limits"
ACCEPTANCE_DAY_USD = 5.00         # the owner: "$5 per day, inclusive of retries"
MAX_SEALS = 4                     # seal attempts inside one episode (each line-up a seal; recorded answers reused)
MAX_SCREENS = 8                   # shortlist screens inside one episode (the lock and step A only: cheap, then a seal)
SEAL_NEED_S = 900                 # a seal's share: the 2 Dec seals took 62-712 s (builds 176-183)
SCREEN_BUDGET_S = 1800            # D (the execution owner, 9 Dec 2026 22:50 ET): the screen's time a window before the
#   editor is asked (build 198's screens took 754-1052 s each); the render's share is kept apart (lean_ops.shares)
SURVIVORS_WANTED = 2              # D: line-ups the screen passes (every pick PASSED) before the editor's one call
VISUAL_PER_SLOT = 2     # THE EXECUTION OWNER, 10 Dec 2026 03:30 ET (item 1 (c)): the screen asks the visual check, paid
#   (xai_vision: $0.08-0.14 a call as xAI reports it, the day ledgers of 7-9 Dec), on at most this many candidates of a
#   slot, in the slot's order, stopping at the first that passes (recorded verdicts first, free): the editor then sees
#   each slot with a passing or at least a non-failing visual record; the seal asks the rest only if it reaches them
EDITOR_NEED_S = 300               # D: the editor's call (38-86 s on record; its own timeout 900 s)
SCREEN_ONLY = "(screen only: the editor writes the host lines after the screen)"
SEAL_ROOT = "/home/ultron/pp_m1_out"
RULES_SINCE = "2026-12-02T23:29:00+00:00"   # the seal's decisions as they stand: pp-m1 e15bb469e (the owner's 18:25 ET
#   ruling, committed 18:29 ET 2 Dec); a refusal recorded before it is not read as today's answer
RUNTIME_FLOOR_S = 44.3            # the owner, 2 Dec (ruling 148 (1)): 44.3-60 s ships with the runtime flag; under it no
CLIPS_FLOOR_S = 36.7             # THE OWNER (PBX, 11 Dec 2026 00:55 ET, ruling B: "If pulse check then that is too short"):
#   a Pulse Check line-up under 36.7 s of clips is too short. 36.7 s is m1/lineups.LINE_60_S (60 s less the 14.3 s tail
#   less a 20-word host line, 9.0 s), so every line-up the enumerator lists, the fillers fill or the screen keeps can carry
#   its closing line; the execution owner's 30 s floor of 9 Dec (pp-m1 acfe08b38) is withdrawn and question (d) closes so
#   (docs/m1/OWNER_RULES_2026-12-11.md). test_m1_lineups pins it to lineups.LINE_60_S
SUPPLY_WORDS = ("the owner, PBX 3 Dec 2026 00:59 ET: \"Prefer three independent channels, but use two or one when the "
                "material and host commentary justify it\"")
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


def delivered_stories(pins, limit=8):
    """The episodes already delivered (the execution owner, 8 Dec: the editor is shown them, so ordinary judgment can
    prefer a different current story; never a rule) -> [{"title", "caption", "at", "story_id"}], this acceptance's own
    episodes first (DELIVERED_FILE: "acceptance", "episode_no", "build_no"; the acceptance needs each of its episodes on
    a different current story, assignment Phase 3), then most recent first, from each delivered pin's own sealed title
    and caption (pins m1 never sealed, lean_ops.DELIVERED's of November, included)."""
    mine = {e["pin"]: e for e in read_delivered() if e.get("pin") and e.get("route") != "hand"}  # this acceptance's
    #   own episodes (its registry); a hand-route delivery (10 Dec 2026) is delivered, never an acceptance episode
    out = []
    for pth in pins:
        try:
            with open(pth) as f:
                pin = json.load(f)
        except (OSError, ValueError):
            continue
        mp = pin.get("moments_package") or {}
        e = mine.get(pth)
        out.append({"title": mp.get("title") or pin.get("headline"), "caption": mp.get("caption"),
                    "at": str(pin.get("approved_at") or "")[:10], "story_id": pin.get("story_id"),
                    **({"acceptance": True, "episode_no": e.get("episode_no"), "build_no": e.get("build_no")}
                       if e else {})})
    out.sort(key=lambda x: (bool(x.get("acceptance")), x["at"]), reverse=True)
    return out[:limit]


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


def _check_of(c):
    """A refused seal candidate's failing check, in the seal's own order (ask_clip) -> (check, why)."""
    ch = c.get("checks") or {}
    a = ch.get("step_a_first") or {}
    if a.get("fails"):
        return "step A, first family", f"{a.get('backend')}: {a.get('fails')}"
    sl = ch.get("second_listen") or {}
    if ch.get("second_listen") and (not sl.get("ok") or ch.get("cuttable") is not True):
        return "the second listen", f"ok {sl.get('ok')}, cuttable {ch.get('cuttable')}, {sl.get('disagree')}"
    oe = ch.get("out_edge") or {}
    if oe.get("refused"):
        return "the out edge", f"{oe.get('refused')}"
    ex = ch.get("exclusion") or {}
    if ex and ex.get("verdict") not in (None, "keep"):
        return "the exclusion screen", f"{ex.get('verdict')}: {ex.get('why')}"
    vi = ch.get("visual") or {}
    if vi.get("block"):
        return "the visual check", f"{vi.get('block')}"
    hk = ch.get("hook") or {}
    if hk:
        return "the hook", f"onset {(hk.get('onset') or {}).get('why')}, rating {(hk.get('rating') or {}).get('why')}"
    return "a check", "refused (the seal's record names no single check)"


OPENER_ONLY = frozenset({"REFERENT_OUTSIDE", "CONDITION_OUTSIDE"})   # step A's codes a supporting clip's predecessor
#   may resolve (the execution owner's reading under PBX 2 Dec 18:25 ET, 8 Dec 22:50 ET)


def _codes(why):
    """A step-A refusal's codes from its record ("['A', 'B']" or "backend: ['A', 'B']") -> [code], [] unreadable."""
    import ast
    s = str(why or "")
    try:
        xs = ast.literal_eval(s[s.index("["):s.rindex("]") + 1])
    except (ValueError, SyntaxError):
        return []
    return [str(x).split(":")[0].strip() for x in xs] if isinstance(xs, list) else []


def scope_of(check, why, after):
    """What a refusal refuses -> "opener", "after" or "any" (editor.refused_index). The hook's own checks judge an
    opener only; a step-A verdict that failed a cut only for a referent or a condition outside it refuses it as an
    opener only when it judged the cut ALONE, and only after THOSE words when it judged it after a predecessor (the
    execution owner, 9 Dec 2026 22:50 ET, A.2: "a support refused after A is unmeasured after C"). Any other check, or
    any other step-A code (NOT_OWN_SINCERE, RETRACTION, ...), refuses the exact cut in every role."""
    if check == "the hook":
        return "opener"
    if check == "step A, first family":
        codes = _codes(why)
        if codes and set(codes) <= OPENER_ONLY:
            return "after" if after else "opener"
    return "any"


def step_a_rule(after):
    """The step-A template version a verdict of this form is asked under now (package.STEP_A_VERSION alone,
    STEP_A_SUPPORT_VERSION after a predecessor) -> 12 hex, or None when the template cannot be read here."""
    import hashlib
    import importlib
    import sys
    pipe = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline")
    if pipe not in sys.path:
        sys.path.insert(0, pipe)
    try:
        CI = importlib.import_module("context_integrity")
    except Exception:                                   # noqa: BLE001 (no template: no version enforced)
        return None
    return hashlib.sha256((CI.STEP_A_SUPPORT if after else CI.STEP_A).encode()).hexdigest()[:12]


def _scoped(entry, after, pred_text, pred_sha, rule, ruling_a=None):
    """A.2: one refusal with its predecessor and rule version -> the entry, or None when it refuses nothing now: an
    "after" refusal whose predecessor words are unknown (unmeasured for that pair, never refused), or a step-A verdict
    asked under a template version that is no longer the one asked (a stale rule: unmeasured). THE OWNER'S RULING A
    (PBX, 11 Dec 2026 00:55 ET, m1/owner_rulings): an opener refused ALONE only for a referent or a condition outside
    (scope "opener"), judged before the ruling (its record carries no ruling_a), refuses nothing now: unmeasured, asked
    again under the ruling. Every other refusal stands as before."""
    from m1 import editor as ED
    from m1 import owner_rulings as OR
    sc = entry["scope"]
    if entry.get("check") == "step A, first family" and rule:
        now = step_a_rule(after)
        if now and rule != now:
            return None
    if entry.get("check") == "step A, first family" and not after and sc == "opener" and ruling_a != OR.RULING_A_ID:
        return None
    if sc == "after":
        pred = pred_sha or ED.words_sha(pred_text)
        if not pred:
            return None
        entry.update(pred=pred, pred_cut=after, pred_text=str(pred_text or "")[:300])
    elif after:
        entry.update(pred_cut=after)
    entry["rule"] = rule
    return entry


def refusals_of(d):
    """Every cut one seal or screen folder REFUSED with an answer -> [{cut, source, video, start, end, channel, text,
    check, why, at}]: a seal candidate whose status is FAIL (the failing check, ask_clip's order), a span its lock HELD,
    a screen candidate whose status is FAIL. UNMEASURED (no answer) and the free rules (the pool's own, asked again
    every time) are never refusals here."""
    out = []
    try:
        with open(os.path.join(d, "M1_RECORD.json")) as f:
            rec = json.load(f)
    except (OSError, ValueError, TypeError):
        return out
    run, at = rec.get("run") or {}, rec.get("now")
    spans = {}
    for lk in run.get("lock") or []:
        for mid, sg in zip(lk.get("lineup") or [], lk.get("segments") or []):
            spans.setdefault(mid, sg)
            if sg.get("verdict") == "hold":
                out.append({"cut": mid, "source": None, "video": sg.get("video_id"), "start": sg.get("start"),
                            "end": sg.get("end"), "check": "the render's lock", "why": f"hold: {sg.get('why')}",
                            "at": at, "seal": os.path.basename(d)})
    cands = run.get("candidates") or {}
    texts = {c.get("moment_id"): c.get("spec") or {} for c in cands.values()}

    def text_of(mid):                                   # a predecessor's words as the record holds them ('~heard':
        sp = texts.get(mid) or texts.get(str(mid or "").split("~")[0]) or {}    # the same cut's span)
        return sp.get("text")
    for key, c in cands.items():
        if c.get("status") == "FAIL" and c.get("moment_id"):
            chk, why = _check_of(c)
            sg = spans.get(c["moment_id"]) or {}
            a = (c.get("checks") or {}).get("step_a_first") or {}
            after = a.get("after")
            e = _scoped({"cut": c["moment_id"], "source": (c.get("spec") or {}).get("moment_id"),
                         "video": sg.get("video_id"), "start": sg.get("start"), "end": sg.get("end"),
                         "channel": (c.get("spec") or {}).get("channel"), "text": (c.get("spec") or {}).get("text"),
                         "check": chk, "why": why, "at": at, "seal": os.path.basename(d),
                         "role": "opener" if str(key).startswith("0.") else "clip",
                         "scope": scope_of(chk, why, after)}, after, text_of(after), a.get("after_words"),
                        a.get("rule"), a.get("ruling_a"))
            if e:
                out.append(e)
        op = (c.get("checks") or {}).get("opener") if isinstance(c.get("checks"), dict) else None
        if c.get("status") == "PASS" and isinstance(op, dict) and op.get("status") == "FAIL" and c.get("moment_id"):
            chk, why = str(op.get("stage") or ""), op.get("why")      # THE BANK (m1/tools/bank.py): a cut banked as a
            a = (c.get("checks") or {}).get("step_a_first") or {}     # support and refused as an OPENER (the hook, or
            sg = spans.get(c["moment_id"]) or {}                      # step A alone): an opener's refusal, scoped so
            e = _scoped({"cut": c["moment_id"], "source": (c.get("spec") or {}).get("moment_id"),
                         "video": sg.get("video_id"), "start": sg.get("start"), "end": sg.get("end"),
                         "channel": (c.get("spec") or {}).get("channel"), "text": (c.get("spec") or {}).get("text"),
                         "check": chk, "why": why, "at": at, "seal": os.path.basename(d), "role": "opener",
                         "scope": scope_of(chk, why, None)}, None, None, None,
                        a.get("rule") if chk == "step A, first family" else None, a.get("ruling_a"))
            if e:
                out.append(e)
    for x in out:                                           # a lock hold's source and words from the candidate's spec
        sp = texts.get(x["cut"]) or {}
        x["source"] = x["source"] or sp.get("moment_id")
        x["channel"] = x.get("channel") or sp.get("channel")
        x["text"] = x.get("text") or sp.get("text")
    try:
        with open(os.path.join(d, "SCREEN.json")) as f:
            scr = json.load(f).get("candidates") or {}
    except (OSError, ValueError, TypeError):
        scr = {}
    for key, x in scr.items():
        if x.get("status") == "FAIL" and x.get("stage") != "free rules":
            after = x.get("step_a_after")
            e = _scoped({"cut": x.get("moment_id"), "source": x.get("source"), "video": x.get("video_id"),
                         "start": x.get("start"), "end": x.get("end"), "channel": x.get("channel"),
                         "text": (texts.get(x.get("moment_id")) or {}).get("text"), "check": x.get("stage"),
                         "why": x.get("why"), "at": at, "seal": os.path.basename(d),
                         "role": "opener" if str(key).startswith("0.") else "clip",
                         "scope": scope_of(x.get("stage"), x.get("why"), after)}, after, text_of(after),
                        x.get("step_a_after_words"), x.get("step_a_rule"), x.get("step_a_ruling_a"))
            if e:
                out.append(e)
    return out


def verdicts_of(d):
    """One seal or screen folder's recorded answers, per cut, passes as well as refusals (the execution owner, 8 Dec
    2026 22:50 ET, item 4: the editor is SHOWN each opener candidate's cached hook rating and each cut's recorded
    verdicts) -> {cut id: [short note]}. Nothing is asked."""
    notes = {}

    def add(cut, note):
        if cut and note and note not in notes.setdefault(cut, []):
            notes[cut].append(note)
    try:
        with open(os.path.join(d, "M1_RECORD.json")) as f:
            run = json.load(f).get("run") or {}
    except (OSError, ValueError, TypeError):
        run = {}
    for key, c in (run.get("candidates") or {}).items():
        mid, ch = c.get("moment_id"), c.get("checks") or {}
        a = ch.get("step_a_first") or {}
        if a.get("backend"):
            add(mid, "step A passed" + (" (as a supporting clip)" if a.get("after") else "") if not a.get("fails")
                else f"step A refused {a.get('fails')}" + ("" if a.get("after") else " (judged alone)"))
        if ch.get("cuttable") is not None:
            add(mid, "the second listen: cuttable" if ch.get("cuttable") is True else "the second listen: not cuttable")
        ex = ch.get("exclusion") or {}
        if ex.get("verdict"):
            add(mid, "the exclusion check: kept" if ex["verdict"] == "keep" else f"the exclusion check: {ex['verdict']}")
        own = (ch.get("hook") or {}).get("own") or {}
        if own.get("passes") is not None:
            add(mid, f"as an opener: scroll {own.get('scroll')}, alone {own.get('alone')}, setup {own.get('setup')} on "
                     f"the hook bar (scroll >= 3, alone >= 4, setup >= 3): "
                     + ("passes" if own["passes"] else f"REFUSED AS AN OPENER ({own.get('short')})"))
    for lk in run.get("lock") or []:
        for mid, sg in zip(lk.get("lineup") or [], lk.get("segments") or []):
            if sg.get("verdict") in ("pass", "adopt"):
                add(mid, "the render's lock: passed")
    try:
        with open(os.path.join(d, "SCREEN.json")) as f:
            scr = json.load(f).get("candidates") or {}
    except (OSError, ValueError, TypeError):
        scr = {}
    for x in scr.values():
        if x.get("status") == "PASS":
            add(x.get("moment_id"), "the screen (lock, step A, second listen): passed"
                + (" as a supporting clip" if x.get("step_a_after") else ""))
        if x.get("lock") == "pass":
            add(x.get("moment_id"), "the render's lock: passed")
    return notes


TRIAL = ("the supporting-clip reading (the execution owner, 8 Dec 2026 22:50 ET; docs/m1/OWNER_RULES_2026-12-02.md) "
         "on trial for the first three delivered videos: the owner, 9 Dec 20:35 ET, \"go with your expertise and careful "
         "assement\"; the execution owner, 9 Dec 20:37 ET: every delivery lists each supporting clip that passed step A "
         "only with the preceding words as context, its words and the preceding clip's side by side")
TRIAL_SINCE = "2026-12-10T01:37:00+00:00"   # 9 Dec 20:37 ET: deliveries recorded from then count toward the three
TRIAL_DELIVERIES = 3
TRIAL_MESSAGE_MAX = 3800                     # characters a Telegram message (its limit is 4096)


def trial_number(path=None):
    """This delivery's number in the trial (1, 2, 3; above TRIAL_DELIVERIES the trial is over): the deliveries
    recorded since TRIAL_SINCE, plus this one (asked before it is recorded)."""
    return 1 + sum(1 for r in read_delivered(path) if str(r.get("at") or "") >= TRIAL_SINCE)


def alone_answers(root=None):
    """Every cut's step-A answers asked ALONE (without preceding words) in the m1 seal and screen records -> {cut:
    {"passed": [folder], "refused": [(folder, why)]}}. A record from before the reading (no "after") was asked alone.
    Nothing is asked."""
    import glob
    root, out = root or SEAL_ROOT, {}

    def put(cut, k, v):
        if cut:
            out.setdefault(cut, {"passed": [], "refused": []})[k].append(v)
    for d in sorted(glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))):
        name = os.path.basename(d)
        try:
            with open(os.path.join(d, "M1_RECORD.json")) as f:
                run = json.load(f).get("run") or {}
        except (OSError, ValueError, TypeError, AttributeError):
            run = {}
        for c in (run.get("candidates") or {}).values():
            a = (c.get("checks") or {}).get("step_a_first") or {}
            if not a.get("backend") or a.get("after"):
                continue
            if a.get("fails"):
                put(c.get("moment_id"), "refused", (name, f"{a.get('backend')}: {a.get('fails')}"))
            else:
                put(c.get("moment_id"), "passed", name)
        try:
            with open(os.path.join(d, "SCREEN.json")) as f:
                scr = json.load(f).get("candidates") or {}
        except (OSError, ValueError, TypeError, AttributeError):
            scr = {}
        for x in scr.values():
            if x.get("step_a_after"):
                continue
            if x.get("step_a_backend"):
                put(x.get("moment_id"), "passed", name)
            elif x.get("stage") == "step A, first family" and x.get("status") == "FAIL" and x.get("why") != "no verdict":
                put(x.get("moment_id"), "refused", (name, str(x.get("why"))))
    return out


def trial_pairings(seal_dir, pin, root=None):
    """THE TRIAL (TRIAL): each supporting clip of the delivered line-up that passed step A only with the preceding
    words as context (its seal asked it after the clip before it, and no m1 seal or screen record holds a pass of that
    cut asked alone: it was refused alone, or never asked alone), in play order -> [{slot, cut, channel, words, alone,
    preceding: {cut, channel, words}, bridge}]. The words are the pin's approved words (what the video plays); the host's
    bridge line is named when it sits between the two. Nothing is asked."""
    with open(os.path.join(seal_dir, "M1_RECORD.json")) as f:
        run = json.load(f).get("run") or {}
    ids = ((run.get("lineups") or [{}])[-1] or {}).get("ids") or []
    cands, segs, br = run.get("candidates") or {}, pin.get("segments") or [], pin.get("bridge") or {}
    alone = alone_answers(root)
    out = []
    for i in range(1, min(len(ids), len(segs))):
        slot = [c for k, c in sorted(cands.items()) if str(k).split(".")[0] == str(i)
                and (c.get("checks") or {}).get("step_a_first")]
        c = next((x for x in slot if x.get("moment_id") == ids[i]), slot[-1] if slot else {})
        a = (c.get("checks") or {}).get("step_a_first") or {}
        if a and (not a.get("after") or a.get("fails")):
            continue                                        # asked alone (passed so), or not passed: not the reading's
        rec = alone.get(ids[i]) or {"passed": [], "refused": []}
        if a and rec["passed"]:
            continue                                        # it passed alone too: not the reading's
        out.append({"slot": i, "cut": ids[i], "channel": segs[i].get("channel"), "words": segs[i].get("approved_text"),
                    "alone": "the seal's record holds no step-A answer for this slot (listed so it is not missed)"
                    if not a else ("refused alone: " + "; ".join(f"{w} ({n})" for n, w in rec["refused"]))
                    if rec["refused"] else "not asked alone in the m1 seal or screen records",
                    "preceding": {"cut": a.get("after"), "channel": segs[i - 1].get("channel"),
                                  "words": segs[i - 1].get("approved_text")},
                    "bridge": br.get("text") if br.get("after_clip") == i - 1 else None})
    return out


def trial_messages(ep):
    """The trial's Telegram note for one delivery (TRIAL), each message within TRIAL_MESSAGE_MAX characters (a pairing
    is never cut) -> [text]; [] when the episode carries no trial record (the trial is over)."""
    t = ep.get("trial")
    if not t:
        return []
    head = (f"TRIAL, delivery {t.get('number')} of {TRIAL_DELIVERIES} ("
            f"{'the hand route' if ep.get('route') == 'hand' else 'episode ' + str(ep.get('episode_no'))}, build "
            f"{ep.get('build_no')}): supporting clips that passed step A ONLY with the preceding words as context")
    if t.get("error"):
        return [head + f"\nThe listing could not be read from the seal's record: {t['error']}. Seal: "
                       f"{ep.get('seal_dir')}"]
    pairs = t.get("pairings") or []
    if not pairs:
        return [head + "\nNone: each supporting clip in this video was asked step A alone, or also passed it alone."]
    blocks = []
    for x in pairs:
        lab = "Clip 1" if x["slot"] == 1 else f"Clip {x['slot']}"
        prev = "the opener" if x["slot"] == 1 else f"Clip {x['slot'] - 1}"
        blocks.append("\n".join([f"{lab} ({x.get('channel')}), {x.get('alone')}:",
                                  f"  BEFORE IT, {prev} ({(x.get('preceding') or {}).get('channel')}): "
                                  f"\"{(x.get('preceding') or {}).get('words')}\""]
                                 + ([f"  then the host's bridge: \"{x['bridge']}\""] if x.get("bridge") else [])
                                 + [f"  {lab}: \"{x.get('words')}\""]))
    msgs, cur = [], head
    for b in blocks:
        if len(cur) + 2 + len(b) > TRIAL_MESSAGE_MAX and cur != head:
            msgs.append(cur)
            cur = head + " (continued)"
        cur += "\n\n" + b
    return msgs + [cur]


CHECKS_OF_A_CUT = ("lock", "step_a", "cuttable", "out_edge", "exclusion", "visual")   # every role; "hook": the opener's


def evidence_of(d):
    """One seal or screen folder's recorded answers per exact cut ('~heard' read as its cut) -> {cut: [{check,
    verdict ("PASS" | "FAIL"), after, codes}]}: the render's lock, step A's first family (with the predecessor it was
    asked after), the second listen's cuttability, the out edge, the exclusion check, the visual check and the hook
    bar. Nothing is asked."""
    import ast
    ev = {}

    def put(cut, check, verdict, after=None, codes=None):
        if cut:
            ev.setdefault(str(cut).split("~")[0], []).append({"check": check, "verdict": verdict,
                                                              "after": str(after or "").split("~")[0] or None,
                                                              "codes": list(codes or [])})
    try:
        with open(os.path.join(d, "M1_RECORD.json")) as f:
            run = json.load(f).get("run") or {}
    except (OSError, ValueError, TypeError, AttributeError):
        run = {}
    for lk in run.get("lock") or []:
        for mid, sg in zip(lk.get("lineup") or [], lk.get("segments") or []):
            if sg.get("verdict") in ("pass", "adopt"):
                put(mid, "lock", "PASS")
            elif sg.get("verdict") == "hold":
                put(mid, "lock", "FAIL")
    for c in (run.get("candidates") or {}).values():
        mid, ch = c.get("moment_id"), c.get("checks") or {}
        a = ch.get("step_a_first") or {}
        if a.get("backend"):
            put(mid, "step_a", "FAIL" if a.get("fails") else "PASS", a.get("after"), a.get("fails"))
        if ch.get("cuttable") is not None:
            put(mid, "cuttable", "PASS" if ch.get("cuttable") is True else "FAIL")
        if ch.get("out_edge"):
            put(mid, "out_edge", "FAIL" if (ch.get("out_edge") or {}).get("refused") else "PASS")
        if (ch.get("exclusion") or {}).get("verdict"):
            put(mid, "exclusion", "PASS" if ch["exclusion"]["verdict"] == "keep" else "FAIL")
        vi = ch.get("visual") or {}
        if vi.get("measured") or vi.get("block"):
            put(mid, "visual", "FAIL" if vi.get("block") else "PASS")
        own = (ch.get("hook") or {}).get("own") or {}
        if own.get("passes") is not None:
            put(mid, "hook", "PASS" if own["passes"] else "FAIL")
    try:
        with open(os.path.join(d, "SCREEN.json")) as f:
            scr = json.load(f).get("candidates") or {}
    except (OSError, ValueError, TypeError, AttributeError):
        scr = {}
    for x in scr.values():
        mid = x.get("moment_id")
        if x.get("lock") in ("pass", "adopt"):
            put(mid, "lock", "PASS")
        if x.get("status") == "FAIL" and x.get("stage") == "lock":
            put(mid, "lock", "FAIL")
        if x.get("step_a_backend"):
            put(mid, "step_a", "PASS", x.get("step_a_after"))
        elif x.get("status") == "FAIL" and x.get("stage") == "step A, first family":
            try:
                codes = [str(y) for y in ast.literal_eval(str(x.get("why")))]
            except (ValueError, SyntaxError):
                codes = [str(x.get("why"))]
            put(mid, "step_a", "FAIL", x.get("step_a_after"), codes)
        sl = x.get("second_listen") or {}
        if sl.get("cuttable") is not None:
            put(mid, "cuttable", "PASS" if sl.get("ok") and sl.get("cuttable") is True else "FAIL")
        for chk in ("out_edge", "visual"):              # the screen's out edge and visual check (the execution owner,
            if x.get(chk) in ("PASS", "FAIL"):          # 10 Dec 2026 03:30 ET, item 1): answered verdicts only
                put(mid, chk, x[chk])
        if x.get("status") == "FAIL" and x.get("stage") == "the hook":
            put(mid, "hook", "FAIL")
    return ev


def recorded_evidence(root=None, since=None, until=None):
    """Every m1 seal and screen folder's recorded answers (evidence_of), from folders clocked in [since, until) ->
    {cut: [answer]}. The ranking's evidence (the execution owner, 9 Dec 2026 23:30 ET, (2): "a line-up with recorded
    passing evidence reaches the short list"): it orders, it never removes (removal is the registry's, A.2). until: a
    replay's decision clock (nothing recorded later is read)."""
    import glob
    root, out = root or SEAL_ROOT, {}
    lo = datetime.fromisoformat(since) if since else None
    hi = datetime.fromisoformat(str(until).replace("Z", "+00:00")) if until else None
    for d in sorted(glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))):
        try:
            with open(os.path.join(d, "M1_RECORD.json")) as f:
                t = datetime.fromisoformat(str(json.load(f).get("now")).replace("Z", "+00:00"))
        except (OSError, ValueError, TypeError):
            continue
        if (lo and t < lo) or (hi and t >= hi):
            continue
        for cut, rows in evidence_of(d).items():
            out.setdefault(cut, []).extend(rows)
    return out


def recorded_verdicts(root=SEAL_ROOT, since=RULES_SINCE, limit=4):
    """verdicts_of every m1 seal and screen folder clocked under the seal's present rules -> {cut id: [note]}, at most
    `limit` notes a cut (the newest folders' first)."""
    import glob
    out = {}
    for d in sorted(glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*")), reverse=True):
        try:
            with open(os.path.join(d, "M1_RECORD.json")) as f:
                now = json.load(f).get("now")
            if datetime.fromisoformat(str(now).replace("Z", "+00:00")) < datetime.fromisoformat(since):
                continue
        except (OSError, ValueError):
            continue
        for cut, ns in verdicts_of(d).items():
            have = out.setdefault(cut, [])
            have += [n for n in ns if n not in have]
    first = lambda n: (not n.startswith("as an opener"), "refused" not in n.lower())   # the hook bar, then refusals
    return {cut: sorted(ns, key=first)[:limit] for cut, ns in out.items()}


def recorded_refusals(root=SEAL_ROOT, since=RULES_SINCE):
    """C (the execution owner, 3 Dec: "Where a check's answer for a cut is already recorded (step A, lock), filter
    those cuts out BEFORE the editor is asked"): the refusals of every m1 seal and screen folder clocked under the
    seal's present rules -> refusals_of entries, oldest first."""
    import glob
    out = []
    for d in sorted(glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))):
        try:
            with open(os.path.join(d, "M1_RECORD.json")) as f:
                now = json.load(f).get("now")
        except (OSError, ValueError):
            continue
        try:
            if datetime.fromisoformat(str(now).replace("Z", "+00:00")) < datetime.fromisoformat(since):
                continue
        except ValueError:
            continue
        out += refusals_of(d)
    return out


def choice_of(c, window_h, need_alternates=True):
    """D: one ranked candidate (editor.ranked_candidates) as a choice the screen can ask BEFORE the editor: its opener
    and supporting clips in enumerated order, each slot's alternates as the editor would be offered them
    (editor.assign_alternates: no cut in two slots), and no host line (the editor writes them after the screen; the
    screen asks none) -> the write_manifest choice, or None when no slot-by-slot distinct alternate exists.
    need_alternates=False: THE BANK ROUTE (the execution owner, 11 Dec 2026 17:50 ET, item 2): with no slot-by-slot
    distinct alternate, every slot goes with none (a refused pair check moves the route to its next bank line-up)."""
    from m1 import editor as ED
    al = c["alts"]
    got = ED.assign_alternates([al["opener"], *[al[y] for y in c["support"]]])
    if got is None:
        if need_alternates:
            return None
        got = [[] for _ in range(1 + len(c["support"]))]
    ids = [c["hook"], *c["support"]]
    return {"story": c["story"], "headline": c["headline"], "candidate": c["n"],
            "slots": [{"pick": x, "alternates": [y for y in got[i] if y != x][:2]} for i, x in enumerate(ids)],
            "closing": [SCREEN_ONLY], "title": SCREEN_ONLY, "caption": SCREEN_ONLY, "bridges": {},
            "why": "screened before the editor is asked (D)", "screen_only": True, "window_h": window_h,
            "editor": {"by": "no editor yet: the ranked short list, screened before the editor is asked (D)",
                       "vendor": "none", "family": "none"}}     # no back-end has them: no verdict is steered


def slots_refused(slots, lu, refused, picks_only=False):
    """Does the registry now refuse any pick (or, unless picks_only, any alternate) of these slots, each in its role
    after the pick before it (A.2)? With picks_only it decides whether a screened survivor is sealed without another
    screen (D): build 201 screened its survivor a second time (821.6 s) only because a screened opener ALTERNATE had been
    refused since; a refused alternate leaves the fallbacks (live_alternates), it never sends the picks back."""
    from m1 import editor as ED
    idx, by = ED.refused_index(refused), cut_index(lu)
    picks = [s_.get("pick") for s_ in slots]
    for i, s_ in enumerate(slots):
        pred = ED.words_sha((by.get(picks[i - 1]) or {}).get("text")) if i else None
        for x in [s_.get("pick"), *([] if picks_only else (s_.get("alternates") or []))]:
            if x and x in by and ED.is_refused(by[x], idx, "opener" if i == 0 else "clip", pred):
                return True
    return False


def live_alternates(alts, i, picks, lu, refused):
    """Slot i's alternates the registry does not refuse in that slot's role after the pick before it (A.2) -> [cut]."""
    from m1 import editor as ED
    idx, by = ED.refused_index(refused), cut_index(lu)
    pred = ED.words_sha((by.get(picks[i - 1]) or {}).get("text")) if i else None
    return [x for x in alts if not (x in by and ED.is_refused(by[x], idx, "opener" if i == 0 else "clip", pred))]


def survivor_key(choice):
    """A screened choice's line-up as the enumeration keys it: [story, opener, sorted supporting clips]."""
    return exclude_key(choice)


def runtime_band(lu):
    """The clips' seconds a line-up of this enumeration may run (CLIPS_FLOOR_S, the owner's ruling B of 11 Dec 2026; the
    enumerator's band's top), as episode.fillers reads them -> (lo, hi)."""
    return (CLIPS_FLOOR_S, float((lu.get("band") or [0, 10 ** 6])[1]))


def screened(choice, screen, band=None):
    """A screen's answers on one choice -> (the choice's slots with the passing candidates first, then the unmeasured
    ones, each slot at most a pick and two alternates, no cut in two slots; [the slot indexes left with none]). A
    refused candidate never stays (the seal would refuse it again: nothing is paid twice). From the screen's own record
    of each candidate's channel and video, no two picks share a video, nor a channel (the seal's line-up rule L-y 4; the
    opener's channel once more only under the choice's supply exception), and no alternate shares one with another
    slot's pick (build 197). THE EXECUTION OWNER, 9 Dec 2026 22:50 ET (the audit's finding A.3): the picks are the
    best WHOLE line-up among every combination of the slots' kept candidates (at most a pick and two alternates a
    slot, so a few dozen combinations), never a slot-by-slot first choice that can leave a slot empty with a valid
    line-up in hand (openers A or B, supports C and D, A sharing C's video: B, C, D). A combination is valid when its
    cuts are distinct, the rule above holds for every pair and, when band (lo, hi) is given, the clips' seconds lie in
    it; the best is the one with the most slots filled, then the most PASSED candidates, then the most supports whose
    step A was judged after the very cut that now plays before them, then the editor's order. A slot left with nothing
    is empty here, so the same story's fillers are tried (episode.fillers)."""
    import itertools
    cands = screen.get("candidates") or {}
    info = {c["moment_id"]: (c.get("channel"), c.get("video_id")) for c in cands.values() if c.get("moment_id")}
    secs = {c["moment_id"]: float(c["end"]) - float(c["start"]) for c in cands.values()
            if c.get("moment_id") and c.get("start") is not None and c.get("end") is not None}
    supply = bool(str(choice.get("supply_exception") or "").strip())

    def clash(x, others, i):
        ch, v = info.get(x, (None, None))
        for j, o in others:
            och, ov = info.get(o, (None, None))
            if v and v == ov:
                return True
            if ch and ch == och and not (supply and 0 in (i, j) and i != j):   # the opener's channel, once more
                return True
        return False
    kept, status, after = [], {}, {}
    for i, s in enumerate(choice["slots"]):
        ids = [s["pick"]] + list(s.get("alternates") or [])
        recs = [(cands.get(f"{i}.{j}") or {}) for j in range(len(ids))]
        for x, r in zip(ids, recs):
            status[(i, x)] = r.get("status")
            after[(i, x)] = str(r.get("step_a_after") or "").split("~")[0] or None
        kept.append([x for x, r in zip(ids, recs) if r.get("status") == "PASS"] +
                    [x for x, r in zip(ids, recs) if r.get("status") == "UNMEASURED"])

    def valid(combo):
        got = [(i, x) for i, x in enumerate(combo) if x]
        if len({x for _, x in got}) != len(got):
            return False
        if any(clash(x, [(j, y) for j, y in got if j < i], i) for i, x in got):
            return False
        if band and len(got) == len(combo) and all(x in secs for _, x in got):
            total = sum(secs[x] for _, x in got)
            if not band[0] <= total <= band[1]:
                return False
        return True

    def score(combo):
        filled = sum(1 for x in combo if x)
        passed = sum(1 for i, x in enumerate(combo) if x and status.get((i, x)) == "PASS")
        context = sum(1 for i, x in enumerate(combo) if i and x and combo[i - 1] and after.get((i, x)) == combo[i - 1])
        order = tuple(kept[i].index(x) if x else len(kept[i]) for i, x in enumerate(combo))
        return (-filled, -passed, -context, order)
    combos = [c for c in itertools.product(*[k + [None] for k in kept]) if valid(c)]
    picks = list(min(combos, key=score)) if combos else [None] * len(kept)
    used = {x for x in picks if x}
    slots, empty = [], []
    for i, keep in enumerate(kept):
        if not picks[i]:
            empty.append(i)
            slots.append({"pick": None, "alternates": []})
            continue
        alts, others = [], [(j, q) for j, q in enumerate(picks) if q and j != i]
        for x in keep:
            if x != picks[i] and x not in used and len(alts) < 2 and not clash(x, others, i):
                alts.append(x)
                used.add(x)
        slots.append({"pick": picks[i], "alternates": alts})
    return slots, empty


def cut_index(lu):
    """Every cut of one enumeration: its stories' playable cuts and its line-ups' clips -> {id: cut}."""
    out = {}
    for st in (lu.get("stories") or {}).values():
        for c in st.get("playable") or []:
            out.setdefault(c["id"], c)
    for x in lu.get("lineups") or []:
        for c in x["clips"]:
            out[c["id"]] = c
    return out


def fillers(lu, story, slots, i, refused_idx, limit=3):
    """B (the execution owner, 3 Dec: "when a supporting slot has no passing alternate, fall back to the same story with
    the remaining clips (two channels, or one ...)"): slot i (a supporting slot) filled from the story's other playable
    cuts (m1/lineups.py's stories[story].playable): never a cut refused in this role after the clip before it (A.2:
    the exact cut, 9 Dec 2026 22:50 ET); never the moment or the
    video of ANY candidate of another slot (pick or alternate: any may come into play); never the channel of any
    candidate of the other supporting slot (the release's edl_rules R5, fail closed: two clips from two channels, so
    never one channel); a third channel first, then an opener candidate's (two channels: the supply exception);
    the clips' seconds kept between CLIPS_FLOOR_S (the owner's ruling B, 11 Dec 2026) and the enumerator's band; the
    enumerator's order within each.
    A CROSS-STORY line-up (Job 2, the execution owner, 10 Dec 2026 07:50 ET: "a slot of a cross-story line-up is refilled
    only from cuts that meet the same relatedness condition with the line-up's opener (and every rule), never from an
    unrelated story"): its story key's playable cuts are the supporting clips related to some opener (m1/lineups.py's
    stories[CROSS]), and a filler must be related to EVERY opener candidate of slot 0 (the pick and its alternates:
    the record's "related"), so whichever opener plays, the pair meets the condition; no opener candidate in the
    record: no filler. -> [cut], at most `limit`."""
    from m1 import editor as ED
    st = (lu.get("stories") or {}).get(story) or {}
    play = st.get("playable") or []
    if st.get("cross"):                                 # Job 2: related to every opener candidate, or no filler
        rel = st.get("related") or {}
        ops = [x for x in [slots[0]["pick"], *(slots[0].get("alternates") or [])] if x]
        ok = set.intersection(*[set(rel.get(o) or ()) for o in ops]) if ops else set()
        play = [c for c in play if c["id"] in ok]
    by = cut_index(lu)
    others = [slots[k]["pick"] for k in range(len(slots)) if k != i and slots[k]["pick"]]
    oc = [by[x] for x in others if x in by]
    if len(oc) != len(others):
        return []
    def cands(k):                                       # a slot's candidates: its pick and its alternates
        return [by[x] for x in [slots[k]["pick"], *(slots[k].get("alternates") or [])] if x and x in by]
    held = {x for k in range(len(slots)) if k != i for x in [slots[k]["pick"], *(slots[k].get("alternates") or [])]
            if x}                                       # build 194: another slot's alternate is no filler either
    every = [c for k in range(len(slots)) if k != i for c in cands(k)]
    videos = {c.get("video") for c in every}            # the replay of 194 (8 Dec): any of them may come into play
    sup_chans = {c.get("channel") for k in range(1, len(slots)) if k != i for c in cands(k)}   # R5: never these
    op_chans = {c.get("channel") for c in cands(0)}      # the opener's channels: a filler of one of them is the
    lo = CLIPS_FLOOR_S                                    # supply exception (episode: recorded on the manifest); the
    #   owner's ruling B (11 Dec 2026): never a filled line-up under 36.7 s of clips
    hi = float((lu.get("band") or [0, 10 ** 6])[1])
    base = sum(float(c.get("s") or 0) for c in oc)
    out = []
    prev = by.get(slots[i - 1]["pick"]) if i > 0 and slots[i - 1].get("pick") else None
    pred = ED.words_sha((prev or {}).get("text"))       # A.2: a filler is judged after the clip that plays before it
    for c in play:
        if c["id"] in held or ED.is_refused(c, refused_idx, "clip", pred) or c.get("video") in videos or \
                any(ED.same_moment(c, d) for d in every):
            continue
        if c.get("channel") in sup_chans:
            continue
        if not lo <= base + float(c.get("s") or 0) <= hi:
            continue
        out.append(c)
    out.sort(key=lambda c: c.get("channel") in op_chans)
    seen, keep = set(), []
    for c in out:
        src = c.get("source") or c["id"]
        if src not in seen:
            seen.add(src)
            keep.append(c)
    return keep[:limit]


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


def ruling_flags(seal_dir):
    """THE EXECUTION OWNER'S ORDER OF 11 Dec 2026 06:55 ET ("Put the clarification in the delivery's flags for the
    owner's review"): each narrow ruling the seal applied to a clip it sealed, as one plain sentence (the seal record's
    owner_ruling_63d4 "flag"); [] when none applied or the record cannot be read (the attestation's flags stand alone)."""
    try:
        with open(os.path.join(str(seal_dir), "M1_RECORD.json")) as f:
            rec = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    r = (rec.get("run") or {}).get("owner_ruling_63d4") if isinstance(rec, dict) else None
    return [str(r["flag"])] if isinstance(r, dict) and r.get("flag") and r.get("clips") else []


ITEM_WORDS = {"bug": "a logo", "lower_third": "a lower third"}     # visual_pin.BURNED's eligible kinds (ruling 93)


def _frames(s, f):
    """How much of the clip a burned-in flag covers, from the clip's sealed visual record: the frames the check looked at
    (its sheet's times) against the frames its matching burned_in item was seen in -> words, or "" when unknown."""
    v = s.get("visual") or {}
    times = (v.get("sheet") or {}).get("times") or []
    item = next((x for x in v.get("burned_in") or [] if isinstance(x, dict) and x.get("kind") == f.get("item") and
                 str(x.get("text") or "") == str(f.get("text") or "")), None)
    at = (item or {}).get("at") or []
    if not times or not at:
        return ""
    seen = len(set(at) & set(times))
    return " in every frame the check looked at" if seen == len(set(times)) else \
        f" in {seen} of the {len(set(times))} frames the check looked at"


def visual_flags(pin):
    """THE EXECUTION OWNER'S ORDER OF 11 Dec 2026 11:15 ET, item 3 ("a logo whole in the 16:9 and outside the 9:16 is
    listed for the owner"): every finding the visual check sealed on a clip of the pin as a FLAG (visual_pin.flags;
    ruling 70: a finding is a flag, never a reject by itself; ruling 93: a lower third or a logo ("bug") wholly inside
    the 16:9, not cut by the 9:16 and not covering the speaker is eligible and flagged), one plain sentence each, in
    play order. The seal keeps them on the clip's visual record and on the pin's visual gate, whose status stays PASS,
    and the release's review flags take FLAGGED rows only (ruling 137): before this none of them reached the END card
    (build 211: the "Ledn" sponsor logo, read by the check as "Loot"). The check's own reading of any text is quoted as
    its reading. -> [sentence]; [] when the pin holds none or is not a pin."""
    out = []
    segs = pin.get("segments") if isinstance(pin, dict) else None
    for i, s in enumerate(segs if isinstance(segs, list) else []):
        v = s.get("visual") if isinstance(s, dict) else None
        if not isinstance(v, dict):
            continue
        who = f"{'The opener' if i == 0 else f'Clip {i}'} ({s.get('channel') or 'its channel'})"
        for f in v.get("flags") or []:
            if not isinstance(f, dict):
                continue
            kind, text, crop = f.get("kind"), str(f.get("text") or "").strip(), f.get("in_9x16")
            read = f' (the visual check read its text as "{text}")' if text else ""
            if kind == "burned_in":
                what = ITEM_WORDS.get(f.get("item"), f"a burned-in {f.get('item') or 'item'}")
                where = ("shows whole in the 16:9 version; the 9:16 crop leaves it out" if crop == "out" else
                         "shows whole in both versions, 16:9 and 9:16" if crop == "whole" else
                         f"shows in the 16:9 version (the 9:16 crop: {crop})")
                out.append(f"{who}: {what}{read} {where}{_frames(s, f)} (ruling 93: eligible, flagged for your "
                           f"review).")
            elif kind == "burned_caption":
                out.append(f"{who}: the source's own captions are burned into the picture{read}" +
                           ("; the 9:16 crop cuts them, so the clip plays in the 16:9 version only" if crop == "cut"
                            else "") + " (ruling 93 amended: flagged for your review).")
            elif kind == "third_person":
                out.append(f"{who}: a third person is shown as a still, a photo or a graphic while the words speak "
                           f"negatively (ruling 70: flagged for your review): {text}")
            elif kind == "on_screen_text":
                out.append(f"{who}: text on the screen asserts more than the words{read}" +
                           (f": {f['why']}" if f.get("why") else "") + " (ruling 70: flagged for your review).")
            else:
                out.append(f"{who}: the visual check flagged {kind or 'an item'}{read} (ruling 70: flagged for your "
                           f"review).")
    return out


def review_flags(att, seal_dir, pin):
    """The END card's review flags, each once, in this order: the attestation's (meaningful_flags), each narrow ruling
    the seal applied (ruling_flags: the execution owner, 11 Dec 2026 06:55 ET), every finding the visual check sealed
    as a flag (visual_flags: 11 Dec 2026 11:15 ET, item 3)."""
    out = []
    for x in meaningful_flags(att) + ruling_flags(seal_dir) + visual_flags(pin):
        if x not in out:
            out.append(x)
    return out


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
           f": {ep['outcome']}" if ep.get("route") != "hand" else \
        f"PULSE CHECK by hand, the build 186 route (build {ep['build_no']}): {ep['outcome']}"
    lines = [head] + ([ep["note"]] if ep.get("route") == "hand" and ep.get("note") else [])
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
        trial = trial_messages(ep)
        if ep.get("trial"):
            pairs = (ep["trial"] or {}).get("pairings")
            lines.append(f"Trial (the supporting-clip reading, delivery {ep['trial'].get('number')} of "
                         f"{TRIAL_DELIVERIES}): " + ("the listing could not be read" if pairs is None else
                                                     f"{len(pairs)} supporting clip(s) passed step A only with the "
                                                     f"preceding words"))
        lines.append(f"Telegram: the two finals and the review messages {', '.join(ep.get('messages') or [])}; the "
                     f"paste-ready caption and the first comment are the two messages above this one."
                     if not trial else
                     f"Telegram: the two finals and the review messages {', '.join(ep.get('messages') or [])}; the "
                     f"paste-ready caption, the first comment and the trial's listing ({len(trial)} message"
                     f"{'' if len(trial) == 1 else 's'}) are the messages above this one.")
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
