# RUNBOOK: the one command (an acceptance episode), then how build 186 was made

## THE ONE COMMAND (current: written 8 Dec 2026 19:30 ET; the history of build 186 from section 0 on)
From the builder worktree, on the branch head (the launcher refuses a detached checkout):
```
cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py episode --build-no <N> --episode-no <1|2|3> --ceiling-usd 5.00 --deadline-s 12600 --telegram
```
- `<N>`: the next build number (one per launch; the campaign is /home/ultron/pp_m1_out/run/attempts/CAMPAIGN.json).
- It detaches and returns at once. Follow it in /home/ultron/pp_m1_out/episodes/episode_b<N>_<UTC stamp>/EPISODE.json
  (stage, choices, screens, seals, renders, outcome) and /home/ultron/pp_m1_out/run/logs/. Telegram: START first, END last.
- Stop it: SIGTERM to the launcher (its pid is in /home/ultron/pp_m1_out/run/RUN.lock). The restore runs on every exit
  path (services stopped, production compared: "PRODUCTION AS BEFORE"); a detached guard covers a SIGKILL.
- Free rehearsal: the same command with `--dry-run` in place of `--telegram`: every check and command printed, nothing
  run, claimed, paid or sent.

### What it does, in order
1. Claims the acceptance attempt (RUN/attempts/ATTEMPT_<spend day>.episode.<N>.json). Refused when the campaign is
   stopped (two failures at one stage), when the acceptance's 9 attempts are used (6 used by build 195), or when
   `--ceiling-usd` is above $5.00. Sends START.
2. Starts the lock pre-check and the scorer in private namespaces; moves any stale lock request aside; snapshots
   production.
3. The preflight, free, any FAIL refuses before a paid step: no production build or render; the trees clean and
   committed; the release copy at the m1-release head; the spend day's ledger readable, not stopped; the deadline inside
   the spend day; the render's reference assets; both services up; the builder's lock DECODER equal to the release's
   decoder_sha (build 190); the lock queue holding no other run's request (build 192); nothing scheduled.
4. When the router's Heimdall health reads plan_b: ruling 87's own probe (m1/tools/heimdall_probe.py).
5. For the windows 12, 24, 48, 72 h in turn: the line-ups (m1/lineups.py: every legal three-clip line-up of the live
   pool; never a delivered clip; recorded refusals excluded; two distinct alternates per slot; since 10 Dec 2026 also
   the cross-story group, CROSS: at most 400 keys a window related by shared topic terms and the news day, shown only in
   a story slot the one-story stories leave free, each with one line telling the editor why it belongs together; the
   switch is m1/lineups.py's CROSS_ON, False for the one-story line-ups only; GAPS.md section 4), then the editor (one
   model call: openai:gpt-6.1-sol, google:gemini-2.5-pro the fallback; shown each story's size and recency, the stories
   already delivered, the refused moments and line-ups; it may abstain), then for each of its choices: the screen
   (free rules, the render's lock per moment, step A's first family, the second listen), a slot refilled from the same
   story when its candidates all fail (a supply exception is written on the manifest when a channel repeats), the
   manifest, the seal (every check; its refused cuts recorded, and the same choice once more without them).
