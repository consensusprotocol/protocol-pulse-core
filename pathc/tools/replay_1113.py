"""STEP 2: replay the 13 Nov 2026 build offline, on its own code, recorded inputs and recorded answers.

The build: pp-selectid tests/package/proof/ledger_20261113_183302 (13:33 ET), code 912370bf, under ruling 66's
--from-candidate path, which tried ONLY the line-up that passed in ledger_20261113_172217. Its pin 61fd55d0 was
re-sealed under ruling 67 as 0c68b589: the video PBX approved.

Run it ONLY through pathc/tools/replay_1113.sh: a namespace with no network (unshare --net) in which /home/ultron is
read-only, so any write the old code attempts outside SCRATCH fails instead of landing. This harness, inside it:
- imports the driver from the detached worktree BASE (pp-selectid 877409bb2 = 912370bf + the build's recorded replies
  and caches, no code change);
- serves every model call from the recordings (Router replay=True). A call with no recording raises ReplayMiss,
  aliased to ProviderError the way a live outage is: it is then UNMEASURED, never answered;
- freezes the driver's clock at the build's own start + 1 s, so the ledger folder never collides with the original;
- writes every output under SCRATCH: proof/ (the ledger folder, the step-A and hook caches, the spend ledger), the
  replies copy, the scorer-candidates file;
- reads the scorer verdicts the build read (the integrator's 18:05:46Z verdicts file), the word-pass rows written
  before the build started, and the build's own audio cache (a copy of its session's lv2/);
- keys: none (the key file is /dev/null); yt-dlp: a stand-in that refuses."""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

BASE = "/home/ultron/worktrees/pp-baseline-1113"
START = datetime(2026, 11, 13, 18, 33, 2, tzinfo=timezone.utc)         # package.log line 1: "now (render clock)"
DELIVERED = ["tests/package/proof/fresh_20261112_050611/MOMENTS_PIN.json",
             "tests/package/proof/fresh_20261112_050611/MOMENTS_PIN_LY.json",
             "tests/package/proof/fresh_20261111_213954/MOMENTS_PIN_BATCH_B1.json",
             "tests/package/proof/ledger_20261113_073738/MOMENTS_PIN_LEDGER.json"]
CANDIDATE = "tests/package/proof/ledger_20261113_172217"
SINCE = "2026-11-13T03:01:09+00:00"


def word_pass_before(src, dst, until):
    kept = dropped = 0
    with open(src, encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as g:
        for line in f:
            try:
                at = datetime.fromisoformat(json.loads(line)["at"].replace("Z", "+00:00"))
            except (ValueError, KeyError, TypeError):
                dropped += 1
                continue
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            if at <= until:
                g.write(line)
                kept += 1
            else:
                dropped += 1
    return kept, dropped


def main():
    scratch, run_no = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    now = START + timedelta(seconds=run_no)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PATH"] = os.path.join(scratch, "bin") + os.pathsep + os.environ["PATH"]
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    sys.dont_write_bytecode = True
    ingest_root = os.path.join(scratch, "ingest_root")
    if os.path.isdir(ingest_root):          # pp-ingest's adapter at a462afda4 (its last commit before the build) over
        os.environ["PP_INGEST_ROOT"] = ingest_root   # the ledger rows mined by the build's start (mined.at)
    os.chdir(BASE)
    sys.argv = [os.path.join(BASE, "tests", "package", "proof_ledger.py")]
    sys.path.insert(0, os.path.join(BASE, "tests", "package"))
    import proof_ledger as PLD                       # its own sys.path setup and imports
    import proof_ly as PL
    import proof_saved_runs as PS
    import package as PK
    import providers as P
    import ledger_build as LB

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return now if tz is not None else now.replace(tzinfo=None)

    PLD.datetime = Frozen
    PLD.HERE = os.path.join(scratch)                 # out_dir, STEP_A_CACHE, HOOK_CACHE: SCRATCH/proof/...
    PL.SPEND = os.path.join(scratch, "proof", "SPEND_LY.json")
    PL.REPLIES = os.path.join(scratch, "replies")
    if hasattr(PL, "DEADLINE_LOG"):
        PL.DEADLINE_LOG = os.path.join(scratch, "proof", "DEADLINES.jsonl")
    PS.ENV = "/dev/null"
    PK.SCORER_VERDICTS = os.path.join(scratch, "verdicts_1805.json")
    code = [os.path.join(scratch, "scorer_code", f) for f in ("stand_alone.py", "story_semantics.py")]
    if all(os.path.exists(c) for c in code):    # the render's scorer code as it was at the build (release 8a6cfaadf,
        sha = PK.render_scorer_sha(code)        # 11:11 ET Nov 13; unchanged at 3395c61fa): ae7f410162d3
        PK.render_scorer_sha = lambda paths=None: sha
        print(f"REPLAY: the render's scorer code at the build: {sha[:12]}", flush=True)
    PK.SCORER_CANDIDATES = os.path.join(scratch, "SCORER_CANDIDATES.json")
    wp = os.path.join(scratch, "word_pass_before.jsonl")
    kept, dropped = word_pass_before(LB.WORD_PASS, wp, now)
    print(f"REPLAY: word-pass rows before {now.isoformat()}: {kept} kept, {dropped} later or unreadable", flush=True)
    real = P.Router

    class ReplayRouter(real):
        def __init__(self, *a, **k):
            k["replay"] = True
            super().__init__(*a, **k)
    P.Router = ReplayRouter
    P.ReplayMiss = P.ProviderError
    argv = ["--delivered", *DELIVERED, "--since", SINCE, "--hours", "72", "--work-dir", os.path.join(scratch, "lv2"),
            "--word-pass", wp, "--from-candidate", CANDIDATE]
    print(f"REPLAY: proof_ledger.main {' '.join(argv)} (clock {now.isoformat()})", flush=True)
    rc = PLD.main(argv)
    print(f"REPLAY: exit {rc}", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
