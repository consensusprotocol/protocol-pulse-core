"""pathc/director.py: (b) ONE director call per story, local model first.

The director sees ONE story's transcripts as numbered sentences with their word-index ranges (and the pool's mined
moment ids in each source), and answers ONE JSON plan: the development, why it matters, an opener and 2-3 supporting
clips from other channels (each with its purpose and up to two ranked alternates), the order, a state per transition
(DIRECT / OPTIONAL_BRIDGE / REQUIRED_BRIDGE, with the host line where one is proposed), and one closing sentence. It
references clips ONLY by source id + word-index range; pathc/plan.py turns ranges into cut points.

validate() is strict (law L-l, "a model reply counts only whole"): every field present, of its exact type, inside its
values; an unknown key, an unknown source, a wrong slot set, an order that does not open on the opener, transitions
that do not join consecutive clips, a bridge state without a line or a DIRECT one with a line, are each a PLAN
FAILURE, never a default. Harmless variations are accepted: an integral float as an int, an enum's case or spaces, an
absent "alternates" or transition "why"."""
import hashlib
import json
import math
from collections import defaultdict

import eligibility as E
import sentence_law

SLOTS = ("opener", "support_1", "support_2", "support_3")
STATES = ("DIRECT", "OPTIONAL_BRIDGE", "REQUIRED_BRIDGE")
MAX_ALTERNATES = 2
CATALOG_CHARS = 30000              # inside gemma3's 16,384-token context with the rules and the reply
CONTEXT_SENTENCES = 2              # shown around each mined moment
MAX_TOKENS = 1800
TOP_KEYS = {"development", "why_it_matters", "slots", "order", "transitions", "closing_line"}
PROMPT_VERSION = "pathc-director-1"


class PlanInvalid(Exception):
    def __init__(self, faults):
        super().__init__("; ".join(faults)[:600])
        self.faults = list(faults)


def _secs(src, a, b):
    s, e = src.tokens[a].get("start"), src.tokens[b].get("end")
    return round(e - s, 1) if all(type(x) in (int, float) and math.isfinite(x) for x in (s, e)) else None


def catalog(story, sources, now, budget=CATALOG_CHARS):
    """-> (entries, meta, left_out). entries: the text block per source, in channel round-robin order (each channel's
    best-ranked source first); meta: {source_id: {video_id, channel_id, channel, published_at, age_h}}; left_out:
    sources the budget did not fit (recorded, never silently cut)."""
    by_src = defaultdict(list)
    for m in story["moments"]:
        by_src[m["source_key"]].append(m)
    by_chan = defaultdict(list)
    for sid, ms in by_src.items():
        by_chan[ms[0].get("channel_id")].append((max(float(m.get("rank_score") or 0) for m in ms), sid))
    queues = [sorted(v, key=lambda x: (-x[0], x[1])) for _, v in sorted(by_chan.items(), key=lambda kv: str(kv[0]))]
    order = []
    while any(queues):
        for q in queues:
            if q:
                order.append(q.pop(0)[1])
    entries, meta, left_out, used = [], {}, [], 0
    for sid in order:
        src, ms = sources[sid], by_src[sid]
        sents = src.sentences
        show = sorted({k for m in ms for k in range(max(0, int(m["sentences"][0]) - CONTEXT_SENTENCES),
                                                    min(len(sents) - 1, int(m["sentences"][1]) + CONTEXT_SENTENCES) + 1)})
        lines, prev = [], None
        for k in show:
            a, b = sents[k]
            if prev is not None and k != prev + 1:
                lines.append("  ...")
            flag = " (partial)" if k == 0 and not src.file_head else (
                " (unfinished)" if not sentence_law.is_terminal(src.tokens[b].get("word")) else "")
            lines.append(f"  S{k} w{a}-w{b} ({_secs(src, a, b)} s){flag}: {E.spoken(src.tokens[a:b + 1])}")
            prev = k
        m0 = ms[0]
        age = E.age_hours(m0.get("published_at"), now)
        head = (f"SOURCE {sid} | channel: {src.channel_name or m0.get('channel_name')} | published "
                f"{m0.get('published_at')} ({age:.1f} h before the build)\n  moments: " +
                "; ".join(f"{m['moment_id']} w{m['words'][0]}-w{m['words'][1]}" for m in ms))
        block = head + "\n" + "\n".join(lines)
        if used + len(block) > budget:
            left_out.append(sid)
            continue
        used += len(block)
        entries.append(block)
        meta[sid] = {"video_id": src.video_id, "channel_id": m0.get("channel_id"),
                     "channel": src.channel_name or m0.get("channel_name"), "published_at": m0.get("published_at"),
                     "age_h": round(age, 2)}
    return entries, meta, left_out


