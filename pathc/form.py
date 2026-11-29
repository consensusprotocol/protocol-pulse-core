"""pathc/form.py: STEP 7 (2)+(4), the director's FIXED SLOT FORM, filled only with menu ids; STEP 9's shapes.

The form (JSON):
  {"development": str, "why_it_matters": str,
   "opener": {"id": "Cnn", "alternates": ["Cnn", ...]},                       ids from the OPENER IDS only
   "supporting": [{"id": "Cnn", "alternates": [...]},                          the first: no join (the opener cuts
                  {"id": "Cnn", "join": {"state": S, "line": str|null}, "alternates": [...]},   straight to it)
                  ...],                                                        0 to 3 entries (the EDITION's shape)
   "closing_line": str}
The first supporting clip carries NO join: the opener always cuts straight to it (the renderer plays no line there).
Every later supporting clip carries exactly ONE join: the join into it from the clip before. So software builds the
N-1 transitions from the form, and their count cannot be wrong. The director never writes a time, a word index or a
source id.
FAILED PLAN (never repaired into a pass): an id that is not on the menu, an unknown state, more than 3 supporting
picks, or any other key or shape.
RULE fault, for the corrective round together with the deterministic checks:
- F_OPENER: an opener id that is not opener-eligible;
- F_OTHER_CHANNEL / F_SAME_CHANNEL: a supporting clip from the wrong channel for the edition;
- F_SHAPE: a supporting count the edition does not take;
- F_TWICE: an id picked twice;
- F_LINE_STATE: a line that does not match its state;
- F_JOIN: a later supporting clip with no join at all (an unknown state stays a failed plan).
An alternate its slot cannot use is dropped, and the drop is recorded.
THE EDITION (STEP 9, the owner's 29 Nov revision; edition() decides it, free, before any model is asked): the most
channels a passing line-up on this menu has, three preferred.
- A multi-channel edition takes 1 to 3 supporting clips, each from a channel other than the opener's: two channels
  is opener + 1 supporting, at least 2 clips.
- A SINGLE-channel edition (the opener, 0 or 1 supporting clip from the same channel, and the host's closing line)
  only when no two-channel line-up passes.
- No passing line-up at all: no edition, and no model is asked.
plan_check() runs the deterministic checks of the form's own picks:
- the clip rules; the edition's channels; overlap;
- 30-45 s finished, every line it plans and the sign-off included (STEP 9: the 30 s floor is on this finished
  length; clips_floor=True keeps the old 30 s of clips alone);
- R4's share and R4's room: one host line per change of channel between the supporting clips, at least one, the
  closing line counting;
- the line rules.
A failure goes back to the director ONCE, with the exact failed checks, for a corrected form (MenuDirector.plan), inside
the plan step. A second failure fails the plan."""
import itertools
import json

from pathc import checks as CK
from pathc import director as D
from pathc import transitions as TR

STATES = D.STATES
MAX_ALTERNATES = D.MAX_ALTERNATES
MAX_TOKENS = 900
PROMPT_VERSION = "pathc-director-3-edition"
SLOTS = ("support_1", "support_2", "support_3")
MAX_SUPPORTING = 3
NEUTRAL_CLOSING = "Watch whether buyers come back before the next big decision."   # 10 words: the edition search
CLOSING_WORDS = (8, 14)                     # rule 6's closing line, for the budget told up front
EDITION_CAP = 20000                         # line-ups tried per channel tier at most (then: not found there)
RULE_ROOM = ("ROOM FOR HOST LINES (the renderer's R4): one host line for each change of channel between the "
             "SUPPORTING clips, at least one, and the closing line uses one. So with 0, 1 or 2 supporting clips there "
             "is NO room for a bridge: every later join is DIRECT. Only 3 supporting clips whose channels change twice "
             "leave room for one bridge.")

