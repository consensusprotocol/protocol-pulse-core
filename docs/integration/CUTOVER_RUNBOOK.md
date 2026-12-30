# Cutover runbook: web-rc10

*Website integration (F500). The release was frozen on 27 Dec 2026. The release commands and this runbook are revision 4.1, of 29 Dec 2026. This document authorizes nothing. Production has not been touched.*

web-rc10 is one release: all of web-rc9, the reviewed security release, plus the new design. The design sits behind one switch, `PP_FEATURE_DESIGN_F`, and is installed switched off. So the release goes live in two steps, each with its own check and its own way back:

1. **Install.** The program files change. The site then looks like web-rc9.
2. **Design on.** Only the switch changes. The new design appears.

Each step restarts the site once. In the rehearsals it needed 22 to 28 seconds to answer again.

If anything looks wrong after step 2: `$T run back`. That turns the design off, keeps every security fix, and takes one restart.

## 1. What is released

| Item | Value |
|---|---|
| Folder on Ultron | `/home/ultron/pp_f500_rc10_r4_20261229` (readable for the ultron user only). `build/` is the release of 27 Dec, byte for byte; `ops/` is new |
| Built from | commit `689054e2b8b422c3d6581a07f8cd1ae27be86d30` of `website-integration` |
| Freeze list `build/FREEZE_web-rc10.sha256` | `1cc218df8942930451595549098cff5edc15b1132e054ec34dab7684e4983a9b` |
| Release `build/rel_web-rc10`, 258 files: 218 new, 40 changed | manifest `777da1069e7c9ec93ccf501a7796fda3db28b4f5babab193c27424be485ea625` |
| It reports at `/health` | `web-rc10 68bdaadc55315fab ok` |
| Recovery `build/rel_web-rc10-r1`, 7 files | manifest `fe68a6ebb6dfaae83ce7f3831f3bc92d8039025059bab7472b4fb573e45798c7` |
| It reports at `/health` | `web-rc10-r1 17fb0770dbeb5ab7 ok` |
| Release tool, unchanged from web-rc9 | `ccca19a1bea1170f8f11790efd5b475d84f7522398588307f7597c1f3113e63e` |
| Release commands and guard files `ops/` | revision 4.1, `ops/SHA256SUMS`; made from revision 3 (`WEB_OPS_R3_20261226`) by `scripts/release/repin_ops.py` |
| Signer of approvals and Hub receipts | **PLACEHOLDER: no key yet.** `SIGNER_PIN` is not set, so every production step is refused. `scripts/release/set_signer_pin.py` sets it and fills in this line |
| All of it | `FREEZE_web-rc10-ops-r4.sha256` in the folder. Its digest is in the coordination record of this revision |

A third bundle, `build/rel_web-rc10-over-rc9`, is for the case that web-rc9 goes live first. See section 7.

**Known and not fixed by web-rc10:**

- Two findings of the review (coordination record 0070). They are the same in production today and in web-rc9, and web-rc10 ships them unchanged. PBX decided on 29 Dec: release web-rc10 first, fix them in the next small release. `ops/PACKAGE.md` names them; that file is not public.
- The podcast refresh (record 0074). Every 30 minutes the site reads its podcast feeds and answers slowly for about 5 minutes. RB-0 has the timing rule for it. The repair is proposed for the same next release (record 0075). PBX decides.

## 2. What has to be true first

These are the eight gates of web-rc9, in the same order. Putting both releases together adds none. Only the first one now covers different bytes.

| # | Gate | Who |
|---|---|---|
| 1 | Accept these exact files, pins and this runbook: `build/`, `ops/`, and the code since web-rc9 (`git diff 32393fd6c 689054e2b`). Two review cycles are in `audit/FINAL_CONSENSUS.md`; what changed after them had one more look, listed there and in `REPORT.md`. The non-author review accepted `build/` (records 0069 and 0071), then `ops/` and this page with three corrections of text (0077). Revision 4.1 makes them | GPT 2 |
| 2 | Accept section 6 (who handles an outage) and decide about the every-minute start job. The review recommends keeping it for this release | GPT 2 and PBX |
| 3 | Decide the environment and signer for the Hub check. **Not confirmed; see the note below** | GPT 2 and PBX |
| 4 | Create the key there and post its public line. Set the signer with `scripts/release/set_signer_pin.py` (RB-0b) and review the new digests | PBX, operator, reviewer |
| 5 | Test `pp_hub_check.ps1` on the Windows PC | PBX and operator |
| 6 | Install the guard files (RB-0b) | operator |
| 7 | Pass the live Hub check with a green gate on the site as it is today | PBX and operator |
| 8 | Authorize the deployment | PBX |

