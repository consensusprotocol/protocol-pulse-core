FAILED: director: both corrected forms still fail P_RUNTIME (30.0-45.0 s): the paid director's (heimdall:minimax/minimax-m3.1-flash) "the corrected form still fails: P_RUNTIME: 45.24 s with every host line (estimated: measured [], estimated ['closing', 'signoff']), 30.0-45.0"; the local gemma3:27b's: 48.26 s

## What executed (build 175: launched 21:16:35 ET; the attempt ran 21:16:53 to 21:47:07 ET, spend day 2026-11-29)
- Before the launch, at 21:15 ET:
  - the dry run passed 19 checks; its 4 FAILs are only what `start` creates (the new spend day's ledger, the two services, the production snapshot): /home/ultron/pp_pathc_out/LAUNCH175_dryrun_pre.log;
  - disk had 279 GB free, no other run was going, and a story was eligible at 12 h.
- The launcher, as prepared: `tests/package/lean/lean_ops.py run --build-no 175 --deadline-s 7200 --telegram` at pp-pathc abf98f7b2. It ran detached (pid 431431, its own session, no tty).
  - It claimed the spend day's one attempt and sent START (Telegram 68519).
  - It initialized the day's ledger ($1.50 of room) and started the experimental lock pre-check and scorer from the pushed lean-release copy (0ab66236cf08). Every launch precondition passed.
- The build stage, pathc/live.py, ran 1803.5 s:
  - the fresh pool at 12 h: 129 moments, 4 stories;
  - story S-315d310d0c68592c2ada-1, "Bitcoin's longest bear market, half off highs": 3 channels (Simply Bitcoin, Altcoin Daily, Digital Asset News), 33 usable moments, 447.93 s;
  - the menu: 32 candidates, 6 opener-eligible, 1 removed (a known ad marker);
  - the edition (software, no model): 3 channels. A line-up that passes every deterministic check exists: C05 + C02 + C07 (83 tried).
  - the local director: gemma3:27b, 2 calls under the GPU0 lease, 21:17:13 to 21:17:52 ET;
  - the paid director: 2 rounds over 10 back-end calls (routing heimdall_first), 21:17:53 to 21:47:05 ET.
    - xai:grok-4.20-0309-reasoning answered round 1 (88.75 s); heimdall:minimax/minimax-m3.1-flash answered round 2 (98.19 s).
    - Before them: qwen3.8-27b and gpt-oss-20b, 2 calls each, each of 16,000 output tokens with no answer used. gemma-4-31b missed its 240 s deadline twice (its breaker opened to 22:15 ET); minimax missed once, glm once.
    - Three late answers were discarded: minimax at 298 s, glm at 421 s, gemma at 579 s.
- There was no plan, so the lean driver never ran: no verification, no voice, no pin, no render, no delivery.
- RESTORE stopped both services and reported "PRODUCTION AS BEFORE".
- END was sent (Telegram 68520):
  - HARD_REJECTED at director; reserved $0.0000, actual $0.0841, remaining $1.4159;
  - the blocker: "Our director's plan still broke the video's rules after one correction, so the build stopped."
- The attempt was closed. The campaign then stopped itself: "2 consecutive failures at stage 'director' (HARD_REJECTED, HARD_REJECTED)".
- Spend:
  - actual $0.0841 of the $1.50: xai's vendor-reported $0.0335, plus $0.0506 booked at list price for gemma's last call, which had no answer by the end;
  - still held: $0.0000;
  - Heimdall's own vendor-reported $0.0301 is shown but not capped (as designed);
  - ingestion in the window: $0.0000.
- Two records do not match the run, and both are left as written:
  - START named the story from the previous stories file ("Bitcoin enters its longest bear market yet", 4 channels, computed at 21:16:44 ET). A new file, stories_021038Z_fad7.json, landed at 21:17:02 ET, and the build read it at 21:17:03.
  - The outcome line records "dollars": 0.0, because pathc/live.py's outcome() never passes the dollars. The ledger, the END message and the attempt record say $0.0841.
- Commits are local on pp-pathc; the push is held by the order.

## The failing stage
The director: path C's plan step inside the build stage, at 21:47:05 ET.
- The outcome line: HARD_REJECTED at director, "Our director's plan still broke the video's rules after one correction, so the build stopped."

## The evidence
- The launcher log: /home/ultron/pp_lean_run/logs/run_20261130T021644Z.log. Beside it are the build stage's log (b175-20261130T021653Z-lean.build.log) and the launch record (b175-20261130T021653Z-lean.launch.json).
- The run folder: /home/ultron/pp_pathc_out/live_20261130T021703Z/. It holds PATHC_LIVE.json (both directors' replies, faults and rounds), MENU.txt and DIRECTOR_PROMPT.txt.
- What both directors were told before they picked (DIRECTOR_PROMPT.txt, item 4):
  - the sign-off takes about 5.8 s and the closing line about 4.5-7.1 s, "so YOUR CLIPS MUST TOTAL 19.8-32.1 s";
  - the menu came shortest first, with a running total.
- The four forms, with clip seconds counted as the check counts them (MENU.txt):

| form | clips | clip seconds | closing line | failed checks |
|---|---|---|---|---|
| local, round 1 | C06 + C02 + C04 + C16 | 45.27 | 10 words | F_OTHER_CHANNEL (C16 is from the opener's channel); P_RUNTIME 61.31 s |
| local, round 2 | C06 + C02 + C04 | 37.13 | 10 words | P_RUNTIME 48.26 s |
| paid, round 1 (xai grok) | C06 + C02 + C05 | 34.17 | 11 words | P_RUNTIME 45.73 s |
| paid, round 2 (heimdall minimax) | C05 + C16 + C02 | 32.81 | 13 words | P_RUNTIME 45.24 s |

- Every form's clips ran over the stated 32.1 s; the last one by 0.71 s. In both paid rounds, P_RUNTIME was the only check that failed.
- The paid calls:
  - the ledger, /home/ultron/pp_spend/SPEND_D20261129.json: 10 calls, by back-end;
  - docs/audits/parallel/pp-selectid_HEIMDALL_DEADLINES.jsonl: this run's 8 lines (4 missed deadlines, 3 late answers, gemma's breaker);
  - the two answers: tests/package/fixtures/replies/83/837fd941ae8c6de9a1d2b7d36f062343fdaadc32c5f1b7275990ced7820384a1.json and tests/package/fixtures/replies/85/857798308fa6bc5cba48404ddb4a20fcaac1c88d5d373faa099b72d507bdcaa3.json.
- The records: data/builds/outcomes.jsonl (build 175), /home/ultron/pp_lean_run/attempts/ATTEMPT_2026-11-29.json, and CAMPAIGN.json beside it (the stop).

## What prevented recovery
- Each director gets ONE corrective round (STEP 7). Both used it, and both second forms still failed P_RUNTIME. The corrective message named the check, the form's clip total and the budget.
- With no plan, path C hands nothing to the lean driver. Software's passing line-up only shows that a plan can exist: path C builds only from a director's plan.
- No retry (the order). The spend day's one attempt is used, and the campaign is stopped.

## Owner decision truly needed
Yes, one:
- The campaign is STOPPED by its own control (2 consecutive failures at the director stage). Only the owner can clear that stop (controls.clear_campaign_stop), and no attempt can start before then.
- The facts for that decision:
  - both nights failed at the director;
  - tonight the paid director's last form failed only P_RUNTIME, by 0.24 s;
  - whether it would pass verification, the pin and the render is UNMEASURED.