RULES = """THE RULES (fixed for every video)
1. You choose ONLY by id from the MENU below. You never write a time, a word number or anything that is not an id.
2. The OPENER must be one of the OPENER IDS. It plays first, cold.
3. {shape} No two picks may come from the same moment of the same video.
4. {budget}
5. The opener always cuts straight to the first supporting clip. For each LATER supporting clip choose one state for
   the join into it: DIRECT (no host line) whenever it makes sense right after the clip before; OPTIONAL_BRIDGE when a
   short host line helps but the cut works without it; REQUIRED_BRIDGE only when it cannot be understood without one.
   A bridge line is one sentence of at most 20 words, states only what the clips support, never finishes a speaker's
   sentence, never says speakers agree or disagree, never names a channel, a show or a speaker. {room}
6. ONE closing line: one sentence of 8-14 words giving the implication or what to watch next; no number, name or
   fact the clips do not carry; never a channel, a show or a speaker; never a recap; no advice.
7. Up to two alternate ids per slot, best first (opener alternates from the OPENER IDS too)."""

EXAMPLE_HEAD = """{"development": "Bitcoin fell after a hot inflation report.",
 "why_it_matters": "Holders are deciding whether it is a reaction or a trend.",
 "opener": {"id": "C04", "alternates": ["C11"]},
 "supporting": """
EXAMPLE_SUPPORTING = {
    0: "[]",
    1: '[{"id": "C09", "alternates": ["C02"]}]',
    2: '[{"id": "C09", "alternates": ["C02"]},\n                {"id": "C15", "join": {"state": "DIRECT", "line": null}, '
       '"alternates": []}]'}
EXAMPLE_TAIL = """,
 "closing_line": "Watch whether buyers return before the next policy decision."}"""


class FormInvalid(D.PlanInvalid):
    pass


def edition_of(menu):
    """The menu's edition (edition() puts it there); without one, the old rules: 3 channels, the clips floor, 12 h."""
    return menu.get("edition") or {"min_channels": None, "clips_floor": True, "window_h": None}


def budget(menu, edition=None):
    """The seconds told to the director up front (STEP 9 item 2): the clips' total that fits 30-45 s finished with the
    sign-off and ANY closing line of 8-14 words, R4's share and, with the old rules, 30 s of clips alone."""
    ed = edition or edition_of(menu)
    need = max(ed.get("min_channels") or CK.MIN_CHANNELS, 1)
    names = sorted({c["channel"] for c in menu["candidates"]}, key=lambda n: len(str(n)), reverse=True)[:need]
    so_s = CK.vo_seconds(CK.signoff_text(names or ["a channel"]))[0]
    cl_min = CK.vo_seconds(" ".join(["word"] * CLOSING_WORDS[0]))[0]
    cl_max = CK.vo_seconds(" ".join(["word"] * CLOSING_WORDS[1]))[0]
    r4_vo = CLOSING_WORDS[1] / 2.5 + 1.0                     # the renderer's R4 count of the longest closing line
    share_lo = r4_vo * (1 - CK.VO_SHARE_MAX) / CK.VO_SHARE_MAX
    lo = max(CK.RUNTIME_MIN_S - so_s - cl_min, share_lo, CK.MIN_CLIPS_S if ed.get("clips_floor", True) else 0.0)
    hi = CK.RUNTIME_MAX_S - so_s - cl_max
    return {"signoff_s": round(so_s, 1), "closing_s": (round(cl_min, 1), round(cl_max, 1)), "lo": round(lo, 1),
            "hi": round(hi, 1), "per_slot": {n: round(min(CK.CLIP_MAX_S, hi / n), 1) for n in (1, 2, 3, 4)}}


def menu_by_seconds(menu):
    """The menu as the directors read it (STEP 9): shortest first, each with its seconds and the running total."""
    lines, run = [], 0.0
    for c in sorted(menu["candidates"], key=lambda x: (x["duration"], x["id"])):
        run += c["duration"]
        lines.append(f"{c['id']} | {c['channel']} | {c['duration']:.1f} s | running total {run:.1f} s | "
                     f"{'; '.join(c['flags'])} | {c['text']}")
    return "\n".join(lines)