**Note on gate 3 (records 0072, 0073 and 0077).** The PC and the Windows account that will hold the key are NOT CONFIRMED. Until GPT 2 accepts them: no `-Setup`, no key. No AI or remote-control tool may be able to reach the key, for example Desktop Commander or Claude in Chrome. Nor may SSH trust between Ultron and that PC lead to it, in either direction. Record 0073, section 4, proposes:

- **First choice: a different Windows PC** with no AI tool, no remote-control tool and no key from Ultron.
- **Otherwise all of these together; one alone is not enough:** a new local Windows account; Ultron's key removed from the PC; the PC's SSH server stopped; that account used only for signing. PBX then restarts the PC, signs in only to that account, runs the PC check of record 0072 there, and creates the key with a passphrase. The passphrase is never typed while the everyday account is signed in. After the release the key is retired. One risk stays: a tool with administrator rights in the everyday account could copy the encrypted key file later, or have prepared something before.

The review recommends the first if PBX has such a PC, otherwise the second with its remaining risk named in the ruling. GPT 2 and PBX decide this, and the other points of that section.

The monitor and the Hub check are byte for byte those of revision 3. `hub_receipt.py` differs from it in one line, the signer, and `verify_containment.py` in the digest of that file. So work done on gates 2 to 7 for web-rc9 counts for web-rc10 as well.

## 3. Before you start

Work in a tmux session whose name starts with `pipeline_`; others are closed on even hours. Do not start between 06:45 and 07:30 ET: the site's own process sends the newsletter at 07:00.

```bash
export XDG_RUNTIME_DIR=/run/user/1000
R=/home/ultron/pp_f500_rc10_r4_20261229
A=/home/ultron/pp_hub_receipts               # signed approvals and Hub receipts arrive here (RB-0b)
G=/home/ultron/pp_infra_guard_20261217
T="python3 -I $R/ops/candidate/web_transition.py"
D="python3 -I $R/build/rel_web-rc10/deploy_phase0.py"
REPO=/home/ultron/worktrees/website-integration
ref() { python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['approval_ref'])" "$1"; }      # reads the reference out of an approval
```

`T` runs one step as a whole: lock, record, change, restart, two checks of the running process, receipt. It refuses to work in production without PBX's signed approval for exactly this step and these files. Its exit codes: 30 done, 31 refused or not verified (the record is kept), 32 finished but on hold for a reviewer. `D` is the release tool that `T` calls. Use `D` yourself only for `verify`.

## 4. The release, step by step

### RB-0 Preflight (reads only)

```bash
(cd $R && sha256sum --quiet -c FREEZE_web-rc10-ops-r4.sha256) && echo "both lists intact"
(cd $R/build && sha256sum --quiet -c FREEZE_web-rc10.sha256) && echo "release files intact"
(cd $R/ops && sha256sum --quiet -c SHA256SUMS) && echo "release commands intact"
$D verify | tail -2      # must end with: consistent: ORIGINAL
$T status                # disk_release baseline-original, profile none, record null, hold false
python3 -I $R/ops/rb0_check.py      # timing and disk; must end with: GO
```

If `verify` says NOT CONSISTENT, somebody has changed one of the 258 files in production since the build. Do not force it. Bring the change into the branch, build again, and have the new pins accepted.

**Timing (record 0074).** Read the site's start time: `systemctl --user show ppweb26 -p ActiveEnterTimestamp`. Do not take a Hub receipt, start or recover a step, or judge a live check from 30 to 40 minutes after it, nor in the same ten minutes of each later half hour. That is when the podcast refresh slows the site. Read the start time again after every restart. `rb0_check.py` does this calculation; run it again each time. Never copy minutes from a record or from an earlier check. A stopped site has no refresh, so there this rule does not apply (RB-5).

**Disk (record 0073).** Stop if less than 50 GB is free, or if more than 10 GB was lost in the last 6 hours. `rb0_check.py` checks both. Start no large job on Ultron during the cutover.

### RB-0b Install the reviewed guard files (operator, once)

**Required before RB-1, not optional.** The monitor that is installed today ignores the release lock and restarts the site when `/health` takes longer than 5 seconds. web-rc10 needs up to 28 seconds to start, so that monitor could restart it in the middle of a step.

