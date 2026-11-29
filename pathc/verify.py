"""pathc/verify.py: (e) verification of the PLAN'S clips only, then one assembled-package check, then the host lines.

Three answers, never more: PASS, FAIL (an answered refusal), UNMEASURED (no answer: an outage, money, a missing
recording). combine() is PASS only when every part is PASS; pending is never a pass.

Per clip: second listen (the words heard match the record's words), context by TWO different vendor families (step
A's decision rule, context_integrity.a_failures), out-edge (the clip ends a thought), lock (the render's lock
pre-check), and for the OPENER only the hook bar. Per package: coherence, redundancy, factual support, attribution,
editorial value, and each DIRECT join. Per host line: fidelity, and for the closing line value, both off the writer's
family.

Recorded: the offline proofs' verifier. It answers ONLY for a clip whose span and words equal a moment the build
recorded, from that build's own records; every other question is UNMEASURED.
Live: the same questions bound to the existing modules (transcript_truth.verify_segment, context_integrity.step_a,
out_edge.ask, lock_precheck.check, vo_fidelity.check, package.takeaway_value). NOT exercised live in this
assignment: its seams are tested with every module stubbed (tests/pathc/test_pathc.py TheLiveSeams)."""
import json
import os

PASS, FAIL, UNMEASURED = "PASS", "FAIL", "UNMEASURED"
CLIP_CHECKS = ("second_listen", "context", "out_edge")      # + the lock, asked once per line-up (lock())


def st(status, why="", by=None, **kw):
    return dict({"status": status, "why": why, "by": by}, **kw)


def combine(parts):
    ss = [p["status"] for p in parts]
    if not ss:
        return UNMEASURED
    if FAIL in ss:
        return FAIL
    if all(s == PASS for s in ss):
        return PASS
    return UNMEASURED


def family_of(backend):
    """A backend name's family: 'xai:grok-4.20' -> 'xai', 'heimdall:qwen/qwen3.8-27b' -> 'qwen',
    'google:gemini-2.5-pro' -> 'google', 'local:gemma3' -> 'gemma'."""
    b = str(backend or "")
    vendor, _, model = b.partition(":")
    if vendor in ("heimdall", "local", "ollama"):
        m = model.split("/")[-1] if "/" in model else model
        for fam in ("qwen", "deepseek", "gemma", "gpt-oss", "minimax", "glm", "llama", "mistral"):
            if fam in m.lower():
                return fam
        return m.split("-")[0].lower() or vendor
    return vendor


def as_moment(c, moment_id):
    """A resolved clip in the shape the existing modules read (out_edge.around, lock_precheck.segments_of)."""
    return {"moment_id": moment_id, "video_id": c["video_id"], "channel_id": c["channel_id"],
            "channel_name": c["channel"], "published_at": c["published_at"], "start": c["start"], "end": c["end"],
            "text": c["text"], "words": [c["w0"], c["w1"]], "sentences": [c["k0"], c["k1"]],
            "source_key": c["source_id"], "duration_s": c["duration"]}


class NoCalls:
    """A router that answers nothing: every call is an outage (providers.ProviderError), so an existing function
    that misses its recording returns its own 'no answer', never a guess."""

    def __init__(self):
        import providers as P
        self.P = P
        self.down = {}
        self.backends = {}
        self.chains = {}

    def call(self, role, *a, **k):
        raise self.P.ProviderError(f"pathc offline: no recorded answer for role {role}")

    def reject(self, *a, **k):
        return False


