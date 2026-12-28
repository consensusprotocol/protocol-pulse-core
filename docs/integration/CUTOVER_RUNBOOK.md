# Cutover runbook: web-rc10

*Website integration (F500), 27 Dec 2026. This document authorizes nothing. Production has not been touched.*

web-rc10 is one release: all of web-rc9, the reviewed security release, plus the new design. The design sits behind one switch, `PP_FEATURE_DESIGN_F`, and is installed switched off. So the release goes live in two steps, each with its own check and its own way back:

1. **Install.** The program files change. The site then looks like web-rc9.
2. **Design on.** Only the switch changes. The new design appears.

Each step restarts the site once. In the rehearsals it needed 22 to 28 seconds to answer again.

If anything looks wrong after step 2: `$T run back`. That turns the design off, keeps every security fix, and takes one restart.

## 1. What is released

| Item | Value |
|---|---|
| Folder on Ultron | `/home/ultron/pp_f500_rc10_20261227` (readable for the ultron user only) |
| Built from | commit `689054e2b8b422c3d6581a07f8cd1ae27be86d30` of `website-integration` |
| Freeze list `build/FREEZE_web-rc10.sha256` | `1cc218df8942930451595549098cff5edc15b1132e054ec34dab7684e4983a9b` |
| Release `build/rel_web-rc10`, 258 files: 218 new, 40 changed | manifest `777da1069e7c9ec93ccf501a7796fda3db28b4f5babab193c27424be485ea625` |
| It reports at `/health` | `web-rc10 68bdaadc55315fab ok` |
| Recovery `build/rel_web-rc10-r1`, 7 files | manifest `fe68a6ebb6dfaae83ce7f3831f3bc92d8039025059bab7472b4fb573e45798c7` |
| It reports at `/health` | `web-rc10-r1 17fb0770dbeb5ab7 ok` |
| Release tool, unchanged from web-rc9 | `ccca19a1bea1170f8f11790efd5b475d84f7522398588307f7597c1f3113e63e` |
| Release commands and guard files `ops/` | `ops/SHA256SUMS`; made from revision 3 (`WEB_OPS_R3_20261226`) by `scripts/release/repin_ops.py` |

A third bundle, `build/rel_web-rc10-over-rc9`, is for the case that web-rc9 goes live first. See section 7.

## 2. What has to be true first

These are the eight gates of web-rc9, in the same order. Putting both releases together adds none. Only the first one now covers different bytes.

| # | Gate | Who |
|---|---|---|
| 1 | Accept these exact files, pins and this runbook: `build/`, `ops/`, and the code since web-rc9 (`git diff 32393fd6c 689054e2b`). Two review cycles are in `audit/FINAL_CONSENSUS.md`; what changed after them had one more look, listed there and in `REPORT.md` | GPT 2 |
| 2 | Accept section 6 (who handles an outage) and decide about the every-minute start job | GPT 2 and PBX |
| 3 | Decide the environment and signer for the Hub check | GPT 2 and PBX |
| 4 | Create the key there, set `SIGNER_PIN`, update the pin in `verify_containment.py`, review both | PBX, operator, reviewer |
| 5 | Test `pp_hub_check.ps1` on the Windows PC | PBX and operator |
| 6 | Install the three guard files (RB-0b) | operator |
| 7 | Pass the live Hub check with a green gate on the site as it is today | PBX and operator |
| 8 | Authorize the deployment | PBX |

The guard files and the Hub check are byte for byte those of revision 3, so work done on gates 2 to 7 for web-rc9 counts for web-rc10 as well.

## 3. Before you start

Work in a tmux session whose name starts with `pipeline_`; others are closed on even hours. Do not start between 06:45 and 07:30 ET: the site's own process sends the newsletter at 07:00.

```bash
export XDG_RUNTIME_DIR=/run/user/1000
R=/home/ultron/pp_f500_rc10_20261227
T="python3 -I $R/ops/candidate/web_transition.py"
D="python3 -I $R/build/rel_web-rc10/deploy_phase0.py"
REPO=/home/ultron/worktrees/website-integration
```

