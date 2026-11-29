"""pathc/form.py: STEP 7 (2)+(4), the director's FIXED SLOT FORM, filled only with menu ids.

The form (JSON):
  {"development": str, "why_it_matters": str,
   "opener": {"id": "Cnn", "alternates": ["Cnn", ...]},                       ids from the OPENER IDS only
   "supporting": [{"id": "Cnn", "alternates": [...]},                          the first: no join (the opener cuts
                  {"id": "Cnn", "join": {"state": S, "line": str|null}, "alternates": [...]},   straight to it)
                  ...],                                                        2 or 3 entries
   "closing_line": str}
The first supporting clip carries NO join: the opener always cuts straight to it (the renderer plays no line there).
Every later supporting clip carries exactly ONE join: the join into it from the clip before. So software builds the
N-1 transitions from the form, and their count cannot be wrong. The director never writes a time, a word index or a
source id. An id that is not on the menu, an unknown state, or any other key or shape: a FAILED PLAN (never repaired into a
pass). A menu id the slot's rule does not allow (an opener id not opener-eligible: F_OPENER; a supporting clip from
the opener's channel: F_OTHER_CHANNEL; an id picked twice: F_TWICE; a line that does not match its state:
F_LINE_STATE) is a RULE fault for the corrective round, with the deterministic checks. An alternate its slot cannot use
is dropped, and the drop is recorded.
plan_check() runs the deterministic checks of the form's own picks:
- length, channels and overlap;
- 30-45 s with every line it plans (the sign-off included);
- R4's share and R4's room: one host line per change of channel between the supporting clips, the closing line
  counting as one;
- the line rules.
A failure goes back to the director ONCE, with the exact failed checks, for a corrected form (MenuDirector.plan), inside
the plan step. A second failure fails the plan."""
import json

from pathc import checks as CK
from pathc import director as D
from pathc import transitions as TR

STATES = D.STATES
MAX_ALTERNATES = D.MAX_ALTERNATES
MAX_TOKENS = 900
PROMPT_VERSION = "pathc-director-2-menu"
SLOTS = ("support_1", "support_2", "support_3")

RULES = """THE RULES (fixed for every video)
1. You choose ONLY by id from the MENU below. You never write a time, a word number or anything that is not an id.
2. The OPENER must be one of the OPENER IDS. It plays first, cold.
3. Then TWO or THREE supporting clips, each from a channel OTHER than the opener's; the video needs at least 3
   different channels in total. No two picks may come from the same moment of the same video.
4. Seconds: the clips together should total 30-34 s. Every host line takes time too (about 2.3 words a second plus
   1 second), and the whole video must stay within 30-45 s, including a sign-off of about 4-6 s.
5. The opener always cuts straight to the first supporting clip. For each LATER supporting clip choose one state for
   the join into it: DIRECT (no host line) whenever it makes sense right after the clip before; OPTIONAL_BRIDGE when a
   short host line helps but the cut works without it; REQUIRED_BRIDGE only when it cannot be understood without one.
   A bridge line is one sentence of at most 20 words, states only what the clips support, never finishes a speaker's
   sentence, never says speakers agree or disagree, never names a channel, a show or a speaker. ROOM: the video has
   room for one host line for each change of channel between the supporting clips, and the closing line uses one of
   them; with two supporting clips there is room for the closing line only.
6. ONE closing line: one sentence of 8-14 words giving the implication or what to watch next; no number, name or
   fact the clips do not carry; never a channel, a show or a speaker; never a recap; no advice.
7. Up to two alternate ids per slot, best first (opener alternates from the OPENER IDS too)."""

FORM_EXAMPLE = """{"development": "Bitcoin fell after a hot inflation report.",
 "why_it_matters": "Holders are deciding whether it is a reaction or a trend.",
 "opener": {"id": "C04", "alternates": ["C11"]},
 "supporting": [{"id": "C09", "alternates": ["C02"]},
                {"id": "C15", "join": {"state": "DIRECT", "line": null}, "alternates": []}],
 "closing_line": "Watch whether buyers return before the next policy decision."}"""


class FormInvalid(D.PlanInvalid):
    pass