RULES = """THE RULES (fixed for every video)
1. Exactly one OPENER and two or three SUPPORTING clips, from at least 3 different channels in total.
2. Every clip is WHOLE sentences: it starts at the first word of a sentence (that sentence's w-start) and ends at the
   last word of a sentence (that sentence's w-end). Never start in a sentence marked (partial); never end in one
   marked (unfinished).
3. Seconds: the opener 8-16 s; each supporting clip 8-15 s; all clips together 30-34 s.
4. The OPENER plays first, cold, with nothing before it: it names Bitcoin, states the development as a statement
   (not a question), and does not begin with a word that points back (and, but, so, that, this, these, he, she,
   they, it, because, also, then, which).
5. Each supporting clip adds something the others do not (a reaction, a reason, a consequence, a number). No two
   clips say the same thing. Every clip is about THIS story's development.
6. Every clip is the speaker's OWN claim: never a speaker reading someone else's post, tweet or quote aloud, never an
   ad, a sponsor message or a promotion.
7. Between consecutive clips choose the MINIMUM voice-over. The opener always cuts straight to the first supporting
   clip (DIRECT). After a supporting clip: DIRECT (no host line) whenever the next clip makes sense right after it; OPTIONAL_BRIDGE when a short host line helps but the cut works without it;
   REQUIRED_BRIDGE only when the next clip cannot be understood without one short line of context. A bridge line is
   one sentence of at most 20 words that states only what the clips themselves support; it never finishes a
   speaker's sentence, never says speakers agree or disagree, and never names a channel, a show or a speaker.
8. ONE closing line for the host: one sentence of 8-14 words that gives the viewer the implication or what to watch
   next. It states no number, name or fact the clips do not carry, never names a channel, a show or a speaker,
   never lists or recaps the clips, gives no advice.
9. For every slot give up to two ALTERNATE clips, best first, each whole sentences, that could take the slot if the
   first choice fails a check. An alternate for a supporting slot must keep the video at 3 or more channels."""

EXAMPLE = """{"development": "Bitcoin fell below a price level after an announcement.",
 "why_it_matters": "Holders are weighing whether the drop is a reaction or a trend.",
 "slots": [
  {"slot": "opener", "purpose": "states the drop and its trigger", "clip": {"source_id": "AAAAAAAAAAA@100.000-190.000", "w0": 40, "w1": 71}, "alternates": [{"source_id": "BBBBBBBBBBB@10.000-95.000", "w0": 12, "w1": 39}]},
  {"slot": "support_1", "purpose": "a trader's reason", "clip": {"source_id": "CCCCCCCCCCC@300.000-380.000", "w0": 88, "w1": 120}, "alternates": []},
  {"slot": "support_2", "purpose": "what it means next", "clip": {"source_id": "DDDDDDDDDDD@50.000-140.000", "w0": 5, "w1": 33}, "alternates": [{"source_id": "DDDDDDDDDDD@50.000-140.000", "w0": 60, "w1": 90}]}],
 "order": ["opener", "support_1", "support_2"],
 "transitions": [
  {"from": "opener", "to": "support_1", "state": "DIRECT", "vo": null, "why": "the reason follows the drop directly"},
  {"from": "support_1", "to": "support_2", "state": "OPTIONAL_BRIDGE", "vo": "One analyst says the next week decides it.", "why": "sets up the outlook"}],
 "closing_line": "Watch whether buyers return before the next policy decision."}"""