def prompt(story, menu, now):
    ed, b = edition_of(menu), budget(menu)
    need = ed.get("min_channels") or CK.MIN_CHANNELS
    single = need == 1
    if single:
        shape = ("This story's clips fit only a SINGLE-CHANNEL edition (software found no two-channel plan that "
                 "fits): the opener, then 0 or 1 supporting clip from the SAME channel as the opener, then the closing "
                 "line.")
        short = "0 or 1 supporting clip from the opener's channel"
    else:
        shape = (f"Then ONE to THREE supporting clips, each from a channel OTHER than the opener's. This video needs at "
                 f"least {need} different channels in total" + (" (three preferred when the seconds allow)."
                                                                 if need == 2 else "."))
        short = f"1 to 3 supporting clips from other channels, at least {need} channels"
    secs = (f"SECONDS (the video is 30-45 s before the outro): the sign-off takes about {b['signoff_s']} s and the "
            f"closing line about {b['closing_s'][0]}-{b['closing_s'][1]} s, so YOUR CLIPS MUST TOTAL {b['lo']}-{b['hi']} "
            f"s. Per slot, at most about: 1 clip {b['per_slot'][1]} s; 2 clips {b['per_slot'][2]} s each; 3 clips "
            f"{b['per_slot'][3]} s each; 4 clips {b['per_slot'][4]} s each (every clip is 8-25 s). Add the seconds as "
            f"you pick: the menu's RUNNING TOTAL column adds the clips from the shortest up. A bridge line costs about "
            f"1 s plus 0.43 s a word, out of the same budget.")
    n_example = 0 if single else (2 if need >= 3 else 1)
    example = EXAMPLE_HEAD + EXAMPLE_SUPPORTING[n_example] + EXAMPLE_TAIL
    openers = "\n".join(f"- {i} ({menu['by_id'][i]['duration']:.1f} s, {menu['by_id'][i]['channel']}): "
                         f"{supporters(menu, i, single)}" for i in menu["opener_ids"]) or "NONE"
    room = RULE_ROOM
    if single or len({c["channel_id"] for c in menu["candidates"]}) <= 2:
        room += (" IN THIS VIDEO every supporting clip comes from one channel, so the room is ONE host line, the "
                 "closing line: plan NO bridge, every join DIRECT.")
    return "\n\n".join([
        "TASK. You are the director of one Protocol Pulse \"Pulse Check\": a 30-45 second video about ONE Bitcoin news "
        "story, made of short clips of other channels' own words and as little host voice-over as possible. Software "
        "already cut every usable clip into the MENU below (whole sentences, 8-25 s each). You choose clips by id and "
        "fill the form; software checks every rule and verifies every clip.",
        "TONE. Factual, plain and confident. Never guess.",
        RULES.format(shape=shape, budget=secs, room=room),
        f"THE STORY: {story['headline']}\nTHE BUILD TIME: {now.isoformat(timespec='seconds')}",
        "THE MENU, SHORTEST FIRST (id | channel | seconds | running total | flags | the words):\n" +
        menu_by_seconds(menu),
        "OPENER IDS (only these may open), each with the ONLY ids that may support it:\n" + openers,
        "HOW TO WORK. 1. Read the menu. 2. Write the development and why it matters in one sentence each, from what the "
        "speakers say. 3. Pick the opener from the OPENER IDS. 4. Pick the supporting clips (rule 3), adding their "
        "seconds to the opener's, and stop when the total is inside the clips' budget (rule 4). 5. Choose each later "
        "join's state (rule 5: no bridge unless there is room). 6. Write the closing line. 7. Add alternates. 8. Check "
        "the channels, the seconds and the room before you answer.",
        "EXAMPLE OF THE FORM (the ids are invented):\n" + example,
        "OUTPUT. ONE JSON object and nothing else, with exactly the keys of the example: development, why_it_matters, "
        "opener {id, alternates}, supporting (a list: its first entry {id, alternates}, any later entry {id, join "
        "{state, line}, alternates}), closing_line.",
        f"REMINDER. Menu ids only; the opener from the OPENER IDS; {short}; the clips total {b['lo']}-{b['hi']} s; no "
        f"bridge unless rule 5 leaves room; JSON only."])


