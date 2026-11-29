"""STEP 9 item 3: build 174's RECORDED director answers, replayed OFFLINE through the fixed form and the deterministic
checks, to show the paid answer (C01 + C12) now proceeds to verification. No model, no paid call: every socket is
blocked (netguard.install).
- the pool and menu are rebuilt at the run's own clock and checked equal to the recorded menu;
- pathc.live.plan_story runs as the live build runs it. Stubs replace only the two clients: the local director's 2
  recorded replies, then the paid director's 1 recorded reply;
- then the plan's next step: the live path's --only set and the lean driver's command line (printed, not run), and
  path C's own assembly (pathc.build.assemble), the edition's rules, the RECORDED verifier: the plan gate and the first
  verification calls (fresh moments have no recorded verdict, so those are UNMEASURED and the build fails closed).
  python3 -B pathc/tools/replay_174.py [<run folder>]   -> REPLAY_STEP9.txt in the run folder, and stdout"""
import contextlib
import json
import os
import sys
from datetime import datetime

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pathc import netguard  # noqa: E402

if "--local" in sys.argv[1:]:
    netguard.install_local_only()                 # only the GPU0 Ollama the lease code reads
else:
    netguard.install()
import pathc.local_model as LMOD  # noqa: E402
from pathc import build as B  # noqa: E402
from pathc import live as LV  # noqa: E402
from pathc import verify as V  # noqa: E402

RUN = "/home/ultron/pp_pathc_out/live_20261129T225827Z"


class Recorded:
    """A client that hands back recorded replies, in order (no model)."""

    def __init__(self, replies):
        self.replies, self.asked = list(replies), 0

    def ask_messages(self, messages, max_tokens, seed=7):
        self.asked += 1
        return self.replies.pop(0)


class Reply:
    def __init__(self, text, backend):
        self.text, self.backend = text, backend