`T` runs one step as a whole: lock, record, change, restart, two checks of the running process, receipt. It refuses to work in production without PBX's signed approval for exactly this step and these files. Its exit codes: 30 done, 31 refused or not verified (the record is kept), 32 finished but on hold for a reviewer. `D` is the release tool that `T` calls. Use `D` yourself only for `verify`.

## 4. The release, step by step

### RB-0 Preflight (reads only)

```bash
(cd $R/build && sha256sum --quiet -c FREEZE_web-rc10.sha256) && echo "release files intact"
(cd $R/ops && sha256sum --quiet -c SHA256SUMS) && echo "release commands intact"
$D verify | tail -2      # must end with: consistent: ORIGINAL
$T status                # disk_release baseline-original, profile none, record null, hold false
```

If `verify` says NOT CONSISTENT, somebody has changed one of the 258 files in production since the build. Do not force it. Bring the change into the branch, build again, and have the new pins accepted.

### RB-0b Install the reviewed guard files (operator, once)

1. `hub_receipt.py` with the digest of PBX's public key file in `SIGNER_PIN`, and `pbx_allowed_signers`. This changes the file, so its pin in `verify_containment.py` changes too. Both go through review as one small revision first. As shipped they refuse every receipt.
2. `verify_containment.py`. It always requires a fresh signed Hub receipt.
3. `site_health_guarded.sh`. While a release step is running or interrupted it reports a dead site but does not restart it. The installed version restarts the site when `/health` takes longer than 5 seconds. web-rc10 needs up to 28 seconds to start, so the installed version could restart it in the middle of a step.

### RB-1 Install, every switch off

```bash
$T draft install_off > install.json          # PBX reads it and signs it on PBX's own PC (namespace pp-web-release)
ls install.json.sig                          # PBX's signature lies beside the approval, with .sig at the end
$T run install_off --approval-ref REF --approval install.json
```

`REF` is the value of `approval_ref` in the draft. The same holds for every signed step below.

What it does, in this order:
1. It writes the settings file `50-rc10.conf` with all twelve switches set to 0, then reloads systemd. Settings come before files, because two background features are on when their switch is missing. A restart in between must already find them off.
2. It replaces the 258 files (`D apply`) and checks them (`D verify`: consistent PATCHED).
3. It restarts ppweb26, waits until the site is ready, and checks that `/health` reports `web-rc10 68bdaadc55315fab ok`.
4. It waits for PBX's signed Hub receipt for the new process, looks at the process a second time, and closes the record.

Then check from outside:

```bash
python3 $REPO/scripts/release/check_live.py https://protocolpulse.io $R/evidence/live_1 --design off --facts $R/build/FACTS.json
```

### RB-2 Design on

```bash
$T draft forward > design.json               # PBX signs it: design.json.sig
$T run forward --approval-ref REF --approval design.json
```

Open the pages with slow sources once, so that their data is read and stored before visitors come. Until then some panels say "not available": right after a first start that is correct, a few minutes later it is a finding.

```bash
for p in /terminal /podcasts /charts /mining /nodes /whale-watcher /solo-slayers /sentiment /bitcoin-boomers /clips \
         /panopticon /ai-tracker /intelligence/backtest /intelligence/scenarios /map /meetup-map /wall; do
  curl -s -o /dev/null -w "%{http_code} %{time_total}s $p\n" http://127.0.0.1:5000$p; done
python3 $REPO/scripts/release/check_live.py https://protocolpulse.io $R/evidence/live_2 --design on --facts $R/build/FACTS.json
tail -50 /home/ultron/protocol_pulse/logs/waitress.log | grep -i -A8 "traceback"
```

`check_live.py` does the three checks of the brief: the main pages, an article and the old addresses answer; the code of the pages carries the new logo and style sheet and nothing of the old look; five pages open on phone and desktop without a script error or a failing request. Look at its ten pictures in `$R/evidence/live_2`.

Nothing has to be cleared at Cloudflare. Style sheets and scripts carry a fingerprint of their content in the address, the design's fonts and pictures are new files, and pages are not kept there.