def supporters(menu, opener, single):
    """The ids that may support `opener` (STEP 9 item 2: told up front): its own channel's in a single-channel
    edition, every other channel's otherwise; a long list is named by the channel it excludes."""
    ch = menu["by_id"][opener]["channel_id"]
    ids = [c["id"] for c in menu["candidates"] if (c["channel_id"] == ch) == single and c["id"] != opener]
    if len(ids) > 15:
        return f"supporting from ANY channel except {menu['by_id'][opener]['channel']} ({len(ids)} ids)"
    return "supporting only from " + (", ".join(ids) if ids else "NONE")


def _ids(x, where, faults):
    if x is None:
        return []
    if not isinstance(x, list) or len(x) > MAX_ALTERNATES or not all(isinstance(i, str) for i in x):
        faults.append(f"{where}: a list of at most {MAX_ALTERNATES} ids")
        return []
    return [i.strip().upper() for i in x]


def validate_form(obj, menu):
    """The form -> the plan in the shape build._assemble reads (slots, order, transitions built HERE), or FormInvalid."""
    faults = []
    by_id, openers = menu["by_id"], set(menu["opener_ids"])
    single = edition_of(menu).get("min_channels") == 1
    if not isinstance(obj, dict):
        raise FormInvalid(["the reply is not a JSON object"])
    top = {"development", "why_it_matters", "opener", "supporting", "closing_line"}
    if set(obj) - top:
        faults.append(f"unknown key(s) {sorted(set(obj) - top)}")
    if top - set(obj):
        faults.append(f"missing key(s) {sorted(top - set(obj))}")
    texts = {k: D._text(obj.get(k), k, faults) for k in ("development", "why_it_matters", "closing_line")}

    rule, dropped = [], []

    def pick(x, where, allowed, code, why_allowed):
        """A slot's pick: an id NOT ON THE MENU is a failed plan (a structural fault); a menu id the slot's rule does
        not allow is a RULE fault (the corrective round); an alternate the slot cannot use is dropped and recorded."""
        if not isinstance(x, dict):
            faults.append(f"{where}: an object is required")
            return None, []
        extra = set(x) - ({"id", "alternates", "join"} if where.startswith("supporting[") and
                          not where.startswith("supporting[0]") else {"id", "alternates"})
        if extra:
            faults.append(f"{where}: unknown key(s) {sorted(extra)}")
        i = x.get("id").strip().upper() if isinstance(x.get("id"), str) else None
        if i not in by_id:
            faults.append(f"{where}: {x.get('id')!r} is not a menu id")
            i = None
        elif i not in allowed:
            rule.append(CK.fail(code, where, f"{i} {why_allowed}"))
        alts = []
        for a in _ids(x.get("alternates", []), f"{where}.alternates", faults):
            if a not in by_id:
                faults.append(f"{where}.alternates: {a!r} is not a menu id")
            elif a not in allowed:
                dropped.append(f"{where}.alternates: {a} dropped ({why_allowed})")
            else:
                alts.append(a)
        return i, alts

    op, op_alts = pick(obj.get("opener"), "opener", openers, "F_OPENER", "may not open (not in the OPENER IDS)")
    op_ch = by_id[op]["channel_id"] if op else None
    sup = obj.get("supporting")
    if not isinstance(sup, list) or len(sup) > MAX_SUPPORTING:
        faults.append(f"supporting: a list of at most {MAX_SUPPORTING} picks is required")
        sup = sup if isinstance(sup, list) else []
    elif single and len(sup) > 1:
        rule.append(CK.fail("F_SHAPE", "supporting", f"a single-channel edition takes 0 or 1 supporting clip, not "
                                                     f"{len(sup)}"))
    elif not single and not sup:
        rule.append(CK.fail("F_SHAPE", "supporting", "this edition needs 1 to 3 supporting clips from other channels "
                                                     "(a single-channel edition only when no two-channel plan passes)"))
    if single:
        allowed, code, why = ({i for i, c in by_id.items() if c["channel_id"] == op_ch}, "F_SAME_CHANNEL",
                              "is not from the opener's channel (a single-channel edition)")
    else:
        allowed, code, why = ({i for i, c in by_id.items() if c["channel_id"] != op_ch}, "F_OTHER_CHANNEL",
                              "is from the opener's channel")
    picks, joins = [], []
    for n, s in enumerate(sup[:MAX_SUPPORTING]):
        i, alts = pick(s, f"supporting[{n}]", allowed, code, why)
        picks.append((i, alts))
        if n == 0:
            continue
        j = s.get("join") if isinstance(s, dict) else None
        if j is None and isinstance(s, dict):            # a MISSING join: a rule fault for the corrective round (STEP
            rule.append(CK.fail("F_JOIN", f"supporting[{n}]", "each supporting clip after the first needs its join "
                                                             "{state, line}; with no room for a bridge: DIRECT, null"))
            joins.append((TR.DIRECT, None))              # (checked as DIRECT for the other faults; never a pass)
            continue
        if not isinstance(j, dict) or set(j) - {"state", "line"}:
            faults.append(f"supporting[{n}].join: exactly {{state, line}} is required")
            joins.append((None, None))
            continue
        st = j.get("state").strip().upper().replace(" ", "_") if isinstance(j.get("state"), str) else None
        if st not in STATES:
            faults.append(f"supporting[{n}].join: unknown state {j.get('state')!r}")
        line = " ".join(j["line"].split()) if isinstance(j.get("line"), str) and j["line"].strip() else None
        if st == TR.DIRECT and line:
            rule.append(CK.fail("F_LINE_STATE", f"supporting[{n}].join", "DIRECT carries no line"))
            line = None
        if st in (TR.OPTIONAL, TR.REQUIRED) and not line:
            rule.append(CK.fail("F_LINE_STATE", f"supporting[{n}].join", f"{st} needs its line"))
        joins.append((st, line))
    chosen = [op] + [i for i, _ in picks]
    if all(chosen) and len(set(chosen)) != len(chosen):
        rule.append(CK.fail("F_TWICE", None, f"an id is picked twice: {chosen}"))
    if faults:
        raise FormInvalid(faults)
    order = ["opener"] + list(SLOTS[:len(picks)])
    ref = lambda i: {k: by_id[i][k] for k in ("source_id", "w0", "w1")}     # noqa: E731
    slots = {"opener": {"purpose": "opener", "clip": ref(op), "alternates": [ref(a) for a in op_alts]}}
    for name, (i, alts) in zip(order[1:], picks):
        slots[name] = {"purpose": "supporting", "clip": ref(i), "alternates": [ref(a) for a in alts]}
    transitions = [{"from": "opener", "to": order[1], "state": TR.DIRECT, "vo": None,
                    "why": "the opener always cuts straight to the first supporting clip (built by software)"}] \
        if picks else []
    for n, (st, line) in enumerate(joins, start=1):
        transitions.append({"from": order[n], "to": order[n + 1], "state": st, "vo": line, "why": ""})
    return {"development": texts["development"], "why_it_matters": texts["why_it_matters"],
            "closing_line": texts["closing_line"], "slots": slots, "order": order, "transitions": transitions,
            "ids": {"opener": op, **{name: i for name, (i, _) in zip(order[1:], picks)}},
            "alternate_ids": {"opener": op_alts, **{name: a for name, (_, a) in zip(order[1:], picks)}},
            "rule_faults": rule, "dropped_alternates": dropped}