class Recorded:
    def __init__(self, moments, step_a_path, step_a_cache, out_edge_cache, hook_cache, lock_results, sources):
        self.by_span = {}
        for m in moments:
            self.by_span.setdefault((m["video_id"], round(float(m["start"]), 2), round(float(m["end"]), 2)), m)
        self.step_a = self._load(step_a_path)
        self.step_a_cache = self._load(step_a_cache)
        self.out_edge_cache = self._load(out_edge_cache)
        self.hook_cache = self._load(hook_cache)
        self.lock_results, self.sources = lock_results, sources

    @staticmethod
    def _load(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError, TypeError):
            return {}

    def recorded_moment(self, c):
        m = self.by_span.get((c["video_id"], round(c["start"], 2), round(c["end"], 2)))
        return m if m is not None and " ".join(m["text"].split()) == " ".join(c["text"].split()) else None

    def _context(self, m):
        import context_integrity as CI
        import package as PK
        firsts = [v for k, v in self.step_a.items() if k.split(":")[0] == m["moment_id"] and isinstance(v, dict)]
        if not firsts:
            return st(UNMEASURED, "no first-family step-A verdict recorded for this moment")
        a = firsts[0]
        f1 = family_of(a.get("backend"))
        fail1 = CI.a_failures(a)
        tsha = PK.text_sha(m["text"])
        second = None
        for k, v in self.step_a_cache.items():
            parts = k.split(":")
            if parts[0] != m["moment_id"] or len(parts) < 2 or parts[1] != tsha or not isinstance(v, dict):
                continue
            for be, verdict in v.items():
                if isinstance(verdict, dict) and family_of(be) != f1:
                    second = (be, verdict)
                    break
            if second:
                break
        if fail1:
            return st(FAIL, f"step A ({a.get('backend')}): {fail1}", by=a.get("backend"))
        if second is None:
            return st(UNMEASURED, f"first family {f1} PASS; no recorded verdict from a second family on these words",
                      by=a.get("backend"))
        fail2 = CI.a_failures(second[1])
        if fail2:
            return st(FAIL, f"step A ({second[0]}): {fail2}", by=second[0])
        return st(PASS, f"two families: {a.get('backend')} and {second[0]}", by=[a.get("backend"), second[0]])

    def _out_edge(self, m):
        import out_edge as OE
        src = self.sources.get(m["source_key"])
        if src is None:
            return st(UNMEASURED, "no source for the out-edge question")
        v = OE.ask(NoCalls(), m, src, cache=dict(self.out_edge_cache), recover=True)
        if not v or not v.get("measured"):
            return st(UNMEASURED, f"out-edge: {str((v or {}).get('why') or 'no recorded answer')[:160]}")
        if v.get("complete") is True:
            return st(PASS, "ends a thought", by=v.get("backend"))
        return st(FAIL, f"does not end a thought: {str(v.get('why'))[:160]}", by=v.get("backend"))

    def lock(self, lineup):
        """The render's lock on the line-up in play order (lock_precheck.segments_of: the first is the hook), read
        from the answers on file only. -> {slot: status}."""
        import lock_precheck as LP
        ms = []
        for slot, c in lineup:
            m = self.recorded_moment(c)
            ms.append((slot, m if m is not None else as_moment(c, "unrecorded")))
        out = {}
        for (slot, m), seg in zip(ms, LP.segments_of([m for _, m in ms])):
            d = LP.decide(seg, LP.answer(seg, results_dir=self.lock_results))
            out[slot] = (st(PASS, str(d.get("why") or d.get("outcome")), by="lock_precheck") if d["verdict"] == "pass"
                         else st(UNMEASURED, d["why"], by="lock_precheck") if d["verdict"] == "error"
                         else st(FAIL, f"{d['verdict']}: {d.get('why')}", by="lock_precheck"))
        return out

    def _hook_bar(self, m):
        import package as PK
        bar, why = PK.hook_live_bar()
        if bar is None:
            return st(UNMEASURED, f"no calibrated hook bar: {why}")
        tsha = PK.text_sha(m["text"])
        for k, v in self.hook_cache.items():
            parts = k.split(":")
            if parts[0] == m["moment_id"] and len(parts) > 1 and parts[1] == tsha and isinstance(v, dict):
                for be, r in v.items():
                    if isinstance(r, dict) and all(isinstance(r.get(x), (int, float)) for x in ("scroll", "alone", "setup")):
                        floors = bar.get("floors") if isinstance(bar, dict) else None
                        floors = floors or {"scroll": 3, "alone": 4, "setup": 3}
                        low = [x for x in ("scroll", "alone", "setup") if r[x] < floors.get(x, 0)]
                        return (st(FAIL, f"hook bar: {', '.join(f'{x} {r[x]} < {floors[x]}' for x in low)}", by=be)
                                if low else st(PASS, f"hook bar: {r}", by=be))
        return st(UNMEASURED, "no recorded hook rating for these words")

    def clip(self, slot, c):
        m = self.recorded_moment(c)
        if m is None:
            checks = {k: st(UNMEASURED, "no recorded answer: the span is not a moment the build recorded")
                      for k in CLIP_CHECKS + (("hook_bar",) if slot == "opener" else ())}
        else:
            checks = {"second_listen": st(UNMEASURED, "the build left no second-listen record for this span"),
                      "context": self._context(m), "out_edge": self._out_edge(m)}
            if slot == "opener":
                checks["hook_bar"] = self._hook_bar(m)
        return {"status": combine(list(checks.values())), "checks": checks,
                "moment_id": m["moment_id"] if m else None}

    def package(self, pkg):
        return {"status": UNMEASURED, "why": "no recorded package verdict exists for a director's line-up",
                "joins": {}, "culprit": None, "checks": {}}

    def line(self, slot, text, clips, writer_family):
        return {"status": UNMEASURED, "why": "no recorded fidelity or value verdict exists for this line",
                "checks": {}}

    def tts(self, slot, text):
        return {"ok": False, "seconds": None, "why": "no voice in this assignment (the paid voice is not called)"}

    def rewrite(self, slot, text, why, context):
        return None


