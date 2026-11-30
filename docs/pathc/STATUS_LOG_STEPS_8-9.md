# pp-pathc status log, steps 8-9 (moved verbatim out of STATUS.md after build 175 ended; its last line 1 was
# the READY FOR 175 line below)

READY FOR 175: send "LAUNCH 175" after 21:10 ET; the command is below; dry run 20 PASS, 3 FAIL (only what start creates); build 174's paid answer now passes the form and checks and proceeds to verification

## LAUNCH 175: after 21:10 ET tonight (the 2026-11-29 spend day's one attempt)
```
cd /home/ultron/worktrees/pp-pathc && python3 -B tests/package/lean/lean_ops.py run --build-no 175 --deadline-s 7200 --telegram
```
- The run detaches (its own session, no tty) and prints its pid and log. START and END messages go to the owner's Telegram. The ceiling is $1.50 (the default). Nothing is published.
- The launch window: from 21:10 ET tonight to 19:10 ET on 30 Nov. The 7200 s deadline must end inside the spend day.
- Admission, checked now (read-only, tests/package/lean/controls.py):
  - the 2026-11-29 spend day's attempt is free;
  - the campaign holds 1 of 7 attempts and $1.50 of $10.50 reserved, and it is not stopped;
  - a second consecutive failure at the director stage would stop the campaign (the designed control).

## The dry run (20 PASS, 3 FAIL): /home/ultron/pp_pathc_out/STEP9_dryrun_175.log
- Run at 18:32 ET at pp-pathc c315ade0b, with `run --dry-run --build-no 175 --deadline-s 7200`.
- The FAILs are only what a live `start` creates: experimental lockcheck up (pipeline_lean_lockcheck); experimental scorer up (pipeline_lean_scorer); production undisturbed since start.
- After 21:10 ET the new spend day's ledger will also read "not initialized" until `start` runs (the same kind of item).
- The START message it would send names the story "Miners quit bitcoin for AI as hash rate falls", 2 channels, the 12 h window. The fresh pool changes before 21:10.

## STEP 9 done
1. **The shapes.**
   - 1 to 3 supporting clips; two channels is the opener + 1 supporting clip from the other channel.
   - Single-channel only when no two-channel line-up passes; software decides the edition before any model is asked.
   - The 30 s floor is on the finished length; at least 2 clips unless single-channel.
   - Recorded in OWNER_REVISIONS_2026-11-29.md (STEP 9).
   - Tests: tests/pathc/test_menu_form.py, 27, with the must-fail test_must_fail_a_single_channel_shape_when_a_two_channel_plan_passes. Mutations: KILLED 7 of 7 (/home/ultron/pp_pathc_out/MUTATIONS_STEP9.txt).
2. **Told to both directors up front.**
   - The edition's shape, each opener's allowed supporting ids, R4's room (no bridge with 0-2 supporting clips), the clips' budget in seconds (lo-hi and per slot), and the menu shortest first with a running total.
   - The corrective round's P_RUNTIME line adds the form's clips total. No model call was added; a missing join is now a rule fault (F_JOIN).
   - Checked locally ($0, GPU0 under the lease, the paid side a refusing stub) on build 174's menu: the local director's corrected form passes every deterministic check (C06 + C09 + C10, 29.9 s). File: /home/ultron/pp_pathc_out/live_20261129T225827Z/REPLAY_STEP9_LOCAL.txt.
   - Three local checks ran while the prompt changed, and each rewrote that file. The 5 replies are in /home/ultron/pp_pathc_out/llm_cache.
3. **The replay** (no model, no paid call; sockets blocked): /home/ultron/pp_pathc_out/live_20261129T225827Z/REPLAY_STEP9.txt.
   - Build 174's paid answer (C01 Digital Asset News 14.0 s + C12 Simply Bitcoin 18.4 s) passes the fixed form and every deterministic check, and proceeds to verification.
   - The live path hands the lean driver 4 moments.
   - Path C's own assembly enters verification with 2 clips. They read UNMEASURED offline, so it fails closed.
   - The first replay, at f2efd6b8c, is kept beside it.
4. **Not launched.**

## What 175 will do
- With a two-channel story, the lean builder makes no medley (ruling 109: 3 channels). It runs its spotlight (ruling 90): ONE moment from the plan's clips, if one passes its gates. Only a three-channel story can become a medley.
- The lean builder and the release render still apply 12 h, 8-25 s clips and an opener that names Bitcoin.

## Tests run
- tests/pathc: 77 of 77.
- test_lean_ops + test_lean_controls + test_outcomes + test_overshoot: 92 of 92.
  - test_lean_ops had 11 failures after STEP 8: it still matched the build by proof_ledger.py and the label by LEAN BUILD. Fixed to match DRIVER and the path C label.