1. **Receipt folder.** Create it once: `mkdir -m 700 /home/ultron/pp_hub_receipts`. Signed approvals and Hub receipts arrive there.
2. **Signer (gate 4).** Take the exact line that `pp_hub_check.ps1 -Setup` printed on PBX's PC and PBX confirmed:

   ```bash
   LINE='PBX namespaces="pp-hub-receipt,pp-web-release" ssh-ed25519 ...'
   python3 -I $REPO/scripts/release/set_signer_pin.py --line "$LINE"
   ```

   This changes only the package, and the signer line of this page (commit that). `hub_receipt.py` gets the digest of `pbx_allowed_signers` in `SIGNER_PIN`; the pins that follow from it, the tests, the drill, the seal and the freeze list are done again. It prints every new digest. They go through review as one small revision before anything is installed.
3. **Install, after that review:**

   ```bash
   python3 -I $REPO/scripts/release/set_signer_pin.py --line "$LINE" --guard $G --reviewed RECORD
   sha256sum $G/hub_receipt.py $R/ops/candidate/hub_receipt.py $G/verify_containment.py $R/ops/candidate/verify_containment.py
   ```

   `--reviewed` must name the reviewer's record that accepts the signer revision. Never 0076 or 0077: they are about the package without a key. Never a record by the author either: the script only looks for a digest in the file, and cannot tell who wrote it or what it decides.

   Four files go in together, because they pin each other: `hub_receipt.py` (the same bytes in the guard folder and in this package), `pbx_allowed_signers`, `verify_containment.py` and `site_health_guarded.sh`. The replaced files are kept in `$R/guard_before/`.

   Install the same bytes of `hub_receipt.py` and `verify_containment.py` in the guard folder and in this package's `candidate/` folder. Compare the sha256 of both copies before going on. A package copy with `SIGNER_PIN = None` refuses every production step.

What the three programs do from then on: `hub_receipt.py` accepts only what PBX's key has signed. `verify_containment.py` always requires a fresh signed Hub receipt. `site_health_guarded.sh` reports a dead site while a release step is running or interrupted, but does not restart it.

### Before every step: PBX's approval and a Hub receipt

`$T run` and `$T recover` change nothing before they have found all of this:

- an approval for exactly this step, signed by PBX;
- a signed Hub receipt for the process that is running now, started less than 10 minutes ago;
- `python3 -I $G/verify_containment.py` with exit code 0. It needs the same receipt. The first time it succeeds on the site as it is today, gate 7 is passed.

Only `recover` of a stopped site needs no receipt beforehand.

After the restart they need a second Hub receipt, for the new process, within 15 minutes. A receipt is valid for 10 minutes from the start of its check, so it has to arrive within that time. **If the 15 minutes run out, the step stays open and RB-5 applies.** So practise the way through the chat once, with the receipt of gate 7.

**How files travel.** The signing account must have no SSH connection to Ultron; files travel through a chat page in a browser without any AI extension. So do not use `-Upload`. A draft goes from Ultron through the relay into the chat, and PBX saves it on the PC. Signed files go back from the PC into the chat and through the relay into `/home/ultron/pp_hub_receipts`. A signature covers every byte, so a signed file travels as an attachment or as base64 text, never as copied plain text. The script for the PC comes the same way: `$R/ops/candidate/pp_hub_check.ps1`. `Get-FileHash pp_hub_check.ps1` on the PC must show `975bd1436a592f5fec06ced229b90d7546df4f22a97628fba87c521dec4c76c0`.

| | Hub receipt | Approval |
|---|---|---|
| On Ultron | `$T status` shows `release_code`; after the restart `$T run` prints the new one | `$T draft ... > $A/draft_NAME.json`, then `base64 -w0 $A/draft_NAME.json` |
| On the PC | `.\pp_hub_check.ps1`, type the code. It writes `hub_receipt_....json` and `.sig` into `pp_hub_check` | save the draft as `NAME.json`, then `.\pp_hub_check.ps1 -Approve NAME.json`. PBX compares the step and the pins with the accepted record, then types APPROVE |
| Back to `$A` | both files under their own names, the `.sig` first | `NAME.json` as it was signed on the PC, and `NAME.json.sig` |

On the PC, in PowerShell (not tried on Windows yet):

```powershell
$f = "$HOME\pp_hub_check\install.json"
[IO.File]::WriteAllBytes($f, [Convert]::FromBase64String('TEXT FROM THE CHAT'))           # save a draft
foreach ($x in "$f.sig", $f) { $x; [Convert]::ToBase64String([IO.File]::ReadAllBytes($x)) }   # both texts go into the chat
```

On Ultron, for each file: `(umask 077; base64 -d <<< 'TEXT FROM THE CHAT' > $A/install.json.sig)`.

Order: first the approval, which is valid for 4 hours. Then `rb0_check.py 12`, because receipt and start of the step must both fit before the next refresh. Then the Hub receipt, and the step at once.