PACKAGE_CHECK = """You check ONE assembled short video before it is published. It plays the clips below in order (each
is a person's own words from a show), with the host lines where shown. Answer with ONE JSON object:
{{"coherence": "yes"|"no", "redundant": "yes"|"no", "supported": "yes"|"no", "attributed": "yes"|"no",
 "value": "yes"|"no", "joins": [{{"after": <clip number>, "ok": "yes"|"no"}}], "culprit": <clip number or null>,
 "why": <one sentence>}}
coherence: the clips tell one development in a sensible order. redundant: two clips say the same thing. supported:
every host line is supported by the clips. attributed: no clip presents someone else's words as the speaker's own.
value: a viewer learns something worth 40 seconds. joins: for each place where one clip cuts straight to the next
with no host line, can a viewer follow it. culprit: the one clip to replace if any answer fails, else null.
{body}"""


class Live:
    """The live bindings (NOT exercised in this assignment). router: a providers.Router in ceiling mode; work_dir:
    the audio windows; writer_family: the director's family (every verdict avoids it)."""

    def __init__(self, router, sources, work_dir, writer_vendor, writer_family, out_edge_cache=None,
                 lock_request_id=None, tts_fn=None, rewrite_fn=None):
        self.router, self.sources, self.work_dir = router, sources, work_dir
        self.writer_vendor, self.writer_family = writer_vendor, writer_family
        self.out_edge_cache, self.lock_request_id = out_edge_cache if out_edge_cache is not None else {}, lock_request_id
        self.tts_fn, self.rewrite_fn = tts_fn, rewrite_fn

    def _second_listen(self, m):
        import transcript_truth as TT
        try:
            r = TT.verify_segment(self.router, m["video_id"], m["start"], m["end"], m["text"], self.work_dir)
        except Exception as e:                                   # noqa: BLE001  no answer is never a pass
            return st(UNMEASURED, f"second listen: {type(e).__name__}: {str(e)[:160]}")
        if not isinstance(r, dict) or "ok" not in r:
            return st(UNMEASURED, "second listen: no record")
        return st(PASS if r["ok"] is True else FAIL, str(r.get("why") or "")[:200], by="transcript_truth")

    def _context(self, m):
        """Step A twice (context_integrity.step_a): first off the writer's family, then off the writer's and the
        first answer's families, so the two verdicts come from two different families."""
        import context_integrity as CI
        src = self.sources[m["source_key"]]
        k0, k1, w0, w1 = m["sentences"][0], m["sentences"][1], m["words"][0], m["words"][1]
        ctx = {m["moment_id"]: {"text": CI._window_text(src, k0, k1, w0, w1), "channel": m["channel_name"],
                                "title": getattr(src, "title", ""), "published": m["published_at"],
                                "show_date": None}}
        verdicts = []
        for _ in range(2):
            avoid = {self.writer_family} | {family_of(b) for b, _ in verdicts}
            try:
                got = CI.step_a(self.router, ctx, self.writer_vendor, 7, writer_family=avoid)
            except Exception as e:                               # noqa: BLE001  no verdict is never a pass
                return st(UNMEASURED, f"step A: {type(e).__name__}: {str(e)[:160]}")
            items, be = got if isinstance(got, tuple) else (got, None)
            a = items.get(m["moment_id"]) if isinstance(items, dict) else None
            if not isinstance(a, dict):
                return st(UNMEASURED, "step A: no verdict")
            be = a.get("backend") or be
            verdicts.append((be, a))
            if CI.a_failures(a):
                return st(FAIL, f"step A ({be}): {CI.a_failures(a)}", by=be)
        if len({family_of(b) for b, _ in verdicts}) < 2:
            return st(UNMEASURED, "step A: two verdicts but not from two families")
        return st(PASS, "two families", by=[b for b, _ in verdicts])

    def _out_edge(self, m):
        import out_edge as OE
        try:
            v = OE.ask(self.router, m, self.sources[m["source_key"]], cache=self.out_edge_cache, recover=True)
        except Exception as e:                                   # noqa: BLE001
            return st(UNMEASURED, f"out-edge: {type(e).__name__}: {str(e)[:160]}")
        if not v or not v.get("measured"):
            return st(UNMEASURED, "out-edge: no answer")
        return st(PASS if v.get("complete") is True else FAIL, str(v.get("why") or "")[:200], by=v.get("backend"))

    def lock(self, lineup):
        """The render's lock pre-check (lock_precheck.check) on the line-up in play order: ONE request, the first
        segment the hook (ruling 72). -> {slot: status}."""
        import lock_precheck as LP
        ms = [as_moment(c, f"pathc-{c['video_id']}-{c['start']:.3f}") for _, c in lineup]
        try:
            res = LP.check(ms, self.lock_request_id or "pathc." + "-".join(m["moment_id"] for m in ms)[:120])
        except Exception as e:                                   # noqa: BLE001  no verdict is never a pass
            return {slot: st(UNMEASURED, f"lock: {type(e).__name__}: {str(e)[:160]}") for slot, _ in lineup}
        rows = res.get("segments") if isinstance(res, dict) else None
        if not isinstance(rows, list) or len(rows) != len(lineup):
            return {slot: st(UNMEASURED, "lock: no verdict") for slot, _ in lineup}
        return {slot: st({"pass": PASS, "error": UNMEASURED}.get(d.get("verdict"), FAIL), str(d.get("why"))[:200],
                         by="lock_precheck") for (slot, _), d in zip(lineup, rows)}

    def clip(self, slot, c):
        m = as_moment(c, f"pathc-{c['video_id']}-{c['start']:.3f}")
        checks = {"second_listen": self._second_listen(m), "context": self._context(m), "out_edge": self._out_edge(m)}
        if slot == "opener":
            checks["hook_bar"] = st(UNMEASURED, "the live hook rating is not bound in this assignment")
        return {"status": combine(list(checks.values())), "checks": checks, "moment_id": m["moment_id"]}

    def package(self, pkg):
        import providers as P
        body = "\n".join(f"CLIP {i + 1} ({c['channel']}): \"{c['text']}\"" + (f"\nHOST: \"{ln}\"" if ln else "")
                         for i, (c, ln) in enumerate(pkg["play"]))
        try:
            r = self.router.call("coherence_verdict", PACKAGE_CHECK.format(body=body), 1500, 7)
            v = json.loads(r.text)
        except (P.ProviderError, ValueError, AttributeError) as e:
            return {"status": UNMEASURED, "why": f"package check: {type(e).__name__}", "joins": {}, "culprit": None,
                    "checks": {}}
        if family_of(getattr(r, "backend", "")) == self.writer_family:
            return {"status": UNMEASURED, "why": "the package check came from the writer's family", "joins": {},
                    "culprit": None, "checks": {}}
        return parse_package(v)

    def line(self, slot, text, clips, writer_family):
        return {"status": UNMEASURED, "why": "the live line checks are bound at the build's seal (vo_fidelity.check, "
                                             "package.takeaway_value) and not exercised here", "checks": {}}

    def tts(self, slot, text):
        if self.tts_fn is None:
            return {"ok": False, "seconds": None, "why": "no voice bound"}
        return self.tts_fn(slot, text)

    def rewrite(self, slot, text, why, context):
        return self.rewrite_fn(slot, text, why, context) if self.rewrite_fn else None


def parse_package(v):
    """The package check's answer, strictly (law L-l): anything out of contract is UNMEASURED."""
    keys = ("coherence", "redundant", "supported", "attributed", "value")
    if not isinstance(v, dict) or any(v.get(k) not in ("yes", "no") for k in keys) or \
            not isinstance(v.get("joins", []), list):
        return {"status": UNMEASURED, "why": "package check out of contract", "joins": {}, "culprit": None,
                "checks": {}}
    joins = {}
    for j in v.get("joins", []):
        if not (isinstance(j, dict) and isinstance(j.get("after"), int) and j.get("ok") in ("yes", "no")):
            return {"status": UNMEASURED, "why": "a join answer out of contract", "joins": {}, "culprit": None,
                    "checks": {}}
        joins[j["after"]] = PASS if j["ok"] == "yes" else FAIL
    good = v["coherence"] == "yes" and v["redundant"] == "no" and v["supported"] == "yes" and \
        v["attributed"] == "yes" and v["value"] == "yes"
    culprit = v.get("culprit") if isinstance(v.get("culprit"), int) else None
    return {"status": PASS if good else FAIL, "why": str(v.get("why") or "")[:300], "joins": joins,
            "culprit": culprit, "checks": {k: v[k] for k in keys}}