def prompt(story, entries, now):
    return "\n\n".join([
        "TASK. You are the director of one Protocol Pulse \"Pulse Check\": a 30-45 second video about ONE Bitcoin news "
        "story, made of short clips of other channels' own words and as little host voice-over as possible. You plan "
        "the video. Software cuts it, checks every rule below and verifies every clip; a plan that breaks a rule is "
        "thrown away. You choose clips ONLY by a source id and a word-index range from the transcripts below; you "
        "never write, change or summarise a speaker's words.",
        "TONE. Factual, plain and confident. Never guess: if the transcripts do not support something, leave it out.",
        RULES,
        f"THE STORY: {story['headline']}\nTHE BUILD TIME: {now.isoformat(timespec='seconds')}",
        "THE SOURCES. Each line is one sentence: S<k> w<first word>-w<last word> (<seconds> s): the words. A clip "
        "from sentences S3 to S5 of a source is {\"source_id\": <that SOURCE id>, \"w0\": <S3's first word>, \"w1\": "
        "<S5's last word>}.\n\n" + "\n\n".join(entries),
        "HOW TO WORK. 1. Read every source. 2. Write the development in one sentence and why it matters in one "
        "sentence, from what the speakers say. 3. Choose the opener that best states the development cold (rule 4). "
        "4. Choose two or three supporting clips from other channels, each adding something new (rule 5). 5. Order "
        "them so each follows from the one before. 6. For each transition choose the minimum voice-over (rule 7). "
        "7. Write the closing line (rule 8). 8. Give alternates (rule 9). 9. Check every rule again, and add up the "
        "seconds, before you answer.",
        "EXAMPLE OF THE SHAPE (the ids and words are invented; use only the sources above):\n" + EXAMPLE,
        "OUTPUT. ONE JSON object and nothing else, with exactly these keys: development (string), why_it_matters "
        "(string), slots (list of {slot, purpose, clip {source_id, w0, w1}, alternates [clip, ...]}), order (list of "
        "slot names, the opener first), transitions (one per pair of consecutive clips in order: {from, to, state, "
        "vo, why}; vo is null for DIRECT and one sentence otherwise), closing_line (string).",
        "REMINDER. Whole sentences only, by source_id and word range; at least 3 channels; 30-34 s of clips; the "
        "opener names Bitcoin and does not point back; the minimum voice-over; JSON only."])


def _int(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, float) and math.isfinite(x) and x == int(x):
        return int(x)
    return None


def _ref(x, where, known, faults):
    if not isinstance(x, dict):
        faults.append(f"{where}: a clip must be an object")
        return None
    extra = set(x) - {"source_id", "w0", "w1"}
    if extra:
        faults.append(f"{where}: unknown key(s) {sorted(extra)}")
    sid, w0, w1 = x.get("source_id"), _int(x.get("w0")), _int(x.get("w1"))
    if not isinstance(sid, str) or sid not in known:
        faults.append(f"{where}: unknown source {sid!r}")
        return None
    if w0 is None or w1 is None:
        faults.append(f"{where}: w0 / w1 must be integers")
        return None
    if w0 > w1:
        faults.append(f"{where}: w0 {w0} > w1 {w1}")
        return None
    return {"source_id": sid, "w0": w0, "w1": w1}


def _text(x, where, faults, required=True):
    if isinstance(x, str) and x.strip():
        return " ".join(x.split())
    if required:
        faults.append(f"{where}: a non-empty string is required")
    return None