def main(run=RUN, local_live=False):
    """local_live: the LOCAL director is the real local model (gemma3:27b, GPU0 lease, $0) on the new prompt; the
    paid side is a stub that refuses, so no paid call can happen. The record goes to REPLAY_STEP9_LOCAL.txt."""
    out_lines = []

    def say(s=""):
        print(s, flush=True)
        out_lines.append(str(s))
    r = json.load(open(os.path.join(run, "PATHC_LIVE.json")))
    local = next(d for d in r["directors"] if d["director"].startswith("local"))
    paid = next(d for d in r["directors"] if d["director"].startswith("paid"))
    now, since = datetime.fromisoformat(r["now"]), datetime.fromisoformat(r["since"])
    import lean.lean_ops as LO
    pick, _trace = LV.choose(now, since, [os.path.join(REPO, x) for x in LO.DELIVERED], lambda *_: None)
    say(f"REPLAY of build 174 ({run}), offline, every socket blocked; run clock {r['now']}")
    say(f"  story {pick['story']['story_id']} '{pick['story'].get('headline')}', window {pick['hours']:g} h, "
        f"asked >= {pick['min_channels']} channel(s)")

    class LocalStub:                              # the local director's 2 recorded replies, in order
        def __init__(self, log=None):
            self.evidence, self.calls, self.hits = [], 0, 0
            self.client = Recorded(local["rounds"]["replies"])

        @contextlib.contextmanager
        def session(self):
            self.evidence.append({"replay": "no lease: no model is asked"})
            yield self

        def ask_messages(self, messages, max_tokens, seed=7):
            self.calls += 1
            return self.client.ask_messages(messages, max_tokens, seed)

    class RouterStub:                             # the paid director's 1 recorded reply
        def __init__(self):
            self.chains, self.asked = {}, []

        def call(self, role, prompt, max_tokens, seed, deadline_s=None):
            self.asked.append(role)
            if len(self.asked) > len(paid["rounds"]["replies"]):
                raise RuntimeError("the recording has no more paid replies")
            return Reply(paid["rounds"]["replies"][len(self.asked) - 1], (paid.get("backends") or ["?"])[0])
    class Refuse:                                 # local_live: the paid side refuses (no paid call in a replay)
        chains = {}

        def call(self, *a, **k):
            raise RuntimeError("no paid call in a replay")
    real_local = LMOD.LocalModel
    if not local_live:
        LMOD.LocalModel = LocalStub
    router = Refuse() if local_live else RouterStub()
    out = os.path.join(run, "replay_step9_local" if local_live else "replay_step9")
    os.makedirs(out, exist_ok=True)
    try:
        plan, menu, prec = LV.plan_story(pick, out, lambda: router, say)
    finally:
        LMOD.LocalModel = real_local
    rec_ids = [(c["id"], c["video_id"], round(c["start"], 3), round(c["end"], 3)) for c in r["menu"]["candidates"]]
    now_ids = [(c["id"], c["video_id"], round(c["start"], 3), round(c["end"], 3)) for c in menu["candidates"]]
    say(f"  the menu rebuilt at the run clock == the recorded menu: {rec_ids == now_ids} ({len(now_ids)} candidates)")
    for d in prec["directors"]:
        rd = d.get("rounds") or {}
        say(f"  {d['director']}: {d['status']}; replies replayed {rd.get('calls')}")
        for i, f in enumerate(rd.get("faults") or [], 1):
            say(f"    round {i}: " + ("PASS every deterministic check" if not f else
                                       "; ".join(f"{x['check']}: {str(x['why'])[:90]}" for x in f)))
    if plan is None:
        say("RESULT: NO PLAN: " + "; ".join(d["status"] for d in prec["directors"]))
        return _write(run, out_lines, 1, local_live)
    by = menu["by_id"]
    say("  THE PLAN (the paid director's recorded answer, through the fixed form):")
    for s in plan["order"]:
        c = by[plan["ids"][s]]
        say(f"    {s}: {c['id']} {c['channel']} {c['duration']:.1f} s: \"{c['text']}\"")
    say(f"    joins: {[t['state'] for t in plan['transitions']]}; closing line: \"{plan['closing_line']}\"")
    ids = LV.only_set(plan, menu)
    say(f"  THE LIVE PATH'S NEXT STEP: the lean driver's --only set {ids} (its real verification calls; NOT run here)")
    say("  PATH C'S OWN ASSEMBLY, the edition's rules, the RECORDED verifier (no call):")
    ed = menu["edition"]
    caches = os.path.join(REPO, "tests", "package", "proof")
    ver = V.Recorded(pick["moments"], os.path.join(out, "no_step_a.json"), os.path.join(caches, "STEP_A_CACHE.json"),
                     os.path.join(caches, "OUT_EDGE_CACHE.json"), os.path.join(caches, "HOOK_CACHE.json"),
                     "/home/ultron/protocol_pulse/data/lock_precheck/results", pick["sources"])
    from pathc.build import source_meta
    import pathc.pool as POOL
    try:
        pkg, arec = B.assemble(plan, pick["sources"], source_meta(pick["moments"], pick["sources"]), ver, now,
                               pick["delivered"], POOL.registry(), V.family_of((paid.get("backends") or [""])[0]),
                               lambda s: None, rules={"min_channels": ed["min_channels"], "clips_floor": False,
                                                      "window_h": ed["window_h"]})
        say(f"    SEALED (unexpected offline): {json.dumps(arec['yield'])}")
        rc = 0
    except B.Abstain as e:
        y = e.rec["yield"]
        say(f"    the plan gate: {e.rec['gate']['status'] if e.rec.get('gate') else None}; yield {json.dumps(y)}")
        kind, stage = B.classify(e)
        say(f"    then: {kind} at {stage}: {e.why[:300]}")
        first = next(iter(e.rec.get("verify", {}).items()), None)
        if first:
            say(f"    the first verification asked: {first[0]}: {json.dumps(first[1], default=str)[:400]}")
        rc = 0 if y["clips"]["entered"] > 0 else 1
        say("RESULT: the plan passes the fixed form and every deterministic check, and PROCEEDS TO VERIFICATION "
            f"(clips entered: {y['clips']['entered']})" if rc == 0 else "RESULT: verification was NOT reached")
    return _write(run, out_lines, rc, local_live)


def _write(run, lines, rc, local_live=False):
    with open(os.path.join(run, "REPLAY_STEP9_LOCAL.txt" if local_live else "REPLAY_STEP9.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return rc


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--local"]
    sys.exit(main(*(args[:1] or [RUN]), local_live="--local" in sys.argv[1:]))