If `$T run` stops, look at `$T status`. With `record` null nothing has changed: remove the cause and repeat. Often it is only the monitor, which holds the lock for a few seconds, or a receipt that is too old. The same approval still works, unless `$T` says it was already used. With a record, go to RB-5.

### RB-1 Install, every switch off

```bash
$T draft install_off > $A/draft_install.json      # to PBX's PC; comes back as install.json and install.json.sig
python3 -I $R/ops/rb0_check.py 12                 # GO, then PBX takes the Hub receipt
python3 -I $G/verify_containment.py               # exit code 0
$T run install_off --approval-ref "$(ref $A/install.json)" --approval $A/install.json
```

What it does, in this order:
1. It writes the settings file `50-rc10.conf` with all twelve switches set to 0, then reloads systemd. Settings come before files, because two background features are on when their switch is missing. A restart in between must already find them off.
2. It replaces the 258 files (`D apply`) and checks them (`D verify`: consistent PATCHED).
3. It restarts ppweb26, waits until the site is ready, and checks that `/health` reports `web-rc10 68bdaadc55315fab ok`.
4. It prints the new release code, waits up to 15 minutes for PBX's signed Hub receipt for the new process, looks at the process a second time, and closes the record.

Then check from outside:

```bash
python3 $REPO/scripts/release/check_live.py https://protocolpulse.io $R/evidence/live_1 --design off --facts $R/build/FACTS.json
```

### RB-2 Design on