def plan_check(plan, menu, now, delivered, registry, min_channels=None, window_h=None, clips_floor=None):
    """The deterministic checks of the form's OWN picks (free) -> [faults]: clip rules, channels, overlap, the 30 s
    floor, 30-45 s with every planned line and the sign-off, R4's share, R4's room, and every line's rules. The
    channels, the window and the clips floor are the menu's edition unless given."""
    ed = edition_of(menu)
    min_channels = ed.get("min_channels") if min_channels is None else min_channels
    window_h = ed.get("window_h") if window_h is None else window_h
    clips_floor = ed.get("clips_floor", True) if clips_floor is None else clips_floor
    by_id = menu["by_id"]
    play = [(s, by_id[plan["ids"][s]]) for s in plan["order"]]
    names = CK.channel_names(registry)
    faults = list(plan.get("rule_faults") or [])            # the form's own rule faults: the opener, the channels
    for s, c in play:
        faults += CK.clip_rules(s, c, now, delivered, window_h=window_h)
    lines = []
    for i, t in enumerate(plan["transitions"]):
        if t["state"] in (TR.OPTIONAL, TR.REQUIRED) and t["vo"]:
            a, b = play[i][1], play[i + 1][1]
            faults += CK.line_rules(f"bridge_{i + 1}", t["vo"], [a["text"], b["text"]], names)
            sec, basis = CK.vo_seconds(t["vo"])
            lines.append({"slot": f"bridge_{i + 1}", "text": t["vo"], "seconds": sec, "basis": basis})
    if plan.get("closing_line"):
        faults += CK.line_rules("closing", plan["closing_line"], [c["text"] for _, c in play], names)
        sec, basis = CK.vo_seconds(plan["closing_line"])
        lines.append({"slot": "closing", "text": plan["closing_line"], "seconds": sec, "basis": basis})
    so = CK.signoff_text([c["channel"] for _, c in play])
    sec, basis = CK.vo_seconds(so)
    lines.append({"slot": "signoff", "text": so, "seconds": sec, "basis": basis})
    faults += CK.package_rules(play, lines, CK.runtime_of(play, lines), min_channels=min_channels,
                               clips_floor=clips_floor)
    sup = [c["channel_id"] for _, c in play[1:]]
    room = max(sum(1 for x, y in zip(sup, sup[1:]) if x != y), 1)
    used = sum(1 for x in lines if x["slot"] != "signoff")
    if used > room:
        faults.append(CK.fail("R4_ROOM", None, f"the form plans {used} host line(s) (bridges and the closing line); "
                                               f"the renderer has room for {room} here (R4: one per change of channel "
                                               f"between the supporting clips)"))
    return faults