### RB-3 Something is wrong

| What you see | What to do | Result |
|---|---|---|
| A page of the new design is wrong, or a live check fails and is not repaired within 15 minutes | `$T run back` | web-rc9's pages, every security fix, one restart |
| With the design off, one of six old pages is broken | `$T run enter_recovery` | web-rc10-r1: those six pages in their earlier form, everything else unchanged |
| The six pages are repaired | `$T run return_to_rc10` | exact web-rc10, design off |
| A fault in the program itself that stays with the design off | No rollback. A corrected release with its own review | |

The six pages: `static/pp26/site.css`, `static/pp26/site.js`, `news26.html`, `signal_terminal.html`, `media_hub.html`, `media_unified.html`. Recovery needs the design to be off first.

Each of these commands needs its own approval, like the steps above. PBX can sign the one for `back` in advance, as soon as the design is on: `$T draft back > back.json`. The draft is valid for 4 hours; PBX can set up to 12.

### RB-5 Interrupted step

**Stop.** Keep the record, the journal and all temporary files. The recovery operator and an independent reviewer first agree on what was interrupted and in which direction to go. Then:

```bash
$T draft recover > recover.json              # PBX signs it: recover.json.sig; an approval that was used cannot be used again
$T recover --direction DIRECTION --approval-ref REF --approval recover.json
```

Each interrupted step has exactly one permitted direction. None adds a switch, none returns to the original code.

| Interrupted | DIRECTION | Result |
|---|---|---|
| RB-1 install | `complete` | web-rc10, design off, then on hold (exit 32) until a reviewer accepts it |
| RB-2 design on | `undo` | design off |
| `back` | `complete` | design off |
| `enter_recovery` | `complete` | web-rc10-r1, design off |
| `return_to_rc10` | `complete` | web-rc10, design off |

- A site that runs but is not ready: recovery refuses. GPT 2 decides whether to repair the cause or to stop the service first.
- A stopped site: recovery may bring it back, and ends on hold. If files still have to change, it refuses, because the release tool needs a running, checked site for that.
- An unknown setting in systemd: recovery stops before anything changes and names the file. Find out who added it.
- The record is missing, the journal names another step, or the files match neither end: hold, and get a reviewer.

A hold is cleared only by a reviewer who has read the receipt in `~/.pp_transition/history/`. There is no command for it.

### RB-6 Never

- Never go back to the original code (`rollback --full` of `rel_web-rc10`, or `recover` without `--forward` after an interrupted install). The founder has ruled out a blind full rollback, and the tool refuses it.
- Never use `rollback --presentation`. It is not offered for this release; the tool stops.
- Never run `D` for anything but `verify` during a release. `T` holds the lock and the record, `D` alone does neither.
- Never apply `rel_web-rc10-r1` with the design on, or on anything but exact web-rc10.
- Never start the site with a plain `waitress ... app:app`. The service file starts it behind its protective gateway; a direct start leaves that out.
- Never remove the record, the journal or the hold file by hand.

## 5. After the release

1. **Payments.** Make one small real card donation on `/donate`; the test systems cannot do that. If PBX agrees, buy one Commander plan at `/terminal/checkout` and check that the account changes.
2. **Data.** After a day, look at `/health`, at the log, and at five pages with numbers. A source that is down must say so instead of showing an old number.
3. **Git.** Record on the serving branch what is live. Leave out the private Library Pulse sample; it must never be committed:

   ```bash
   cd /home/ultron/protocol_pulse
   python3 -c "import json; print('\n'.join(f for f in json.load(open('$R/build/rel_web-rc10/MANIFEST.json'))['files'] if f != 'data/books/pulse_archive_private.json'))" > /tmp/rc10_files.txt
   git add -f --pathspec-from-file=/tmp/rc10_files.txt && git status --short | grep -c '^[AM]' && git commit -m "web-rc10 as deployed"
   git tag web-rc10
   ```

   Whether the serving branch is pushed is the owner's decision: the repository is public (checked 27 Dec).