def prompt(story, menu, menu_text, now, min_channels=3):
    rules = RULES if min_channels == 3 else RULES.replace(
        "the video needs at least 3\n   different channels in total",
        f"the video needs at least {min_channels}\n   different channel(s) in total (the story has no more)")
    return "\n\n".join([
        "TASK. You are the director of one Protocol Pulse \"Pulse Check\": a 30-45 second video about ONE Bitcoin news "
        "story, made of short clips of other channels' own words and as little host voice-over as possible. Software "
        "already cut every usable clip into the MENU below (whole sentences, 8-25 s each). You choose clips by id and "
        "fill the form; software checks every rule and verifies every clip.",
        "TONE. Factual, plain and confident. Never guess.",
        rules,
        f"THE STORY: {story['headline']}\nTHE BUILD TIME: {now.isoformat(timespec='seconds')}",
        "THE MENU (id | channel | seconds | flags | the words):\n" + menu_text,
        "OPENER IDS (only these may open): " + (", ".join(menu["opener_ids"]) or "NONE"),
        "HOW TO WORK. 1. Read the menu. 2. Write the development and why it matters in one sentence each, from what the "
        "speakers say. 3. Pick the opener from the OPENER IDS. 4. Pick 2 or 3 supporting clips from other channels, "
        "each adding something new. 5. Choose each later join's state (rule 5). 6. Write the closing line. 7. Add "
        "alternates. 8. Check the channels, the seconds and the room before you answer.",
        "EXAMPLE OF THE FORM (the ids are invented):\n" + FORM_EXAMPLE,
        "OUTPUT. ONE JSON object and nothing else, with exactly the keys of the example: development, why_it_matters, "
        "opener {id, alternates}, supporting [{id, alternates}, {id, join {state, line}, alternates}, ...], "
        "closing_line.",
        "REMINDER. Menu ids only; the opener from the OPENER IDS; 2 or 3 supporting clips from other channels; "
        f"{min_channels} channel(s) at least; 30-34 s of clips; one join state for each supporting clip after the "
        "first; JSON only."])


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
    if not isinstance(sup, list) or not 2 <= len(sup) <= 3:
        faults.append("supporting: a list of 2 or 3 picks is required")
        sup = sup if isinstance(sup, list) else []
    others = {i for i, c in by_id.items() if c["channel_id"] != op_ch}
    picks, joins = [], []
    for n, s in enumerate(sup[:3]):
        i, alts = pick(s, f"supporting[{n}]", others, "F_OTHER_CHANNEL", "is from the opener's channel")
        picks.append((i, alts))
        if n == 0:
            continue
        j = s.get("join") if isinstance(s, dict) else None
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
                    "why": "the opener always cuts straight to the first supporting clip (built by software)"}]
    for n, (st, line) in enumerate(joins, start=1):
        transitions.append({"from": order[n], "to": order[n + 1], "state": st, "vo": line, "why": ""})
    return {"development": texts["development"], "why_it_matters": texts["why_it_matters"],
            "closing_line": texts["closing_line"], "slots": slots, "order": order, "transitions": transitions,
            "ids": {"opener": op, **{name: i for name, (i, _) in zip(order[1:], picks)}},
            "alternate_ids": {"opener": op_alts, **{name: a for name, (_, a) in zip(order[1:], picks)}},
            "rule_faults": rule, "dropped_alternates": dropped}


def plan_check(plan, menu, now, delivered, registry, min_channels=None, window_h=None):
    """The deterministic checks of the form's OWN picks (free) -> [faults]: clip rules, channels, overlap, clips >= 30 s,
    30-45 s with every planned line and the sign-off, R4's share, R4's room, and every line's rules."""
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
    pk = CK.package_rules(play, lines, CK.runtime_of(play, lines))
    if min_channels is not None:                     # STEP 8's owner revision 2: the channels the story was picked at
        n = len({c["channel_id"] for _, c in play})
        pk = [f for f in pk if f["check"] != "P_CHANNELS"] + \
            ([CK.fail("P_CHANNELS", None, f"{n} channel(s), at least {min_channels}")] if n < min_channels else [])
    faults += pk
    sup = [c["channel_id"] for _, c in play[1:]]
    room = max(sum(1 for x, y in zip(sup, sup[1:]) if x != y), 1)
    used = sum(1 for x in lines if x["slot"] != "signoff")
    if used > room:
        faults.append(CK.fail("R4_ROOM", None, f"the form plans {used} host line(s) (bridges and the closing line); "
                                               f"the renderer has room for {room} here (R4: one per change of channel "
                                               f"between the supporting clips)"))
    return faults


def feedback(faults):
    return ("Software checked your form and it FAILED these checks:\n" +
            "\n".join(f"- {f['check']}" + (f" ({f['slot']})" if f.get("slot") else "") + f": {f['why']}"
                      for f in faults) +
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
            messages += [{"role": "assistant", "content": raw}, {"role": "user", "content": feedback(faults)}]
        raise AssertionError("unreachable")