def _lineup(ids):
    order = ["opener"] + list(SLOTS[:len(ids) - 1])
    return {"ids": dict(zip(order, ids)), "order": order, "closing_line": NEUTRAL_CLOSING, "rule_faults": [],
            "transitions": [{"state": TR.DIRECT, "vo": None} for _ in ids[1:]]}


def edition(menu, now, delivered, registry, window_h=None, clips_floor=True, cap=EDITION_CAP):
    """STEP 9: the edition, decided by software before any model is asked (free): the most channels (3, then 2) that a
    line-up on this menu reaches while passing every deterministic check (all joins DIRECT, a 10-word closing line, the
    sign-off); a single-channel edition (the opener, 0 or 1 supporting clip from its channel) ONLY when no two-channel
    line-up passes. -> {"min_channels": 3 | 2 | 1 | None, "example", "tried", "capped", "window_h", "clips_floor"}.
    A tier whose search reaches `cap` line-ups is "not found" there; when the two-channel search is capped, no
    single-channel edition is offered (it would need that search to be complete): min_channels None."""
    by = menu["by_id"]
    out = {"min_channels": None, "example": None, "tried": {}, "capped": [], "window_h": window_h,
           "clips_floor": clips_floor}

    def passes(ids, need):
        return not plan_check(_lineup(ids), {**menu, "edition": None}, now, delivered, registry, min_channels=need,
                              window_h=window_h, clips_floor=clips_floor)
    for need in (3, 2):
        n_tried = 0
        for k in range(1, MAX_SUPPORTING + 1):
            for op in menu["opener_ids"]:
                others = [c["id"] for c in menu["candidates"] if c["channel_id"] != by[op]["channel_id"]]
                for sup in itertools.combinations(others, k):
                    ids = (op,) + sup
                    if len({by[i]["channel_id"] for i in ids}) < need:
                        continue
                    if n_tried >= cap:
                        break
                    n_tried += 1
                    if passes(ids, need):
                        out.update(min_channels=need, example=list(ids))
                        out["tried"][need] = n_tried
                        return out
        out["tried"][need] = n_tried
        if n_tried >= cap:
            out["capped"].append(need)
    if 2 in out["capped"]:
        return out                                    # not known that no two-channel plan passes: no single edition
    n_tried = 0
    for op in menu["opener_ids"]:
        same = [c["id"] for c in menu["candidates"] if c["channel_id"] == by[op]["channel_id"] and c["id"] != op]
        for sup in [()] + [(s,) for s in same]:
            n_tried += 1
            if passes((op,) + sup, 1):
                out.update(min_channels=1, example=[op, *sup])
                out["tried"][1] = n_tried
                return out
    out["tried"][1] = n_tried
    return out


