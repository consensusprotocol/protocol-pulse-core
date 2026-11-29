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