4. **Documents.** Update `docs/handoff/CURRENT_STATE.md` and `docs/integration/REPORT.md` (Phase 6 of the brief).

## 6. If the site stops answering

The new monitor writes `ALERT` to `protocol_pulse/logs/site_health.log` and to the system journal (`journalctl -t pp-site-monitor`). Proposed, and part of gate 2: GPT 2 handles the outage as operator of ppweb26. PBX is told if it lasts longer than 20 minutes, and alone can approve a step or a recovery.

| Alert | What to do |
|---|---|
| step interrupted | RB-5. Do not restart by hand. |
| file swap unfinished, no open step | Somebody ran the release tool directly. Hold, and get a reviewer. |
| state unknown | Find out why the lock, record or journal cannot be read, and repair owner, permissions or path. Delete nothing. The monitor tries again within 5 minutes. |

If the site is dead and 5 minutes are too long: check that `$T status` shows no record and that neither `~/.pp_transition/record.json` nor `~/.pp_release_state/journal.json` exists. Then `flock -n ~/.pp_transition.lock systemctl --user restart ppweb26.service`. It refuses while a step holds the lock. Write down who did it, when and why.

Two other things start the site and do not look at the lock: the every-minute line in the crontab and systemd's own restart after a crash. During an interrupted step they can start it with the settings that systemd has loaded. RB-1 loads "everything off" before the first file changes, for this reason. Changing the crontab line is GPT 2's decision, because the containment check requires it.

## 7. If web-rc9 goes live first

Nothing here prevents that. `build/rel_web-rc10-over-rc9` (manifest `e6dda77b96fab19197a80e2b5ce53c27ea12985b02c66896c86fa0a7a530c830`, 200 files) turns exact web-rc9 into web-rc10, and its `rollback --full` gives exact web-rc9 back. Both are drilled. The command `T` of this package, however, starts only from production as it is today. It would need one more starting point (web-rc9 with every switch off), and that change of its rules has to be reviewed. Ask for it before web-rc9 is released, not afterwards.

## 8. How this differs from Phase 5 of the brief

| Brief | Here | Why |
|---|---|---|
| `git merge` in production | The reviewed release tool swaps 258 files | Production has 23 live files that git does not know and several with uncommitted changes, so a merge would probably stop. The tool refuses if any file has changed, keeps a journal and can resume. |
| Start waitress by hand on :5000 | Restart the service | A start by hand would leave out the protective gateway that the service puts in front of the app. |
| `git reset --hard` to go back | `$T run back`, or web-rc10-r1 | A reset would throw away live code that is in no commit, and it would undo the security fixes. |
| Purge Cloudflare | Not needed | See RB-2. |

## 9. Evidence

| Check | Result |
|---|---|
| Files of the release equal the commit; production equals what the release expects to replace | 258 of 258, read again on 27 Dec at 23:09 ET, `evidence/verify_production.log` |
| Drills with the release tool: install, interruption at any file, resume, recovery, return, changed files | 103 of 103, `evidence/drill.log` |
| Rehearsal on copies of production's own files, real app behind the real gateway, no network: web-rc9, web-rc10 with the design off, with the design on, web-rc10-r1 | 28 of 28, `evidence/rehearsal.log` |
| With the design off, 96 addresses give the same answer and the same page as web-rc9; `/newsletter` leads to the form instead of 404 | yes, same log |
| Tests: web-rc9's own 359, and 631 for the design | 990 of 990 with the design off |
| The same with the design on | 974; the other 16 are web-rc9 tests that look for the old pages' markup, listed one by one in `docs/integration/15_SITE_QA.md` |
| Release commands: tests and interruption drills | `ops/PACKAGE.md` |
| Pages, browsers, keyboard, links, search | `docs/integration/15_SITE_QA.md` |

**Not proven yet.** The Hub check has never run against the live Hub. A real payment has not been tried. The commands in `ops/` were drilled in a sandbox: with the same systemd program as here, started as a second, private manager, with a stand-in for the live service and without file watching. They have never run against the manager that production uses. Results and limits: `ops/PACKAGE.md`.