def validate(obj, known):
    """The director's reply -> the plan, or PlanInvalid with every fault. known: the source ids shown."""
    faults = []
    if not isinstance(obj, dict):
        raise PlanInvalid(["the reply is not a JSON object"])
    extra = set(obj) - TOP_KEYS
    missing = TOP_KEYS - set(obj)
    if extra:
        faults.append(f"unknown key(s) {sorted(extra)}")
    if missing:
        faults.append(f"missing key(s) {sorted(missing)}")
    plan = {"development": _text(obj.get("development"), "development", faults),
            "why_it_matters": _text(obj.get("why_it_matters"), "why_it_matters", faults),
            "closing_line": _text(obj.get("closing_line"), "closing_line", faults), "slots": {}}
    slots = obj.get("slots")
    if not isinstance(slots, list) or not 3 <= len(slots) <= 4:
        faults.append("slots: a list of 3 or 4 slots is required")
        slots = slots if isinstance(slots, list) else []
    for i, s in enumerate(slots):
        if not isinstance(s, dict):
            faults.append(f"slots[{i}]: not an object")
            continue
        extra = set(s) - {"slot", "purpose", "clip", "alternates"}
        if extra:
            faults.append(f"slots[{i}]: unknown key(s) {sorted(extra)}")
        name = s.get("slot").strip().lower() if isinstance(s.get("slot"), str) else None
        if name not in SLOTS:
            faults.append(f"slots[{i}]: unknown slot {s.get('slot')!r}")
            continue
        if name in plan["slots"]:
            faults.append(f"slots[{i}]: slot {name} given twice")
            continue
        clip = _ref(s.get("clip"), f"{name}.clip", known, faults)
        alts = s.get("alternates", [])
        if not isinstance(alts, list) or len(alts) > MAX_ALTERNATES:
            faults.append(f"{name}.alternates: a list of at most {MAX_ALTERNATES}")
            alts = []
        refs = [_ref(a, f"{name}.alternates[{j}]", known, faults) for j, a in enumerate(alts)]
        plan["slots"][name] = {"purpose": _text(s.get("purpose"), f"{name}.purpose", faults), "clip": clip,
                               "alternates": [r for r in refs if r is not None]}
    need = {"opener", "support_1", "support_2"}
    if not need <= set(plan["slots"]):
        faults.append(f"slots: missing {sorted(need - set(plan['slots']))}")
    order = obj.get("order")
    if not isinstance(order, list) or not all(isinstance(x, str) for x in order):
        faults.append("order: a list of slot names is required")
        order = []
    order = [x.strip().lower() for x in order]
    if sorted(order) != sorted(plan["slots"]) or len(set(order)) != len(order):
        faults.append(f"order {order} is not exactly the slots {sorted(plan['slots'])}")
    elif order[0] != "opener":
        faults.append("order: the opener must play first")
    plan["order"] = order
    trs = obj.get("transitions")
    if not isinstance(trs, list) or len(trs) != max(0, len(order) - 1):
        faults.append(f"transitions: exactly {max(0, len(order) - 1)} are required")
        trs = trs if isinstance(trs, list) else []
    plan["transitions"] = []
    for i, t in enumerate(trs):
        if not isinstance(t, dict):
            faults.append(f"transitions[{i}]: not an object")
            continue
        extra = set(t) - {"from", "to", "state", "vo", "why"}
        if extra:
            faults.append(f"transitions[{i}]: unknown key(s) {sorted(extra)}")
        fr = t.get("from").strip().lower() if isinstance(t.get("from"), str) else None
        to = t.get("to").strip().lower() if isinstance(t.get("to"), str) else None
        st = t.get("state").strip().upper().replace(" ", "_") if isinstance(t.get("state"), str) else None
        if i + 1 < len(order) and (fr, to) != (order[i], order[i + 1]):
            faults.append(f"transitions[{i}]: {fr}->{to} does not join {order[i]}->{order[i + 1]}")
        if st not in STATES:
            faults.append(f"transitions[{i}]: unknown state {t.get('state')!r}")
        vo = t.get("vo")
        if st == "DIRECT" and vo not in (None, ""):
            faults.append(f"transitions[{i}]: DIRECT carries no host line")
        if st in ("OPTIONAL_BRIDGE", "REQUIRED_BRIDGE") and not (isinstance(vo, str) and vo.strip()):
            faults.append(f"transitions[{i}]: {st} needs its host line")
        why = t.get("why", "")
        plan["transitions"].append({"from": fr, "to": to, "state": st,
                                    "vo": " ".join(vo.split()) if isinstance(vo, str) and vo.strip() else None,
                                    "why": why if isinstance(why, str) else ""})
    if faults:
        raise PlanInvalid(faults)
    return plan


def reply_key(model, digest, prompt_text, max_tokens):
    return hashlib.sha256(json.dumps([model, digest, max_tokens, prompt_text]).encode()).hexdigest()


class LocalDirector:
    """The local model (pathc.local_model, gemma3:27b on the GPU0 Ollama under the GPU0 lease)."""
    family = "local:gemma3"

    def __init__(self, client):
        self.client = client

    def plan(self, prompt_text, known, attempts=2):
        faults_all = []
        for k in range(attempts):
            raw = self.client.ask(prompt_text, MAX_TOKENS, seed=7 + k)
            try:
                obj = json.loads(raw.strip()) if isinstance(raw, str) else None
            except ValueError as e:
                faults_all.append(f"attempt {k + 1}: not JSON: {e}")
                continue
            try:
                return validate(obj, known), {"raw": raw, "attempts": k + 1, "faults": faults_all}
            except PlanInvalid as e:
                faults_all.append(f"attempt {k + 1}: " + "; ".join(e.faults))
        raise PlanInvalid(faults_all)


class PaidDirector:
    """The fallback director: ONE paid call through the router (role pathc_director), off the local family, for when
    the local model fails the plan-quality gate (docs/pathc/PROOFS.md P2 records whether it did). It is NEVER called
    in this assignment (no paid call of any kind): __init__ refuses unless explicitly allowed."""
    family = "paid"
    ROLE = "pathc_director"

    def __init__(self, router, allow_paid=False):
        if not allow_paid:
            raise PermissionError("the paid director is wired but not allowed in this assignment (no paid calls)")
        self.router = router

    def plan(self, prompt_text, known, attempts=1):
        r = self.router.call(self.ROLE, prompt_text, MAX_TOKENS, 7)
        return validate(json.loads(r.text), known), {"raw": r.text, "attempts": 1, "backend": r.backend}