6. The first sealed pin: the render (the release's scripts/pulse_check_run.sh --pinned, the approved renderer), the
   fidelity guard (m1/fidelity.py), the delivery (both formats and the review messages), then the paste-ready caption
   and the first comment as two messages, then the END card: outcome, story, channels, editor, elapsed, spend, each
   source's channel, link and age, the review flags, the Telegram message ids.
7. The restore.

### Before each launch (the operator)
- Spend: the spend day's ledger /home/ultron/pp_spend/SPEND_D<YYYYMMDD>.json (21:10 ET to 21:10 ET). The owner's cap is
  on what is actually spent (the execution owner, 8 Dec 22:50 ET): the ceiling's own basis, spend_ceiling.spent() =
  every capped vendor's reported dollars + every unreported estimate (metered or list) + held reservations (the
  launcher's preflight prints it: "the one ledger ... room $X"). EVERY EDITOR CALL needs about $1.05-1.22 of that room
  at the moment it is asked (the router reserves a call's upper bound before sending it: gpt-6.1-sol at max_tokens 6000
  since 9 Dec 20:40 ET, the execution owner's item 2 (b): $1.0516 on a 23,653-character prompt, $1.1956 on build 197's
  24 h prompt of 46,691, $1.2192 on the largest on record, 50,478; it was $2.70 at max_tokens 16000, and build 197's
  24 h editor was refused at room $2.34), and an episode asks the editor once a window it reaches; the reservation is
  released and the call settled at its real cost when it answers (13 calls on record: $0.21-0.49). So launch only
  when the room covers about $1.25 plus what the episode spends before its last editor call (build 196 used $2.28 on
  four windows at the old cap). usd_estimate (the router's list price for every call, xAI's about 9x what xAI reports) is shown, never the
  cap. Never raise the cap; never edit or reset a ledger.
- The deadline must end inside the spend day (`--deadline-s 12600` is 3.5 h).
- No other run (RUN.lock), no production build or render; tests/m1 passing; the dry run passing all but what start
  creates (the two services, the production snapshot).

### The three outcomes (exactly one; the END card says which)
- DELIVERED: both formats in the owner's Telegram, not published anywhere; recorded in
  /home/ultron/pp_m1_out/episodes/DELIVERED.json (its story and clips are never offered again).
- EDITORIAL ABSTENTION: the editor declined, or no line-up passed the checks; nothing rendered or sent; neither a
  delivery nor a failure. The END card gives every refusal in the check's own words.
- INFRASTRUCTURE FAILURE: a stage failed (start, preflight, a service, a vendor, the render, the fidelity guard, the
  delivery). The END card names the stage, the cause, what is preserved and the resume command. It closes with the
  stage's failure code (two at one stage stop the campaign: only the owner clears it).

### Resume, never from zero
- A sealed pin whose render stopped: the END card's command, `python3 -B m1/launch.py run --build-no <N+1> --manifest
  <the episode's manifest> --window-h <w> --deadline-s 3600 --ceiling-usd 5.00 --pin <the sealed pin> --owner-override
  "<the owner's words>" --telegram` (the pin kept, nothing sealed again).
- A rendered, attested run whose delivery stopped: resend with the release's telegram.deliver_run, which resumes after
  the last sent message (section 7 did it for build 189).
- A stop before any seal: a new episode; every paid answer is on file (tests/package/fixtures/replies, the lock's
  answers in RUN/lock_precheck) and served free.
- A suspected defect: replay free first, `python3 -B m1/tools/replay_episode.py --episode <the episode folder>
  --windows 12,24 --out <a new folder>` (every socket blocked, an empty ledger, recorded answers only, the render never
  run), then a test and a local commit.

### Roll back to the approved 186b
- Tags (local, annotated; never moved): build186b-approved = pp-m1 f1ef2e7b7; build186b-approved-m1-release =
  m1-release 31869f24c. The frozen reference: /home/ultron/pp_reference/build186b_2026-12-03, its RESTORE.md proven
  3 Dec 01:09-01:17 ET (the finals re-rendered byte-identical).
- Since 9 Dec 22:45 ET the renderer is TWO commits past its tag: m1-release 37a4819b8 (canon.same_words: a written
  token split or not is the same with digits too: the execution owner's 8 Dec 22:50 ET item 1) and f43d09c6c (that
  rule narrowed: with a digit on either side only a split at a digit/letter boundary is the same, '5G rates' is not '5
  grates': the execution owner's 9 Dec 22:50 ET amendment, A.1), decoder_sha e5b24187c0e6; the builder's canon.py is
  byte-identical and its lock_precheck.DECODER is e5b24187c0e6 (pp-m1 8a5a4e0fe, then 8fbd9dda9). The
  builder's commits since its tag: the episode mode (m1/) and these pipeline files: lock_precheck.py (the DECODER
  lockstep), canon.py (the same as the release's), model_providers.json (plan_b's vision fallbacks), providers.py (a
  call waits for its own router's breaker trial), context_integrity.py and package.py (a supporting clip's step A
  asked after the clip before it: the execution owner's reading under PBX 2 Dec 18:25 ET, for the owner to confirm).
- TO UNDO ONLY THE RENDERER CHANGE (both sides at once, or the launcher refuses: the lockstep guard): the renderer to
  its tag, `git -C /home/ultron/worktrees/pp-m1-release branch m1-release-kept-<date> m1-release && git -C
  /home/ultron/worktrees/pp-m1-release switch -C m1-release build186b-approved-m1-release`, and the builder's side
  reverted, newest first, `git -C /home/ultron/worktrees/pp-m1 revert --no-edit 8fbd9dda9 8a5a4e0fe` (canon.py and
  DECODER back to e72c2b85b4c8, the approved renderer's; the two tests that pin the sha move back with them). Undoing
  only the 9 Dec narrowing (f43d09c6c / 8fbd9dda9) would bring back the audit's false pass ('5G rates' = '5 grates'):
  not a rollback to take. The builder's own tag f1ef2e7b7 predates the lockstep fix (its DECODER names
  the pre-186b decoder 9326604699a7: build 190's failure): a builder rolled back to that tag needs 26c2e13e2's DECODER.
- To return a branch to its tag, keep the current head first, then switch (RESTORE.md section 3; the launcher runs only
  from a branch head): `git -C /home/ultron/worktrees/pp-m1 branch pp-m1-kept-<date> pp-m1 && git -C
  /home/ultron/worktrees/pp-m1 switch -C pp-m1 build186b-approved` (the renderer likewise with its own tag, only if it
  has moved).


## THE HAND ROUTE (the owner, PBX 10 Dec 2026 07:43 ET: "Deliver me a video with this new route you're describing")
Build 186's route, through the episode's own seal, render, delivery and END card; the session is the editor, no editor
model call, and it is NOT counted toward the three autonomous episodes (pp-m1 bdd5e230e):
```
cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no <N> --manifest <the hand manifest> --reserve <a reserve line-up's manifest> --window-h <12|24|48|72> --deadline-s 10800 --ceiling-usd 5.00 --owner-order "<the owner's words>" --telegram
```
- The manifests: m1/write_manifest.py from a choice JSON and a cut file (the session's free reads of the whole pool:
  docs/m1/hand_20261210/pool_now.py and its README). The blind clips-alone verdict may be paid first on candidate
  orderings (m1/tools/clips_alone_first.py, the build stage's environment), as on 2 Dec: the seal asks it only after every
  per-clip check, and a host line must sit exactly at a join it flags.
- The attempt: ATTEMPT_<spend day>.hand.<build>.json, marked hand_route with the owner's words, never acceptance; the
  campaign's stop after two failures at one stage still refuses it, and so does a ceiling above $5.00 (why_not_hand).
- G for this route: no seal starts unless the day's room carries a seal and the render (FINISH_USD: $0.60 + $0.60).
- Each manifest in turn: the seal (a refused clip falls to its alternate there; an infrastructure failure runs the same
  manifest once more); the first SEALED pin goes to the render, the fidelity guard and the delivery under the route's
  note ('Line-up chosen by the pipeline session by hand (the build 186 route), on the owner's order of 10 Dec 07:43 ET.
  Not counted toward the three autonomous episodes.'), then the paste-ready caption, the first comment, the trial's
  listing and the END card. Its record: /home/ultron/pp_m1_out/episodes/hand_b<N>_<UTC stamp>/EPISODE.json; a delivery is
  written to DELIVERED.json with route "hand" (its clips are never offered again; never an acceptance episode).
- `--pin <a sealed MOMENTS_PIN_M1.json>` with hand: the render of that pin again, nothing sealed.
- Before a launch: Heimdall's health (tests/package/proof/HEIMDALL_HEALTH.json) must read heimdall_first, or the out edge
  and step A's second family are not asked: the episode runs ruling 87's probe itself at its start, the hand route does
  not, so run `m1/tools/heimdall_probe.py` in the build stage's environment first (10 Dec 08:33 ET: plan_b, then
  heimdall_first after one round).

Written 2026-12-03 00:40 ET. Facts only: the commands, inputs, settings and manual interventions, in order. Every commit hash below
was read from git when this file was written; every count and dollar figure from the records (campaign
/home/ultron/pp_m1_out/run/attempts, data/builds/outcomes.jsonl, the ledgers in /home/ultron/pp_spend). The session's own command log
(145 commands, verbatim): /home/ultron/pp_m1_out/inputs/session_commands_2026-12-02.txt.

## 0. What was produced
- Build 186: the render of the sealed pin f1a76872c37e8db4 (seal folder /home/ultron/pp_m1_out/seal_20261202T233731Z),
  run pinned_20261203_003727; both finals 55.542 s; delivered to the owner's Telegram (messages 68629-68633) at about
  20:28 ET. Preserved read-only with SHA256SUMS: /home/ultron/pp_reference/build186_2026-12-02 (tags build186-reference -> pp-m1 f55bda328,
  build186-reference-m1-release -> m1-release 7fe4ec15f).
- 186b (the revision of 186): build 189's run pinned_20261203_003727_revision_20261203_045528, both finals 55.542 s,
  delivered to the owner's Telegram (messages 68645-68649) at 00:39 ET 3 Dec; section 7.

## 1. Fixed settings
- Workspaces: builder /home/ultron/worktrees/pp-m1 (branch pp-m1), renderer /home/ultron/worktrees/pp-m1-release (branch m1-release), outputs /home/ultron/pp_m1_out
  (RUN = /home/ultron/pp_m1_out/run). One git repository for both branches (/home/ultron/protocol_pulse/.git). Commits local only; no push.
- Launcher: m1/launch.py (wraps tests/package/lean/lean_ops.py in-process): ledger-init, start (the lock service
  pipeline_lean_lockcheck and the scorer pipeline_lean_scorer in private namespaces), preconditions, build, render,
  fidelity guard (m1/fidelity.py), delivery, restore. It detaches itself (`--foreground` only for its child), sends
  Telegram START and END with `--telegram`.
- Spend: one ledger per spend day, /home/ultron/pp_spend/SPEND_D<YYYYMMDD>.json (21:10 ET to 21:10 ET); the cap is the
  launch's `--ceiling-usd` (PP_SPEND_CAP_USD): $1.50 for build 176, then $4.00 (178) and $5.00 (177, 179-186);
  the 2 Dec spend day (186b): $1.00. The campaign: m1/launch.py why_not_per_day (a day's ceiling counted once;
  at most 14 attempts; sum of the days' ceilings at most $10.50).
- Window: `--window-h 48` (PP_WINDOW_H). Deadline: `--deadline-s 7200` for a build, `3600` for a render of a sealed
  pin (`--pin`).
- The downloader on every m1 path: RUN/bin/yt-dlp, a shim that runs /home/ultron/worktrees/pp-m1/.venv/bin/yt-dlp 2026.10.21 with a fresh
  copy of /home/ultron/protocol_pulse/data/yt_cookies.txt per call (the live file only read): pp-m1
  cd1941b71 (build stage), 4b443e6f7 (every namespace);
  the release's acquisition retries (private downloader, no-HLS formats, whole source cut locally): m1-release
  4acf8803d.
- The render: in a private user+mount namespace, the release copy RUN/release (a checkout of m1-release HEAD)
  mounted at /home/ultron/protocol_pulse, each top folder an overlay (the release copy first, the live tree second,
  writes to RUN/ns/render/upper). Its environment and command for build 186 (run log, verbatim but PATH):
  `3474 s): CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PATH=<RUN/bin first> PP_HEARTBEAT_DIR=/home/ultron/pp_m1_out/run/heartbeats PP_LOCK_PRECHECK_DIR=/home/ultron/pp_m1_out/run/lock_precheck PP_OUTSIDE_LEDGER=/home/ultron/pp_m1_out/run/spend/integrator_outside.jsonl PP_SCORER_DIR=/home/ultron/pp_m1_out/run/stand_alone_scorer PP_SIGNOFF_FIXED=1 PP_SPEND_CAP_USD=5.00 PP_SPEND_CEILING=1 PP_SPEND_RUN=build186 PP_WINDOW_H=48 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<RUN/bin first> PYTHONUNBUFFERED=1 timeout --signal=TERM --kill-after=30 3474 unshare --user --map-root-user --mount bash /home/ultron/pp_m1_out/run/ns/render.ns.sh lean-ns bash scripts/pulse_check_run.sh --pinned /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --foreground --no-telegram`
- The sign-off: PP_SIGNOFF_FIXED=1 in the render's environment only (m1-release 7fe4ec15f,
  pp-m1 7c021d377): the optional writer declines, vo.py speaks its rotating
  fallback (the EDL carries no sign-off text; build 186 spoke "Big thanks to Simply Bitcoin, Stephan Livera, and
  Swan Bitcoin for today's clips. Follow them all, links are below.").
- The delivery (run log, verbatim but PATH): `542 s): CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PATH=<RUN/bin first> PP_HEARTBEAT_DIR=/home/ultron/pp_m1_out/run/heartbeats PP_LOCK_PRECHECK_DIR=/home/ultron/pp_m1_out/run/lock_precheck PP_OUTSIDE_LEDGER=/home/ultron/pp_m1_out/run/spend/integrator_outside.jsonl PP_SCORER_DIR=/home/ultron/pp_m1_out/run/stand_alone_scorer PP_SIGNOFF_FIXED=1 PP_SPEND_CAP_USD=5.00 PP_SPEND_CEILING=1 PP_SPEND_RUN=build186 PP_WINDOW_H=48 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<RUN/bin first> PYTHONUNBUFFERED=1 timeout --signal=TERM --kill-after=10 542 unshare --user --map-root-user --mount bash /home/ultron/pp_m1_out/run/ns/render.ns.sh lean-ns bash -c 'cd pipeline && exec python3 -c "$0" "$@"' '<lean_ops.DELIVER: telegram.deliver_run(run_dir), every caption's first line FIRST_LINE>' <run dir> <first line>`