- The full regression has not been run since step 6. It writes into the proof caches the live build reads, so it was not run before a launch.

## Build 174 (STEP 8), as reported
FAILED: director: the local gemma3:27b's corrected form still fails F_OTHER_CHANNEL (C03 is from the opener's channel), P_RUNTIME 76.25 s (30.0-45.0), R4_ROOM; the paid fallback's form (heimdall:qwen/qwen3.8-27b) is invalid: "supporting: a list of 2 or 3 picks is required"

## What executed (build 174, 17:58:05 to 18:00:21 ET, spend day 2026-11-28)
- The launcher: `tests/package/lean/lean_ops.py run --build-no 174 --deadline-s 7200 --telegram` at pp-pathc 1437949f4, detached (pid 4100906, its own session, no tty). The dry run before it passed 19 checks; its 4 FAILs were the items only `start` creates (the ledger init, the two services, the production snapshot).
- It claimed the spend day's one attempt and sent the START message (Telegram 68511: the story, 2 channels, the 12 h window). It started the experimental lock pre-check and scorer from the pushed lean-release copy.
- The build stage, pathc/live.py, ran 112 s:
  - the fresh pool, read at 12 h: no story had 3 channels;
  - story S-466814b3ddf1cca1a399-1, "Miners quit bitcoin for AI as hash rate falls": 2 channels, 12 usable moments, 194.12 s;
  - the menu: 12 candidates, 6 opener-eligible;
  - the local director: 2 calls, under the GPU0 lease (placement on GPU0, release_all after);
  - the paid director: 1 call, answered by heimdall:qwen/qwen3.8-27b.
- There was no plan, so the lean driver never ran: no verification, no voice, no pin, no render, no delivery.
- RESTORE stopped both services and reported "PRODUCTION AS BEFORE". The END message was sent (Telegram 68512) and the attempt was closed.
- Spend: reserved $0, actual $0.0000; the day's room is $1.5000 of $1.50. Ingestion in the window: $0.0000.
- Commits are local on pp-pathc; the push is held by the order. tests/pathc: 71 of 71 pass. The full regression was not re-run after STEP 7.

## The failing stage
The director: path C's plan step inside the build stage, at 18:00:19 ET.
- The outcome line reads: HARD_REJECTED at director, "Our director's plan still broke the video's rules after one correction, so the build stopped."
- That note describes the local director. The paid director's failure was a malformed form, which path C's own build.direct classes INDETERMINATE; pathc/live.py classed it HARD_REJECTED.
- The recorded line is left as written.

## The evidence
- The launcher log: /home/ultron/pp_lean_run/logs/run_20261129T225805Z.log. The build stage's log is beside it: b174-20261129T225818Z-lean.build.log.
- The run folder: /home/ultron/pp_pathc_out/live_20261129T225827Z/. It holds PATHC_LIVE.json (both directors' replies, faults and rounds), MENU.txt, DIRECTOR_PROMPT.txt and AFTER_RUN_FEASIBILITY.txt.
- The local director:
  - round 1: F_OTHER_CHANNEL (C04, C06), P_RUNTIME 81.87 s;
  - round 2: F_OTHER_CHANNEL (C03), P_RUNTIME 76.25 s, R4_ROOM.
- The paid director answered opener C01 plus ONE supporting clip, C12. That is a shape fault ("supporting: a list of 2 or 3 picks is required"), which gets no correction.
- Measured after the run, no model (AFTER_RUN_FEASIBILITY.txt; the rebuilt menu equals the recorded one). Line-ups on this menu that pass every deterministic check:
  - 3 of 82 with 2 supporting clips;
  - 0 of 110 with 3;
  - 9 of 34 with 1.
- On the same measurement, the paid director's form (C01 Digital Asset News 14.0 s + C12 Simply Bitcoin 18.4 s, with its own closing line) passes every deterministic check.
- The records: data/builds/outcomes.jsonl (build 174) and /home/ultron/pp_lean_run/attempts/ATTEMPT_2026-11-28.json.

## What prevented recovery
- Each director gets one corrective round for a failed check. The local director used its round and still failed. A malformed shape gets no round (STEP 7: unknown ids, states or shapes are a failed plan).
- With no plan, path C hands nothing to the lean driver.
- No retry today (the owner's order), and the spend day's one attempt is used.

## Owner decision truly needed
Yes, one: may a two-channel edition's slot form carry ONE supporting clip? STEP 7 fixed "2 or 3".
- Tonight's paid answer was refused for that shape alone, and it passes every deterministic check.
- Whether it would have passed verification, the pin and the render is UNMEASURED.
- Nothing else needs the owner.