```bash
$T draft forward > $A/draft_design.json           # to PBX's PC; comes back as design.json and design.json.sig
python3 -I $R/ops/rb0_check.py 12                 # GO, then PBX takes the Hub receipt
python3 -I $G/verify_containment.py               # exit code 0
$T run forward --approval-ref "$(ref $A/design.json)" --approval $A/design.json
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

**Slow is not down (record 0074).** A single slow `/health` is not an outage. Probe three times, 20 seconds apart, with a 30-second limit. Inside the refresh window, wait for its end and probe again before going back. A stopped service or a refused connection is an outage at once.

```bash
for i in 1 2 3; do curl -s -o /dev/null -m 30 -w '%{http_code} %{time_total}s\n' http://127.0.0.1:5000/health; sleep 20; done
```

| What you see | What to do | Result |
|---|---|---|
| A page of the new design is wrong, or a live check fails and is not repaired within 15 minutes | `$T run back` | web-rc9's pages, every security fix, one restart |
| With the design off, one of six old pages is broken | `$T run enter_recovery` | web-rc10-r1: those six pages in their earlier form, everything else unchanged |
| The six pages are repaired | `$T run return_to_rc10` | exact web-rc10, design off |
| A fault in the program itself that stays with the design off | No rollback. A corrected release with its own review | |

The six pages: `static/pp26/site.css`, `static/pp26/site.js`, `news26.html`, `signal_terminal.html`, `media_hub.html`, `media_unified.html`. Recovery needs the design to be off first.

Each of these commands needs its own approval and a fresh Hub receipt before and after it, like the steps above. PBX can sign the approval for `back` in advance, as soon as the design is on: `$T draft back > $A/draft_back.json`. The draft is valid for 4 hours; PBX can set up to 12.

### RB-5 Interrupted step

**Stop.** Keep the record, the journal and all temporary files. The recovery operator and an independent reviewer first agree on what was interrupted and in which direction to go. Then:

```bash
$T draft recover > $A/draft_recover.json          # to PBX's PC, as before; an approval that was used cannot be used again
python3 -I $R/ops/rb0_check.py 12                 # GO, then PBX takes the Hub receipt (not needed if the site is stopped)
$T recover --direction DIRECTION --approval-ref "$(ref $A/recover.json)" --approval $A/recover.json
```

**If the site is stopped, the timing line does not apply. Only the disk line counts,** because there is no refresh to wait for. `rb0_check.py` then shows `n/a` for the timing, and GO if the disk is fine.

If the site is running, the timing rule of RB-0 matters most here. If the site stalls after the approval is spent, recovery stops, the record stays, and PBX has to sign a new approval.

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

   Whether the serving branch is pushed is the owner's decision: the repository is public (checked 29 Dec).
4. **Documents.** Update `docs/handoff/CURRENT_STATE.md` and `docs/integration/REPORT.md` (Phase 6 of the brief).

## 6. If the site stops answering

**First: is it down or only slow?** The rule is in RB-3: three probes, 20 seconds apart, 30-second limit, and wait for the end of a refresh window. About once a day the monitor restarts the site because of the podcast refresh. That happened before web-rc10 too, and alone it is no evidence against it.

**Who acts.** Part of gate 2; PBX has approved the watching plan in principle (record 0073). PBX is accountable and decides about every step and every recovery. GPT 2 finds the cause and repairs it, as operator of ppweb26, if it accepts that.

| When | Who watches | How |
|---|---|---|
| From the first step until 60 minutes after the last one | the operator who runs the steps | follows `tail -F /home/ultron/protocol_pulse/logs/site_health.log`; checks `/health`, `/ready` and `$T status` after every step and after 5, 15, 30 and 60 minutes. PBX is reachable |
| The 7 days after that | the review project that wrote records 0069 to 0075 | every hour, from outside, read only; reports to PBX when something is wrong |
| Always | the health scan on Ultron | every 15 minutes; a Telegram message to PBX when the homepage fails its check |

**What reaches a person.** The new monitor writes `ALERT` to `site_health.log` and to the system journal (`journalctl -t pp-site-monitor`), and tells nobody. Only the health scan sends a message. It can be 15 minutes late, does not try again, does not carry the `ALERT` lines, and is silent when Ultron itself is offline. So during the release somebody has to follow the log. A test message was accepted by Telegram on 29 Dec at 18:15 ET; PBX had not yet confirmed that it arrived.

Proposed and **not installed**: a watch that looks every minute, `/home/ultron/claude_rc10_review_20261229/site_watch_r2/pp_site_watch.py`, sha256 `4c471f4886351d4f8d3332085eaae69d7ebd02c482898adc2ac98b2b2e34915d` (record 0075; the earlier file of record 0073 is withdrawn). It needs GPT 2's review and PBX's authorization. Nothing in this runbook depends on it.

| Alert | What to do |
|---|---|
| step interrupted | RB-5. Do not restart by hand. |
| file swap unfinished, no open step | Somebody ran the release tool directly. Hold, and get a reviewer. |
| state unknown | Find out why the lock, record or journal cannot be read, and repair owner, permissions or path. Delete nothing. The monitor tries again within 5 minutes. |

**If the site is dead and 5 minutes are too long:** check that `$T status` shows no record and that neither `~/.pp_transition/record.json` nor `~/.pp_release_state/journal.json` exists. Then:

```bash
export XDG_RUNTIME_DIR=/run/user/1000
flock -n ~/.pp_transition.lock systemctl --user restart ppweb26.service
```

If `flock -n` returns without restarting, the monitor may be holding the lock; try again after a few seconds. If it still refuses, a step is open: go to RB-5. Write down who restarted, when and why.

**Three other things start the site and do not look at the lock:** the every-minute line in the crontab, systemd's own restart after a crash, and the crontab's `@reboot` line (`sleep 15`, then `systemctl --user start ppweb26.service`). During an interrupted step they can start it with the settings that systemd has loaded. RB-1 loads "everything off" before the first file changes, for this reason. The remaining risk is a start in the middle of an interrupted file swap: old and new files mixed, with every switch off. Changing the crontab lines is GPT 2's decision, because the containment check requires the every-minute one.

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

The logs named here are in `/home/ultron/pp_f500_rc10_20261227/`, the folder of 27 Dec. They stay valid, because no byte of `build/` has changed: `evidence/rebuild_identical.log` in the new folder compares all 529 files.

| Check | Result |
|---|---|
| Files of the release equal the commit; production equals what the release expects to replace | 258 of 258, read again on 27 Dec at 23:09 ET, `evidence/verify_production.log` |
| Drills with the release tool: install, interruption at any file, resume, recovery, return, changed files | 103 of 103, `evidence/drill.log` |
| Rehearsal on copies of production's own files, real app behind the real gateway, no network: web-rc9, web-rc10 with the design off, with the design on, web-rc10-r1 | 28 of 28, `evidence/rehearsal.log` |
| With the design off, 96 addresses give the same answer and the same page as web-rc9; `/newsletter` leads to the form instead of 404 | yes, same log |
| Tests: web-rc9's own 359, and 631 for the design | 990 of 990 with the design off |
| The same with the design on | 974; the other 16 are web-rc9 tests that look for the old pages' markup, listed one by one in `docs/integration/15_SITE_QA.md` |
| Release commands, revision 4.1: tests, drill, and the trial of the signer script with a throwaway key | `ops/PACKAGE.md` in the new folder |
| Pages, browsers, keyboard, links, search | `docs/integration/15_SITE_QA.md` |

**Not proven yet.** The Hub check has never run against the live Hub. A real payment has not been tried. The commands in `ops/` were drilled in a sandbox: with the same systemd program as here, started as a second, private manager, with a stand-in for the live service and without file watching. They have never run against the manager that production uses. Results and limits: `ops/PACKAGE.md`.