## 2. The editorial inputs, in order
1. Line-ups enumerated (free; m1/lineups.py, pp-m1): 14:20 ET (six stories) and 14:36 ET (three more):
   `PP_WINDOW_H=72 python3 -B -u m1/lineups.py --story-hours 30 --story-ids <ids> --top 15 --json lineups_short.json`
   and `... --top 0 --json lineups_more.json`; outputs /home/ultron/pp_m1_out/inputs/lineups_short.json, lineups_more.json.
2. The first manifest (14:39-15:20 ET, m1/write_manifest.py from a choice JSON) was builds 176-179's line-up; the
   delivered line-up D replaced it (below).
3. The candidate clips' free checks (17:44 ET, m1/seal_manifest.resolve + m1/lineups.free_why on every candidate) wrote
   docs/m1/inputs/cand_specs.json.
4. The source windows: `python3 -B m1/tools/windows.py docs/m1/MANIFEST_TODAY.json windows.json` (15:58 ET; outputs
   docs/m1/inputs/windows_manifest.json, windows_alt.json, windows_new.json), then downloads only through the release's
   own acquisition: `python3 -B m1/tools/fetch_windows.py windows.json /home/ultron/pp_m1_out/sources [labels to force]`
   (15:59, 16:06, 17:48 ET) into /home/ultron/pp_m1_out/sources/<video>.<start>-<end>/. The delivered line-up's
   windows: XqjS9fGZz2c.191.881-196.781 (16:06), 5igJyvGw0Ws.619.608-634.328 (15:59), HlJtscjvZqc.223.260-238.920
   (build 176's own lock service, 15:28).
5. Seeding (16:10 ET; 17:51 for one more window): each window file copied into the lock service's work folder
   RUN/lock_precheck/work/<video>.<start>-<end>.9326604699a7/sources/<video>.mp4 (9326604699a7: the decoder sha then;
   a later change to the decoder's files changes it, see section 6).
6. The blind clips-alone verdict paid FIRST (the owner's order): 17:46 ET candidates A..C (A passed), 17:56:58 ET
   candidates D then C (D passed at the first ask), 18:03 ET candidate F (did not pass); results
   docs/m1/inputs/medley_first.json, medley_second.json, medley_third.json. Run in the build stage's environment:
   ENV = lean_ops.env_builder(paths(RUN), name) + PP_SPEND_CAP_USD=5.00 + PP_WINDOW_H=48 + PATH with RUN/bin first,
   then `env $ENV python3 -B <probe>`. The committed equivalent: `python3 -B m1/tools/clips_alone_first.py
   docs/m1/inputs/cand_specs.json OUT.json D:31185916,842e687c,e767562f` (answers D from its recording, unpaid).
7. The manifest, docs/m1/MANIFEST_TODAY.json (manifest sha256 39d74971a1c43af0, unchanged since pp-m1 61086cc80):
   line-up D written 17:58 ET (pp-m1 53a967686); the first closing line set per the owner's
   18:25 ruling (pp-m1 e15bb469e); title and caption rewritten in the clips'
   words 18:37 ET (pp-m1 61086cc80). The page: docs/m1/MANIFEST_TODAY.md.
8. The owner's ruling (PBX, 18:25 ET: conditional assertions are legitimate claims) implemented narrowly in
   m1/seal_manifest.py (conditional_by_ruling), pp-m1 e15bb469e; docs/m1/OWNER_RULES_2026-12-02.md.

## 3. The launches, in order (exact commands from the session log)

- build 176 | launched 15:21 ET | ceiling $1.5 | outcome INDETERMINATE at lock | counted $0.0344
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 176 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --telegram`
  Recorded: hook: no alternate left; hook: error: no verdict: outcome 'error' the source window did not download (before the lease)
- build 177 | launched 16:15 ET | ceiling $5.0 | outcome INDETERMINATE at lock | counted $0.0
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 177 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 15:53 ET: run today's re-run straight through, at most \$5.00 of reservations today" --telegram`
  Recorded: hook: no alternate left; hook: error: no verdict: outcome 'error' CeilingRefused: the spend ledger is STOPPED (1 reservation(s) of a process that ended before it settled (2116051:132f8d7a01): the cost is unknown): no paid call until the owner clears it
- build 178 | launched 16:35 ET | ceiling $4.0 | outcome HARD_REJECTED at clips | counted $0.2553
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 178 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 4.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: resume from the lock, one further override for today" --telegram`
  Recorded: the 2 replacement rounds are spent; still failing: clip_02: FAIL {"step_a_first": {"backend": "xai:grok-4.20-0309-reasoning", "fails": ["NOT_OWN_SINCERE"]}}
- build 179 | launched 17:29 ET | ceiling $5.0 | outcome HARD_REJECTED at medley | counted $0.1004
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 179 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: build 179, resume after build 178's downloader fix" --telegram`
  Recorded: clip_02: no alternate left; the blind clips-alone verdict rated ['clip_01', 'clip_02'] under 3
- build 180 | launched 17:51 ET | ceiling $5.0 | outcome HARD_REJECTED at clips | counted $0.0665
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 180 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: the new line-up, passed by the blind clips-alone verdict; continue without waiting" --telegram`
  Recorded: hook: no alternate left; hook: FAIL {"step_a_first": {"backend": "xai:grok-4.20-0309-reasoning", "fails": ["NOT_OWN_SINCERE"]}}
- build 181 | launched 17:59 ET | ceiling $5.0 | outcome HARD_REJECTED at step A, second family | counted $0.0121
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 181 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: line-up D, passed by the blind clips-alone verdict; continue without waiting" --telegram`
  Recorded: hook: no alternate left; hook: ['NOT_OWN_SINCERE']
- build 182 | launched 18:29 ET | ceiling $5.0 | outcome HARD_REJECTED at lines | counted $0.0541
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 182 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 18:25 ET: run line-up D now and deliver" --telegram`
  Recorded: fidelity of the title / caption: [{'slot': 'title', 'rule': 'VERDICT_NO', 'detail': "The video's title references bank encryption, Bitcoin's math, and slow upgrades as its topics"}]
- build 183 | launched 18:37 ET | ceiling $5.0 | outcome RENDER_FAILED at delivery | counted $0.0982
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 183 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 18:25 ET: deliver the video; the title fixed after build 182's fidelity verdict" --telegram`
- build 184 | launched 19:01 ET | ceiling $5.0 | a render of build 183's sealed pin (--pin): render exit 3 (235.8 s), delivery not run (launch record logs/b184-20261203T000114Z-m1.launch.json)
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 184 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 3600 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's orders of 2 Dec 15:53 and 18:25 ET: resume the render of the sealed pin f1a76872c37e8db4" --pin /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --telegram`
- build 185 | launched 19:08 ET | ceiling $5.0 | a render of build 183's sealed pin (--pin): render exit -9 (1300.0 s), delivery not run (launch record logs/b185-20261203T000815Z-m1.launch.json)
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 185 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 3600 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's orders of 2 Dec 15:53 and 18:25 ET: resume the render of the sealed pin f1a76872c37e8db4 (the sign-off writer's timeout fixed)" --pin /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --telegram`
- build 186 | launched 19:36 ET | ceiling $5.0 | a render of build 183's sealed pin (--pin): render exit 0 (3051.4 s), delivery exit 0 (launch record logs/b186-20261203T003640Z-m1.launch.json)
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 186 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 3600 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's orders of 2 Dec 15:53 and 18:25 ET: resume the render of the sealed pin f1a76872c37e8db4 (the cleanup cron's kill fixed)" --pin /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --telegram`
- Build 186 was launched three times at 19:34-19:36 ET: refused twice before anything started (the campaign STOPPED by
  2 failures at stage None; then "the campaign has had its 10 attempts"), each refusal fixed (section 5), then run.

## 4. What stopped each build, and the fix (in order)
- 176 (lock): the opener's window did not download (stderr discarded): the release's acquisition routes,
  m1-release 4acf8803d; per-run lock-request folder, pp-m1 1a6b95657.
- 177 (lock): the ledger STOPPED by build 176's interrupted Scribe reservation (cost unknown): settled and cleared
  (section 5); the restore now settles reservations of the processes it stops: pp-m1 ab419a627.
- 178 (clips): the builder's yt-dlp ran by name without cookies ("Sign in to confirm you're not a bot"): the private
  downloader with fresh cookies in the build stage, pp-m1 cd1941b71, then in every namespace, pp-m1
  4b443e6f7; clip 2's refused alternates removed, pp-m1 91b607f4f.
- 179 (medley): the blind clips-alone verdict rated clips 1 and 2 under 3 (no through-line): a new line-up, the verdict
  paid first (section 2).
- 180 (clips): the question opener refused by step A (NOT_OWN_SINCERE): line-up D.
- 181 (step A, second family): the conditional opener refused for its form: the owner's 18:25 ruling (section 2.8).
- 182 (lines): the fidelity verdict refused the title ("bank encryption": no clip says it): title and caption rewritten.
- 183 (render held at the voice): the spend guard read the run's own render as production: the detached launcher marks
  itself (--lean-ops), pp-m1 ee4bc0585. Build 183 SEALED the pin delivered.
- 184 (render, exit 3): the optional sign-off writer's xAI call timed out (30 s), its unknown cost stopped the ledger:
  PP_SIGNOFF_FIXED=1 (section 1); the reservation settled at its full $0.05 and the stop cleared (section 5).
- 185 (render, exit -9 after 1300.0 s): the production cleanup cron (ultron_cleanup.py, `pkill -9 -f`) matched the inline
  namespace wrapper's argv: the namespace script moved into a file (m1/launch.py in_ns_file), pp-m1
  1f65491ca; the orphaned render processes stopped by pid (section 5).
- 186: the campaign closed resumes by the wrong line (fixed, pp-m1 4d94c5e04);
  the attempt cap 10 -> 12, pp-m1 f55bda328; then rendered and delivered.

## 5. Manual interventions (every stop cleared, every process stopped), with the exact calls

- Ledger SPEND_D20261201.json: stopped 16:17 ET ("1 reservation(s) of a process that ended before it settled (2116051:132f8d7a01): the cost is unknown"); cleared 16:33 ET by "the execution owner (under PBX's order of 2 Dec 15:53 ET)", reason recorded: "dead reservation settled at its full reserved amount; cleared by the execution owner under PBX's order of 2 Dec 15:53 ET"
- Ledger SPEND_D20261201.json: stopped 18:48 ET ("a production build or render is running (pid 2867548: bash scripts/pulse_check_run.sh --pinned /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --foreground --no-telegram): production does not reserve in this ledger, so no further paid call (B1)"); cleared 18:59 ET by "the execution owner (under PBX's orders of 2 Dec 15:53 and 18:25 ET)", reason recorded: "false production reading of the m1 run's own render (pid 2867548), guard fixed in ee4bc0585; cleared by the execution owner under PBX's orders of 2 Dec 15:53 and 18:25 ET"
- Ledger SPEND_D20261201.json: stopped 19:05 ET ("the cost of a xai:grok-3-mini call is unknown after it (sign-off pinned_20261203_000203): its $0.0500 stays counted"); cleared 19:08 ET by "the execution owner (under PBX's orders of 2 Dec 15:53 and 18:25 ET: a failed component, isolate, fix, resume)", reason recorded: "the optional sign-off writer's xai:grok-3-mini call timed out (read timeout 30 s, build 184's render); its reservation settled at its full $0.05 as spent; the m1 render no longer calls that writer (PP_SIGNOFF_FIXED, m1-release 6b6...); cleared under the execution owner's standing order"
- Campaign (/home/ultron/pp_m1_out/run/attempts): stopped 16:17 ET ("2 consecutive failures at stage 'lock' (INDETERMINATE, INDETERMINATE)"); cleared 16:33 ET (the session log) by "the execution owner (under PBX's order of 2 Dec 15:53 ET)", reason recorded: "build 177 was refused by the stopped ledger, not by the lock; PBX 2 Dec 15:53 ET: the product, not a campaign"
- Campaign (/home/ultron/pp_m1_out/run/attempts): stopped 19:30 ET ("2 consecutive failures at stage None (INDETERMINATE, INDETERMINATE)"); cleared 19:36 ET (the session log) by "the execution session (under the execution owner's standing order of 2 Dec: a failed component, isolate, fix, resume; do not wait)", reason recorded: "builds 184 and 185 (resumes of the sealed pin f1a76872c37e8db4) were closed INDETERMINATE at stage None by the launcher's own bookkeeping (it looked for a line of the resume's build number; fixed in 4d94c5e04); their real ends: 184 the render held at the voice (the optional sign-off writer's xAI timeout; fixed in m1-release 7fe4ec15f), 185 the render killed by the production cleanup cron's pkill -f (fixed in 1f65491ca)"
- Campaign (/home/ultron/pp_m1_out/run/attempts): stopped 22:38 ET ("2 consecutive failures at stage 'render' (RENDER_FAILED, RENDER_FAILED)"); cleared 22:45 ET (the session log) by "the execution session (under PBX's 186b order of 2 Dec 20:42 / 20:46 ET, 'Do not ask ... continue', and the standing order: a failed component, isolate, fix, resume)", reason recorded: "build 186 was DELIVERED (Telegram 68629-68633; its outcome line still reads RENDER_FAILED from build 185's killed render, recorded in STATUS); build 187 (186b's first pass) HELD at G18 because the 6-frame opener pad re-timed every reused section by 0.167 s on the music bed: fixed in m1-release bf54d15f3 (the revision keeps the opener's 137 frames)"
- The calls (run from the worktree named; P = the day's ledger path):
  `cd pp-m1 && python3 -B -c` with `import spend_ceiling as SC` (pipeline/): `SC.settle(KEY, backend, usd, reported=False,
  role=role, path=P)` (a dead reservation settled at its full reserved amount: 16:33 ET 2116051:132f8d7a01 $0.009909
  elevenlabs_stt:scribe_v1; 19:08 ET the sign-off writer's $0.05 xai:grok-3-mini), then `SC.clear_stop(cleared_by, why,
  path=P)` (16:33, 18:59, 19:08 ET); `cd pp-m1/tests/package/lean && python3 -B -c` with `import controls as CT`:
  `CT.clear_campaign_stop("/home/ultron/pp_m1_out/run/attempts", cleared_by, why)` (16:33, 19:36 ET). Each before/after
  is in docs/m1/STATUS.md ("Stops cleared 2 Dec" and the build sections). The 19:08 ledger reason names the release fix
  as "m1-release 6b6..." (typed in error); the commit is 7fe4ec15f.
- Owner overrides recorded per build: `--owner-override "<the owner's words>"` writes
  RUN/attempts/ATTEMPT_2026-12-01.override.<build>.json (builds 177-186; the texts are in section 3's commands).
- 18:59:17 ET: the background waiter for a 21:11 ET build stopped (it launched nothing).
- 19:33 ET: build 185's orphaned render processes stopped by exact pid: `kill -TERM 2958596 2958597 2956505`, then
  `kill -KILL` on any still alive after 30 s; checked: no pulse_check_run.sh / run_fresh.py left.

## 6. Checks run before a live launch (free)
- `python3 -B m1/launch.py run <the same arguments> --dry-run` (every command printed, nothing executed; FAILs that
  only `start` creates are expected: the release copy, the ledger init, the two services, PRODUCTION_BEFORE).
- `python3 -B m1/tools/preconditions.py windows_manifest.json windows_alt.json` (the ledger not stopped and no dead
  reservation, GPU0, the lock service's decoder sha and seeded windows; it reads the 1 Dec ledger by name).
- `python3 -B -m pytest -q tests/m1` (pp-m1) and the release's suites named in each commit.
- Note: the decoder sha (lock_precheck.decoder_sha over select_passages, punctuation, pinned, sentence_law, canon,
  gpu0) changes with any edit of those files (sentence_law.py changed for 186b): seeded work folders and cached lock
  results under the old sha are not reused by a new build; pp-m1's pipeline/sentence_law.py is kept byte-identical.

## 7. The 186b revision (owner PBX, 2 Dec 20:42 and 20:46 ET)
- Preserve: `cp -a` of build 186's files into /home/ultron/pp_reference/build186_2026-12-02/, `sha256sum` of every file
  into SHA256SUMS, `chmod -R a-w`; `git tag -a build186-reference f55bda328` and `git tag -a
  build186-reference-m1-release 7fe4ec15f`.
- Code (m1-release): the opener's in point (b6eca05bb); the brand assets, the card, the outro, the gates and the
  revision path (3c19e2248); assets rebuilt by `python3 scripts/brand_2026_12.py` (brand/2026-12/ASSETS.json).
  pp-m1: 7f3f97a7a, 3f02d1d0f, 36e3e1c1a.
- The launches, exact (the same command but the build number):
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no <187|188> --manifest docs/m1/MANIFEST_TODAY.json --window-h 48
  --deadline-s 3600 --ceiling-usd 1.00 --pin /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json
  --revise-of /home/ultron/pp_reference/build186_2026-12-02/render_run/pinned_20261203_003727 --label "186b: revised (opening audio + new branding). FOR OWNER
  REVIEW (pp-m1 / m1-release). Not published anywhere." --telegram`
  - Build 187 (21:55:20 ET): HELD at G18_word_for_word (HARD), not delivered: the law's 6-frame D1 pad made the opener 4
    frames longer (5.708 -> 5.875 s), every reused section sat 0.167 s later on the music bed, and the final's decode read
    clip 1's "Mersenne was a mathematician" as "uh we're saying was mathematician" (clip 1's prepared audio byte-identical
    to 186's; its A/V alignment 8 of 8). Fix: the revision keeps the programme's timing after the opener (m1-release
    bf54d15f3: the pad sized to the frames that restore the opener's recorded 137 frames, 2 frames = 0.083 s, G17a's own
    measure 110 ms of genuine lead >= 80; pp-m1 0e2a0c12c keeps sentence_law.py identical).
  - Build 188: refused three times before anything started (22:44-22:45 ET): the campaign STOPPED by 2 failures at
    stage 'render' (186's outcome line still reading RENDER_FAILED, and 187): cleared 22:45 ET (section 5); "the campaign
    has had its 12 attempts": cap 12 -> 14, pp-m1 77e46d0ca; "spend day 2026-12-02 already had its attempt (build 187)":
    the owner's 186b words as the recorded override (RUN/attempts/ATTEMPT_2026-12-02.override.188.json, `--owner-override
    "PBX 2 Dec 2026 20:42 / 20:46 ET: 186b, the revision of build 186 ..."`). Launched 22:46:08 ET: HELD at G17_onset_tail (G17c on the opener: its 0.083 s pad put every 10 ms frame 3 ms off the source's grid: 'If' 6.9 dB, 'bitcoin.' 11.35 dB against 1.0); fixed in m1-release 31869f24c (the pad on the grid, 0.08 s; the cut that keeps none of 'lattices.', 14.38)
  - The candidate check before any further full run (the execution owner, 23:33 ET), 23:40-23:48 ET:
    `PP_WINDOW_H=48 python3 -B m1/launch.py start`; then /home/ultron/pp_m1_out/inputs/candidate_run.py (prepare_ns,
    the GPU0 Ollama's owner recorded, env_instance('render'), in_ns_file, the launcher's own Ops.do) running
    `bash -c 'cd pipeline && exec python3 replay.py <build 188's run> --candidate'` in the render namespace (m1-release
    31869f24c); then `PP_WINDOW_H=48 python3 -B m1/launch.py restore`. PASS: G3, G3b, G3c, G16, G17, G18 in both
    formats on the re-cut opener (14.38, 20 ms fade, 0.08 s = 2-frame pad, 137 frames) and 188's reused intermediates;
    402.1 s. Its record: RUN/ns/render/upper/runs/<188's run>_candidate_<stamp>/CANDIDATE_GATES.json.
  - Build 189, the one full run (the execution owner's GO, 23:55 ET): the campaign stop cleared ("187: G18 and 188: G17c,
    both causes fixed and proven by the candidate check 23:41-23:48 ET"); launched 23:54:37 ET with `--build-no 189` and
    `--owner-override "PBX 2 Dec 2026 20:42 ET: create a revised copy (186b), verify the revised outputs and deliver both
    formats to Telegram for my review; do not publish automatically"`; the render exit 0 (2568.0 s), every gate run, no
    HARD row held, attestation PASS_WITH_FLAGS (deliverable). The launcher's fidelity guard then refused: "hook: the cut
    differs in ['revision_timing']" (a record field the comparison did not list): fixed in pp-m1 f1ef2e7b7; the guard
    re-run on 189's records: `python3 -B m1/fidelity.py --plan <seal>/M1_PLAN.json --pin <seal>/MOMENTS_PIN_M1.json
    --run-dir <189's run> --against <186's run> --out <seal>/FIDELITY_b189-20261203T045439Z-m1.recheck.json` PASS; then the
    launcher's own delivery command for that run (/home/ultron/pp_m1_out/inputs/deliver189.py), 00:39 ET: Telegram
    68645-68649. No re-render.
  The render step inside the namespace: `bash scripts/pulse_check_run.sh --pinned <pin> --revise <the 186 run>
  --foreground --no-telegram` -> `python3 replay.py <the 186 run> --revise` (copy into runs/, env stage, the opener
  re-cut, prepare and layout for the opener only, render reusing clip 1 and 2's segments, their 9:16 reframes, the
  bridge visuals and stems, then every gate, the verification pack, the verdict, the attestation); the fidelity guard
  checks the plan and fidelity.against(the 186 run) into the seal folder's FIDELITY_<build id>.json.