def feedback(faults, plan=None, menu=None):
    """The exact failed checks; for P_RUNTIME also its numbers in the director's own terms (STEP 9): the clips' total
    the form picked and the clips' budget told up front."""
    lines = [f"- {f['check']}" + (f" ({f['slot']})" if f.get("slot") else "") + f": {f['why']}" for f in faults]
    if plan is not None and menu is not None and any(f["check"] == "P_RUNTIME" for f in faults):
        b = budget(menu)
        total = sum(menu["by_id"][plan["ids"][x]]["duration"] for x in plan["order"])
        lines.append(f"  (P_RUNTIME in seconds of clips: your clips total {total:.1f} s; they must total "
                     f"{b['lo']}-{b['hi']} s, so " + ("drop a clip or pick shorter ones)" if total > b["hi"] else
                                                     "add a clip or pick longer ones)"))
    return ("Software checked your form and it FAILED these checks:\n" + "\n".join(lines) +
            "\nAnswer with ONE corrected form (the same keys), choosing only menu ids, that passes every check. "
            "JSON only.")


class MenuDirector:
    """The local model (pathc.local_model) filling the form: one answer, then at most ONE corrective round for a
    deterministic failure. Never a third call; a malformed form is a failed plan (no correction)."""
    family = "local:gemma3"

    def __init__(self, client):
        self.client = client

    def plan(self, prompt_text, menu, check, seed=7):
        """check(plan) -> [faults]. -> (plan, record) or FormInvalid (malformed) / D.PlanInvalid (checks failed
        twice). record: every reply, every fault list, and how many calls were made."""
        rec = {"calls": 0, "replies": [], "faults": []}
        messages = [{"role": "user", "content": prompt_text}]
        for attempt in (1, 2):
            raw = self.client.ask_messages(messages, MAX_TOKENS, seed=seed)
            rec["calls"] += 1
            rec["replies"].append(raw)
            try:
                obj = json.loads(raw.strip()) if isinstance(raw, str) else None
                plan = validate_form(obj, menu)
            except (ValueError, FormInvalid) as e:
                bad = e if isinstance(e, FormInvalid) else FormInvalid([f"attempt {attempt}: not JSON: {e}"])
                bad.rec = rec
                raise bad from None
            faults = check(plan)
            rec["faults"].append([{k: f.get(k) for k in ("check", "slot", "why")} for f in faults])
            rec.setdefault("plans", []).append({"ids": plan["ids"], "alternate_ids": plan["alternate_ids"],
                                                "transitions": plan["transitions"],
                                                "closing_line": plan["closing_line"],
                                                "dropped_alternates": plan["dropped_alternates"]})
            if not faults:
                return plan, rec
            if attempt == 2:
                bad = D.PlanInvalid([f"the corrected form still fails: {f['check']}: {f['why']}" for f in faults])
                bad.rec = rec
                raise bad
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": feedback(faults, plan, menu)}]
        raise AssertionError("unreachable")
