#!/usr/bin/env python3
"""m1/tools/replay_episode.py: THE EPISODE MODE REPLAYED, FREE, END TO END (the execution owner, 8 Dec 2026 17:20 ET:
"replay builds 192, 194 and 195's windows through the current code using the recorded answers ... all the way through
screen -> seal logic -> pin writing, so that every remaining defect of the MODE ... shows up without a paid call").
The CURRENT code's own loop (m1/launch.py launch_episode: the refusals, the editor's candidates, the shortlist screen,
the same-story fill, the seal and its pin) with an offline executor:
  - the line-ups: the episode's recorded enumeration (lineups_w*.json); with --today, m1/lineups.py run now (free);
  - the editor: its RECORDED answer (the episode's checked choices: picks, alternates, texts) put to the current rules
    (m1/editor.py check_choice); a recorded line-up the current rules no longer show is reported with why; with none
    standing, a STAND-IN (the best-ranked current line-up of the recorded story, else of the pool) carries the recorded
    texts, named so (with --today there is no recorded answer: every choice is a stand-in);
  - the screen and the seal: the REAL m1/seal_manifest.py at the window's recorded clock (--proof-clock), every socket
    blocked (tests/pathc/netguard_site), an empty spend ledger (an unrecorded paid call is refused before it is tried),
    the lock's answers on file only (a 3 s wait), its folders under --out. Only recorded answers are served: what is
    not recorded stays UNMEASURED and is listed as needing a live answer; the loop then goes on to the next line-up;
  - the render: never run; a seal that reaches its pin (PROOF_PIN_M1.json) is reported as WOULD SEAL.
Run it from a SCRATCH copy of pp-m1 with the recorded replies copied in: the circuit breakers and the Heimdall health
it touches are the copy's own (tests/package/proof/*.json).
  python3 -B m1/tools/replay_episode.py --episode DIR --out DIR [--windows 12,24]
  python3 -B m1/tools/replay_episode.py --today --out DIR [--windows 12,24]"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]
from m1 import launch as ML  # noqa: E402
from m1 import episode as EP  # noqa: E402
from m1 import editor as ED  # noqa: E402
import lean_ops as LO  # noqa: E402

NETGUARD = os.path.join(REPO, "tests", "pathc", "netguard_site")
LIVE_RUN = ML.M1_RUN


class Offline:
    """The executor (lean_ops.Ops(run=...)): each stage's command served offline, as the module docstring says."""

    def __init__(self, a, out):
        self.a, self.out, self.clocks, self.notes = a, out, {}, []
        self.ledger = os.path.join(out, "empty_ledger")
        self.seal_root = os.path.join(out, "seals")
        for d in (self.ledger, self.seal_root):
            os.makedirs(d, exist_ok=True)

    def __call__(self, cmd, env, timeout, log):
        cmd = [str(x) for x in cmd]
        s = " ".join(cmd)
        if "m1/tools/heimdall_probe.py" in s:
            with open(log, "w") as f:
                f.write("HEIMDALL HEALTH: replay (no probe: every socket is blocked)\n")
            return 0
        if "m1/lineups.py" in s:
            return self.lineups(cmd, env, timeout, log)
        if "m1/editor.py" in s:
            return self.editor(cmd, log)
        if "m1/seal_manifest.py" in s:
            return self.seal(cmd, env, timeout, log)
        return self.run(cmd, env, timeout, log)

    def run(self, cmd, env, timeout, log, extra=None):
        e = dict(env or os.environ)
        e.update(extra or {})
        with open(log, "a") as f:
            return subprocess.run(cmd, env=e, cwd=REPO, stdout=f, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode

    def lineups(self, cmd, env, timeout, log):
        w = float(cmd[cmd.index("--story-hours") + 1])
        out = cmd[cmd.index("--json") + 1]
        if self.a.today:
            rc = self.run(cmd, env, timeout, log)
        else:
            src = os.path.join(self.a.episode, f"lineups_w{w:g}.json")
            if os.path.exists(src):
                shutil.copyfile(src, out)
            else:                                    # the recorded episode never reached this window
                with open(out, "w") as f:
                    json.dump({"clock": self.clocks.get(min(self.clocks)) if self.clocks else
                               datetime.now(timezone.utc).isoformat(), "window_h": w, "tail_s": 14.3, "stories": {},
                               "lineups": []}, f)
            rc = 0
        try:
            self.clocks[w] = json.load(open(out))["clock"]
        except (OSError, ValueError, KeyError):
            pass
        return rc

    def editor(self, cmd, log):
        lj, out, exf = (cmd[cmd.index(k) + 1] for k in ("--lineups", "--out", "--exclude"))
        lu, ex = json.load(open(lj)), json.load(open(exf))
        w = float(lu["window_h"])
        cands, cuts, sets, rankpos, without = ED.ranked_candidates(lu, ex)
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, ex)
        with open(out + ".prompt.txt", "w") as f:
            f.write(prompt)
        lab = {v: k for k, v in labels.items()}
        recorded = [] if self.a.today else [json.load(open(p)) for p in sorted(glob.glob(os.path.join(
            self.a.episode, f"choices_w{w:g}_choice*.json")))]
        got, notes = [], []
        for rc in recorded:
            picks = [s["pick"] for s in rc["slots"]]
            c = next((c for c in cands if c["hook"] == picks[0] and set(c["support"]) == set(picks[1:])), None)
            if c is None:
                ix = ED.refused_index(ex)
                why = [x for j, x in enumerate(picks) if x in cuts and ED.is_refused(
                    cuts[x], ix, "opener" if j == 0 else "clip",
                    ED.words_sha((cuts.get(picks[j - 1]) or {}).get("text")) if j else None)]
                notes.append(f"the recorded line-up {[p[:8] for p in picks]} is not shown under the current rules: "
                             + (f"refused cut(s) {[x[:8] for x in why]}" if why else
                                "no distinct alternate for every slot, or not among the shown line-ups"))
                continue
            given = {"opener": [lab[x] for x in rc["slots"][0].get("alternates", []) if x in lab]}
            for s_ in rc["slots"][1:]:
                given[lab[s_["pick"]]] = [lab[x] for x in s_.get("alternates", []) if x in lab]
            ch = {"lineup": c["n"], "order": [lab[x] for x in picks[1:]], "alternates": given,
                  "closing": rc["closing"], "title": rc["title"], "caption": rc.get("caption_as_written") or
                  rc["caption"], "why": rc.get("why"), "bridge": None}
            x, why = ED.check_choice(ch, cands, labels, alts, w, rc.get("editor") or ED.EDITORS["openai:gpt-6.1-sol"])
            if x:
                got.append(dict(x, replay="the recorded answer, checked by the current rules"))
            else:
                notes.append(f"the recorded choice {[p[:8] for p in picks]}: {why}")
        if not got and not self.a.today:            # the editor's RECORDED RAW REPLIES (choices_w*.json.answerN.txt):
            got, more = self.raw_replies(w, lj, cands, cuts, labels, alts)   # its labels mapped through its recorded
            notes += more                                                     # prompt; never a stand-in
        if not got and cands:                       # a STAND-IN: the best-ranked current line-up of the recorded story
            story = (recorded[0]["story"] if recorded else None)
            c = next((c for c in cands if c["story"] == story), None) or cands[0]
            texts = recorded[0] if recorded else {
                "closing": ["The clips together show where this story stands for Bitcoin holders today."],
                "title": c["headline"][:60], "caption": c["headline"], "why": "a stand-in"}
            ch = {"lineup": c["n"], "order": [lab[x] for x in c["support"]], "alternates": {},
                  "closing": texts["closing"], "title": texts["title"], "caption": texts.get("caption_as_written") or
                  texts["caption"], "why": "STAND-IN for the editor (no recorded answer stands)", "bridge": None}
            x, why = ED.check_choice(ch, cands, labels, alts, w, ED.EDITORS["openai:gpt-6.1-sol"])
            if x:
                got.append(dict(x, replay="STAND-IN: the best-ranked current line-up, the recorded texts"))
            else:
                notes.append(f"the stand-in: {why}")
        rec = {"decision": "choose" if got else "abstain", "choices": got, "candidates": len(cands),
               "without_alternates": without, "why": "; ".join(notes) or None,
               "answered_by": "replay (the recorded answer)", "editor_note": "replay: the recorded answer"}
        with open(out, "w") as f:
            json.dump(rec, f, indent=1)
        for i, x in enumerate(got, 1):
            with open(f"{os.path.splitext(out)[0]}_choice{i}.json", "w") as f:
                json.dump(x, f, indent=1)
        self.notes.append({"window_h": w, "candidates": len(cands), "without_alternates": without,
                           "refusals_known": len(ex.get("moments") or []), "notes": notes,
                           "choices": [[s_["pick"] for s_ in x["slots"]] for x in got]})
        return 0

    def raw_replies(self, w, lj, cands, cuts, labels, alts):
        """The execution owner, 10 Dec 2026 02:05 ET: the editor's own recorded replies, put to the current rules: each
        recorded answer file of this window (its call record names the back-end), its labels mapped to cut ids through
        the recorded prompt's own label lines, then to the current prompt's labels, then editor.check_choice. ->
        ([choice], [note]); a reply whose labels cannot all be mapped is named, never guessed."""
        base = os.path.join(self.a.episode, f"choices_w{w:g}.json")
        try:
            calls = json.load(open(base)).get("calls") or []
            old_prompt = open(base + ".prompt.txt", encoding="utf-8").read()
        except (OSError, ValueError):
            return [], []
        old_lab = {}                                # a label's line: channel, video, age, seconds and its words; two
        for m in re.finditer(r'\[(A\d+)\] [^\n]*?video (\S+), [^\n]*?, ([\d.]+) s: "([^"]+)"', old_prompt):  # cuts of
            hit = [k for k, v in cuts.items() if v.get("video") == m.group(2).rstrip(",") and   # one moment share their
                   abs(float(v.get("s") or 0) - float(m.group(3))) < 0.011 and              # first words: the video
                   str(v.get("text") or "").startswith(m.group(4)[:80])]                    # and the seconds decide
            if len(hit) == 1:
                old_lab[m.group(1)] = hit[0]
        new_lab = {v: k for k, v in labels.items()}
        old_hook = {int(m.group(1)): old_lab.get(m.group(2)) for m in re.finditer(r"#(\d+): (A\d+), then", old_prompt)}
        got, notes = [], []
        for n, call in enumerate(calls, 1):
            try:
                ans = json.load(open(f"{base}.answer{n}.txt", encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for ch in ans.get("choices") or []:
                try:
                    order = [new_lab[old_lab[x]] for x in ch.get("order") or []]
                    given = {("opener" if k == "opener" else new_lab[old_lab[k]]):
                             [new_lab[old_lab[y]] for y in v if y in old_lab and old_lab[y] in new_lab]
                             for k, v in (ch.get("alternates") or {}).items()}
                except KeyError as e:
                    notes.append(f"the recorded reply {n} ({call.get('backend')}): label {e} not mappable")
                    continue
                c = next((c for c in cands if c["hook"] == old_hook.get(ch.get("lineup")) and
                          set(c["support"]) == {old_lab.get(x) for x in ch.get("order") or []}), None)
                if c is None:
                    notes.append(f"the recorded reply {n} ({call.get('backend')}): its line-up is not shown now")
                    continue
                x, why = ED.check_choice(dict(ch, lineup=c["n"], order=order, alternates=given), cands, labels, alts,
                                         w, ED.EDITORS.get(call.get("backend")) or ED.EDITORS["openai:gpt-6.1-sol"])
                if x:
                    got.append(dict(x, replay=f"the recorded reply {n} ({call.get('backend')}), checked by the "
                                              f"current rules"))
                else:
                    notes.append(f"the recorded reply {n} ({call.get('backend')}): {why}")
            if got:
                break
        return got, notes

    def seal(self, cmd, env, timeout, log):
        man = cmd[cmd.index("--manifest") + 1]
        m = re.search(r"_w(\d+(?:\.\d+)?)_", os.path.basename(man))
        clock = self.clocks.get(float(m.group(1))) if m else None
        cmd = cmd + (["--proof-clock", clock] if clock else []) + ["--lock-timeout-s", "3", "--out-root",
                                                                    self.seal_root]
        extra = {"PYTHONPATH": NETGUARD + os.pathsep + (env or {}).get("PYTHONPATH", ""),
                 "PP_SPEND_LEDGER_DIR": self.ledger, "HTTP_PROXY": "http://127.0.0.1:9",
                 "HTTPS_PROXY": "http://127.0.0.1:9", "PP_LOCK_PRECHECK_RESULTS":
                 os.path.join(LIVE_RUN, "lock_precheck", "results"),     # the lock's and the scorer's recorded
                 "PP_SCORER_VERDICTS": os.path.join(LIVE_RUN, "stand_alone_scorer", "verdicts", "latest.json")}
        return self.run(cmd, env, timeout, log, extra)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--episode", default=None)
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--windows", default="12,24,48,72")
    a = ap.parse_args(argv)
    if bool(a.episode) == bool(a.today):
        print("REFUSED: --episode DIR or --today")
        return 2
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    windows = tuple(float(x) for x in a.windows.split(","))
    t_start = None
    if a.episode:
        try:
            t_start = json.load(open(os.path.join(a.episode, "EPISODE.json"))).get("t0")
        except (OSError, ValueError):
            t_start = None
    real_recorded = EP.recorded_refusals
    before = (datetime.fromtimestamp(t_start, timezone.utc).isoformat() if t_start else None)

    def recorded():
        xs = real_recorded()
        return [x for x in xs if before is None or str(x.get("at")) < before]
    real_classify = EP.classify_seal

    def classify(result):
        if (result or {}).get("outcome") == "INDETERMINATE" and (result or {}).get("stage") == "proof":
            return "sealed"                              # the proof reached its pin: WOULD SEAL
        k = real_classify(result)
        return "refused" if k == "infrastructure" else k   # unrecorded: needs a live answer; the loop goes on
    rendered = []

    def render(o, ep, record, d, man, choice, w, sh_, run_name, bid, episode_no):
        pin = os.path.join(d, "PROOF_PIN_M1.json")      # m1/seal_manifest.PROOF_PIN_NAME
        rendered.append({"window_h": w, "seal_dir": d, "pin": pin, "exists": os.path.exists(pin),
                         "slots": choice.get("slots")})
        ep.update(outcome="REPLAY: WOULD SEAL", stage="the pin", why=f"the proof's pin {pin}")
        return 0
    import spend_ceiling as SC
    os.environ[SC.CAP_ENV] = "5.00"                      # the acceptance launch's --ceiling-usd (lean_ops puts it in
    #   the launcher's own environment): the room-to-finish guard (G) reads it; the replay's own ledger is empty
    ex = Offline(a, out)
    p = LO.paths(os.path.join(out, "run"))
    p["work"] = os.path.join(LIVE_RUN, "work")
    for k in ("logs", "ns", "spend"):
        os.makedirs(p[k], exist_ok=True)
    said = open(os.path.join(out, "replay.log"), "a")
    ML.configure_episode(9000, None, windows)
    LO.REQUESTS = os.path.join(out, "lock_requests")
    os.makedirs(LO.REQUESTS, exist_ok=True)
    ML.EPISODE.clear()
    with mock.patch.object(LO, "preconditions", lambda *x, **k: True), \
            mock.patch.object(LO, "finish", lambda o, record, d: 0), \
            mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)), \
            mock.patch.object(ML, "ytdlp_shim", lambda p, write=True: os.path.join(p["run"], "bin")), \
            mock.patch.object(ML, "_render_episode", render), \
            mock.patch.object(EP, "classify_seal", classify), \
            mock.patch.object(EP, "recorded_refusals", recorded), \
            mock.patch.object(EP, "MAX_SEALS", 8), \
            mock.patch.object(EP, "EP_ROOT", os.path.join(out, "episodes")), \
            mock.patch.object(EP, "DELIVERED_FILE", os.path.join(out, "DELIVERED.json")):
        o = LO.Ops(False, run=ex, p=p, out=lambda x: (said.write(str(x) + "\n"), said.flush()))
        ML.launch_episode(o, 9000, 40000, episode_no=None, windows=windows)
    ep = dict(ML.EPISODE)
    report = {"episode": a.episode or "today", "windows": ex.notes, "screens": ep.get("screens"),
              "seals": ep.get("seals"), "fallbacks": ep.get("fallbacks"), "would_seal": rendered,
              "outcome": ep.get("outcome"), "why": ep.get("why")}
    with open(os.path.join(out, "REPLAY.json"), "w") as f:
        json.dump(report, f, indent=1, default=str)
    print(json.dumps({k: report[k] for k in ("outcome", "why")}, default=str)[:600])
    print(f"REPLAY: {out}/REPLAY.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
