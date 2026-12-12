BLOCKED: NEXT 20:30 ET the free checks, 21:10 ET the banker buys the two openers (banker.py once), then the chain starts attempt 14 (build 214) without R4; BLOCKS: no bank line-up until those openers are banked; RISK: the render re-asks ruling 162 (1)'s out edge on its own decode and that answer can flip (1 of 3 identical re-asks did); the seal now asks it three times (7633e4fc7), which narrows the risk but cannot remove it; acceptance 0 of 3, 13 of 30
<!-- BANKER:BEGIN (m1/tools/banker.py rewrites this section once an hour: the execution owner's order of 11 Dec 2026 12:55 ET, R1) -->
## THE BANKER (R1: m1/tools/banker.py in tmux pipeline_pp_bank; this section written 18:37 ET)
- THE MONEY, spend day D20261210: the bank $1.2211 of its $1.20, keeping $0.40 of the day's room (the execution owner, 14:30 ET: for the rest of spend day D20261210 the floor is $0.40 (a bank-route seal, pair checks and a closing line's voice); the banker spends the rest now (about $0.95) on the line-ups that can become entirely banked; counted from 11:15 ET ($0.2313 spent since), at most the day's $1.20).
- THE STOCK inside 48 h: 3 openers, 12 supports on 7 channels (target 4 / 12 / 6): SHORT: openers 3 of 4.
- THE LAST PASS (2026-12-11T23:18:09+00:00): free pass: the day's ledger is stopped: {'why': 'a xai_vision:grok-4.7 call billed $0.2105, above its $0.1792 reservation (visual_check); the overshoot policy: $0.0313 is 17.5% of its $0.1792 reservation (at most 15%); $0.0313 is above $0.03', 'at': '2026-12-11T21:38:07Z', 'key': '3995077:1987149e65'}
- Passes since the banker started: 8 (2 paid). Next pass about 18:38 ET.
<!-- BANKER:END -->

## THE OUT-EDGE CHECK ANSWERED DIFFERENTLY ON THE SAME CUT (the execution owner's order of 19:50 ET, item 1; written 19:44 ET)
- (a) YES, A REAL LAUNCHED RUN RE-ASKS. The render's cut stage (m1-release pipeline/run_fresh.py check_out_edges -> out_edges -> owner_rules.out_edge) asks the question itself. It serves a stored answer only from its OWN cache, data/out_edge/answers under the release's tree (PP_OUT_EDGE_CACHE), keyed by owner_rules.answer_key: the exact prompt (the clip's words read from the RENDER's own decode between the selection lock's i0..i1, two sentences before, three after) PLUS the cut's coordinates (video, i0, i1, transcript sha256, cut_in, cut_out). The seal's answers never reach it: the builder (pp-m1 pipeline/out_edge.py) keeps them in the seal's own OUT_EDGE_CACHE.json, keyed by moment, span, rules sha and texts. It also asks on DIFFERENT TEXT, the pool's punctuated words ("There's been proposals already. ... We're going to get an official one in about a month or so.") where the render reads its own decode of the window ("...post -quantum threat, there's been proposals already ... we're going to get an official one in about a month or so. uh again, not not an official roadmap..."). In an m1 launch that cache is the namespace's data/ overlay: production's data/out_edge/answers (empty) read through, plus RUN/ns/render/upper/data/out_edge/answers (6 answers, from earlier m1 renders). The proof render's re-ask happened because its scratch namespace lacked the m1 run's 6 answers: in a real launch, build 211's own three cuts would have been served from cache. BUT EVERY NEW LINE-UP's CUTS (tonight's) ARE NOT IN ANY CACHE, SO A REAL LAUNCH ASKS THEM AGAIN. Build 211's own real render did so (its verdict wording differs from the seal's).
- (b) THE MODEL: Heimdall gateway qwen/qwen3.8-27b, temperature 0, seed 7, reasoning effort low, max_tokens 2000. At the render that is owner_rules.HeimdallText; at the seal it is the builder's providers.Router role "out_edge" = heimdall:qwen/qwen3.8-27b@low (model_providers.json: temperature 0, min_out 2000, effort low), seed 7. FLIPS ON AN IDENTICAL INPUT IN OUR RECORDS:
  - The renders (every PROVENANCE out_edge entry and every cache, by answer_key): 3 keys were asked live twice (build 211's hook, clip_01 and clip_02: by build 211's render at 07:27 ET and by the proof render at 18:53 ET), and 1 of the 3 answered differently: clip_02, complete, then NOT complete.
  - The seal's side: 110 recorded replies on 97 distinct prompts, all seed 7. 13 prompts appear twice (most likely the same answer kept in two worktrees' fixtures) and none differs.
  - So: 1 flip in 16 repeated identical inputs, all of them on Heimdall at temperature 0 with the same seed. The gateway is not deterministic.
- (c) SO A SEALED LINE-UP CAN DIE AT THE RENDER ON A COIN FLIP: a borderline ending (clip_02's next sentence qualifies "an official one") can pass the seal and be held at the render's cut stage, which ends the attempt there (HOLD: RENDER).
- THE FIX, IN pp-m1 ONLY (the order's smallest change; DONE 19:47 ET, 7633e4fc7): the m1 seal (and the bank, which runs the seal's own checks) asks the out edge THREE times (seeds 7, 11, 13: seed 7 is the render's own; each seed is its own record key, so each is a real ask) and keeps a cut only if all three say complete. A split is recorded with its votes and the clip is not sealed. The cache key carries the votes, so no single-ask answer of today is ever reused. Other callers keep one ask (the lean builds and their tests unchanged). Tests: tests/m1/test_m1_out_edge_votes.py (7: three completes seal it, each seed a real ask, the three-ask answer kept; any split refused with its votes, never extended; three not-completes as before; a one-ask answer never stands for three; one unanswered ask is UNVERIFIED, never cached, and stops the asking; every other caller asks once; the m1 seal passes three). Mutations 6 of 6 killed (one seed; any-complete-wins; no votes in the key; the seal passing one; the split branch removed; an unanswered ask skipped). Suites: tests/m1 446, the lock suites 54, the out-edge suites 45, tests/providers 50: rc 0. Tonight's seals re-ask every clip's out edge three times (Heimdall, free; about three times the seconds of that check), the bank's clips included (their one-ask answers are not reused).
- WHAT IT CANNOT DO: the render still asks again, on its own decode's text (above), so a cut all three seal asks call complete can still, rarely, be called NOT complete at the render. Removing that needs m1-release (the render reading the seal's sealed answer, or asking three times itself), and per the order it is NOT touched tonight. TONIGHT'S ATTEMPT RUNS WITH THAT RISK, stated on line 1.


## THE EXECUTION OWNER'S ORDER OF 18:50 ET: R4's PROOF ONCE MORE, THE OVERSHOOT (written 18:58 ET)
- THE PROOF RENDER, ONCE MORE (seeder v2: run_fresh paused the moment its run folder exists, build 211's inputs copied to their final names with no rename, then resumed; proven on a throwaway mount at 18:12 ET):
  - 18:44 and 18:50 ET: two preflight HOLDs, run_fresh never started. At 18:44 a foreign Ollama model (qwen3-coder:30b, not this run's) sat on GPU0 (the preflight unloaded it), and my seeder's argument "run_fresh.py" tripped the preflight's own no_other_run (pgrep). At 18:50 the 18:44 start's seeder was still polling (it waited 900 s for a run folder that never came) and tripped the same check. Fixed: the seeder takes a pattern that is no process's name, and it stops when its run script ends; every leftover was killed first.
  - 18:52-18:54 ET, THE RENDER: the preflight passed; the inputs were seeded cleanly (seed.log "ok=1"); the pinned stage took the three sources from cache (3.0 s) and placed exactly build 211's cut points (hook 14.34-24.2, clip_01 14.81-26.94, clip_02 14.89-34.72). Then HOLD at the CUT stage (43.5 s), on ruling 162 (1)'s HARD out-edge check (heimdall qwen3.8-27b): hook and clip_01 complete, clip_02 "NOT complete: The speaker says 'an official one' and immediately qualifies it ... 'not an official roadmap from Bitcoin Core per se, but from various developers,' which is a direct clarification of the same thought". Build 211's own render said of the same ending "complete ... the following sentence merely clarifies what 'official' means", as the seal had. So the check's answer on this borderline ending changed between asks; the layout, render, gates and verify stages (R4's code) never ran.
  - NOTHING LANDS. Not repeated without the execution owner's word (the order said once more). ONE more render would need its start by about 19:35 ET to land with its suites by 20:50 ET; the same verdict can flip again, and nothing in the release lets a proof reuse a recorded verdict.
  - ALSO A RISK FOR TONIGHT'S RENDER, R4 or not: the render asks the out edge again after the seal, and a borderline ending can hold it at the cut stage.
- THE OVERSHOOT THAT STOPPED D20261210 (what the rule measured): the call was the bank pass's visual check (role visual_check, xai_vision:grok-4.7, 16:38 ET, ledger key 3995077:1987149e65): 3,537 input and 34,194 output tokens. Its reserve was $0.179164: RULING 130 (3)'s fraction 0.6 of the guard's list bound $0.2986 (1.25 x list price on the prompt's reserved tokens and the output cap). The vendor's own figure (xAI's reported cost) was $0.21051, 70.5 % of the bound and $0.0313 (17.5 %) over the reserve. The overshoot policy books at most 15 % and at most $0.03 over, so the ledger stopped. The bound is in list dollars on CAPPED tokens, while the bill is the vendor's dollars on ALL tokens, reasoning included, which max_tokens does not cap.
- COULD TONIGHT'S BANKER TRIP IT AGAIN: at 0.6, YES. Of the 95 recorded vision calls with the vendor's cost, two passed 0.6 of the bound ($0.1942 on 3 Dec, booked 8.3 % over; $0.21051 today), and the largest bills grow (28,400 output tokens on 16 Nov, 31,337 on 3 Dec, 34,194 today). At 0.6, any visual check past about 33,500 output tokens stops the day. CORRECTED (2dc6233a5): the xai_vision reserve is its whole list bound (reserve_list_fraction 1.0, the data in its "why"). The largest recorded bill then leaves $0.0881, and a stop needs about 53,000 output tokens. Test tests/providers/test_providers.py test_every_vendor_reported_vision_cost_fits_its_reserve: every recorded vision bill fits the reserve the guard really holds; it fails at 0.6 on exactly the 16:38 ET call (its recomputed reserve $0.1791636 equals the ledger's $0.179164); mutation back to 0.6 killed. tests/providers 50, tests/m1 439, the lock suites 54: all pass. The cost: a vision call holds $0.30 instead of $0.18 while it runs (released when it settles).
- IF THE OWNER CLEARS THE STOP BEFORE 21:10 ET: today's room is $5.00 - $4.6211 = $0.3789, already under the $0.40 floor, so nothing is left above it: no same-day purchase and no same-day attempt unless the floor itself is changed. The openers wait for the new day at 21:10 ET as planned.


## R4's WHOLE-PATH PROOF (the execution owner's order of 17:50 ET, item 1): NOT PASSED, NOTHING LANDS, TONIGHT WITHOUT R4 (written 18:11 ET)
- WHAT RAN: build 210's sealed pin through m1-release-r4 at 227c2660a (a fresh shared clone, /home/ultron/pp_m1_out/r4_proof_20261211/run/release), by the release's own `scripts/pulse_check_run.sh --pinned ... --foreground --no-telegram`, in a scratch namespace made by the launcher's own helpers (m1/launch.py in_ns_file, env_instance; PP_WINDOW_H 72 and PP_SIGNOFF_FIXED as build 211), the m1 run lock held. No launcher, no campaign record, no attempt, no Telegram, no ledger line; build 211's run folder and build 210's seal folder only read. PAID: $0.00 (stated first: the render path's one paid call is the ElevenLabs sign-off, 103 characters at $0.00 by the code's own voice rate, and the day's ledger is stopped anyway; the rest is Heimdall and the local GPU). The record: /home/ultron/pp_m1_out/r4_proof_20261211 (r4_proof.py, PLAN.json, PROOF*.json, render*.log, seed*.log, probe.log).
- THE INPUTS: build 211's own source windows, transcripts and sign-off stem (byte-identical copies) were to sit in the new run's own cache folders, where the release itself reuses them, so that any difference would be R4's code.
- THREE STARTS, ONE RENDER, ALL BEFORE ANY R4 CODE:
  1. 17:57 ET: the preflight HOLD "git: the branch has no upstream": my scratch copy lacked two of lean_ops.release_copy_cmds' steps (the origin ref, the upstream). run_fresh never started.
  2. 18:01 ET: the preflight HOLD "yt_dlp": YouTube's bot check refused the preflight's own 60 s metadata probe. run_fresh never started. The same probe by the same downloader answered at 18:03 ET (14 s) and the render started at once.
  3. 18:03-18:06 ET, THE RENDER: HOLD at its pinned stage after 171 s: "OSError: [Errno 116] Stale file handle: sources/Kqc2cptD07w.mp4.retry.mp4 -> sources/Kqc2cptD07w.mp4" and "FileNotFoundError: sources/EBP-lyQUSTk.mp4". THE CAUSE IS MY SEEDER: it copied build 211's inputs into the new run folder inside the namespace and renamed them into place, and every rename returned "Stale file handle" in that overlay mount (the files are on disk, byte-identical to 211's). For the rest of that mount those names stayed stale: the release did not see the seeded Kqc2cptD07w.mp4, fetched it itself ("the window did not download ... the whole source"; 23,947,830 bytes, the size of 211's) and its own rename into that name failed the same way; EBP-lyQUSTk.mp4 was not visible at all. The layout, render, gates and verify stages (where R4's code is) never ran.
- NOT REPEATED (the order: "One render only; do not repeat a failed one tonight"): nothing lands. m1-release stays at f43d09c6c, no tag was made, pp-m1-r4-visual is not merged; the R4 branches are as they were (renderer 227c2660a, visual check 3d4698a99).
- TONIGHT'S RENDERS ARE NOT AFFECTED (free probes, 18:07-18:10 ET): a rename works in a fresh mount of the same scratch namespace, in the held run's own sources folder after a re-mount, and in the LAUNCHER's own render namespace (RUN /home/ultron/pp_m1_out/run, under the run lock; the probe folder removed; build 211's folder untouched). The fault is renaming into a live overlay mount from a second process, which only my seeder did; the launcher's renders never seed.
- FOR THE EXECUTION OWNER'S DECISION: ONE corrected render (plain copies into place with no rename, or only the sign-off stem while the release fetches its own windows: today's fetch of Kqc2cptD07w matched 211's file size exactly), about 50 minutes, $0.00, tonight before 20:45 ET or tomorrow outside the attempts. I do not run it without your word.

## WHY THE BANK MAKES NO LINE-UP, IN NUMBERS (the 17:50 ET order, item 2; free; written 18:11 ET; the full table: docs/m1/bank/WHY_NO_LINEUP_20261211.md)
- 19 BANKED, none expired. 3 are build 211's (delivered: 2ad87158, 365a9543, 63d4eb7f); 1 dies within the hour (02c91d97 CNBC: time-sensitive words past 24 h at the render's clock).
- OPENERS BANKED (4): 2ad87158 (Swan Bitcoin; delivered); 16c571e2 (Simply Bitcoin, 5.08 s, in the 48/72 h pool, story "Quantum and AI fear rattles Bitcoin"); 6a88cc67 (Simply Bitcoin, 5.36 s, 48/72 h, "Post-quantum upgrade sparks fork debate"); 6d661f9d (Simply Bitcoin, 11.74 s, 24/48/72 h, "Ledger security vulnerability affects Taproot"). Each passes the free rules as an opener and opens NO enumerated line-up at any window: its own story holds no two clips on two other channels that reach the 36.7 s floor with it (6a88cc67: at most 35.36 s, 1.34 s short; 6d661f9d: 27.7 s; 16c571e2: 12.86 s), and the cross-story relation ties no banked support to any of them.
- SUPPORTS BANKED, per channel (window / story in the table): Bankless 4 (fddcc241, 7953b53f, 71c2b977 in every window; 365a9543 delivered); Simply Bitcoin 6 (the three openers; 2ffac6dd at 72 h only; 63d4eb7f delivered); Swan Bitcoin 2 (c1de0bd4 in no story of any window; 2ad87158 delivered); Natalie Brunell 2 (4e938cdd at 48/72 h; 2871d5b8 in no story); Bitcoin Mechanic 1 (08f43452); CoinTelegraph 1 (cb196074); CNBC 1 (02c91d97, dying); The Bitcoin Layer 1 (f6fb608c); Altcoin Daily 1 (d74a9a0b, in no story); TFTC 1 (7a8ea45f, in no story).
- From the bank's side, all 612 combinations of a banked opener with two banked supports at each window fail the same story or the cross-story relation AND the opener rule (and at 24 h most also fail the window).
- THE FIVE NEAREST WOULD-BE LINE-UPS (from the enumeration: 44 line-ups at each window hold both supports banked, fddcc241 Bankless + cb196074 CoinTelegraph, story "AI cryptography breakthrough fears shake Bitcoin security"). EACH LACKS ONE THING, ITS OPENER BANKED:
  1. d306d926 (Simply Bitcoin) + fddcc241 + cb196074, 48.74 s: the opener never asked.
  2. 19a893db (Swan Bitcoin) + fddcc241 + cb196074, 47.5 s: the opener never asked.
  3. 5415a293 (What Bitcoin Did) + the two, 45.72 s: a crop-skipped channel, needs R4.
  4. 90b554b7 (Yahoo Finance) + the two, 41.62 s: crop-skipped, needs R4.
  5. a4c26442 (Yahoo Finance) + the two, 38.64 s: crop-skipped, needs R4.
  Not a third channel, not the 36.7 s floor, not the story relation, not a delivered clip, not an alternate.
- WHAT THE BANKER BUYS NEXT: 19a893db (published 16:04 ET today, 16.98 s) and d306d926 (12:57 ET today, 18.22 s), in both roles. They are already first and fifth on its own target list (its 17:37 ET pass: bank_targets, closest to whole first). Today nothing can be bought: the day's ledger is stopped and its room ($0.3789) is under the $0.40 floor. From 21:10 ET they come from the new day's $1.20 (about $0.30 an opener, the visual check's xai_vision call the largest part), by `banker.py once --cands /home/ultron/pp_m1_out/inputs/attempt14_prep/cands_two_openers.json` before the chain's launch, so that attempt 14 meets two whole bank line-ups.
- THE ALTERNATE: not today's missing thing, but the next one the moment a bank line-up exists (the bank holds no alternate for these slots). The code did NOT already do it: editor.ranked_candidates and episode.choice_of refused a bank line-up without slot-by-slot alternates, as on the walk. MADE SO (44f4d9787): both take need_alternates (default True: the walk unchanged); the bank route passes False, so a refused pair check moves on to the next bank line-up. Test: with only the picks banked, the line-up is screened and sealed with no alternate, and the walk still shows nothing (tests/m1/test_m1_bank_route.py: 11 passed; 4 of 4 mutations killed). Three older bank-route tests now bank only what their point needs (with every alternate banked too, the route rightly moves on to those line-ups first).

## THE WORD PASS SINCE 14:39 ET: production's own fix (the second session, pipeline_pp_m1b; noted 15:02 ET)
- The second session (the 12:55 ET order gave it the production downloader) landed the code fix in production as
  local commit a8a7fba11 at 14:35 ET:
  - "HTTP Error 403" is in the worker's block guard, and the control check downloads media, so a platform 403 writes
    no row and is retried;
  - the store resolves yt-dlp through PP_YTDLP.
- It restarted the worker at 14:39 ET as PID 2559874, with no shim on its PATH. My operational fix of 12:51 ET (the
  shim, PID 1414336) is superseded; its record and rollback stay in /home/ultron/pp_wordpass_bin/ROLLBACK.md.
- Not mine to touch: I change nothing there.

## THE WORD PASS, REPAIRED ON ULTRON (the execution owner's order of 12:45 ET, with the owner's word; written 13:25 ET)
- WHAT CHANGED IN PRODUCTION'S OPERATION (and nothing else):
  1. THE WORKER'S yt-dlp, BY PATH ONLY. The word-pass worker (production pipeline/word_pass_worker.py, tmux
     pipeline_pp_wordpass:2, pane %125) now runs with PATH starting /home/ultron/pp_wordpass_bin, whose `yt-dlp` is a
     shim. The shim runs:
     - yt-dlp 2026.12.6 (pp-m1's private venv, Python 3.12) with deno;
     - WITHOUT cookies first: up to 3 calls, 15 s apart;
     - then ONE call with the worker's own arguments unchanged, its --cookies included (the cookie file is never copied);
     - paced through the lock pp-m1 and pp-ingest share (4 s between call starts);
     - each yt-dlp tied to the shim (setpriv --pdeathsig), so the worker's timeouts still stop a download.
     - Every call is logged in /home/ultron/pp_wordpass_bin/calls.log.
     - NOT done: proxies, IP rotation, token generators, anything built to defeat the bot check.
  2. THE REFUSED ROWS. data/editorial/moments/word_pass.jsonl was copied to word_pass.jsonl.backup_20261211_1250ET
     (sha256 0b7978ac...e174, identical). Then the 223 rows whose error is an acquisition failure with "HTTP Error 403",
     written since 03:00 ET, were MOVED to word_pass.jsonl.requeued_20261211 (nothing deleted).
     - Counts: 15,548 rows before; 15,325 after plus 223 moved. The two files rebuild the original byte for byte.
     - All 223 moments were inside the worker's 12 h age rule (the oldest 6.2 h).
     - No moved moment holds another row.
     - Videos: Jack Mallers 4rRqSX8-TR4 100, Bankless h2Aq8jsx0ak 50, 6dYeNShEHDc 33, 3FouI-Xj4tE 18, FTJ9gBxdF4A 10,
       -0C2qjngZ0A 8, 4EELj02WhMY 3, Pr8fe0fBR6k 1.
  - NO PRODUCTION CODE FILE WAS EDITED. Production's git status shows only the other sessions' three files, as before.
- HOW IT WAS DONE:
  - 12:47-12:48 ET: proved by hand through production's own transcript_store._ytdlp (the worker's exact argument lists,
    its --cookies included; only the audio's -o folder was a scratch one):
    - the meta -J, the control probe and the audio of 4rRqSX8-TR4 all exited 0 on the first call without cookies;
    - the audio: 72,037,709 bytes, AAC, 4454.3 s (the video's 4454 s); a window decodes;
    - the file was then removed.
  - 12:49:28 ET: SIGTERM to the old worker (PID 3119100, running since 23 Nov) during its 900 s sleep, with no child.
  - 12:50 ET: the rows moved (above).
  - 12:51:46 ET: restarted in the same pane with `tmux respawn-pane` and its own start command plus the PATH entry.
    - New PID 1414336; CUDA_VISIBLE_DEVICES=1; the same `tee -a logs/word_pass_worker.log`. Down 2 min 18 s.
    - Keys typed into the pane's shell did not run: its tty was left in -icanon -echo, so Enter arrived as a CR. No
      newline was ever sent (it would have run with a stray CR in tee's file name).
  - THE RECORD AND THE EXACT ROLLBACK: /home/ultron/pp_wordpass_bin/ROLLBACK.md.
- ROLLBACK: restart without the PATH entry:
  `tmux respawn-pane -k -t %125 'cd /home/ultron/protocol_pulse && PATH=/home/ultron/.local/bin:/home/ultron/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin CUDA_VISIBLE_DEVICES=1 python3 pipeline/word_pass_worker.py 2>&1 | tee -a logs/word_pass_worker.log; exec sh'`
  - Do it while the worker sleeps after a "cycle done". The original PATH is spelled out because tmux's own lacks
    ~/.local/bin.
  - The moved rows stay in the side file. To put them back, merge them; never copy the backup over (rows written
    since 12:50 would be lost).
- THE PROOF (item 3):
  - Two cycles watched:
    - 12:51-13:00 ET: 120 picked, 120 written, 108 sentence-ready, 0 failed;
    - 13:00-13:22 ET: 117 picked, 117 written, 110 sentence-ready, 0 failed.
  - Then 0 picked: every moment worked. 218 sentence-ready rows; the first since 02:47 ET.
  - The shim: 20 calls, 17 on the first call; 3 needed a second call; the cookies were never needed.
  - THE POOL TAKES THEM (13:04 ET read): 354 cuts from the re-queued videos.
    - What Bitcoin Did (Jack Mallers): 155 cuts, 40 can open, 48 can play, 46 in a story.
    - Stacker News: 30 cuts, 20 in a story.
    - Scott Melker 100, Bitcoin Magazine 30, CoinTelegraph 23 (in no story yet).
  - THE EPISODE'S DRY ENUMERATION changed at 24 h: 21 -> 36 line-ups (13:00 ET). At 12 h still 0 (no story yet).
  - THE SHORT LIST is still EMPTY. Every 24 h line-up holds a clip refused on record: Altcoin Daily 1f90addd and
    6c251094, Bitcoin Mechanic d8cccd2e / 33968e76 / a93b67a6, Natalie Brunell 0995fea4, ...
  - So no never-asked clip of a short-listed line-up exists to bank ($0 spent for item 3).
  - What Bitcoin Did and Scott Melker are on the crop-refused skip list until R4 (the 9:16 zoom) is built.
- THE TWO CODE FIXES THAT REMAIN TO BE ORDERED IN PRODUCTION (not ours; the second session, pipeline_pp_m1b, takes
  the production downloader):
  1. A YouTube 403 counted as the platform's failure (its control check), so it is retried. Today word_pass_worker
     writes it as the moment's own failure and passed_ids never works it again; its block guard knows only the
     sign-in wording.
  2. The shared ~/.local/bin/yt-dlp 2026.08.19 on Python 3.10 has no JavaScript runtime. It also serves production's
     transcript_ingest cron, which hits the same refusals.

## R6, THE THREE-HOUR CLOCK: WHERE BUILD 211's 48 MINUTES WENT, AND WHAT WOULD CUT THEM (free analysis; no change tonight; written 13:40 ET)
- The render took 47.8 min (2867 s, 07:26:54-08:14:41 ET). The whole launch took 48.3 min.
  - Times come from the run's own status.json, the render log ("Render time: 83s" / "97s"; gates "Elapsed: 229.8s" /
    "208.4s") and the run folder's file times.
- WHERE IT WENT:
  - the credits card, drawn twice (16:9 6.4 min, then 9:16 6.5 min): 12.9 min;
  - the gates: 14.4 min (16:9 3.8, 9:16 3.5, the paired G11/G14/G15/G20 2.3, G8 run again 1.2, G4 run again 2.0,
    G16-G19 1.6);
  - verify: 7.7 min (frame grabs and sheets, and about 26 vision calls made one after another);
  - the rest:
    - prepare 2.9 min;
    - the two renders 3.1 min;
    - source downloads 2.0 min (one after another);
    - layout 1.3 min;
    - transcripts 0.7 min;
    - review 0.6 min;
    - validate and cut 0.5 min;
    - Telegram 0.3 min.
- WHAT WOULD CUT IT:
  1. The credits card, about 6.4-12.9 min:
     - draw both formats at once (saves 6.4 min);
     - reuse the card when the channels and sign-off are the same (saves 12.9 min on a resume);
     - draw only what changes (the renderer blends about 8 full-frame layers a frame in PIL, about 2 s a frame).
  2. About 330 single-frame grabs, each its own ffmpeg: about 7-9 min. Decode each file once and cache the frames;
     drop the repeated runs (G10 grabs G8's frames; G8 and G4 run twice).
  3. The verify stage's vision calls, one at a time: about 3.5-4 min if run in parallel and started while the gates run.
  4. The two formats' gate runs, one after the other: about 2.5-3.5 min if run together.
  5. Downloads in parallel, cached by video and window: about 1.3-2 min. Build 210 had already downloaded two of 211's
     three windows, byte for byte.
- A fresh render could take about 27-30 min, and a resume of the same pin about 20 min. Builds 186-189 took 2507-3051 s;
  the credits card cost the same 12 min then.
- FROM NOW, every run's STATUS entry gives its elapsed minutes by stage (the line-ups, the screen, the pair checks and
  the words, the seal, the render, the gates, Telegram), read from its own records.

## AN OUTSIDE CHECK OF R1-R3 (the owner's audit-first law): WHAT IT WOULD COST, BEFORE ANYTHING RUNS (written 13:40 ET)
- R1-R3 are committed: 685632e44, c0eadc906, e5d5bd510 (with 75623b4e8 and 9dd19ab08). The m1/ diff is 1,393 lines
  across 11 files, about 89 KB (about 22,000 tokens).
- utils/cross_llm_audit.py as written:
  - It sends each changed file WHOLE, line-numbered (up to 20 files), not the diff: about 375 KB, about 94,000-104,000
    tokens a call with the law text.
  - Each of its two cycles asks Gemini 2.5 Pro, GPT-4o and Grok 3 in parallel, then a synthesis.
  - At list prices, about $0.17 + $0.30 + $0.41 + $0.05 a cycle: ABOUT $1.80-2.00 FOR BOTH CYCLES. Sending only the
    diff, about $0.50.
  - GPT-4o's 128k and Grok 3's 131k context leave little room at 104k: an answer could be cut short.
- WHICH LEDGER: none of ours.
  - It calls the vendors' SDKs directly, not through the router, so nothing books on the day's capped ledger
    (/home/ultron/pp_spend).
  - Grok goes through production's core/services/xai_gateway.py, whose own daily budget file is data/xai_budget.json
    ($1.00 a day by default, with XAI_AUDIT_API_KEY).
  - Gemini and GPT-4o land only on the vendor accounts.
  - ITS SYNTHESIS CALLS THE ANTHROPIC API (claude-sonnet-4-6), which the standing order keeps unused. As written it
    cannot run without that step being changed or ordered.
  - R1-R3 is not one of its features yet (its FEATURE_MAP).
- THE ALTERNATIVE we have used under the spend freeze: the same two cycles on Heimdall's in-house models (gpt-oss,
  qwen, gemma), $0.00 on the capped ledger (booked as in-house, uncapped).
- Nothing has run. YOURS TO DECIDE.

## THE OWNER'S VERDICT ON BUILD 211 (PBX 12:54 ET; the order of 13:00 ET)
- OWNER VERDICT: APPROVED QUALITY; the hand route; not counted. Recorded in ACCEPTANCE and in the editorial record
  docs/m1/editorial/GOLD_EXAMPLES.json, as the second gold example beside 186b.
- His one wish, a brief closing voice line, is R3's amendment 1. Build 211b follows R3 if the day's room allows.

## R3's PROOF ON BUILD 211's LINE-UP, STATED BEFORE IT PAYS (the order of 13:00 ET, amendment 1; written 13:30 ET)
- What runs: m1/writer.py on 211's three clips (Swan 2ad87158, Bankless 365a9543, Simply Bitcoin 63d4eb7f).
  - The clips' words are taken from build 208's recorded value prompts, so 211b's seal can reuse every verdict.
  - Round 1: the writer (gpt-6.1-sol) writes at least 5 closing lines of 8-16 words; the value check (unchanged:
    Grok 4.20, off the writer's vendor) judges each.
  - Round 2, only if none passes: a rewrite shown each refused line with the judge's reason.
- Cost, at most:
  - the writer, 2 calls: about $0.05-0.20 reported, each reserving up to its list bound first;
  - the value check, 10 calls at about $0.007 reported each.
  - So under $0.35 on the day's ledger. The day $3.2891 of $5.00; the banker's $0.45 stays its own.

## R3's PROOF ON BUILD 211's LINE-UP: THE CANDIDATES AND THE VERDICTS (13:30-13:32 ET, $0.1109 on the day's ledger)
- The writer: openai:gpt-6.1-sol, round 1, 101 s. It LANDED: 3 of its 5 candidates passed the value check (Grok 4.20,
  unchanged), so no rewrite round was needed. Its words record:
  /home/ultron/pp_m1_out/inputs/hand_20261211/r3_proof/WORDS_211.json.
- Each candidate and the value check's verdict:
  - [refused] "When the official proposal arrives, check what choosing not to upgrade means for spending." (14 words): adds yes, no_restate yes, missed no, short yes. The judge: "The line adds a specific call to action about checking spending implications that the clips do not state while staying concise and avoiding direct restatement."
  - [PASSED] "For long-term storage, read the proposal through the lens of leaving your bitcoin alone." (14 words): adds yes, no_restate yes, missed yes, short yes. The judge: "The line offers a distinct recommendation on interpreting the proposal for long-term holders that builds on but does not restate the clips."
  - [PASSED] "Watch whether the official proposal preserves the choice described here, not just quantum protection." (14 words): adds yes, no_restate yes, missed yes, short yes. The judge: "The line adds a unique call to monitor future proposals for optionality beyond what the clips state while avoiding any direct restatement or summary of them."
  - [refused] "Distinguish the option being discussed from the details of the official proposal still to come." (15 words): adds yes, no_restate yes, missed no, short yes. The judge: "The line directs distinguishing current options from future proposals which the clips do not explicitly state while avoiding any restatement and staying under 20 words but would not be clearly missed if cut."
  - [PASSED] "Use your ability to keep spending as the test when weighing proposed quantum protection." (14 words): adds yes, no_restate yes, missed yes, short yes. The judge: "The line adds an evaluative criterion for proposals that builds on clip themes without restating, summarizing, or cheering them directly."
- The narrow ruling's condition (06:55 ET: no "official" in our voice when 63d4eb7f plays) leaves out the second
  passing line ("the official proposal"). The writer's own caption also said "an official proposal": it is not used.
  The ruling's condition is now in code (pp-m1 e5d5bd510): the writer is told it, and any of our words saying it are
  dropped before any judge.
- The writer's titles: "An Optional Quantum Upgrade for Bitcoin" / "Bitcoin Quantum Protection Without Forced Upgrades". Not used for 211b: build 211's approved title and
  caption stay.

## R4: BOTH HALVES BUILT AND TESTED; NOT LANDED TONIGHT (written 16:40 ET)
- THE RENDERER, branch m1-release-r4 (/home/ultron/worktrees/pp-m1-release-r4; record docs/audits/R4_RENDERER_2026-12-11.md):
  - commits ee08103c3, e3e62c70c and 7b9129fa0, with tests de9fb1cb5 to 270cd0ad1 and the record 227c2660a;
  - decisions 1-3 as decided: chin 0.5; headroom 0.5 clamped into the speaker's picture box down to 0.25 (none
    under); a window slicing a measured graphic is no window; two-panel calls stacked; 3+ panels a grid on #0B1510;
    screens unchanged;
  - windows on even pixels (ffmpeg's 4:2:0 crop rounds odd x/y);
  - it RENDERS THE PIN'S JUDGED WINDOW (segments[i].vertical_window), re-checked by its own guards, and stops rather
    than fall back;
  - tests: test_r4_vertical 50 passed; mutations 40 of 40. Of 25 affected files, 21 pass; the 4 others fail exactly
    as at the base (NVENC; reference files absent; a listed pre-existing test).
- THE VISUAL CHECK, branch pp-m1-r4-visual (/home/ultron/worktrees/pp-m1-r4-visual: 67de1a777, 63bbdfcc1,
  3d4698a99):
  - the free geometry by the release's own code; a separate tight ask (visual-4w: the old records stay valid);
  - the record names its window; the pin carries vertical_window (sealed via SEALED_LATER);
  - m1/tools/bank_r4.py re-asks the bank's visual refusals only where a window exists: today 2 liftable (Digital
    Asset News 6806e890 and Altcoin Daily 7164aeba; the latter is a screen, so no window and nothing paid). The
    tickers stay refused.
  - tests/m1 458 (25 new), the lock suites 54, test_visual_pin 18; mutations 25 of 25.
- THE GUARD: in pp-m1 already (a72da99b2), inert until the approval tag exists.
- LANDING CONDITIONS (the order of 15:40 ET, 5):
  - (a) tests and mutations: MET.
  - (c) the lockstep: MET. The decoder files hash e5b24187c0e6..., unchanged.
  - (b) "one real banner clip renders through the whole release path in both formats with the 16:9 byte-for-byte
    unchanged": ONLY PARTLY MET.
    - Met: the CNBC banner clip 0c68b589 ran through the release's own per-clip stages in both trees (f43d09c6c and
      R4) on CPU. The 16:9 is byte-identical (sha256 4b54c81e...45f1 in both; framemd5 identical). The 9:16 moves
      from crop=607:1080:94:0 (slicing the banner) to crop=364:648:214:40 (the tight window).
    - Not met: the WHOLE path (the NVENC encodes, the GPU edge-word check, the gates and verify) was not run. That
      needs full renders through an R4 release copy, about 50 GPU minutes each for today's renderer and R4's.
  - So, as ordered: TONIGHT RUNS WITHOUT R4, and nothing is half-landed. pp-m1 and m1-release are unchanged by R4;
    both branches wait.
- WHY NOT THE FULL RENDERS BEFORE 20:30 ET: the only path is a hand-route --pin render through the launcher, recorded
  as a campaign attempt. Two test renders ending without a delivery would be "two consecutive failures at one stage",
  which stops the campaign (only the owner clears it) and so refuses tonight's attempt 14. Not worth that risk tonight.
- TO LAND (when you say (b)'s full renders are to run, or that the per-clip comparison suffices):
  1. the full test renders;
  2. merge pp-m1-r4-visual into pp-m1, and run tests/m1 and the lock suites;
  3. fast-forward m1-release to m1-release-r4;
  4. the annotated tags: m1-release-pre-r4-20261211 at f43d09c6c (rollback) and m1-release-r4-approved-20261211 at
     the new head, with your order quoted;
  5. the guard and the lockstep checked;
  6. bank_r4.py within the banker's budget.
- No 3+-panel grid clip is at hand (only two-panel calls in the references and on disk); none was made up.
- The CNBC sheet at the decided constants: /home/ultron/pp_m1_out/r4_sheets/banner_cnbc_0c68b589/
  banner_cnbc_0c68b589_sheet.jpg (the top strip now excluded by the clamp).

## R4, THE EXECUTION OWNER'S DECISIONS OF 15:40 ET: UNDER WAY (written 16:05 ET)
- 1-3 (chin 0.5; headroom 0.5 clamped to 0.25 under a frame graphic; no window that slices any graphic or caption;
  two-panel calls stacked, 3+ panels a grid on the brand background, screens unchanged): the renderer side, in
  /home/ultron/worktrees/pp-m1-release-r4 (branch m1-release-r4), being built now. It also renders the window the
  pin carries, and the CPU byte comparison of the 16:9 against today's renderer on the CNBC banner clip.
- 4 (the visual check shown the tight window; its record names the window; the bank's ruling-93 refusals re-asked
  only where a window exists): the builder side, in /home/ultron/worktrees/pp-m1-r4-visual (branch pp-m1-r4-visual
  from pp-m1 b7329b8ee), being built now, offline with stubs. pp-m1 itself stays clean for the banker and tonight's
  launch.
- 5 (landing): THE APPROVED-TAG GUARD is in pp-m1 (a72da99b2; tests 5; mutations 35 of 35, the guard's 2 included).
  - FOUND: origin holds NO m1-release branch at all (git ls-remote, 15:45 ET). Since 2 Dec the launcher has read the
    release's committed local head (head_committed), not origin.
  - So the guard is inert until the approval tag exists. Once the local annotated tag m1-release-r4-approved-20261211
    exists, the release head must be its commit or the rollback tag's (m1-release-pre-r4-20261211, made at landing at
    today's f43d09c6c). Any other head is refused, and a lightweight tag is no approval.
  - The real release passes it today as before.
- Landing happens only when (a), (b) and (c) hold, both halves are merged and tests/m1 and the lock suites pass. If
  that is not done by 20:30 ET, tonight runs without R4 and nothing is half-landed: line 1 will say which.

## THE SHORT LIST'S CLIPS, BANKED BY HAND (15:13-15:21 ET, screen_20261211T201331Z, $0.0750); THE POOL AT 15:19 ET
- 1 BANKED: CoinTelegraph cb196074, as an opener (it opens the 24 h short list's line-ups #3 and #4).
- 6 REFUSED, each with its own reason on record:
  - the render's lock held CoinTelegraph 3d0c0c04 and fcb3855e (each ends mid-sentence), and CoinTelegraph 2213126b,
    Bankless c9032bcf and bd91a30a (the second recogniser reads a material word differently);
  - Bankless 1d6ccf58: the visual check allows the 16:9 only.
- So two of the 24 h short list's four line-ups lost their openers before tonight's screen could pay for them.
- The bank: 17 clips on 9 channels. The bank's spend since 11:15 ET: $0.6030; the day about $4.078 of $5.00.
- THE FREE POOL WATCH FOUND A SHORT LIST at 15:19 ET and ended:
  - 12 h: 689 line-ups, short list 6; 24 h: 989 line-ups, short list 6; 48 h: 993, short list 6.
  - Every 12 h short-listed line-up plays a What Bitcoin Did clip, and all but one a Scott Melker clip (both
    crop-skipped: the bank cannot make them whole; the walk screens them tonight).
  - Today's stories: "AI cryptography breakthrough fears threaten Bitcoin security"; "Bitcoin price drops amid market
    volatility".
  - Attempt 14 has material for its walk; the bank route has none yet.
- The banker loop restarted at 15:23 ET with the rest of today's money above the $0.40 floor.

## A SHORT LIST AT LAST (15:00 ET enumeration), AND ITS CLIPS BANKED (stated before paying, 15:18 ET)
- The banker's paid pass (14:33-15:11 ET) banked 3 for $0.3717: Bankless fddcc241 and 7953b53f, CNBC Television
  02c91d97. 3 were refused. The bank now holds 16 clips: 3 openers, 16 supports, 8 channels.
  The day: $4.0030 of $5.00, room $0.9970.
- ITS ENUMERATION (15:00 ET) GIVES THE WALK A SHORT LIST: 4 line-ups at each of 24, 48 and 72 h. All four are in
  today's new story, "AI cryptography breakthrough sparks Bitcoin security panic".
  - Every one plays What Bitcoin Did 2ea7c31b (Jack Mallers). Two also play Scott Melker. Both channels are on the
    crop-skipped list, so the bank can never make these line-ups whole.
  - The bank route makes no line-up (0 entirely banked).
  - So attempt 14 has material for its walk tonight, and the 12:45 ET hold does not apply.
- NOW, BY HAND, under the banker's own rules (the run lock, today's $0.40 floor, cheapest checks first): the 24 h short
  list's never-asked clips on channels the bank asks (m1/tools/banker.py once --cands; the banker loop stopped during its
  pool read, nothing paid, and restarted after):
  - CoinTelegraph openers 3d0c0c04, 2213126b, cb196074, fcb3855e;
  - Bankless opener 1d6ccf58;
  - Bankless supports c9032bcf, bd91a30a.
  - Not What Bitcoin Did or Scott Melker (crop-skipped).
- COST: at most about $0.40. The floor stops every step that could leave under $0.40 of room. Their answers on record
  make tonight's screen cheaper and faster.

## THE EXECUTION OWNER'S DECISIONS OF 14:30 ET, CARRIED OUT (written 14:35 ET)
1. TODAY'S FLOOR is $0.40 for the rest of spend day D20261210.
   - The banker's budget for the day: /home/ultron/pp_m1_out/bank/BUDGET.json, $1.20 counted from 11:15 ET ($0.2313
     spent), keep $0.40. So about $0.97 to spend NOW, read at its next pass with no restart.
   - It goes on the never-asked clips of the 72 h line-ups that can become entirely banked first (m1/tools/
     bank_targets.py), then the 48 h and 24 h ones as today's videos arrive, cheapest checks first (bank.py's order).
   - Every paid step stops before the room could fall under $0.40 (it reserves up to $0.20 first).
   - Its running cost is in its own section above, once an hour, and in each pass's line in
     /home/ultron/pp_m1_out/bank/banker.log.
2. A SAME-DAY ATTEMPT 14 ON THE BANK ROUTE (pp-m1 3217d9b6d):
   - `m1/launch.py episode --bank-only` runs the bank route alone, on its own rule G of $0.40
     (launch.BANK_FINISH_USD: screen $0.05, words $0.10, seal $0.15, render $0.10). Refused, it is an editorial
     abstention: it never walks on a room the walk cannot finish.
   - The writer asks gemini-2.5-pro first when the room is under $0.75. The ceiling reserves a call's upper bound
     before sending it: about $0.52 for gpt-6.1-sol, which a room near $0.40 would refuse; a refused reservation ends
     the call.
   - When the bank makes a line-up before 21:10 ET, its pair checks go first (step A both families after the
     predecessor, the blind clips-alone verdict, as for builds 207-211). If they pass within the $0.40, attempt 14
     runs at once as an autonomous episode, and this line 1 says so.
3. 211b: DROPPED. The rule against re-using delivered clips stands; the closing-line writer applies from the next video.
- A FIGURE CORRECTED: an episode's rule G from the screen is $2.90, not $2.45 (launch.FINISH_USD since 10 Dec 2026 03:30
  ET, when the screen began paying two visual checks a slot). From the new day the banker keeps $2.90 of the room,
  and the chain waits for the next day below $2.90. The bank route alone needs $0.40.
- Tests: tests/m1 433 pass. Mutations: 33 of 33 killed (docs/m1/r1_r5_20261211/mutations.json).

## BUILD 213 (211b): REFUSED BY THE SEAL'S FREE RULES, NOTHING PAID (13:58-13:59 ET); A QUESTION FOR THE EXECUTION OWNER
- The seal (b213-20261211T185804Z-m1): HARD_REJECTED at the free rules, before any paid step ($0.0000). The hook,
  clip_01 and clip_02 each fail "the pool's rules: delivered (or overlaps a delivered moment)".
- Telegram 70724 (start) and 70725 (end).
- WHY: build 211 delivered these three clips. The pool never offers a delivered clip again, and a new seal reads the
  pool's rules. 186b, the one revision so far, was a render of 186's own sealed pin (--revise-of, no new seal); its
  words did not change.
- A 211b WITH A CLOSING LINE NEEDS A NEW SEAL OF DELIVERED CLIPS. That is a rule decision, so I have not worked around
  it. The narrow way, if you rule it:
  - the seal of a REVISION of delivered build 211 exempts 211's own three clips (and nothing else) from "delivered";
  - every other check stays as it is, labelled a revision of 211, the hand route, not counted.
- The closing lines are ready: the two that passed the value check on this line-up (R3's proof above). Their value
  verdicts are on record, so the seal would reuse them.

## THE BANK ROUTE TONIGHT, MEASURED (free; written 14:15 ET)
- The bank holds 13 live clips (3 openers). Build 211's three are spent: delivered.
- On the 13:00 ET enumeration:
  - 24 h and 48 h: 174 and 182 line-ups, and every one holds a clip refused on record, so none can ever be made only
    of banked clips;
  - 72 h: 7,796 line-ups, 294 of them hold no refused clip;
  - 9 line-ups across 13 never-asked clips can become ENTIRELY banked, once their channels are not ones the bank
    skips (Simply Bitcoin openers 01e8e420, 97dbf326, 1c50c668; Digital Asset News d92f5af4; Anthony Pompliano
    c9e69c90, 0e6580bc, e3307e52; ...).
- So the banker now asks those first (m1/tools/bank_targets.py, a108eb263). The fresh order applies only when no
  line-up can become whole.
- TODAY'S MONEY IS SPENT DOWN TO ITS FLOOR: the banker's passes 1-3 spent $0.1963 and $0.0350, then the room $1.3687
  stood at the $1.20 kept, so pass 3 paid nothing. The targets are paid from 21:10 ET, the new day's $1.20.
- THE CHAIN WILL NOT SPEND ATTEMPT 14 ON AN EMPTY POOL (a108eb263):
  - before each launch it runs the episode's own enumeration and both short lists at every window, the bank route's
    and the walk's;
  - when both are empty everywhere it HOLDS and looks again after the banker's next pass, launching the moment either
    holds a line-up.

## BUILD 212 (211b's first launch): REFUSED AT START, MY ERROR (13:33-13:44 ET; nothing started, $0.0000)
- It waited for the run lock while the banker's first pass ran. The launch's preconditions are checked AFTER that wait,
  and in the meantime I had edited m1/launch.py (R6's stage clock) and tests/m1/test_m1_bank_route.py, uncommitted.
  So "pp-m1's m1/ clean and committed" and "pp-pathc clean and committed" FAILED, and it was REFUSED before
  anything started.
- What it left:
  - the hand attempt file ATTEMPT_2026-12-10.hand.212.json;
  - Telegram 70722 (start) and 70723 (end: refused at start);
  - CAMPAIGN.json: build 212 INDETERMINATE at "start". A second failure at that stage in a row would stop the
    campaign, and only the owner clears it. The campaign is NOT stopped.
- The rule from now: no .py or .sh edit in pp-m1 while a launch waits or runs (tree_clean judges .py and .sh only).
- 211b relaunched at 13:46 ET as BUILD 213; it took the run lock at 13:58 ET with every precondition passed.
  Attempt 14 moves to BUILD 214.

## BUILD 211b, STATED BEFORE IT PAYS (the order of 13:00 ET: after R3, if today's room allows; written 13:35 ET)
- WHAT: build 210's manifest, the owner's approved 211, with ONE change: the closing lines are the two above that
  passed and do not say "official" (docs/m1/hand_20261211/b211b/MANIFEST_HAND_211b_main.json).
  - A new seal; every recorded answer served: the clips' checks, the pair checks, the blind verdict, both lines' value
    verdicts. Then the render and the Telegram review delivery.
  - The hand route, labelled 211b, NOT counted toward the three. Build 212 was refused at start (below); 211b
    runs as build 213 and attempt 14 moves to build 214.
- COST, at most:
  - the seal's new asks (fidelity, context and coherence with the line): about $0.10-0.20;
  - the render: the voice (the line and the sign-off, about 190 characters), Scribe, the sign-off check and the
    vision check at their stated bounds: under $0.50 reported, about $0.60 reserved at most at a time.
  - Today's room $1.6000. The banker's $0.45 stays its own, leaving $1.15 for 211b. Tonight's money is the next spend
    day's.
- It waits for the banker's first pass to end (the run lock). No commits while its render is live.

## THE BANKER'S MONEY, STATED BEFORE IT PAYS (R1; written 13:25 ET)
- TODAY (spend day D20261210, to 21:10 ET): the bank's budget is the $0.45 the 11:15 and 12:45 ET orders granted.
  - It counts from 11:15 ET; bank runs 1-6b before it were the 03:00 ET order's. $0.00 of it is spent.
  - $1.20 of the day's room is kept. The day: $3.2891 of $5.00, room $1.7109.
  - The config: /home/ultron/pp_m1_out/bank/BUDGET.json.
- FROM 21:10 ET, every spend day: at most $1.20 a day on the same capped ledger. The day's room is never let under the
  $2.45 an episode needs under rule G.
- Per pass:
  - at most 8 cuts; every step checked before it is paid (bank.Budget);
  - nothing paid while a launch holds the run lock;
  - its spend written into its own section of this file once an hour.
## HANDOFF NOW (updated 18:11 ET 11 Dec, step 2 at 18:59 ET; read this first; the 18:50 ET order's section above)
- STATE AT 18:11 ET:
  - BUILT AND COMMITTED (pp-m1, local only): R1 the banker, R2 bank-first (no alternate needed on the bank route since
    44f4d9787), R3 our words and title fallbacks, R5 attempts 30 and the chain, R6 the stage clock, the approved-tag
    guard (inert: no approval tag exists).
  - THE DAY'S LEDGER (D20261210) IS STOPPED since 16:38 ET (an xai_vision overshoot of 17.5% on a bank pass's visual
    check; clearing it is the owner's step); $4.6211 of $5.00. Nothing can be paid until the new spend day at 21:10 ET,
    which opens its own ledger (the stop does not carry over).
  - R4 NOT LANDED; TONIGHT RUNS WITHOUT R4 (section "R4's WHOLE-PATH PROOF" above: the one proof render held on a
    stale-file-handle error my seeder caused; not repeated; a corrected render waits for the execution owner's word).
    The branches: renderer m1-release-r4 227c2660a (worktree /home/ultron/worktrees/pp-m1-release-r4), visual check
    pp-m1-r4-visual 3d4698a99. m1-release stays f43d09c6c. To land later: ff m1-release to 227c2660a; annotated tags
    m1-release-pre-r4-20261211 (f43d09c6c) and m1-release-r4-approved-20261211 (227c2660a; message drafted in
    /home/ultron/pp_m1_out/r4_proof_20261211/TAG_APPROVED_HEAD.txt); merge pp-m1-r4-visual into pp-m1 (no conflict,
    checked 18:05 ET); decoder e5b24187c0e6 is unchanged by R4; then tests/m1, the lock suites, the release's
    pipeline/test_r4_vertical.py; then m1/tools/bank_r4.py for the two liftable visual refusals (paid, banker budget).
  - THE BANK: 19 banked, no line-up; 44 enumerated line-ups lack only their opener (section "WHY THE BANK MAKES NO
    LINE-UP" above).
- TONIGHT, IN ORDER:
  1. 20:30 ET, the free checks: tests/m1 and the lock suites (rc 0); the stories (`ls -t
     /home/ultron/pulse_intel/stories/2026-12-1*/ | head`); the dry enumeration and both short lists
     (/home/ultron/pp_m1_out/inputs/attempt14_prep/enumerate_dry.py, shortlist_dry.py, bank_dry.py); the
     downloader's --simulate (/home/ultron/pp_m1_out/run/bin/yt-dlp); PRODUCTION'S TREE (`git -C
     /home/ultron/protocol_pulse status --porcelain -- pipeline video_pipeline_v3`: any .py/.sh there and every
     launch is refused at start: HOLD and say so); `python3 -B m1/tools/banker.py status`. STATUS line 1 at 20:30 ET
     says "without R4".
  2. THE BANKER'S SERVE LOOP IS ALREADY STOPPED (by hand at 18:43 ET, during a free pass: the R4 proof first, the
     execution owner's order of 18:50 ET). Its free passes hold the run lock about 20 of every 20 minutes, and a launch
     waits at most 1800 s for that lock, so it stays stopped until the chain's episode holds the lock (step 4).
  3. RIGHT AFTER 21:10 ET (the new day): `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/tools/banker.py once
     --cands /home/ultron/pp_m1_out/inputs/attempt14_prep/cands_two_openers.json` (19a893db Swan Bitcoin and
     d306d926 Simply Bitcoin, both roles; money gate: the new day's $1.20, keep $2.90; about $0.60; it runs
     launch.py start ... restore itself). Then bank_dry.py on a fresh enumeration to see the bank line-ups.
  4. THEN THE CHAIN in tmux pipeline_pp_m1_chain (a start file with tee): `cd /home/ultron/worktrees/pp-m1 &&
     python3 -B m1/tools/chain.py --build-no 214 --episode-no 1`. It launches `m1/launch.py episode --build-no 214
     --ceiling-usd 5.00 --deadline-s 10800 --telegram --episode-no 1` (bank route first, then the walk); each delivery
     starts the next at once, until three in a row or the room is short. Restart the banker (its start file
     /home/ultron/pp_m1_out/bank/banker.start.sh, `tmux new-session -d -s pipeline_pp_bank 'bash <file>'`) only after
     the episode holds the run lock.
  5. NO pp-m1 .py/.sh EDITS AND NO COMMITS while a launch waits or runs. Report attempt 14's outcome with its stage
     minutes (R6).
- THE ORDERS IN FORCE (execution owner, 11 Dec): 12:45 (word pass: done), 12:55 R1-R6, 13:00 (211's verdict; the
  closing-line writer; attempt 14 bank-first), 13:05 (R4 zoom), 14:30 (floor $0.40; 211b dropped), 15:40 (R4's
  decisions and landing conditions), 17:50 (R4's proof outside the campaign; the bank in numbers; STATUS line 1 kept
  current).
- MONEY: D20261210 $4.6211 of $5.00, stopped. From 21:10 ET: the banker $1.20 a day keeping $2.90 (BUDGET.json
  "default"); rule G for the walk $2.90; the bank route's own $0.40.
- THE OUTSIDE AUDIT of R1-R3: its cost is stated above; nothing runs until the execution owner decides.

## ATTEMPT 14 PREP (the execution owner's order of 11:15 ET; written 11:29 ET; the record: docs/m1/attempt14_20261211/PREP.md)
- THE BLOCKER: TODAY'S NEW VIDEOS NEVER REACH THE POOL.
  - The word pass (production's pipeline/word_pass_worker.py, PID 3119100 since 23 Nov) downloads audio with the
    shared ~/.local/bin/yt-dlp 2026.08.19 on Python 3.10, no JavaScript runtime, always --cookies (production's
    transcript_store._ytdlp).
  - Today it refused 142 moments with HTTP 403: Jack Mallers 4rRqSX8-TR4 65, Bankless h2Aq8jsx0ak 50, 3FouI-Xj4tE 18,
    -0C2qjngZ0A 8, Kitco WsA16GKA-TI 1. The last sentence-ready row was written at 02:47 ET.
  - Its block guard knows only the sign-in wording, so a 403 is the moment's own failure, never retried.
  - IT NEEDS (its session; I do not touch production): the runtime (deno) on a current yt-dlp in a private Python
    >= 3.11 venv; no cookies first; a 403 treated as the platform's failure (its control check); the 142 re-queued.
- ITEM 1, the episode's own enumeration and short list, dry (11:10-11:19 ET):
  - line-ups at 12/24/48/72 h: 0 / 21 / 40 / 2031 (112 / 182 / 7902 in every order);
  - SHORT-LISTED: 0 at every window. Entirely banked: 0. Need only pair checks: 0.
  - 24 h and 48 h: every line-up holds a clip refused on record.
  - 72 h: 3628 of 3951 keys hold a refused clip; 316 lack an alternate; 7 cross-story keys lose theirs to the
    related-only rule.
  - Every refusal is an answered verdict; none is a download failure (searched).
- ITEM 2, banking: $0 spent. Nothing is short-listed, so no never-asked clip belongs to a short-listed line-up.
  - Skipped for their crop record: Bitcoin Magazine, Digital Asset News, Fox Business, Altcoin Daily, Scott Melker,
    CoinDesk, Bloomberg Television, Yahoo Finance, What Bitcoin Did.
  - The free pool check every 30 min (the episode's own two dry tools) runs until 20:30 ET. When a short list appears,
    its never-asked clips are banked within $0.45 before 21:10 ET, the cost stated here first.
- ITEM 3:
  - (a) The ranking uses the bank: launch_episode reads a bank folder through episode.recorded_evidence() and screens
    the banked line-up first (tests/m1/test_m1_bank_reuse.py, 538baa53c). On the real records, every banked clip's
    single-clip checks are evidence; the three openers score 7 of 7.
  - (b) Nothing is paid twice: one router record serves identical asks live, nothing sent or booked (tested). Builds
    208-210, sealed on banked clips, wrote no new single-clip answer: they paid only the line-up's checks ($0.0792,
    $0.0462, $0.0839). Evidence: replies_by_seal.txt.
  - (c) The END card now lists every flag the visual check sealed (4e5fe5ca2), build 211's logo as: "Clip 2 (Simply
    Bitcoin): a logo (the visual check read its text as "Loot") shows whole in the 16:9 version; the 9:16 crop leaves it
    out in every frame the check looked at (ruling 93: eligible, flagged for your review)." No rule changed.
  - tests/m1 373 passed; 11 of 11 mutations killed.

## BANK RUN 6b, ON THE FIXED DOWNLOADER (09:33-09:49 ET, screen_20261211T143318Z; written 09:50 ET)
- All six MEASURED (0 unmeasured). The lock service acquired every window. $0.2198 (the bank's budget $0.45; the day's
  room above the kept $1.20 never touched).
- 2 BANKED:
  - Simply Bitcoin 6a88cc67, as an OPENER and a support (5.36 s: "On December 3rd, nine of Bitcoin's most respected
    developers made post-Quantum signatures their top priority.");
  - Bitcoin Mechanic 08f43452, as a support (3.88 s).
- 4 REFUSED:
  - Altcoin Daily 7164aeba: ruling 93, a lower third ('BEN FISCH: QUANTUM-PROOFING BITCOIN') the 9:16 crop cuts
    mid-word;
  - Bitcoin Mechanic 33968e76 and Natalie Brunell 401f4899: the lock held each mid-sentence;
  - Natalie Brunell 066243f7: not CUTTABLE.
- THE BANK: 14 clips, 3 openers (Swan 2ad87158, Simply Bitcoin 16c571e2 and 6a88cc67), 8 channels.
- THE MONEY: the day D20261210 stands at $3.2891 of $5.00, room $1.7109; $1.20 kept. Attempt 14 runs on the new day
  (D20261211) right after 21:10 ET, as in HANDOFF NOW.

## YOUTUBE: DIAGNOSED AND FIXED FOR pp-m1 (the execution owner's order of 09:25 ET; written 09:35 ET)
- (a) THE VERSION AND THE RUNTIME:
  - The shim ran yt-dlp 2026.10.21 (yt-dlp-ejs 0.8.0, Python 3.10) with no JavaScript runtime. deno 2.7.11 was installed
    at ~/.deno/bin but not on its PATH: the warning of 02:5x ET.
  - Current: yt-dlp 2026.12.6 and yt-dlp-ejs 0.9.0, both needing Python >= 3.11.
  - MEASURED (09:20 ET, the same video, the same minute):
    - no runtime: "Sign in to confirm you're not a bot";
    - with deno (yt-dlp's documented --js-runtimes): the default clients read it;
    - a 40 s section downloaded WITHOUT cookies;
    - WITH the cookies the media still answer 403. The cookie session itself is refused.
- (b) THE VOLUME, LAST 12 H (read-only; estimates with their basis):
  - pp-ingest's watch cycle: 68 cycles x 64 channels by yt-dlp --flat-playlist, about 4,350 youtube.com listings,
    plus about 41 new videos' metadata and captions. Its own yt-dlp gate: 3 at once, a breaker of 10-60 min on bot
    checks; it logged an outage and switched to RSS mode at 06:15 ET.
  - Production's transcript_ingest cron (every 30 min, 24 runs): most videos cached; RSS feeds per channel (about
    1,400 requests) and a few metadata calls a run.
  - The word pass: audio for the new videos.
  - pp-m1, everything: about 180 calls (the lock service, six bank runs, two renders, my diagnostics).
  - So pp-m1 is about 3% of the machine's YouTube calls; pp-ingest's listing is about three quarters. Our volume may
    weigh on the IP's standing, but the bot check measured here is the missing runtime: the same minute, the same
    video, it passes with deno.
- (c) PER CLIENT (documented --extractor-args youtube:player_client=..., with deno, no cookies):
  - default: ok; android_vr: ok (format 18);
  - web, web_safari, mweb, tv_simply, web_embedded, ios: "Requested format is not available";
  - tv: "The page needs to be reloaded".
  Not a block on every client of this IP.
- THE FIX, ours, reversible (pp-m1 ecf36e7b6; tell after, as ordered):
  - yt-dlp 2026.12.6 + yt-dlp-ejs 0.9.0 in a private Python 3.12 venv (uv), at
    /home/ultron/pp_m1_out/run/venvs/ytdlp-2026.12.6, outside the repo and production.
  - THE ROLLBACK: the 2026.10.21 venv is untouched at /home/ultron/worktrees/pp-m1/.venv; PP_M1_YTDLP=<its yt-dlp>
    rolls the shim back.
  - The shim passes --js-runtimes deno:~/.deno/bin/deno.
  - WITHOUT COOKIES FIRST (up to 3 tries, 15 s apart). Then ONE call with a fresh private copy of the cookies, the
    last resort.
  - A SHARED PACING GUARD: at least 4 s between two pp-m1 YouTube calls (RUN/bin/.yt_pace under flock), across the
    bank's workers, the lock service and the render.
  - The release's own private routes (post_live_prefetch, PP_YTDLP) go through the shim too.
  - Tests: tests/m1/test_m1_ytdlp_shim.py (8, the real script under /bin/sh), the launch's downloader test updated;
    tests/m1 365 pass. 4 of 4 mutations killed: no runtime; cookies first again; no pacing; the release's routes not
    through the shim.
  - Not used, as ordered: proxies, IP rotation, token generators. Nothing built to defeat the bot check: deno is
    yt-dlp's documented runtime for YouTube's player.
- THE PROOF (09:31-09:32 ET), through the live shim, --simulate:
  - build 211's three sources: Swan Kqc2cptD07w, Bankless oJcENOj6a4o, Simply Bitcoin EBP-lyQUSTk;
  - three of today's videos: Bankless h2Aq8jsx0ak, Bitcoin Mechanic eVgiDqYMqhU, Kitco WsA16GKA-TI;
  - all six read, 57 s with the pacing.
  - In the RENDER'S OWN NAMESPACE (09:33 ET), the release's private route (PP_YTDLP = the shim) downloaded the
    EBP-lyQUSTk window that held build 210's render: 38 s, 49 s of picture and sound.
- (3) FOR pp-ingest'S SESSION (its tree untouched; what it needs, exactly):
  - ITS DOWNLOADER: pipeline/transcript_store._ytdlp runs `yt-dlp` by name, the shared ~/.local/bin/yt-dlp 2026.08.19,
    with NO JavaScript runtime and ALWAYS --cookies <its data>/yt_cookies.txt. Every listing, probe, caption and
    metadata call of pp-ingest's gate (watch.YouTubeGate.run -> config.ts()._ytdlp) goes through it.
  - IT NEEDS:
    1. The runtime: --js-runtimes deno:/home/ultron/.deno/bin/deno, or deno on the service's PATH (yt-dlp enables
       deno by default when it finds it).
    2. A current yt-dlp (2026.12.6 needs Python >= 3.11): its own private venv as pp-m1's, never the shared
       ~/.local/bin one.
    3. Cookies NOT first: the cookie session gets 403 on media with the runtime too, and calls without cookies work.
       Its yt-dlp also writes the cookie jar back into the file it is given: it should work on a private copy.
    4. ITS OWN PACING: 64 listings every ~10 min (about 384 an hour, 3 processes at once) is the largest YouTube load
       on this machine. A minimum gap between calls, or RSS for listing (it has an RSS mode), would lighten it.
  - THE WORD PASS (the integrator's worker, audio downloads) needs the same runtime and order. The videos it refused
    today (Bankless h2Aq8jsx0ak, Kitco WsA16GKA-TI, ...) stay refused unless re-queued, because refused rows are
    never re-worked.
- (4) THE "LEDN" LOGO: already answered and recorded at 08:46 ET (pp-m1 99c562a74), in this file under "BUILD 211:
  DELIVERED ...", REVIEW FLAGS, and in docs/m1/ACCEPTANCE.md's row 211. In short:
  - ruling 161: visible sponsor material is information, never a refusal; only sponsor words or an ad-read segment
    refuse;
  - ruling 93: a logo whole in the 16:9 and out of the 9:16 is eligible, sealed as a flag;
  - asked: question 4 listed it as a channel "bug" misread "Loot"; question 5 (advertising) answered none; the
    exclusion check judges words;
  - the flag stayed on the visual gate, so the owner's card did not show it.

## BANK RUN 6, AND YOUTUBE NOW REFUSES THIS MACHINE (written 09:00 ET)
- BANK RUN 6 (08:50-08:59 ET, screen_20261211T135044Z): all six UNMEASURED at the lock. $0.0000 spent. In the lock
  service every source download failed: "the window did not download (live_status None)", and the metadata read
  failed too. BANK.json is unchanged: 12 banked.
- MEASURED AT 09:00 ET, outside any namespace, on Bitcoin Mechanic eVgiDqYMqhU:
  - the private yt-dlp WITHOUT cookies: "Sign in to confirm you're not a bot";
  - the run's shim: the same on all three tries.
  Since about 03:15 ET the cookie session gets 403 on every media URL. Now the calls without cookies are refused
  every time too, no longer intermittently.
- WHAT IT STOPS: everything that downloads.
  - The lock service, the second listen, the visual check, and the render's sources.
  - The word pass's audio (today's new videos refused whole).
  - So: no banking, no screening, no seal of new clips and no render until it lifts.
- FOR TONIGHT'S ATTEMPT 14: it can run only if, by 21:10 ET, YouTube lifts the block on this machine, or a fresh
  cookie export makes the cookie session download again. The cookies are the owner's: a signed-in browser's export,
  not a thing a program can make.
  - The free check before launching: the shim's own metadata read,
    `PATH=/home/ultron/pp_m1_out/run/bin:$PATH yt-dlp --simulate --print "%(id)s" <a recent video>`.
  - Without it, the episode's lock and seal stop UNMEASURED or INFRASTRUCTURE, and nothing is delivered.
  - No new tool or vendor is added for it (the standing order of 8 Dec): e.g. a PO-token provider.

## BANK RUN 6 FOR TONIGHT'S EPISODE (stated 08:50 ET, before paying)
- WHY: the episode runs right after 21:10 ET on the new spend day. What the bank answers today is served to tonight's
  screen and seal from the record, unpaid. Today's room above the kept $1.20 ($0.73) would otherwise lapse at 21:10.
- WHAT: the six story cuts of the current 24 h line-ups not yet in the bank:
  - Simply Bitcoin 6a88cc67 (an opener: "nine of Bitcoin's most respected developers made post-Quantum signatures their
    top priority");
  - Bitcoin Mechanic 08f43452 and 33968e76 (the video stays inside tonight's 24 h window);
  - Altcoin Daily 7164aeba;
  - Natalie Brunell 401f4899 and 066243f7.
  Altcoin Daily 1f90addd is left out: it is not CUTTABLE on record.
- MONEY: at most $0.45 (budget), keeping $1.20 of the day's room.

## STORIES: WHY MY STATUS SAID NONE, AND THE EPISODE'S LINE-UPS NOW (the execution owner's order of 08:40 ET, item 1; written 08:49 ET)
- MY STATUS WAS WRONG. Stories are back since 03:50 ET:
  - the owner's "do main key" (03:07 ET); pulse_intel bd47421, the HEIMDALL_API_KEY by name;
  - its files at /home/ultron/pulse_intel/stories/2026-12-11/stories_*.json, one every 15 min, each a 12 h window
    grouped again, so many files hold 0-2 stories.
  My "no cut in any story" (06:30 and 08:16 ET) came from MY OWN free pool reader
  (docs/m1/hand_20261210/pool_now.py), not from the stories.
- THE CAUSE, MEASURED (read-only on pulse_intel; pp-m1's readers):
  - The stories name each moment by the LEDGER's id: pulse_intel reads the ingest's moment_ledger.jsonl.
  - The m1 pool gives every moment its OWN id (ledger_build re-anchors it: moments.moment_id over the word record's
    span) and keeps the ledger's as mined.ledger_moment_id. Of 801 pool moments, 0 have the same id as their ledger
    row.
  - My pool reader compared the two kinds of id directly: 76 story moments of 10-11 Dec, 0 found.
  - THE EPISODE'S OWN ENUMERATOR (m1/lineups.py) already mapped them (package.in_pool_ids, as builds 41-57 taught),
    but WITHOUT the ledger build's duplicates_of: 28 of the 76 mapped, 31 with it.
  - FIXED (pp-m1 2e0ad2237): lineups.load_stories maps with the aliases, and my pool reader uses it. Tests: 3 more in
    tests/m1/test_m1_lineups.py. Both mutations killed. tests/m1: 363 pass.
  - Nothing in pp-m1's reader is pinned to an old story file. It reads every stories_*.json one folder down whose
    generated_at is inside the window, newest first, a story id keeping its newest version.
- WHAT IS NOT pp-m1's (for the execution owner to order its session): the WORD PASS (the integrator's word-pass worker;
  its rows at /home/ultron/protocol_pulse/data/editorial/moments/word_pass.jsonl) REFUSES WHOLE VIDEOS with
  "acquisition: AcquisitionError: audio download failed". That is the same YouTube refusal of the cookie session (403
  since about 03:15 ET).
  - Bankless h2Aq8jsx0ak (published 11:30Z today; 50 ledger rows, 0 sentence-ready); Kitco WsA16GKA-TI.
  - ledger_build never re-works a refused row. So today's new videos never reach the m1 pool: 35 of the 76 story
    moments sit on such videos. That is also why my 30-minute pool checks saw no new video.
  - pp-m1's own downloader retries without cookies (c629cc672, 3f9534b46); the word pass calls its own.
  - The rest of the 76: 10 are no ledger row in this 72 h window; 3 do not re-anchor.
  - pulse_intel's output is in the documented shape, and its ids are the ledger's, as they should be.
- THE EPISODE MODE'S LINE-UPS RIGHT NOW: its own command (m1/lineups.py --story-hours W --top 0 --json ... --delivered
  <8 pins>, PP_WINDOW_H=W), on 2e0ad2237, 08:40-08:43 ET. Logs in docs/m1/stories_20261211/.
  - 12 h: 0 line-ups; 16 pool moments; 14 stories.
  - 24 h: 112 line-ups, 12 cross-story; 131 moments; 14 stories.
  - 48 h: 236 line-ups, 104 cross-story; 402 moments; 26 stories.
  - 72 h: 15152 line-ups, 800 cross-story; 801 moments; 73 stories.
- THE COOKIES (item 3): no copy of the cookie file is left in my scratchpad or in /tmp (checked 08:42 ET).
  - Each copy I made for a download test (04:40, 04:43, 05:17, 07:21 ET) was a private 600-mode file, removed by the
    same command. The copy at 07:21 is the one the order names.
  - Never again: tests use the run's shim or a no-cookie call.

## AFTER BUILD 211 (written 08:25 ET)
- THE EPISODE READS THE BANK (the order of 06:20 ET; pp-m1 30cffbefd):
  - The episode's refusal registry (episode.refusals_of) now reads the bank's opener-only refusals, with their scope
    (the hook bar; step A alone for a referent or a condition only: scope "opener").
  - The bank follows A.2 (the execution owner, 9 Dec): a step-A-alone refusal with any other code refuses the cut in
    every role. Applied to BANK.json: Pompliano 001d5223 (a question: NOT_OWN_SINCERE) moved to refused. 12 clips are
    banked.
  - The evidence, verdict and refusal readers already walked the bank's screen_* folders (item 4 of 03:00 ET).
  - Tests: tests/m1/test_m1_bank.py (15). 3 of 3 mutations killed.
- RESOLUTION D (pure disfluencies; the execution owner, 06:20 ET; "lower priority", 06:55 ET): pp-m1 64723ddb6,
  d7376e762, f2df3cefb. Recorded in docs/m1/OWNER_RULES_2026-12-11.md.
  - Tests: tests/m1/test_m1_resolution_d.py (12): the order's three synthetic must-fail cases, a changed name, a date;
    all five real RETRACTIONs on record stay refused.
  - Mutations: 6 of 6 killed (docs/m1/rulings_20261211/mutations_d.json).
  - D5 first survived. Its stronger test exposed a real defect: "Saylor said or Saylor and Szabo said" passed, because
    a sentence's first word was not counted as a name. Fixed.
- THE POOL (free, 08:16 ET): 4204 cuts. No video new since 04:24 ET, and no cut in any story.
- tests/m1: 360 pass (and 68 subtests).

## BUILD 211: DELIVERED FOR THE OWNER'S REVIEW (07:26:45-08:15:20 ET; the hand route, NOT counted toward the three)
- Build 210's sealed pin (503585744d9b4810) rendered, with no new build. The render took 2867 s and acquired all
  three sources, EBP-lyQUSTk included, with the downloader's retries.
- VERDICT: CANDIDATE FOR HUMAN REVIEW WITH FLAGS | RELEASE STATE: HOLD_FOR_HUMAN_APPROVAL. Nothing is published
  anywhere.
- THE VIDEO: "A quantum upgrade Bitcoin holders can choose", 54 s, both formats (16:9 and 9:16). Assembled only from
  the bank:
  - Swan Bitcoin 2ad87158;
  - Bankless 365a9543;
  - Simply Bitcoin 63d4eb7f.
- Caption: "Bitcoin developers expect to publish a post quantum proposal in about a month, and using the new signature
  scheme is your choice." First comment: "credits: @Swan_Bitcoin @Bankless @SimplyBitcoin".
- REVIEW FLAGS (the END card):
  - "This video runs 54 seconds, shorter than usual."
  - "No closing line: our writers did not produce one that adds value."
  - "In the 16:9 version, the vision check doubted that a watermark is visible on the clips."
  - The 63d4eb7f clarification, as the execution owner ordered at 06:55 ET.
  - ADDED 08:37 ET (the execution owner looked at the finals): the Simply Bitcoin clip shows a "Ledn" sponsor logo top-left
    in the 16:9 for its whole length; the 9:16 crop removes it. No rule is changed; the report follows.
    - THE RULES: ruling 161 (PBX, 24 Nov 07:28 ET: "If there's a sponsor banner or something flashes on the screen,
      that's totally fine ... So long as it is not actually an ad that the entire segment is being cut from") makes
      sponsor material that is only VISIBLE information on the pin, never a refusal and never a flag. What refuses a
      clip for a sponsor is its WORDS or its SEGMENT: moments.ad_read_marker, the exclusion model's ad_read risk, step
      A's AD_READ code. Ruling 93 makes a logo ("bug") that sits whole in the 16:9 and wholly out of the 9:16 eligible,
      sealed as a "burned_in" flag.
    - ASKED, AND WHAT IT ANSWERED (the visual check, qwen3.8-27b, confirmed by grok-4.7 vision; every seal and bank
      record of 63d4eb7f the same):
      - question 4 (burned-in items) listed it as a channel "bug" with its text misread as "Loot", in every frame,
        whole in the 16:9, "out" of the 9:16, not covering the speaker;
      - question 5 (advertising: "an advertiser's name or logo shown AS AN AD ... IF YOU ARE UNSURE ... LIST IT")
        answered NO advertising. It did not recognise the logo as a sponsor's.
      - The exclusion check judges words and segments, not pictures; it kept the clip.
    - WHY THE OWNER'S CARD DID NOT SHOW IT: the flag was sealed on the pin's visual gate, as status PASS with flags. The
      pin's review_flags take only rows marked FLAGGED (ruling 137), so the logo never reached the END card.
- TELEGRAM: the finals and review messages 70710-70714; the paste-ready caption 70715; the first comment 70716; the
  trial listing 70717; the END card 70718. Each carries the hand-route label: "Not counted toward the three autonomous
  episodes. FOR OWNER REVIEW (pp-m1 / m1-release). Not published anywhere."
- THE MONEY:
  - nothing more on the capped ledger (no voice: no closing line);
  - the day $3.0693 of $5.00, room $1.9307;
  - the ledger went from $2.0591 (03:14 ET, before the bank) to $3.0693: $1.0102 for the bank, the pair
    checks and builds 207-211 together;
  - from each run's own record: builds 207-211 $0.2314, the bank's five runs $0.6310; the pair checks are the rest
    ($0.1478);
  - CORRECTION (written 08:16 ET): the $0.3348 first written here for the pair checks was my sum, and it was wrong.
    Some pair-check costs stated earlier (the main line-up's blind verdict "$0.1003", its step A "$0.0337") were ledger
    differences taken while bank run 3 was spending at the same time. They include run 3's spend.
- EPISODE ATTEMPT 14 (the order of 06:20 ET: "with stories back, state ... whether the episode mode (attempt 14) can run
  today under rule G or runs right after 21:10 ET"):
  - Stories are NOT back: no cut of the pool reads through 06:30 ET sits in any story. The story builder still waits
    on the owner's word about its key, which is not ours to touch.
  - Rule G needs $2.45 of room for an episode; the day has $1.9307. So attempt 14 CANNOT run today.
  - It runs right after 21:10 ET (the new spend day's $5.00), if the stories are back by then.

## BUILD 210 SEALED, ITS RENDER HELD; BUILD 211 RENDERS THE PIN (written 07:26 ET, before 211 starts; NOT counted)
- BUILD 210 (07:12:47-07:20:11 ET): SEALED, 503585744d9b4810.
  - Every seal gate passed with no closing line: fidelity and the context gate passed the 06:20 title.
  - THE RENDER (198.8 s) HELD: "pinned: pinned decision rejected: EBP-lyQUSTk: source download failed". The other two
    sources were acquired. $0.0839 for the seal and the render. Telegram END 70707.
  - The episode record calls it an INFRASTRUCTURE FAILURE at the render, and preserves the sealed pin and the render
    run.
- WHY, MEASURED IN THE RENDER'S OWN NAMESPACE (07:23-07:24 ET): the shim's cookie call got 403, and its call without
  cookies got YouTube's bot check ("Sign in to confirm you're not a bot") in about 5 s. The same command 60 s later
  downloaded the whole window in 37 s (49 s, picture and sound). The bot check comes and goes.
- THE FIX (pp-m1 3f9534b46): the call without cookies is tried up to 3 times, 15 s apart. That fits inside the
  render's 120 s window limit. Tests 6; tests/m1 344 pass; both mutations killed.
- BUILD 211: the resume the episode record names, rendering the SEALED pin with no new build:
  `m1/launch.py hand --build-no 211 --manifest .../MANIFEST_HAND_210_main.json --window-h 72 --deadline-s 3600
  --ceiling-usd 5.00 --pin /home/ultron/pp_m1_out/seal_20261211T121256Z/MOMENTS_PIN_M1.json --owner-order "..."
  --telegram`
  - It re-acquires the sources. Build 210's HOLD stays on record; nothing is cleared or relaxed.
  - RISK STATED: a second failure at the render would stop the campaign (two failures at one stage), and only the
    owner clears that.

## BUILD 209: THE OUTCOME, AND BUILD 210 (written 07:12 ET, before 210 starts; NOT counted toward the three)
- BUILD 209 (07:08:15-07:11:27 ET): EDITORIAL ABSTENTION at the context gate. $0.0462 in the run. Telegram END 70705.
  - The value check again refused the three closing lines (from the record), so the video had no closing line.
  - FIDELITY PASSED the new title "Bitcoin developers expect a quantum proposal soon".
  - THE CONTEXT GATE refused it: FALSE_RELATION on hook+clip_01, "the package makes them look agreeing; they are not
    one conversation". The title groups the Swan and Bankless speakers as "Bitcoin developers" who expect. In 208, with
    the same caption and clips, the context gate passed.
- BUILD 210: the title the execution owner named at 06:20 ET, "A quantum upgrade Bitcoin holders can choose".
  - One claim (365a9543: the new scheme is optional), grouping no speakers, with no "official".
  - The attribution to Bitcoin developers stays in the CAPTION, which passed fidelity and the context gate in 208.
  - The clarification is in the delivery's review flags.
  - For the owner's review: no attributed title has passed (one failed fidelity, one the context gate), so condition
    (b)'s attribution is carried by the caption and the flags, not the title.
- THE MONEY: the day $2.9854 of $5.00, room $2.0146. Rule G needs $1.20.
- Records: docs/m1/hand_20261211/b210/.
- THE LAUNCH: as build 209's, with --build-no 210 --manifest .../MANIFEST_HAND_210_main.json.

## BUILD 208: THE OUTCOME, AND BUILD 209 (written 07:07 ET, before 209 starts; NOT counted toward the three)
- BUILD 208 (06:59:38-07:05:14 ET): EDITORIAL ABSTENTION at the lines. $0.0792 in the run. Telegram END 70703.
  Services restored; production as before.
  - The seal passed step A's second family on 63d4eb7f by the narrow ruling: "clip_02: PASS BY THE EXECUTION OWNER'S
    NARROW RULING ON 63d4eb7f".
  - THE VALUE CHECK refused all three closing lines: "adds: no", "no_restate: no", e.g. "a concise summary of details
    already covered in clips 2 and 3". Only two closing lines on record have ever passed it, and both failed fidelity.
  - WITH NO CLOSING LINE (53.73 s), FIDELITY refused only the TITLE "An optional quantum upgrade from Bitcoin
    developers" (COMMENTARY: "fails fact"). The CAPTION passed, with its attribution: "bitcoin developers expect to
    publish a post quantum proposal in about a month, and using the new signature scheme is your choice". The
    context gate passed.
- WHAT IT TAUGHT: fidelity judges our words against the CLIPS. The title fused two clips' claims (the optional scheme,
  the developers' proposal) into one attribution the clips do not state. The caption keeps them apart.
- BUILD 209, THE EDITOR'S FIX (the execution owner's condition (b) kept: no "official" in our voice; the proposal from
  Bitcoin developers):
  - Only the title changes: "Bitcoin developers expect a quantum proposal soon". It carries one claim, as the caption
    does, attributed and framed as an expectation (no forecast stated as fact). House style clean.
  - The line-up, the caption and the closing lines stay. The lines' recorded value verdicts are served again. With
    none passing, the video plays no closing line: 53.73 s, flagged short (ruling 148 (1)).
  - The clarification is in the delivery's review flags (m1/episode.ruling_flags).
- THE MONEY: the day $2.9392 of $5.00, room $2.0608. Rule G needs $1.20.
- Records: docs/m1/hand_20261211/b209/.
- THE LAUNCH: as build 208's, with --build-no 209 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_209_main.json.
- No commits in pp-m1 while it runs.

## BUILD 208: BUILD 207's LINE-UP RELAUNCHED (stated 06:58 ET, before it starts; NOT counted toward the three; the times first typed here, 07:25 and 07:2x, were guesses: corrected from the run's own clock)
- THE EXECUTION OWNER'S DECISION (06:55 ET, verbatim in docs/m1/OWNER_RULES_2026-12-11.md):
  - (a) a NARROW RULING on Simply Bitcoin 63d4eb7f only: the later sentence "is not coming from Bitcoin Core per se, but
    rather from various Bitcoin developers" is an elaboration, not a retraction;
  - (b) our own words carry the clarification;
  - (c) TFTC 7a8ea45f stays refused;
  - then relaunch 207's line-up; Resolution D (pure disfluencies) afterwards, lower priority.
- THE RULING (pp-m1 f8e0df503; ruling 10c9afad2ac3; m1/owner_rulings.by_ruling_63d4):
  - Like ruling A, in step A's first family (any role) and its second family; the pair tool mirrors the seal.
  - That clip only, RETRACTION the only code, and the retraction field holding exactly the recorded clarification.
  - PASS_BY_EXECUTION_OWNER_RULING_63D4 and the raw words in the records; an amendment in the seal's record.
  - Its sentence goes into the delivery's review flags (m1/episode.ruling_flags).
  - Tests: tests/m1/test_m1_ruling_63d4.py (11, on the real recorded verdicts and synthetic real changes). tests/m1:
    342 pass.
  - Mutations: R1, R3, R4 killed; R2 and R5 equivalent alone and killed together
    (docs/m1/rulings_20261211/mutations_63d4.json).
- THE PROOF, with the real router (06:52-06:54 ET):
  - Step A, both families, as the seal asks them, on 2ad87158 -> 365a9543 -> 63d4eb7f: PASS, every answer served from
    the record ($0.0000). 63d4eb7f's second-family RETRACTION passes by the ruling.
  - TFTC 7a8ea45f's two recorded refusals stay refused.
- NO RESERVE: the reordered line-up 2ad87158 -> 63d4eb7f -> 365a9543 ($0.0358) passes the first family (the ruling).
  - Its second family refuses 63d4eb7f in a NEW wording of the same clarification: "clarifies that the upcoming
    official proposal is not an official roadmap from Bitcoin Core per se, but an official roadmap from various Bitcoin
    developers".
  - Its words "roadmap" and "proposal" are outside the ruling's recorded words, so it fails closed.
  - FOR THE EXECUTION OWNER: widening the ruling to that paraphrase is yours to decide.
- THE LINES (condition (b): no "official" in our voice; the proposal is from Bitcoin developers). House style clean.
  - Closing: "Bitcoin developers expect to publish a post-quantum proposal in about a month, and using the new
    signature scheme is optional." (the execution owner's own example, 20 words, 62.73 s).
  - Rewrites: "Bitcoin developers are building quantum protection as an option, so holders storing coins for a decade can
    leave them untouched."; "The quantum fix Bitcoin developers are building is an option for each holder, not an
    order to upgrade."
  - Title: "An optional quantum upgrade from Bitcoin developers".
  - Caption: "bitcoin developers expect to publish a post quantum proposal in about a month, and using the new signature
    scheme is your choice."
  - Runtime 61.9-62.7 s; 63.9-66.1 s with an alternate.
  - The blind verdict (5/4, clips alone) is unaffected by the lines.
- THE MONEY: the day $2.8600 of $5.00, room $2.1400. Rule G needs $1.20.
- Records: docs/m1/hand_20261211/b208/.
- THE LAUNCH: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no 208 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_208_main.json --window-h 72 --deadline-s 10800
  --ceiling-usd 5.00 --owner-order "PBX 10 Dec 2026 07:43 ET: ..." --telegram
- No commits in pp-m1 while it runs.

## WAITING FOR NEW VIDEOS (06:00 ET)
- THE POOL at 05:47 ET (free): 825 moments, 4331 cuts. No video new since the 04:24 read.
- A search for long same-point supports for the bank's other opener (Simply Bitcoin 16c571e2: "nobody has cracked a
  single Bitcoin key") found nothing new that can pass:
  - TFTC 46a9513c starts at its file's head, where 47da84be failed CUTTABLE;
  - Altcoin Daily 1f90addd is not CUTTABLE on record;
  - the Digital Asset News cuts are on the video whose chat overlay failed the visual check twice.
- THE LAST PROBE (stated here after it was paid, $0.0287): Swan 2ad87158 -> Natalie Brunell 2871d5b8 -> Altcoin Daily
  d74a9a0b (37.22 s; one point: leave Satoshi's coins alone).
  - The lock passed it in play order (free).
  - Step A's first family refused 2871d5b8 after the opener: REFERENT_OUTSIDE. Its "If they don't have to do
    anything with Satoshi coins" means the community, which nothing before it supplies. The second family was not
    asked.
- THE MONEY:
  - the bank: $0.6310 of the order's $1.50;
  - the pair checks since 04:45 ET: $0.2461;
  - build 207's seal: $0.0221;
  - the day: $2.8242 of $5.00, room $2.1758. The $1.20 for a seal and render stays untouched.
- NEXT: a free pool check every 30 min (docs/m1/hand_20261210/pool_now.py). New videos are banked with
  m1/tools/bank_select.py and bank_run.sh. A line-up goes to the seal only when every answer passes:
  - the bank;
  - the lock in play order (lineup_lock.py);
  - step A, both families (m1/tools/step_a_after.py);
  - the blind verdict (clips_alone_first.py).

## BANK RUN 5 (05:42:54-05:47:01 ET, screen_20261211T104300Z; $0.0286)
- Both candidates passed the render's lock (no_difference) and were refused at the second listen (CUTTABLE):
  - Natalie Brunell 0995fea4, in: the recogniser runs on into the clip ('innovation,' 80 ms before it);
  - Anthony Pompliano 837c5ddf, out: the recogniser's sentence continues past the clip.
- The bank holds 13 clips. With Swan 2ad87158 the only opener reaching 36.7 s, what is left:
  - joins the blind verdict has already refused (quantum -> Satoshi's identity; quantum -> AI-code);
  - or Natalie 2871d5b8 after the opener, which opens on an unanchored "If they don't have to do anything with Satoshi
    coins" (a likely REFERENT refusal);
  - or the two clips whose heard words carry a self-correction (63d4eb7f, 7a8ea45f).
- So, as the order says: keep banking as new videos arrive. A fresh pool read began at 05:48 ET (free).

## BUILD 207: THE OUTCOME (05:39:04-05:40:40 ET; NOT counted toward the three)
- EDITORIAL ABSTENTION, $0.0221 in the run. Telegram END 70701. Services restored; production as before.
- The seal reused every answer paid before it: the lock, the per-clip checks, and the opener's hook and step A (PASS by
  ruling A). It then refused the line-up at "step A, second family":
  - clip 2, Simply Bitcoin 63d4eb7f~heard: RETRACTION from google:gemini-2.5-pro;
  - the opener and clip 1 passed both families (xai:grok-4.20 and gemini-2.5-pro);
  - no alternate for clip 2's slot.
- WHY (CORRECTED 06:30 ET; the first version of this paragraph was my guess, written as fact, and it was WRONG):
  - I wrote that the RETRACTION pointed at 63d4eb7f's self-repair ("one of biggest or one of Bitcoin's biggest tests")
    and that TFTC 7a8ea45f's pointed at "to to act" / "rush, rush". I had not read the verdicts' retraction fields.
  - They quote LATER words in the source that qualify the clip:
    - 63d4eb7f, gemini-2.5-pro (seal 207): "The speaker clarifies that the upcoming official road map is not coming
      from Bitcoin Core per se, but rather from various Bitcoin developers."
    - 63d4eb7f, grok (after 2ad87158, 05:32 ET): "not not an official road map coming from Bitcoin Core per se, but an
      official road map coming from various Bitcoin developers".
    - 7a8ea45f, grok (twice): "Granted, there could be a potential scenario where we do need to move fast, but it's
      like how do you make the right decisions in that space?"
  - The execution owner's order of 06:20 ET (Resolution D) was written on my wrong note.
- MY MISS: the second family is a pair-dependent check (asked in context, one batch on the line-up), and
  m1/tools/step_a_after.py asked only the first.
  - FIXED (pp-m1 5053616da, 684feb24a): seal_step_a asks both families as the seal does. First: the opener alone under
    ruling A, then each support after its heard predecessor. Then the second family on the whole line-up in one
    package.second_screen batch, with the owner's two rulings exactly where the seal applies them.
  - Tests: 9 in tests/m1/test_m1_bank_step_a_after.py. 5 of 5 mutations killed: the second family not asked; not one
    batch; ruling A on supports; ruling A on any code; NOT_OWN_SINCERE always passing.
- The campaign is not stopped. Hand builds 204-207 each ended as EDITORIAL ABSTENTION ("refused by the checks").
- NEXT: bank run 5 (05:42 ET) on two clean clip-2 candidates for 2ad87158 -> 365a9543 -> X, where X is at least
  16.26 s on a third channel:
  - Natalie Brunell 0995fea4 (16.70 s: "how everyone could make the choice", the same opt-in point);
  - Anthony Pompliano 837c5ddf (19.15 s: an upgrade so Bitcoin "becomes quantum safe").
  Then both step-A families and the blind verdict before any seal.

## BUILD 207, THE HAND ROUTE, FROM THE BANK (stated 05:40 ET, before it starts; NOT counted toward the three)
- BANK RUN 4 (05:19-05:29 ET, screen_20261211T101937Z): 6 same-point candidates, $0.0886.
  - 3 PASS as supports: Anthony Pompliano 001d5223, Natalie Brunell 2871d5b8, Simply Bitcoin 63d4eb7f.
  - 001d5223 cannot open: step A alone gave NOT_OWN_SINCERE, REFERENT_OUTSIDE, CONDITION_OUTSIDE; NOT_OWN_SINCERE is
    outside the owner's ruling A.
  - 3 FAIL: Swan 0dfa1780 and TFTC 47da84be (not CUTTABLE); DAN 75a15891 (16:9 only).
  - The bank now holds 13 clips on 8 channels. Its openers: Swan 2ad87158; Simply Bitcoin 16c571e2 (too short to make
    36.7 s).
- THE CHOICE (my editorial judgment; ONE point: Bitcoin's answer to the quantum threat is OPTIONAL; an official
  proposal is about a month away, and nobody is forced onto the new scheme):
  - Swan 2ad87158 (opener): "I should be able to add quantum protection to my Bitcoin without setting an expiration
    date on your ability to spend yours."
  - Bankless 365a9543: "If you don't want to use the new post -quantum signature scheme, you don't have to. right?
    Like That's the beautiful thing. We're just creating a new option for people ..." (the lock's adopted words).
  - Simply Bitcoin 63d4eb7f: "... developers are taking very seriously the post quantum threat. There's been
    proposals already ... We're going to get an official one in about a month or so." (the lock's adopted words).
  - 39.43 s of clips, three channels.
  - Alternates, banked, clip 1 only: Natalie Brunell 2871d5b8, Altcoin Daily d74a9a0b. Each keeps 36.7 s and three
    channels. No banked clip qualifies for the opener or clip 2.
  - No reserve line-up: Q1 is the only line-up whose every answer is PASS (the order: only such a line-up goes).
- EVERY ANSWER PASS before the seal:
  - per clip: the bank (BANK.json: runs screen_20261211T081435Z and screen_20261211T101937Z);
  - the render's lock in this play order (free, 05:30 ET);
  - step A after the predecessor: 2ad87158 -> 365a9543 PASS (from the record), 365a9543 -> 63d4eb7f PASS;
  - the blind clips-alone verdict, on the heard words: PASSES 5/4, both joins followable. Its through-line: "Bitcoin
    developers are creating optional post-quantum signature schemes to address quantum threats while preserving user
    choice for long-term holders."
  - The other order, 2ad87158 -> 63d4eb7f -> 365a9543, was refused at step A (2ad87158 -> 63d4eb7f: RETRACTION).
  - Pair checks since 04:45 ET: $0.0337 + $0.1003 (main), $0.0227 + $0.0086 (f), $0.0467 + $0.0054 (Q).
- THE LINES, house style clean. Closing (18-19 words; 61.9-62.3 s, 63.9-65.7 s with an alternate):
  - "Developers expect an official post-quantum proposal in about a month, and using the new signature scheme is
    optional."
  - Then its two rewrites.
  - Title: "A quantum upgrade Bitcoin holders can choose".
  - Caption: "bitcoin developers expect an official post quantum proposal in about a month, and using the new signature
    scheme is your choice."
- THE MONEY:
  - The bank's runs: $0.6024 of the order's $1.50 (runs 1-4: $0.0153, $0.0087, $0.4898, $0.0886).
  - The day: $2.7448 of $5.00, room $2.2552. Rule G needs $1.20.
- THE DRY RUN (free, 05:38 ET): 29 PASS. 3 FAIL only for what the launch's start creates (the lock service, the scorer,
  PRODUCTION_BEFORE).
- Records: docs/m1/hand_20261211/b207/.
- THE LAUNCH: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no 207 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_207_main.json --window-h 72 --deadline-s 10800
  --ceiling-usd 5.00 --owner-order "PBX 10 Dec 2026 07:43 ET: Deliver me a video with this new route you're
  describing. Regarding the 186 lineup crossed stories that automation can't: go ahead and allow it, whatever
  discernment and your best judgment." --telegram
- No commits in pp-m1 while it runs.

## BANK RUN 3, THE PAIR CHECKS, AND BANK RUN 4 (written 05:30 ET; stated before paying)
- THE LINE-UP'S LOCK (04:41 ET, free): Swan 2ad87158 (hook) no_difference; Altcoin Daily d74a9a0b (clip) adopted (the
  approved words stand); Coin Bureau 51f80353 (clip) no_difference. Every answer was already on file.
- BANK RUN 3 (04:42-05:10 ET, screen_20261211T094206Z): 19 candidates. $0.4898.
  - 4 PASS: Simply Bitcoin 2ffac6dd, 16c571e2 (opener and support), 05ef1109; Natalie Brunell 4e938cdd.
  - 12 FAIL:
    - CUTTABLE: Bankless 38225670, Simply Bitcoin ed976cdc and b2143a5a, Bitcoin Mechanic d8cccd2e;
    - lock holds: Altcoin Daily 6c251094 (ruling 73), Simply Bitcoin e7745b43 and CoinTelegraph 0747e603 (ruling 143,
      a material word), Bitcoin Mechanic a93b67a6 and DAN 0f0555d1 (mid-sentence);
    - ruling 93: Fox Business bacd6922 (a DOW ticker), DAN 6806e890 (a lower third the crop cuts);
    - the out edge: DAN 339d0d6a.
  - 3 UNMEASURED: the lock service's window downloads failed for TFTC 0cf7ff96, Coin Bureau 3873a2b7 and Natalie
    36807558. The same command through the shim downloads by hand in 32-42 s; likely contention against
    select_passages' 120 s limit while the bank downloads in parallel.
  - BANK: 10 clips, 2 openers (Swan 2ad87158; Simply Bitcoin 16c571e2, 5.08 s, too short to make 36.7 s).
- THE PAIR CHECKS (paid, from the bank only):
  - MAIN, Swan 2ad87158 -> Altcoin Daily d74a9a0b -> Coin Bureau 51f80353 (38.88 s): step A after the predecessor
    PASS, PASS ($0.0337). The blind verdict REFUSED it ($0.1003): through-line "none", supports 1 and 1 under the floor
    of 3, both joins not followable ("abrupt jump from quantum protection to Satoshi's identity").
  - (f), 2ad87158 -> 51f80353 -> TFTC 7a8ea45f (38.22 s): step A PASS, PASS ($0.0227; 7a8ea45f on its heard words).
    The blind verdict REFUSED it ($0.0086): "no link from quantum protection to AI/code vulnerabilities".
  - (b), 2ad87158 -> 51f80353 -> Natalie 4e938cdd: NOT ASKED. 4e938cdd has no lock answer on file in the clip role.
  - What it taught: the judge wants ONE narrow point with each clip answering the one before. The bank's
    same-point clips cannot reach 36.7 s on three channels.
- BANK RUN 4 (next): 6 unasked cuts from the 04:24 pool read, on ONE point: what happens to Satoshi's coins (freeze
  them?).
  - Openers: Anthony Pompliano 001d5223 ("What's going to happen to Satoshi's coins? Are we going to freeze them?");
    DAN 75a15891 ("discussions about reallocating Satoshi's Bitcoin to miners ... That's ridiculous").
  - Supports: Swan 0dfa1780 ("I'd rather see every coin attributed to Satoshi hit the market tomorrow than ... cut off
    somebody else's right to move their coins"); TFTC 47da84be ("no ... evidence ... ECC is actually broken ... an
    unforced error ... It should not be done if it can be avoided"); Natalie 2871d5b8; Simply Bitcoin 63d4eb7f.
  - Target line-ups: 001d5223 -> 0dfa1780 -> 47da84be (39.01 s); 75a15891 -> 0dfa1780 -> 47da84be (42.00 s).
  - Money: at most $0.98 (the order's $1.50 less $0.5138), keeping $1.20 of the day's room.

## BANK RUN 2, THE DOWNLOADER, AND WHAT IS NEXT (written 04:45 ET; stated before paying)
- BANK RUN 2 (04:24-04:37 ET, screen_20261211T092424Z): 17 candidates. 2 PASS: TFTC 7a8ea45f and Altcoin Daily
  d74a9a0b, both as supports. Neither as an opener: the hook bar, scroll 2 < 3; and 0 ms of quiet before the hook's
  onset. 15 UNMEASURED. $0.0087. The lock-folder fix worked live: every request went to the service's folder.
- WHY 15 WERE UNMEASURED: YOUTUBE REFUSED THE COOKIE SESSION.
  - From about 03:15 ET, every media URL fetched with the cookies answered HTTP 403: the checks' 480p sheet, their
    audio windows, every route of the lock service, and the render's own format 137+140.
  - A fresh copy of the live cookies gets the same 403 (the live file was rotated at 04:30 ET). The same calls
    WITHOUT cookies download (measured 04:19-04:43 ET).
  - This would also have stopped any render.
- THE FIX (pp-m1 c629cc672): the run's downloader (m1/launch.ytdlp_shim, RUN/bin/yt-dlp) still uses the cookies
  first, as build 178 needs. A call that fails with them is made ONCE more without any: the shim's own and the
  caller's --cookies are both removed.
  - Tests: tests/m1/test_m1_ytdlp_shim.py runs the real script under /bin/sh (4 tests). 4 of 4 mutations killed.
    tests/m1: 326 pass.
  - Proven live at 04:40 ET: the cookie call got 403, the retry fetched 13.70 s.
  - No check, bar, prompt or threshold is changed.
- STEP A AFTER THE PREDECESSOR (pp-m1 173b66bcb): m1/tools/step_a_after.py now asks exactly what the seal asks.
  - It takes whole line-ups. It reads the lock's answers from file in each clip's line-up role and judges each
    adopted clip on the words the lock heard (package.heard).
  - Tests: tests/m1/test_m1_bank_step_a_after.py (4, on Bankless 365a9543's real adoption). 4 of 4 mutations killed.
- THE MAIN LINE-UP (my editorial choice from the bank's 6 play orders; one point: quantum protection, Satoshi's
  coins, and where the real threat is today):
  - Swan 2ad87158: "I should be able to add quantum protection to my Bitcoin without setting an expiration date on
    your ability to spend yours".
  - Altcoin Daily d74a9a0b: "Satoshi's probably dead ... Because Bitcoin is the most decentralized, it will probably
    take the longest".
  - Coin Bureau 51f80353: "AI doesn't need to crack Bitcoin's cryptography to steal billions ...".
  - 38.88 s of clips, three channels. 51f80353 reaches a render only until 07:30 ET.
  - TFTC 7a8ea45f is not used: step A refused it twice after different openers (RETRACTION).
- NEXT (bank_run3.sh):
  1. The lock service up.
  2. The main line-up's lock, in its play order (free; d74a9a0b has been answered only as an opener).
  3. BANK RUN 3: the 19 candidates neither banked nor refused, budget $1.47 (the order's $1.50 less runs 1-2),
     keeping $1.20.
  4. Restore.
  Then, paid and small: step A after the predecessor for both joins, and the blind verdict. Only all-PASS goes to
  `m1/launch.py hand`.

## THE BANK, RUN 1: THE OUTCOME (03:14:29-04:17:36 ET; screen_20261211T081435Z)
- 26 candidates. RESULT: 4 PASS (banked), 1 FAIL, 21 UNMEASURED, 0 NOT_ASKED. The bank spent $0.0153 (the run's
  record, bank_usd). The day stands at $2.0744 of $5.00. The ledger's room printed by `restore` ($-0.5744) is
  measured against its default $1.50 ceiling, not the day's $5.00 cap.
- WHY 19 WERE UNMEASURED: THE BANK'S OWN DEFECT, at the lock.
  - The bank asked the lock through lean_ops' default request folder (tests/package/proof/lock_requests).
  - The lock service that `m1/launch.py start` brings up reads only its run's folder: PP_LOCK_PRECHECK_EXTRA, here
    RUN/lock_requests/20261211T081429Z. That folder was never written.
  - All 13 requests (for 19 candidates) timed out unanswered. Only 5 candidates' lock answers were already on file.
  - FIX (pp-m1 38e6b83ec, 6e0ac980f): the bank takes the folder from the start script the service's session runs
    (RUN/ns/lockcheck.start.sh). It refuses when the script names no folder, or one outside this run's
    lock_requests.
  - Tests: tests/m1/test_m1_bank.py, 11 pass. They run main() with everything around the lock stubbed; the request
    lands where the service reads.
  - 3 of 3 mutations killed: the original defect, any folder accepted, a refusal not stopping the run.
  - The 13 unread requests are kept in docs/m1/bank/run1/unread_lock_requests/.
- WHY 2 WERE UNMEASURED: a YouTube 403, not transient.
  - Simply Bitcoin 16c571e2 (the visual's sheet) and ed976cdc (the second listen's audio), videos loGLtYfcR9Y and
    EBP-lyQUSTk.
  - Every download of these sections returns HTTP 403 Forbidden from googlevideo. In 16c571e2's case that is the
    480p format yt-dlp picks (itag 397, from the visionos client).
  - Measured at 04:19 ET with the run's downloader (RUN/bin/yt-dlp) and again with deno on PATH: the same 403.
  - The retry (item 3) did its 3 tries; both stay fail-closed, as the order says.
  - The lock service's own fallback (format avc1, no m3u8) fetched loGLtYfcR9Y at 02:39 ET. The per-clip checks
    have no such route, and no check is changed (the order).
  - These two videos' clips are left out of the bank until they download.

## THE BANK, RUN 1 (stated before paying, 03:14 ET)
- WHAT: m1/tools/bank.py on 26 single clips (docs/m1/bank/run1/bank_cands_0304_final.json), cheapest first, each clip
  stopped at its first refusal. The lock service comes up for it (m1/launch.py start) and goes down after
  (restore, the run script's EXIT trap): docs/m1/bank/run1/bank_run.sh.
- THE CHOICE (my editorial judgment on the free selection m1/tools/bank_select.py, 44 cuts from the 03:04 ET read):
  - KEPT: the material on one current point, the quantum and curve debate and its Satoshi-coins side:
    - openers: Simply Bitcoin 2ffac6dd, 16c571e2, 05ef1109; Swan 2ad87158, b281a3dc; Bankless 365a9543, 38225670;
      TFTC 7a8ea45f; Altcoin Daily d74a9a0b, 6c251094;
    - supports: Swan c1de0bd4; Simply Bitcoin e7745b43, ed976cdc, b2143a5a; TFTC 0cf7ff96; Fox Business bacd6922;
      Digital Asset News 6806e890, 0f0555d1, 339d0d6a; the new Bitcoin Mechanic video (0.9 h old) d8cccd2e,
      a93b67a6; Natalie Brunell 4e938cdd, 36807558; CoinTelegraph 0747e603; Coin Bureau 3873a2b7.
  - ADDED BY HAND: Coin Bureau 51f80353, which passes every per-clip check on record. Its window reaches a render
    only until about 07:30 ET.
  - DROPPED, with the reason per cut in bank_cands_0304_dropped.json: 51c83944 (hook onset 30 ms, build 206),
    8e16c30f and 50eff330 (step A hypothetical), and 16 off the point.
- THE MONEY: at most $1.50 over the day's spent + held at the start. The day's room never falls under $1.20 (one seal
  and its render). Recorded answers are served unpaid. The running cost is in the run's log line by line and is
  stated here after the run.

## HANDOFF (written 02:53 ET 11 Dec, before a context compaction; read this first)
- THE STATE:
  - 0 of 3 acceptance episodes delivered; 13 of 15 attempts used.
  - Hand builds 203, 204, 205 and 206 all ended without a video. The hand route is never counted toward the three.
  - Nothing is running. The day D20261210 (21:10 ET 10 Dec to 21:10 ET 11 Dec) stands at $2.0591 of $5.00, room
    $2.9409. The D20261209 ledger is STOPPED: the owner's step only, never cleared by us.
- THE OWNER'S RULINGS A, B, C (11 Dec 00:55 ET) landed and are proven: docs/m1/OWNER_RULES_2026-12-11.md; pp-m1
  0593800ea (B), 33a6ea565 (A), 497eb93da (C); 21 of 21 mutations killed (docs/m1/rulings_20261211/). Hook bar and ruling
  93 not ruled.
- THE ORDER IN FORCE: the execution owner's of 11 Dec 03:00 ET. Change how we spend, not what checks decide; no check,
  bar, prompt or threshold changes.
  - (3) DONE (pp-m1 8115e48df; 9 of 9 mutations KILLED, docs/m1/order_20261211_0300/mutations_retry.json):
    every downloader call behind a per-clip check (the frame sheet's section, the word checks' audio window,
    a post_live whole stream) goes through transcript_truth.download: 3 tries, 30 s then 90 s between them;
    only a non-zero exit or a timeout is tried again; after the last try it fails closed as before, and the
    record names each try's exit and the downloader's ERROR line. CAVEAT: build 206's failures were about 8
    minutes apart on the same section, so these retries would probably NOT have saved its opener. The
    order as written: a check UNMEASURED by a transient tool failure (build 206: the visual's yt-dlp
    contact sheet) is retried 3 times with backoff; still unmeasured after that, it stays fail-closed.
  - (1) THE BANK: docs/m1/bank/BANK.json.
    - Fresh pool, 72 h, newest and best-evidence first.
    - Skip the channels whose crop failed: Bitcoin Magazine, CoinDesk, Bloomberg, Yahoo Finance, What Bitcoin Did,
      Scott Melker.
    - Every per-clip check on SINGLE clips, cheapest first, stopping at the first refusal: free filters -> lock
      pre-check + CUTTABLE + the out edge's free part -> second listen -> out edge -> hook bar (openers) -> step A alone
      (openers, ruling A) -> visual 9:16 -> exclusion.
    - Aim: >=3 openers and >=8 supports on >=5 channels.
    - Budget: up to $1.50, the running cost stated here every ~$0.30; always keep $1.20 for one seal and render.
  - (2) ASSEMBLE ONLY FROM THE BANK: 3 clips, 3 channels, >=36.7 s, one point. Pay only step A after the predecessor
    (each join) and the blind verdict. Only an all-PASS line-up goes to `m1/launch.py hand`. Otherwise keep banking,
    with a free pool check every 30 min; never seal unscreened clips again.
  - (4) the episode's screen reads BANK.json's passes as evidence (confirm with a test, change nothing else). The
    story builder waits on the owner's word about its key: not ours to touch.
  - (5) this block.
- PATHS AND TOOLS:
  - Pool reads: /home/ultron/pp_m1_out/inputs/hand_20261211/pool_72_HHMM.json. The latest is 0218: 833 moments.
    Written by docs/m1/hand_20261210/pool_now.py OUT 72 3 (free, ~8 min).
  - fresh_probe.py, fresh_openers.py (same folder).
  - The paid single-clip tools run in the build stage:
    /home/ultron/pp_m1_out/inputs/hand_20261210/tonight/stage_env.sh RUN CAP env PP_WINDOW_H=72 python3 -B <tool>.
    - the hook bar: /home/ultron/pp_m1_out/inputs/hand_20261210/hooks_first.py SPECS OUT ID... --all;
    - step A alone: m1/tools/step_a_opener.py SPECS OUT ID...;
    - the blind verdict: m1/tools/clips_alone_first.py SPECS OUT NAME:id,id,id.
  - The hand launch: as build 206's section below (--window-h 72 --deadline-s 10800 --ceiling-usd 5.00 --owner-order
    ... --telegram). No commits in pp-m1 while a run is live.
- WHAT THE RECORDS SAY PER CUT (the seals and screens of 8-11 Dec):
  - PASSES EVERY CHECK: Coin Bureau 51f80353 (support); Swan 2ad87158 (every opener check; step A by ruling A);
    Bankless 365a9543 (support after 2ad87158).
  - FAILS:
    - not CUTTABLE: Altcoin Daily 1f90addd and 6c251094's moment, TFTC 49891e12, TFTC 9c1de87d;
    - step A in context: TFTC 7a8ea45f (RETRACTION after 2ad87158 and after 2ffac6dd); What Bitcoin Did a2e4b273 after
      Simply Bitcoin 16c571e2;
    - the lock mid-sentence: TFTC 12e09f11;
    - hook onset: Simply Bitcoin 51c83944;
    - ruling 93 bug: What Bitcoin Did ddaefc12;
    - step A hypothetical: Altcoin Daily 8e16c30f.
  - UNMEASURED (transient): Simply Bitcoin 16c571e2's visual (its hook 3/5/4, step A plain, CUTTABLE and out edge
    passed).
- STANDING RULES: local commits only, nothing pushed, production untouched. The stop hook's complaint about
  production's three files: no action. Never print .env or keys. Telegram review delivery only.

## BUILD 206: EDITORIAL ABSTENTION (02:39:02-02:50:14 ET; written 02:52 ET)
- Nothing delivered; 11.2 min; Telegram END 70696; the launcher restored itself, production as before. Records:
  seal_20261211T073913Z (the main), seal_20261211T074904Z (the reserve).
- THE MAIN (Simply Bitcoin 16c571e2 -> What Bitcoin Did a2e4b273 -> Coin Bureau 51f80353): HARD_REJECTED at clips.
  - THE OPENER 16c571e2: step A, CUTTABLE and the out edge passed. Its 9:16 visual check was UNMEASURED: yt-dlp could
    not fetch the video's section for the contact sheet. CORRECTED at 03:01 ET: my 02:51 ET fetch used the shell's yt-dlp 2026.08.19 with no cookies, not
    the run's. The run's OWN downloader (RUN/bin/yt-dlp: the private 2026.10.21 with a fresh copy of the cookies)
    fetched the same section at 02:54 ET. Inside the run, another section of the same video (51c83944's) downloaded at
    02:46:45, between the two failures. The downloader's stderr was captured but never recorded, so the cause is not
    known; it is recorded from now on (item 3 below).
  - Its alternate 51c83944 passed the visual and the hook bar (3/5/4) but failed the hook ONSET (G17a: 30 ms of quiet
    before the first word, under 90 ms).
  - What Bitcoin Did a2e4b273 failed step A after the opener (REFERENT_OUTSIDE, CONDITION_OUTSIDE: its 'each bit').
  - TFTC 12e09f11 was held at the lock (ruling 162 (1): it ends mid-sentence, on 'it,').
  - What Bitcoin Did ddaefc12 failed the 9:16 visual check (the channel's bug outside the frame).
  - Coin Bureau 51f80353 PASSED every check again.
- THE RESERVE (Simply Bitcoin 51c83944 -> TFTC 12e09f11 -> Coin Bureau 51f80353): HARD_REJECTED at clips, on the same
  answers (the opener slot: 51c83944's onset; 16c571e2 UNMEASURED again at the visual).
- THE MONEY: $0.2052 in the run ($0.0667 before it); the day $2.0591 of $5.00; room $2.9409. An abstention: the campaign
  is not stopped.

## BUILD 206, THE OWNER'S HAND ROUTE, CHOSEN AGAIN FROM WHAT 205 TAUGHT (written 02:38 ET)
- WHY: the owner's order of 10 Dec 07:43 ET, as carried at 07:50 ET: 'choose again from what the refusals taught, as long
  as the spend rule allows'. Build 205's opener held, but its supports failed. Tonight's fresh material (02:18 ET) brings
  a new Simply Bitcoin video, whose openers pass the hook bar AND step A plainly.
- THE MAIN: Simply Bitcoin 16c571e2 -> What Bitcoin Did a2e4b273 -> Coin Bureau 51f80353, 39.0 s of clips, three channels.
  - The opener: 'AI hackers are breaking into more government systems every day, and yet nobody has cracked a single
    Bitcoin key.' It passed the hook bar at 3/5/4 and step A plainly.
  - What Bitcoin Did a2e4b273: at $20 million to crack a key, a holder of 10 bitcoin is fine.
  - Coin Bureau 51f80353: AI need not crack the cryptography; the code around it is vulnerable.
  - Both supports pass every per-clip check on record.
  - THE BLIND VERDICT, paid first: PASSES 4/4, both joins followable: 'AI hackers can't crack Bitcoin's secure keys but
    can still steal crypto by exploiting other vulnerabilities in the industry.'
  - Title 'The weak spot is code, not Bitcoin's keys' (the first title opened on a possessive, which the house style
    refuses).
- THE RESERVE: Simply Bitcoin 51c83944 ('Bitcoin's curve hasn't been broken, but the pressure to replace it has never
  been higher.'; hook 3/5/4, step A plainly) -> TFTC 12e09f11 ('broken' to a cryptographer is not cracked) -> Coin Bureau
  51f80353, 38.05 s.
  - Its blind verdict, paid first, PASSES 4/3 with both joins followable.
  - With Bitcoin Magazine ad6d6681 as clip 2 it had flagged a join, so ad6d6681 is an alternate.
- PAID FIRST (02:27-02:37 ET, $0.0667):
  - the hook bar on six new openers ($0.0282);
  - step A on two ($0.0197);
  - four blind verdicts ($0.0188).
  The blind-verdict tool had read the pool at a fixed 48 h; fixed to the run's own window (pp-m1 53c5e606b). It had
  stopped before its call, so nothing was paid.
- Records: docs/m1/hand_20261211/b206/ (the choices with every alternate, rejection and the evidence per cut).
- THE MONEY: --ceiling-usd 5.00. The day is at $1.8539, room $3.15; the hand route's rule G needs $1.20. Attempt 14 runs
  only with rule G's $2.45 left and fresh stories (still none at 02:24 ET).
- THE LAUNCH: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no 206 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_206_main.json --reserve
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_206_reserve.json --window-h 72 --deadline-s 10800
  --ceiling-usd 5.00 --owner-order "PBX 10 Dec 2026 07:43 ET: Deliver me a video with this new route you're
  describing. Regarding the 186 lineup crossed stories that automation can't: go ahead and allow it, whatever
  discernment and your best judgment." --telegram

## THE NEXT HAND CHOICE (written 02:27 ET)
- THE POOL (free, 02:18 ET, inputs/hand_20261211/pool_72_0218.json): 833 moments, 108 new since 01:41 ET, 100 cuts free
  to open. Among them is Simply Bitcoin's new video loGLtYfcR9Y (9.3 h; its channel's crop passes 3 of 3 on record).
  The story builder still finds 0 claims, so no new story exists: the episode mode would see only the old stories,
  and attempt 14 waits for them (the order: no attempt on stale material).
- STEP (1) AGAIN, PAID, stated before paying (about $0.03, the seal's own call and bar, 72 h): the hook bar on six new
  openers:
  - Simply Bitcoin 16c571e2 'AI hackers are breaking into more government systems every day, and yet nobody has
    cracked a single Bitcoin key.';
  - 51c83944 'Bitcoin's curve hasn't been broken, but the pressure to replace it has never been higher.';
  - 6e06a8c9 '... if your setup is right, you shouldn't need a deadline at all.';
  - 6a88cc67 (nine developers made post-quantum signatures their priority);
  - 163a391c (KYC for the math itself);
  - Digital Asset News 9f24bc45 (two red years in a row).

- THE HOOK BAR (02:27-02:29 ET, $0.0282; inputs/hand_20261211/hooks_fresh_b.json): four new openers PASS: 16c571e2
  3/5/4, 51c83944 3/5/4, 6a88cc67 3/5/4, 163a391c 3/4/4; 6e06a8c9 2/3/4 and 9f24bc45 2/4/3 fail.
- NOW (02:30 ET), PAID, stated before paying (about $0.035):
  - step A alone on 16c571e2 and 51c83944 (m1/tools/step_a_opener.py);
  - the blind verdict on Simply Bitcoin 16c571e2 -> What Bitcoin Did a2e4b273 -> Coin Bureau 51f80353 (39.0 s; both
    supports pass every per-clip check on record). The point: AI breaks into government systems, yet nobody has
    cracked a Bitcoin key; a key costs millions to crack; AI steals through vulnerable code instead.

## BUILD 205: EDITORIAL ABSTENTION (02:02:49-02:17:03 ET; written 02:17 ET)
- Nothing delivered; Telegram START 70693, END 70694; 13.8 min; the launcher restored itself, production as before.
  Records: seal_20261211T070301Z (the main), seal_20261211T071119Z (the reserve), episodes/hand_b205_20261211T070250Z.
- THE OPENER PASSED EVERY OPENER CHECK, in both seals: Swan 2ad87158.
  - The lock, and step A judged alone, PASS BY THE OWNER'S RULING A (its 'your'/'yours' and the freeze debate around it).
  - CUTTABLE, the out edge, the exclusion check and the 9:16 visual check.
  - The hook bar, 3/4/3; and step A's second family.
  - No opener had passed all of them since 2 Dec.
- THE MAIN (Swan -> TFTC 7a8ea45f -> Altcoin Daily 1f90addd): refused at the blind verdict.
  - TFTC 7a8ea45f failed step A after the opener (RETRACTION, as once before after Simply Bitcoin 2ffac6dd).
  - The new Altcoin Daily 1f90addd was not CUTTABLE.
  - Round 1 (Bankless 365a9543 -> What Bitcoin Did a2e4b273): every per-clip check PASSED, but the blind check could not
    follow the join.
  - Round 2 (-> Coin Bureau 51f80353): rated 1. HARD_REJECTED at medley.
- THE RESERVE (Swan -> Altcoin Daily 1f90addd -> Bankless 365a9543): refused at the clips.
  - 1f90addd was not CUTTABLE again.
  - What Bitcoin Did a2e4b273 passed its checks; the blind verdict rated it under 3 there.
  - TFTC 49891e12 was not CUTTABLE. HARD_REJECTED at clips.
- WHAT IT TAUGHT, for the choice that follows:
  - The opener holds.
  - Bankless 365a9543 passes every per-clip check after it.
  - The third clip must carry the same point, optional protection with no deadline: the cost-of-cracking and
    vulnerable-code clips do not.
  - Neither new Altcoin Daily cut nor TFTC 49891e12 is cuttable.
- THE MONEY: $0.3073 in the run ($0.0570 before it); the day $1.7873 of $5.00; room $3.2127. An abstention: the campaign is
  not stopped.

## BUILD 205, THE OWNER'S HAND ROUTE, ON THE FIRST FRESH MATERIAL (written 02:02 ET)
- WHY NOW: the execution owner's order of 11 Dec 01:05 ET, step (2): rulings A, B and C are proven; the pool has held
  material newer than the 20:16 ET read since 01:40 ET (the free probe). Step (1), the hook bar on the fresh openers, is
  done: the one that passed, Altcoin Daily 8e16c30f, is refused by step A alone as hypothetical. Not counted toward the
  three (ACCEPTANCE's hand-route table).
- THE CHOICE, as main: Swan 2ad87158 -> TFTC 7a8ea45f -> Altcoin Daily 1f90addd, 42.65 s of clips, three channels.
  - THE POINT: Bitcoin can already offer quantum protection as an option (a quantum safe transaction works today for
    about a dollar), so nobody's coins need a deadline and nobody should rush.
  - THE OPENER: the owner's own example. It passed the hook bar at 3/4/3 and step A by ruling A on its fresh answer.
  - Altcoin Daily 1f90addd is new tonight (published 10 Dec 18:49 ET).
  - Closing lines of 19-20 words; title 'Quantum protection without a deadline'.
- THE RESERVE: Swan 2ad87158 -> Altcoin Daily 1f90addd -> Bankless 365a9543 (the new scheme is an option nobody has to
  use), 39.97 s; title 'Quantum protection as an option, not a deadline'.
- THE RECORDS: every alternate, every rejection and the evidence per cut are in each choice's why. Records:
  docs/m1/hand_20261211/b205/ (and the first drafts, with what refused them).
- PAID FIRST (01:49-01:59 ET, $0.0570 in all):
  - the hook bar on three fresh openers ($0.0155);
  - step A alone on 8e16c30f ($0.0139);
  - the blind clips-alone verdict on four orders ($0.0286).
  - THE FIRST DRAFT (the Altcoin Daily clip second) flagged its last join, so it is not used: a bridge is a bet on the
    seal's own verdict.
  - The first reserve (with Simply Bitcoin 2ffac6dd) failed the through-line check on the words 'There is no urgent
    need', a quirk of the check's 'none' pattern, recorded here for the owner and not changed.
  - THE MAIN AND THE RESERVE ABOVE PASS: 4/5, every join followable, a through-line stated.
- RULING B: each alternate alone keeps 36.7 s of clips; two slots replaced at once may not, and then the length rule
  refuses that line-up at 'lines'.
- THE MONEY: --ceiling-usd 5.00, the day's cap. The day is at $1.4800, room $3.52; the hand route's rule G needs $1.20
  for a seal and the render. The episode (step (3), attempt 14 of 15) runs only if rule G's room ($2.45 from the
  screen on) is still there after this.
- THE LAUNCH: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no 205 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_205_main.json --reserve
  /home/ultron/pp_m1_out/inputs/hand_20261211/MANIFEST_HAND_205_reserve.json --window-h 72 --deadline-s 10800
  --ceiling-usd 5.00 --owner-order "PBX 10 Dec 2026 07:43 ET: Deliver me a video with this new route you're
  describing. Regarding the 186 lineup crossed stories that automation can't: go ahead and allow it, whatever
  discernment and your best judgment." --telegram

## THE EXECUTION OWNER'S ORDER OF 11 Dec 01:05 ET: THE OWNER'S RULINGS A, B, C, LANDED AND PROVEN (written 01:32 ET)
- The owner's words and each ruling as implemented, with the proof: docs/m1/OWNER_RULES_2026-12-11.md.
- B (pp-m1 0593800ea): a line-up under 36.7 s of clips is too short.
  - One floor, 36.7 s, for the enumerator, the fillers and the screen; the 30 s floor of 9 Dec is withdrawn and
    question (d) is closed.
  - Tonight's pools as build 202 enumerated them: 48 h 19,116 → 10,512 line-ups, 72 h 100,214 → 49,528.
- A (pp-m1 33a6ea565, m1/owner_rulings.py, ruling 71f888e00f97): an opener judged alone that states its own complete
  claim passes REFERENT_OUTSIDE / CONDITION_OUTSIDE by the ruling, recorded as PASS_BY_RULING.
  - It passes only when its outside words are the speaker, the listener or people in general, and its outside
    conditions are the setting.
  - Earlier opener-only refusals are asked again under it.
  - THE PROOF, paid, fresh (01:17-01:21 ET, $0.1668 of $0.30): #13 Swan 2ad87158 PASSES BY THE RULING; #1, #2, #4, #5,
    #6, #8, #10 and #11 stay REFUSED; #3 and #7 REFUSED (NOT_OWN_SINCERE); #9 passed outright; #12 PASSES BY THE RULING
    ("We").
- C (pp-m1 497eb93da, providers.Router._clear_after_late): the stop an abandoned call set clears itself when its own
  late answer is booked at the vendor's reported cost with nothing held, recorded in stops_cleared with ruling "C".
  - It stays the owner's step with an unreported cost, no answer, anything held, a bill over its reservation, or any
    other cause.
- PROVEN:
  - tests/m1 rc=0, 296 passed; the lock suites rc=0, 54 passed; test_ceiling, test_ledger_router and test_deadline: 44
    passed.
  - 21 mutations, every one KILLED by a failing test (docs/m1/rulings_20261211/mutate_1211.py, mutations_1211.json). A
    mutation whose file does not compile earns no credit: the first run's A6 was such a case; it was fixed and rerun.
- NOW: the order's condition for any further paid step is material newer than the 20:16 ET read. The free probe (every
  30 min, /home/ultron/pp_m1_out/inputs/hand_20261211/fresh_probe.log) reads it STALE (719 moments, newest video 10 Dec
  12:30 ET; the story builder 0 claims). No attempt is spent on stale material.
- FRESH MATERIAL (01:41 ET): the free probe read the pool FRESH at 01:40 ET: 726 moments (719 before); 7 new, all
  from one Altcoin Daily video published 10 Dec 23:49Z (18:49 ET); the ledger's rows 1,869 (1,331 at 01:09 ET), so
  ingestion is catching up and more moments are likely. A full pool read (free) runs now. STEP (1), PAID NEXT, stated
  before paying: the hook bar (hooks_first.py, the seal's own call and bar, at the 72 h window) on the new moments'
  free openers, about $0.005 each, under the day's $5.00 cap.
- STEP (1) DONE (01:49-01:50 ET, $0.0155; inputs/hand_20261211/hooks_fresh_a.json): the hook bar on the fresh
  openers: Altcoin Daily 8e16c30f "If I want to destroy Bitcoin, I would just fund infinite developers who are very
  talented and tell them to make it better." 4/5/3 PASSES; 5aaaa137 ("... He says that the fear has gone further than
  the facts.") 3/2/4 and 1f90addd ("My perspective on the matter ...") 2/2/3 fail.
- NOW (01:51 ET), PAID, stated before paying: step A asked alone, fresh, on 8e16c30f (m1/tools/step_a_opener.py, one
  call, about $0.012): the seal's first question of an opener, asked first because the line is ironic and
  conditional. Then the hand route's choice (step (2)), stated here before its launch.
- STEP A ON 8e16c30f (01:52 ET, $0.0139): REFUSED, view hypothetical (NOT_OWN_SINCERE; neither owner ruling covers it).
- STEP (2), THE HAND ROUTE, CHOSEN (01:56 ET, free; inputs/hand_20261211/choice_205_*.json, MANIFEST_HAND_205_*.md):
  - MAIN: Swan 2ad87158 (the owner's own example: protection for me, no expiration date on your coins) -> Altcoin
    Daily 1f90addd (new tonight: the fear was overdone; a quantum safe transaction works on Bitcoin today for about a
    dollar) -> TFTC 7a8ea45f (everybody is forced to act swiftly; in Bitcoin you never want to rush): 42.65 s, three
    channels. The point: protection is already an option, so no deadline on anyone's coins and no rush.
  - RESERVE: the same opener and fact, then Simply Bitcoin 2ffac6dd (not an imminent threat; years away): 37.71 s.
  - Every alternate keeps 36.7 s of clips; every closing line has 19-20 words (60-70 s with any alternate); both
    manifests pass read_manifest and the house style.
  - The opener passed the hook bar (3/4/3) and step A by the owner's ruling A on its fresh answer; the seal asks every
    check again.
  - NOW, PAID (stated before paying): the blind clips-alone verdict (the seal's own call) on both orders, about $0.01
    each. Then, if they pass, the launch of build 205 (hand) is stated here before it starts.
- THE BLIND VERDICTS (01:56 ET, $0.0139): MAIN passes, but it flags the join Altcoin Daily -> TFTC ('an abrupt shift to
  general rushing advice'). RESERVE reads well (clips 5/4, no join flagged) but fails package._line_ok: its through-line
  begins 'There is no urgent need ...', and the check's NO_LINE pattern takes any line beginning 'there is no' for 'no
  through-line'. That is a quirk of the check, recorded here for the owner; the check is not changed.
- NOW (01:59 ET), PAID, stated before paying: the blind verdict on two more orders, about $0.016:
  - M2: Swan 2ad87158 -> Altcoin Daily 1f90addd -> Bankless 365a9543, 39.97 s;
  - M4: the main reordered, Swan 2ad87158 -> TFTC 7a8ea45f -> Altcoin Daily 1f90addd, 42.65 s.
  The aim is a line-up whose joins a viewer follows with no bridge. A bridge offered at a join the seal's own verdict
  does not flag refuses the whole seal.
- WHEN FRESH MATERIAL ARRIVES, in the order's order, each stated here before paying: (1) the hook bar on fresh openers
  (cents), (2) the hand route by the build 186 route on a line-up I believe in, (3) the episode mode, attempt 14 of 15,
  only with rule G's room.

## THE EXECUTION OWNER'S ORDER OF 10 Dec 23:50 ET (FREE WORK ONLY): WHY NO VIDEO (written 11 Dec 00:06 ET)
- Items 1-4 and 6: docs/m1/WHY_NO_VIDEO_2026-12-10.md (the numbers first, about two pages of prose plus tables).
  - Its tables come from the records only, via docs/m1/why_no_video/why_tables.py: 835 recorded answers (139 from
    builds 179-183, 696 from builds 196-204 and the hand route's three choices); nothing was asked.
  - Every list is in why_tables.md; each check's git history from 2 Dec to now is in check_history.md.
- Item 5: pp_record was refreshed through tonight by its own builder (build_record.py --as-of now, exit 0). Its tests:
  32 passed, exit 0 (rerun at 00:06 ET). Its credential scan: 0 hits. Not committed: its README keeps record.sqlite
  out of git.
- Nothing paid (D20261210 still $1.2553 of $5.00), nothing launched, no rule or threshold changed, production
  untouched, nothing pushed.
- FOUND ON THE WAY (read-only; ingestion is another session's): no story since 9 Dec 16:17 ET. The story builder runs
  every 15 minutes, and since 10 Dec 02:09 ET every file has 0 stories; its 12-hour window now holds 0 claims. The
  pool's newest video was published 10 Dec 12:30 ET. Ingestion's configuration is untouched.
- THE HEADLINE NUMBERS:
  - 0 of 44 openers since 8 Dec passed every opener check.
  - The hook bar passed 1 of 10 openers; 8 of the 9 refusals scored scroll 2 (the bar is 3).
  - Step A judged alone refused 15 of 30, 13 of them REFERENT_OUTSIDE.
  - The opener checks are unchanged since before 2 Dec (git: no diff in the hook bar's files since 61086cc80; the
    step-A opener prompt hashes to 9d43580c729b then and now). The material changed.

## THE HAND ROUTE'S THIRD CHOICE: STOPPED AT THE HOOK BAR, NO SEAL (23:24-23:37 ET; written 23:38 ET)
- WHY IT WAS TRIED: the owner's order of 07:50 ET lets the hand route "choose again from what the refusals taught, as
  long as the spend rule allows". Build 202's screens had just passed, in the 72 h window, an opener the evening's 48 h
  hand window never held: Swan Bitcoin b281a3dc ('The journal told readers that Bitcoin's defenses had been breached
  without showing a single Bitcoin key that anyone had cracked.'): the lock, step A alone, the second listen, the out
  edge and the visual check all PASS on record. Only the hook bar was unknown (the screen does not ask it).
- THE CHOICE (free): the pool read again at 23:24 ET (/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72_2324.json):
  719 moments, the same as at 20:16 ET; its newest video was published 10 Dec 12:30 ET. The line-up: Swan b281a3dc (no
  key has been cracked) -> What Bitcoin Did a2e4b273 (cracking a key would cost about $20 million, so a holder of 10
  bitcoin is fine) -> Coin Bureau 51f80353 (billions are stolen through vulnerable code, not broken cryptography):
  41.20 s of clips, above the 36.7 s a closing line needs (the correction in build 202's section below). It is 202's
  survivor in a new order (the claim, then the cost of cracking, then the real risk), which answers the editor's
  objection that it had no through-line. Both supports pass step A alone and every other per-clip check on record.
- THE MONEY: rule G for the hand route needs $1.20 of room (a seal and the render). Under the evening's $2.10 split
  (made so build 202 kept its share; 202 has ended) the room was $0.8586. The pre-check ran under $2.55: the day's
  $5.00 less the $2.45 G keeps for one more autonomous episode on this spend day.
- THE HOOK BAR, PAID FIRST (23:35 ET, $0.0139; hooks_first.py, the seal's own call and bar, at the 72 h window):
  b281a3dc scroll/alone/setup 2/4/4: FAILS ("scroll 2 < 3"); its opener alternates Simply Bitcoin
  0f4aec2e ('From all we can see as Bitcoiners, Bitcoin is safe. You can't crack Bitcoin.') 2/4/3: FAILS, and
  Anthony Pompliano dda8c68d ('The threat of AI is way larger for it cracking a wallet or an exchange or something like
  that than it cracking the Bitcoin network.') 3/2/4: FAILS. (A first run at stage_env.sh's fixed 48 h window
  resolved none of the three and paid nothing.) Records: docs/m1/hand_20261210/b205/.
- DECIDED: no third hand launch. On tonight's stories, the openers that could carry a point a stranger follows have now
  been rated or refused on record. The only one that passed the hook bar (Swan 2ad87158, 3/4/3) is refused by step A
  alone. The rest fail the hook bar: b281a3dc, 0f4aec2e and dda8c68d tonight; 0dfa1780, be2cb4cb, Bankless 365a9543,
  Simply Bitcoin 8bd34ba1, Swan c1de0bd4 and What Bitcoin Did a2e4b273 on record. Or they sit on channels whose 9:16 crop fails on record: the
  GameStop story's openers are all Scott Melker, Yahoo Finance and Bitcoin Magazine. A seal on a known hook-bar failure
  would only buy a refusal.
- NEXT: nothing launches tonight. The hand route and the next autonomous attempt (14 of 15) both wait for new material.
  Between 20:16 and 23:24 ET the pool gained 5 ledger rows and no moment, and build 202's 12 h and 24 h windows held no
  line-up. Ingestion is another session's; its configuration is untouched.

## BUILD 202: EDITORIAL ABSTENTION (22:05:17-23:13:34 ET; written 23:25 ET)
- Episode 1, attempt 13 of 15, on pp-m1 921a0b401 with the cross-story line-ups on (the execution owner, 10 Dec 10:40
  ET), under --ceiling-usd 5.00 and --deadline-s 12600; 67.9 min; the launcher restored itself, production as before;
  Telegram START 70687, END 70689. Its record: /home/ultron/pp_m1_out/episodes/episode_b202_20261211T030517Z/
  (EPISODE.json). Every screen's and the editor's words: docs/m1/ACCEPTANCE.md, 'Build 202'.
- 12 h and 24 h: no line-up lands the runtime. 48 h: 4,688 line-ups of 5 stories (800 of them cross-story); the short
  list's first two, both one-story ('Quantum and AI threats to Bitcoin cryptography'), refused at the screen (their
  openers Bankless 365a9543 by step A and 1578a3cf by the render's lock, no opener alternate left), then the screen's
  time budget closed the window; no editor call. 72 h: 21,296 line-ups of 20 stories (800 cross-story); three short-list
  line-ups screened (six screens), one survivor: Swan Bitcoin b281a3dc -> Coin Bureau 51f80353 -> What Bitcoin Did
  a2e4b273 (41.20 s of clips). Every line-up the screen reached was one-story.
- THE EDITOR (OpenAI gpt-6.1-sol, one call, $0.1838) ABSTAINED: "A1 offers a clear opener, but the listed sequence
  shifts from an unsubstantiated breach report to vulnerable crypto software and then hypothetical key cracking costs,
  without a sufficiently clear progression between those distinct risks. The alternatives do not convincingly repair
  that sequence while preserving complete, self-contained thoughts. Given the recently delivered cryptography episode,
  I would hold rather than publish another treatment without a clearer development and stronger supporting clips."
- CLASS (c), a sound editorial refusal: the three clips name three different risks with no through-line, as the editor
  says; no check failed for the mode's own reasons and no vendor failed. Not a failure (controls.FAILED): the campaign is
  not stopped; the count stays 0 of 3.
- THE MONEY: $0.8038 in the run (six screens $0.6201, the editor $0.1838; in-house $0.0037); the day $1.2414 of $5.00,
  nothing held, room $3.7586.
- A CORRECTION TO BUILD 204'S PLAN (found at 23:25 ET, free, from the code and its tests): 204's line-ups ran 34.88 s and
  32.62 s of clips, under 36.7 s, and the 21:19 ET section below says the main "seals with none [no closing line], under
  the owner's runtime flag". That was wrong. The seal as it stands omits the closing line only when a line fails on its
  merits; a closing line that fails ONLY the length rules is refused at "lines", "not the owner's omission case"
  (m1/seal_manifest.py, lines(); tests/m1/test_m1_seal.py: test_must_fail_a_closing_line_under_60_s_is_still_refused_
  never_flagged, test_a_closing_line_that_is_only_too_long_is_not_omitted). With at most 20 words, no closing line
  brings those line-ups to 60 s, so had their clips passed, both would have been refused at "lines". It did not decide
  204 (both fell at the opener slot first). This is the open question (d) of 02:12 ET below, still unanswered; nothing
  in the seal is changed. A hand line-up therefore needs at least 36.7 s of clips, with a closing line long enough to
  reach 60 s and short enough to stay under 70 s.
- NEXT (as written at 23:25 ET): the hand route would choose again only on a line-up of at least 36.7 s of clips, on an
  opener the checks already passed, making one clear point; no autonomous relaunch on the material 202 had just
  screened. What came of it: the section above (stopped at the hook bar, no seal).

## BUILD 204: EDITORIAL ABSTENTION (21:19:58-21:59:46 ET; written 22:04 ET)
- Nothing delivered. Both manifests sealed nothing: HARD_REJECTED at clips after the owner's two replacement rounds
  each (seal_20261211T022011Z, the main, $0.2290; seal_20261211T023907Z, the reserve, $0.1740). Every check's words:
  docs/m1/ACCEPTANCE.md, 'Build 204, what each check said'.
- WHAT REFUSED THEM: the opener Swan 2ad87158, which passed the hook bar (3/4/3), was refused by step A judged alone
  (REFERENT_OUTSIDE, CONDITION_OUTSIDE: 'an expiration date on your ability to spend yours' names a proposal the clip
  never explains); its alternates Swan 0dfa1780 and Bitcoin Magazine be2cb4cb passed step A and were refused as not
  CUTTABLE (and had failed the hook bar in the paid pre-check). Bankless 365a9543 was refused by step A after the opener
  (REFERENT_OUTSIDE), TFTC 9c1de87d as not CUTTABLE. In the reserve's last round TFTC 7a8ea45f and Simply Bitcoin 2ffac6dd
  passed every per-clip check in that order: only the opener slot failed.
- THE MONEY: the day $0.4375 of $5.00 (the run $0.4030; before it $0.0345); nothing held; room $4.5625. Build 204 is an
  EDITORIAL ABSTENTION, which is not a failure under the campaign's two-at-one-stage rule (controls.FAILED): the campaign
  is not stopped.
- NOT CHOSEN A THIRD TIME (the order of 07:50 ET allows it while the spend rule allows; free, 22:00-22:04 ET): every
  opener of the 20:16 ET pool on a channel whose crop passes was read again against what the refusals taught. The only
  one that passed the hook bar is refused by step A alone; the others either fail the hook bar on record (0dfa1780,
  365a9543, 8bd34ba1, be2cb4cb, c1de0bd4), depend on a referent outside themselves ('those coins', 'the freeze chain',
  'all of this', 'it will probably take the longest'), never name the topic, or sit on channels whose crop fails on
  record (Bitcoin Magazine, Scott Melker, Yahoo Finance, Bloomberg). A third paid attempt would seal nothing a stranger
  could follow, so the evening goes to build 202 now, with its $2.90 or more.
- NEXT: build 202 (episode 1, attempt 13), the autonomous episode with the cross-story line-ups on:
  cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py episode --build-no 202 --episode-no 1 --ceiling-usd 5.00
  --deadline-s 12600 --telegram

## BUILD 204, THE OWNER'S HAND ROUTE, TONIGHT (written 21:19 ET)
- WHY NOW: the owner did not clear the D20261209 stop by 20:15 ET, so the hand route runs right after 21:10 ET on the new
  spend day's ledger, ahead of build 202, as this file said at 11:12 ET. The D20261209 stop is untouched (only the owner
  clears it).
- THE CHOICE, MADE AGAIN (free, 20:16-20:45 ET): the pool read at 20:16 ET
  (/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72_2016.json, clock 01:16:22Z: 719 moments, 3781 cuts; one new
  moment since 10:55 ET, none on the topic) refuses two picks of the 11:12 ET choice under the free rules: Swan 569a922e
  ('When the quantum scare hit last week ...': time-sensitive words from a source 27.0 h old, L-v 3) and Altcoin Daily
  21fa01df ('... today only has 105 cubits ...': over 24 h at the render's clock). (The 11:12 ET block below also named
  TFTC 3178db46 as an alternate: another span of the pick's own moment, which is no alternate; the drafts had already
  replaced it.) THE POINT: Bitcoin can add quantum protection as an option people choose, with no deadline on anyone
  else's coins, because the threat is modest (the freeze-or-sunset debate since last week's quantum scare; a different
  angle from 186/186b's story).
- THE MAIN: Swan Bitcoin 2ad87158 (the speaker's own principle in one sentence, naming quantum protection first; 8.92 s)
  -> Bankless 365a9543 (the new post-quantum signature scheme is voluntary, a new option; 11.52 s) -> TFTC 9c1de87d
  (the threat is pretty modest; a dramatic change should be avoided; 14.44 s). 34.88 s of clips: no closing line can
  reach 60 s (it would need 25 words; the house limit is 20), so it seals with none, under the owner's runtime flag
  (2 Dec: 44.3-60 s), unless a longer alternate replaces a clip. Title 'Quantum protection without an expiration date'.
- THE RESERVE (no Bankless clip): Swan 2ad87158 -> TFTC 9c1de87d -> Simply Bitcoin 2ffac6dd ('this isn't an imminent
  threat ... It's in a few years'); 32.62 s. Title 'Don't get scared into changing Bitcoin'.
- WHAT THE RECORDS DECIDED: TFTC's whole moment 47da84be opens on the window file's first spoken word and was refused
  CUTTABLE on record (ruling 38), so TFTC plays from sentence 1; ruling 93's crop on record fails Scott Melker (its
  'Wolf' bug), Bitcoin Magazine (a BMTV lower third) and Yahoo Finance, and passes Swan 2 of 2, Simply Bitcoin 3 of 3,
  Bankless 1 of 1 (TFTC: no record); the same Swan video's c1de0bd4 passed every per-clip check but the hook in build
  203's seal. Two alternates a slot, every rejection and the evidence per cut: each choice's why
  (docs/m1/hand_20261210/b204/choice_204_main.json, choice_204_reserve.json; the pages MANIFEST_HAND_204_*.md).
- PAID FIRST ON D20261210 (21:13-21:17 ET, under --ceiling-usd 2.10's cap in the build stage's environment; $0.0345 in
  all; records docs/m1/hand_20261210/b204/): the new day's ledger created first by its ledger-init (the launcher's own
  step 1, B1 (a): tests/package/lean/ceiling_seed.py --write, carried in $0.0000), run by hand because no paid call can
  reserve before it (spend_ceiling.before_reserve); the launches run it again (each source keeps the larger figure).
  Ruling 87's probe: plan_b, then heimdall_first after 3 rounds ($0.0021). THE HOOK BAR: 2ad87158 3/4/3 PASSES;
  0dfa1780 2/3/4, be2cb4cb 2/3/3, Bankless 365a9543 2/3/3 and Simply Bitcoin 8bd34ba1 2/4/3 fail, so the opener's
  listed alternates are recorded as failing and both line-ups stand on 2ad87158 ($0.0202). THE BLIND CLIPS-ALONE
  VERDICT: the main PASSES, no join flagged ('Bitcoin can adopt optional post-quantum signature schemes to add
  protection without forcing dramatic changes or disrupting users who prefer to do nothing.'; clips 5 and 4); the
  reserve PASSES, no join flagged ('The quantum threat to Bitcoin is modest and not imminent, so dramatic protocol
  changes should be avoided if possible.'; clips 5 and 4) ($0.0122). No bridge is needed.
- THE MONEY: the room under the attempt's $2.10 after these checks $2.0655: the main's seal ($0.60 bound), the reserve's
  seal if needed ($0.60) and the render ($0.60) fit; build 202 keeps at least $2.90 of the day's $5.00.
- THE CAMPAIGN RULE TO WATCH: two consecutive failures at one stage stop the campaign (controls.close); build 203 ended
  at 'seal (lock)', so a second infrastructure failure at the seal's lock tonight would stop the campaign before build
  202, for the owner to clear.
- THE LAUNCH: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py hand --build-no 204 --manifest
  /home/ultron/pp_m1_out/inputs/hand_20261210/tonight/MANIFEST_HAND_204_main.json --reserve
  /home/ultron/pp_m1_out/inputs/hand_20261210/tonight/MANIFEST_HAND_204_reserve.json --window-h 48 --deadline-s 10800
  --ceiling-usd 2.10 --owner-order "PBX 10 Dec 2026 07:43 ET: Deliver me a video with this new route you're
  describing. Regarding the 186 lineup crossed stories that automation can't: go ahead and allow it, whatever
  discernment and your best judgment." --telegram

## BLOCKED AT 09:12 ET: THE SPEND LEDGER IS STOPPED (the owner's step to clear)
- What: /home/ultron/pp_spend/SPEND_D20261209.json carries stop {why: 'a xai:grok-4.20-0309-reasoning call was
  abandoned at its 96.5 s deadline (context_verdict): its cost is unknown', at 2026-12-10T13:59:08Z (08:59 ET), key
  4122027:328fc398b8}. The call was step A's first family on clip 1 (Bankless 38225670, asked after the opener) in build
  203's seal: Heimdall's deepseek answered HTTP 503, then xAI gave no answer inside 96 s (ruling 102: the clip HELD,
  unmeasured, never refused). Rule R1 keeps an abandoned capped call's reservation counted and stops the ledger.
- Its cost is known now: the late answer arrived and settled the kept reservation at xAI's own reported figure (xAI's
  61 calls of the day all carry a reported cost; nothing is held). The day: $3.4643 of $5.00 spent, room $1.5357.
- The effect: every paid call refused since 08:59 ET; build 203's round-2 lock (its Scribe) was refused, so its seal
  ended INDETERMINATE at the lock twice (the one retry), not on any check.
- THE CLEAR (spend_ceiling.clear_stop's own words: 'the owner's step, never a program's'), for the owner to run or to
  order: `cd /home/ultron/worktrees/pp-m1 && python3 -B -c "import sys; sys.path[:0]=['pipeline']; import
  spend_ceiling as SC; SC.clear_stop('<the owner>', 'build 203: the abandoned xAI context_verdict call of 08:59 ET
  answered late and is booked at its reported cost; nothing held', path='/home/ultron/pp_spend/SPEND_D20261209.json')"`.
- Without it: Job 2 continues (free); the hand route's next attempt runs right after 21:10 ET on the new spend day's
  ledger, ahead of build 202 (the order's own rule for a day that cannot carry an attempt).

## JOB 2 MERGED: CROSS-STORY LINE-UPS FOR BUILD 202 (the execution owner's decision of 10 Dec 10:40 ET), written 10:53 ET
- REVIEWED AND MERGED pp-m1b (git diff e53102b79..pp-m1b: the code read in full, lineups.py, editor.py, episode.py
  fillers, write_manifest.py, fair_replay.py; its 24 tests listed and run; its REPORT.md read whole): e09b3e350, no conflict (episode.py:
  the hand route's END card and the related refills merge apart); on the merge tests/m1 267 passed (20 subtests) and the
  lock suites 54 passed, rc=0 each.
- THE PLACE, my choice of the two the order allows: ONLY A SLOT THE ONE-STORY STORIES LEAVE FREE, never one extra slot
  beyond MAX_STORIES (d19675fa0: editor.ranked_candidates sorts every cross group after every one-story story, whatever
  its evidence). Why: Job 2's own order keeps the short list and the editor's request from growing (an extra slot makes 36
  line-ups and a longer request; the group added 5.8-33.4 % to the prompts pp-m1b measured, REPORT.md 6), and the one-story
  list is then exactly what it was, so nothing can be lost by construction. Its cost: the group is never shown where 8
  one-story stories fill the list (186-48h loses the 4 cross line-ups pp-m1b's placement recovered there; D was not among
  them).
- THE SWITCH: m1/lineups.py CROSS_ON, True; False makes the one-story line-ups only (as --no-cross), so the editor, the
  refills and the manifest never see a cross group.
- THE PROOF, all free: (a) the fair replay over the same 20 windows (pp-m1b's rebuilds at their frozen clocks, the same
  baseline lists): 0 LOST; 11 RECOVERED (196-24h 4, 197-24h 4, 198-24h 3: cross-story, PARTIAL); the one-story part of
  every list equal to the baseline's in all 20 windows; COMPLETE line-ups preserved (186-48h: 2 in both, none elsewhere
  in either); the group listed in 4 windows (16 line-ups: PARTIAL 11, REFUSED 5). (b) tests/m1/test_m1_cross_placement.py
  (3 tests); mutations: the place, the "one extra slot" design and the switch, each broken alone, each KILLED by an
  assertion. (c) tests/m1 rc=0, 270 passed, 20 subtests; the lock suites rc=0, 54 passed. Records:
  /home/ultron/pp_m1_out/replays/20261210_job2_cross/placed/ (README.md, SUMMARY.md, score_AP/, score_BP/,
  MUTATIONS_PLACE.json).
- MEASURED ON TODAY'S POOL (11:19 ET; free: m1/lineups.py at the 11:14 ET clock with the episode's pins, then the
  short list as the episode forms it; /home/ultron/pp_m1_out/replays/20261210_job2_cross/placed/live/):
  - 12 h and 24 h: no line-up at all (only 2 pool moments were published today);
  - 48 h: 23 line-ups of 6 one-story stories, so 2 story slots were free;
  - THE CROSS GROUP LISTED NONE. 400 keys were kept: 16 refused by the registry (A.2), and none of the other 384 has an
    alternate in every slot (257 have no opener alternate, 120 a supporting slot without one, 7 no distinct assignment;
    WHY_NO_CROSS_48h.json);
  - the alternates rule, not the placement, decides whether the group adds anything: its alternates come only from its
    own kept keys (REPORT.md section 11.1 (a) and 11.3);
  - the remedy the report names (opener alternates from one-story line-ups) is NOT built, under the 10:40 ET order. So
    expect build 202's list to be the one-story list unless tonight's pool differs.
- SO BUILD 202 RUNS ON IT at 21:10 ET (after the hand route, if the ledger is not cleared before: the order's rule). D
  (186-48h) is offered but still not short-listed (no opener alternate; short): REPORT.md section 4.3.
- NOT BUILT (REPORT.md section 11, as written): opener alternates from one-story line-ups, the walk's treatment of short
  line-ups, K2. OPEN QUESTION FOR THE EXECUTION OWNER, in GAPS.md section 4: the scorer and the short list disagree on a
  step A FAIL judged alone on a referent or a condition (the short list refuses it as an opener only; the replay's label
  counts it against a supporting clip too).

## JOB 1, THE HAND ROUTE (the owner, PBX 10 Dec 2026 07:43 ET; the execution owner's order 07:50 ET), written 08:17 ET
MONEY, STATED BEFORE THE FIRST PAID CALL: the D20261209 spend day's room on the ceiling's basis is $1.6674 (spent
$3.3326 of $5.00, nothing held) until 21:10 ET. This route has no screen and no editor call, so rule G's $2.90 is not its
figure. ONE FULL ATTEMPT = $1.20: the seal $0.60 (one round was $0.197 in build 198; up to three rounds; recorded answers
reused) and the render $0.60 (its chargeable calls at their stated bounds: an xAI vision call reserved at up to $0.50,
Scribe $0.012 a minute; the sign-off writer is off). Paid first, as on 2 Dec: the blind clips-alone verdict on the chosen
line-up (one call, a few cents). The room carries ONE full attempt; the reserve line-up's seal runs only while the room
still carries a seal and the render ($1.20): `m1/launch.py hand` refuses any seal the room could not carry to the render.
Numbering: tonight's episode keeps the number the owner gave it (build 202 at 21:10 ET); the hand route launches as
build 203.

THE NEXT HAND ATTEMPT (written 11:12 ET; nothing paid since 08:59 ET, the ledger is stopped). It runs as build 204, as
soon as the owner clears the stop, else right after 21:10 ET on the new spend day's ledger and ahead of build 202. The
choice, re-made for free from build 203's refusals on the pool read at 10:55 ET
(/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72_1055.json; re-read about 20:30 ET before any paid call):
- the same point, freezing old coins against a quantum thief that is years away;
- an opener that names the scare itself (Swan Bitcoin 569a922e, "When the quantum scare hit last week ... Some freeze
  chain advocates quickly used that opening ..."), so the link to quantum comes first; build 203's first ordering was
  refused for lacking it, and build 203's opener c1de0bd4 failed the hook bar 2/2/3;
- supports that are the speakers' own claims, not reports of others' views (step A refused 2ffac6dd NOT_OWN_SINCERE after
  Bankless's report of Saylor's view): TFTC 9c1de87d (the threat is modest; "a heart transplant ... can be trivially
  avoided"), then Altcoin Daily 21fa01df (105 qubits against the hundreds of thousands an attack needs);
- parts that end where the audio ends a sentence (the lock held 0add4dfb on "crypto,").
Alternates per slot, from other moments: Swan 0dfa1780 and 2ad87158; TFTC 3178db46 and 7a8ea45f; Simply Bitcoin
972db206 and 2ffac6dd. All three channels pass the crop (Swan 1/1, Altcoin Daily 5/5) or have no record (TFTC); no
banner source.
Paid first, in this order:
- ruling 87's probe;
- the hook bar on the three Swan openers (m1/tools/hooks_first.py's pattern, one call each);
- the blind clips-alone verdict on the orderings, a few cents each.
The manifests are then written, and the seal runs.
MONEY ON THE NEW DAY (D20261210, $5.00): the hand attempt runs under --ceiling-usd 2.10. That covers the paid checks
(at most $0.10), the main seal $0.60, the reserve's seal $0.60 and the render $0.60, at their stated bounds, so build
202 keeps at least $2.90, its own G. If the owner clears the stop first, the attempt runs on today's room ($1.5357):
one full attempt ($1.20 plus the checks); the reserve's seal only if the first seal's real cost leaves $1.20.

## MORNING SUMMARY FOR THE OWNER (10 Dec 2026, written 04:36 ET)
NOTHING DELIVERED: 0 of 3 acceptance episodes; 12 of 15 attempts used; the day's room $1.6674 of $5.00 (no launch before
the new spend day at 21:10 ET).

THE LAST SIX BUILDS (what stopped each; its cost on the ceiling's basis):
- 196: EDITORIAL ABSTENTION: four line-ups, each lost to a check proper (12 h at the seal: the hook bar; 24 and 48 h:
  step A judged alone; 72 h at the seal: ruling 93, CoinDesk's lower third); two mode defects corrected on the way. $2.2811.
- 197: INFRASTRUCTURE FAILURE at the editor: the day's ceiling refused the editor's call before it was sent. $0.3759.
- 198: EDITORIAL ABSTENTION: every line-up to a check proper (24 h sealed: opener and clip 2 at ruling 93's 9:16 crop,
  clip 1 at step A after the opener; 48 and 72 h: no opener left at the screen). $2.1015.
- 199: INFRASTRUCTURE FAILURE at the screen: the mode's own defect (a started screen given the budget's end as its
  deadline), corrected. $0.2129.
- 200: INFRASTRUCTURE FAILURE at the editor: the mode's own defect (the survivors reached the editor with no alternate),
  corrected. $0.5100.
- 201: the first run the mode carried cleanly through the screen, the editor and a full seal: the 24 h line-up an
  EDITORIAL REFUSAL at the seal (the opener's out edge; clip 2's BMTV lower third in 9:16), then a SPEND-ROOM STOP by
  rule G at 48 h, not a defect. $0.5040.

WHAT NOW WORKS END TO END (live in 201): the free line-ups, the ranked short list, the screen in rank order (the lock,
step A after the clip before it, the second listen), the editor's ONE call with alternates in every slot, the manifest,
a full seal. Not yet reached by the new order: the render after a seal (its path is unchanged since 186b).

THE WALL: the seal-only checks refuse line-ups the screen passed (201: the out edge and ruling 93 in 9:16; 198: ruling
93 twice; 196: the hook bar and ruling 93). Item 1 moved the out edge and the visual check INTO the screen. Replayed on
201's own answers (free, offline), the new screen refuses both of 201's survivors before the editor (167c47af at the out
edge, d38837cd at the visual check): the editor's $0.27 and the seal are not spent on them, and with no other answer on
record the episode closes as INFRASTRUCTURE FAILURE 'screen (unanswered)', never as an editorial abstention.

THE ORDER OF 03:30 ET, ITEM BY ITEM:
1. DONE (pp-m1 660635d0c, d0c283274, 780b6836f, 46975061e; tests/m1 + lock + ruling 105: 300 passed; 14 mutations, all
   killed; the replays below). (a) the out edge's FREE part is computed for every candidate (sentence end, window record,
   extendable): it decides nothing in m1, because every cut of today's pool is a window record (120 of 120 at 24 h, 261
   of 261 at 48 h: none extendable) and the m1 seal admits no extension; on the record (100 verdicts) only 4 ran on and
   nothing free predicted them; so the out edge's own answer (heimdall qwen@low, priced: $0 against the cap) is asked in
   the screen. (b) every recorded out-edge, visual and hook verdict for the exact cut counts in evidence_score; recorded
   verdicts are used first by the audit's rules (exact span; the visual verdict only on the very sheet bytes judged, its
   rule version and sheet parameters in its key; the record frozen at the run's clock; never an unmeasured answer).
   (c) the visual check (ruling 93; ruling 70 for an opener, an opener-only refusal) is asked in the screen per slot, at
   most 2 paid a slot, stopping at the first pass; rule G's screen reserve is now $1.10 ($2.90 from the screen on). The
   editor sees only the screen's survivors, so every slot it sees carries a passing or non-failing visual and out-edge
   record. Also: a survivor goes back to the screen only for a refused PICK (201 screened its survivor a second time,
   821.6 s, for a refused alternate).
   SHARES OF TODAY'S POOL (clock 03:51 ET; replays/20261210_pool/SHARES.txt and its script): 24 h: 68,274 line-ups on 120 cuts: (a) leaves 100%; (b) the registry leaves
   8,259 (12.1%), with passing visual AND out-edge records in all three slots: 0; (c) by the record's per-channel pass
   rates, about 17% of those would pass the visual check in all three slots (an estimate, never a verdict); short list
   15. 48 h: 145,966 on 261 cuts: (a) 100%; (b) 37,828 (25.9%), all three passing: 0; (c) about 26%; short list 32.
2. RULING 93 IN 9:16 BY CHANNEL (every visual record on the machine that asked the crop question; 73 records, 17 not
   tied to a channel): Simply Bitcoin 13 met, 12 passed; BITCOIN MAGAZINE 6 met, 1 passed (5 failed: its BMTV lower
   third and ticker); Altcoin Daily 5/5; Scott Melker 5, 3 passed (bugs); Strategy 5/5; Natalie Brunell 4, 2 passed;
   YAHOO FINANCE 4, 2 passed (bugs); Coin Bureau 3/3; BTC Sessions 2/2; Stephan Livera 2/2; Pompliano 1/1; Blockware 1/1;
   Swan 1/1; BLOOMBERG 1, 0 passed; COINDESK 1, 0 passed; Digital Asset News 1, 0 (ticker); What Bitcoin Did 1, 0; CNBC:
   none on record. Bitcoin Magazine fails nearly always; the other banner channels have too few records to say. A
   question for you (the rule is yours); nothing changed. (The table and its script:
   /home/ultron/pp_m1_out/replays/20261210_item2_table/VISUAL_BY_CHANNEL.json.)
3. HEIMDALL (probed 04:0x ET through the day's ledger): answered, PRICED, booked $0 against the cap: qwen@low (2.3 s),
   qwen (3.7 s), gpt-oss-20b (3.0 s), nemotron-3.5-super-vl (4.6 s), gemma-4-31b-it (8.6 s). NO ANSWER in 60 s, each
   booked at its prompt tokens against the cap: deepseek (503 since 3 Dec), minimax, glm (+$0.0042 in all). On every day
   ledger since 24 Nov an UNPRICED reply is booked at the model's reported rate or list price (glm 2 of 34, gemma 1 of 4).
   So, as you ruled, NO in-house scoring at pool scale. THE BENCHMARK (ranking-only, recorded data only, priced route
   only): nemotron-3.5-super-vl asked ruling 93's own question on all 73 recorded contact sheets (the same bytes Grok
   judged), $0.000000 against the cap: of the 64 it answered readably it agrees with Grok on 52 (81%); it catches 7 of
   Grok's 17 refusals, and 7 of its 9 refusals are Grok's too (2 false alarms in 47 passes); 9 unread. A modest ranking
   signal, never a check; not wired in. (replays/20261210_item3_bench/VISION_BENCH.json.)
4. BUILD 201's WINDOWS REPLAYED (fair replay rules: replays/20261210_item4_fair; and end to end on HEAD, free:
   replays/20261210_b201_e2e_head): NO line-up of either window has passing records in all three slots (0 of 15 at 24 h,
   0 of 32 at 48 h), so none would have reached the editor on passing records. At 24 h the new screen refuses 6 of the
   15 by its new checks (both of 201's survivors among them), 2 by step A as before, and 7 have no answer on record; at
   48 h 19 are refused by step A in the screen and 13 have no answer on record.

OPEN QUESTIONS FOR YOU: (1) the banner channels in 9:16 (item 2); (2) line-ups across stories (186's line-up D; GAPS 1);
(3) Heimdall's cost booking (unpriced and abandoned calls count against the cap); (4) deepseek 503 since 3 Dec (minimax
and glm also silent at 04:0x ET); (5) ingestion's Heimdall key: 401 'Missing or invalid API key' still, on every probe
route and on its qwen27b calls, in its last hour to 09:00Z (mimo, gemma and gpt-oss answer); (6) a line-up under 36.7 s
of clips with a closing line (02:05 ET); (7) anthropic in the verdict chains (02:2x ET).

THE LAUNCH: build 202 as episode 1 at 21:10 ET (the new spend day) with the one command, items 1 and 4 being done and
proven. Its risks, stated: the screen's visual check has ONE back-end (xai_vision; its breaker has opened four times on
runaway outputs), and the out edge now in the screen needs heimdall qwen@low: an outage of either leaves the screen
unanswered, which closes the episode as an infrastructure failure, never an editorial one.
DISCLOSED: the one-word Heimdall probes of 02:2x ET ran without the ceiling's hook, so those four calls (uncapped, under
$0.001 at list) were never booked; the 04:0x probes were booked.


## THE CONDITION FOR ATTEMPT 12, MET (written 02:25 ET)
- THE FREE REPLAY of build 200's 24 h window on the corrected code (pp-m1 14d32c165; replays/20261210_b200_e2e_replies2;
  every socket blocked, an empty spend ledger, only recorded answers served):
  1. the screen, on its recorded answers: round 1 passed 3 of 11 cuts, round 2 passed 3 of 5; two survivors, as in 200;
  2. the editor, on its RECORDED RAW REPLIES put to the current rules (labels mapped through 200's own prompt on video,
     seconds and words): reply 1 (OpenAI) USABLE; and each reply alone (free check): reply 2 (OpenAI) USABLE, reply 3
     (gemini) USABLE with both survivors. Every slot carries two alternates (opener 6a6998c3, 4e280eac; second
     e4ec951d, ad6fbfa8; third 34824833, 2ffac6dd); the closing line is OpenAI's own ("Bitcoin's quantum response
     is also a coordination question, not just a debate about cryptography.");
  3. the manifest (the real writer) and the seal (the real m1/seal_manifest.py): round 0 reused the screen's lock
     (passed, decoder e5b24187c0e6), step A first family (after the predecessor) and the second listen, then asked
     the out edge, which a replay cannot answer (never asked in 200; sockets blocked): UNMEASURED, so the seal took
     each slot's first alternate (round 1), its line-up rule replaced the second slot's (L-y 4: one clip a channel
     and a video), and the lock pre-check for the three new segments went unanswered (the replay's lock answers only
     from file): INDETERMINATE at the lock. Every hand-off ran; the stop is where the recorded answers end, not a mode
     error. (The replay counts an unanswered seal as a refusal so its loop goes on; live it is an infrastructure stop,
     episode.classify_seal.)
- LIVE CHECKS, FREE, before the launch: the out edge's only back-end, heimdall qwen3.8-27b@low, answered a one-word
  probe in 2.8 s (qwen and glm answered too; deepseek did not in 60 s, as at 200's start; deepseek is on none of this
  path's chains). The CMP box (192.168.1.121) answers neither ping nor ssh, but Heimdall is api-staging.heimdallm.com,
  not that box: nothing on this path runs there. Nothing written to the day's ledger (last changed 01:53:40 ET).
- FOR THE OWNER, flagged and NOT changed (a configuration change): the builder's verdict chains carry
  anthropic:claude-opus-5-5 behind the API vendors (step A: grok, gemini, OpenAI, anthropic, the local judge; the
  blind verdict: grok, gemini, OpenAI, anthropic), unchanged since 186b, and the key is on file. It is reached only
  if every vendor before it fails (no day ledger since 29 Nov names it). The order "the Anthropic API stays unused"
  (3 Dec 01:45 ET) was given for the editor's choice. Say if it should leave the verdict chains too.

## THE EXECUTION OWNER'S ORDER OF 10 Dec 02:05 ET: THE EDITOR'S CALLS, THE PATH WALKED, THE HAND-OFFS (written 02:12 ET)
- THE ATTEMPT LIMIT: 15 (pp-m1 3c8bdb4e7), the reason recorded in the constant in the execution owner's words: since
  the order of paid steps changed, the failures are the mode's own defects surfacing one stage further each time (199
  at the screen, $0.21; 200 at the editor, $0.51), each corrected and proven, none an editorial refusal; the $5.00 day
  and rule G are the real limits. 11 of 15 used.
- WHY GEMINI ANSWERED IN BUILD 200 (plainly): it did not answer three times. The editor made THREE calls, as it is
  built to while no answer is usable: OpenAI gpt-6.1-sol at seed 7 ($0.1508, 34 s), OpenAI again at seed 11 ($0.1613,
  37 s), then the fallback ALONE, google gemini-2.5-pro at seed 7 ($0.0503, 28 s). OpenAI was NOT refused by the
  near-cap rule (no refusal before either call; the room was about $2.38): it answered twice. All three answers chose
  the same line-up (survivor #1, the same order) with a closing line, title and caption, and each was refused by the
  editor's own rule because no slot had an alternate (the mode's defect); "answered_by" names the LAST back-end that
  answered, which is why the record reads gemini. ($0.3624 for the three.)
- THE PATH WALKED ON PAPER, against what build 200 produced, each hand-off with its free test:
  1. the short list -> the screen -> survivors: ran live in 199/200 (the budget corrected: 75693e3b4, TheBudget).
  2. survivors -> the editor: each survivor slot now carries its screened alternates first, then the enumeration's,
     never a cut refused in that role after its predecessor (7a2b5ff7b; TheSurvivorsAlternates). Build 200's own
     record with the editor's recorded answer: USABLE, two alternates a slot (replays/20261210_b200_alternates).
  3. the editor's choice -> a survivor kept as screened: sealed without another screen, its fallbacks the screened
     alternates then the editor's, at most two (b1b711005; TheSealsFallbacks); another order or a retry is screened.
  4. -> the manifest: the REAL m1/write_manifest.py writes a short-list choice (TheRealManifest) and a filler-completed
     line-up (its cut from the story's playable list: cuts_of reads it).
  5. -> the seal, per clip: the lock under e5b24187c0e6 (the survivor's spans were decoded and filed under it by the
     screen: reused); step A's first family after the very clip that plays before it (asked so by the screen for
     survivor #1: reused; recorded with its words' hash and template version); the second listen (reused); the out
     edge (Heimdall qwen@low, free); the exclusion check; the visual check (ruling 93) for every slot in both formats
     and the hook bar for the opener: the seal's own code, unchanged, never yet reached by the new order.
  6. -> the line-up checks: step A's SECOND family on the whole line-up asks the opener alone and each support in the
     support form after its own predecessor, one form a call (the real second_screen and prescreen: TheSecondFamily);
     the blind clips-alone verdict (unchanged); the closing line and its rewrites.
  7. -> the pin -> the render hand-off (the pin's format unchanged; the release copy at f43d09c6c, decoder
     e5b24187c0e6 in lockstep, the launcher's guard) -> the render's lock and G18 with the narrowed comparator (the
     release's comparison suites: 198 passed; the 72 recorded holds unchanged but for the approved variants) -> the
     fidelity guard (m1/fidelity.py compares canon.canon_tokens, which A.1 did not change; test_m1_fidelity passes)
     -> Telegram (the review delivery, the trial's listing and the END card: tested).
- THE NEW HAND-OFFS TO THE OLD CODE (as asked): (a) a survivor kept as screened: tested (3); (b) alternates from the
  screen: tested (2); (c) a filler-completed line-up: shown to the editor and written by the real writer (tested);
  (d) a line-up under 36.7 s of clips (short_flag): ONE CONFLICT, BELOW; (e) the decoder e5b24187c0e6: lockstep
  guarded, comparator tested in both trees, lock answers under it filed by 199/200 and reused.
- QUESTION FOR THE EXECUTION OWNER, (d): the owner's 2 Dec length rule AS THE SEAL APPLIES IT (m1_short; test_m1_seal's
  must-fail "a closing line under 60 s is still refused, never flagged") lets a package run 44.3-60 s only with NO
  closing line, and the seal omits a line only when it fails on its merits: a line-up under 36.7 s of clips with a
  closing line that passes runs 53-60 s and is refused at "lines" ("every closing line failed only the length rules"),
  after its clip checks were paid. Your 23:30 ET words for (1) were "a host line allowed, under 60 s flagged", which
  the release's ruling 148 (1) and the builder's package.runtime_short both support (a medley of 30 s or more of clips
  under 60 s seals its runtime row FLAGGED, with or without a closing line; the render's G5 then accepts 44.3-72 s).
  Changing the seal to flag rather than refuse would flip that must-fail test: a check's change, not made without your
  word. Meanwhile such a line-up ranks after the ones that can carry a closing line (603d2981c), never removed; build
  200's survivors ran 48.49 s and 36.75 s of clips (neither under 36.7 s).

## BUILD 199: INFRASTRUCTURE FAILURE AT THE SCREEN, THE MODE'S OWN DEFECT (00:12:51-00:52:31 ET; written 00:53 ET)
Attempt 10 of 12; 39.5 min; $0.2129 on the ceiling's basis (the day $2.3144 of $5.00, room $2.6856); START 70542,
END 70567; restored by itself. The first live run of the new order: 12 h empty; 24 h 16,297 line-ups, the short list
15, 40 controls; line-up #1 refused at its screen (1,044 s: the opener held by the lock, three cuts at step A, one
not cuttable; Scott Melker 2c5c3b2b passed after another opener: A.2's scope live); line-up #2's screen was given the
budget's end as its deadline (743 s), cut off by timeout before it wrote its answers, run once more with 71 s, and the
two screens without answers ended the episode. CLASS (a), the mode's defect in D's screen budget (pp-m1 a64f61cc5): a
budget must stop STARTING screens, never cut one off; an unfinished screen is neither a refusal nor the episode's
failure. Correcting it free with tests and the free replay; no relaunch tonight (the execution owner, 00:15 ET: "On a
failure: classify, record, no relaunch tonight; free work only"). Details: docs/m1/ACCEPTANCE.md "Build 199".
CORRECTED (pp-m1 75693e3b4, 01:08 ET): a short-list screen STARTS only while the window's budget lasts, and a started
screen's deadline is the build share less the editor's and a seal's time (never the budget's end); a screen cut off
by its deadline (exit 124, no answers) stops the window's screening as unfinished (neither a survivor nor a refusal)
and the episode goes on; any other screen answering nothing twice is still an infrastructure failure. Tests:
test_m1_order.TheBudget (3; two fail on the old code); tests/m1 + lock + ruling 105: 279 passed. FREE PROOF on build
199's own record (/home/ultron/pp_m1_out/replays/20261210_b199_budget_fix, recorded answers only, sockets blocked):
line-up #1's screen reproduced (6 refused, 4 passed), line-ups #2-6 screened (unrecorded answers UNMEASURED, never
refused), the stop at 6 screens before the editor held, and the window closed as an editorial abstention, not an
infrastructure failure. NEXT: no relaunch tonight; the next launch (build 200, attempt 11 of 12) on the owner's word
or the standing order, inside a spend day's room by G's rule.

## THE EXECUTION OWNER'S ORDER OF 9 Dec 23:30 ET ((1) the floor, (2) the ranking, (3) the controls): WHERE IT STANDS (written 23:55 ET)
- ANSWERED (the execution owner, 10 Dec 2026 00:15 ET, written 00:12 ET): "(a). The anchor is 'a complete line-up of
  line-up D's material at 186's own clock', and the candidate meets it where the baseline offers none. (b), a line-up
  taking a clip from outside its story, is NOT made now: record it in STATUS and GAPS as a known limit of the episode
  mode against the hand route ... H is therefore met ... Launch build 199 now as episode 1 (attempt 10 of 12)".
  Recorded in docs/m1/GAPS.md (1). Build 199 launches now.
- THE QUESTION AS IT WAS PUT (H could not be met as written): build 186's line-up D (Simply Bitcoin 31185916 / Stephan
  Livera 842e687c / Swan e767562f) CROSSES STORIES. At 186's own clock its opener's moment (ledger 589501bf) is in
  the pool but in NO story of the 48 h story files; its two supports sit together in four quantum stories (Livera's in
  a fifth too). The episode mode builds every line-up inside one story, so it can never offer D, at any floor, in
  either mode; 186 was hand-built across the pool. Free diagnostics: /home/ultron/pp_m1_out/replays/20261209_E_fair/
  diag_186_opener.log, diag_186_story.log. The closest the candidate offers at 186's window is a COMPLETE line-up
  (every check on record and passed) of D's two supports with another opener of D's opener's own video (Simply
  Bitcoin 0bfe80ed, 63.7-71.6 s of XqjS9fGZz2c: "The low in Bitcoin came days before Elon's replies to an AI threat
  about cracking encryption. The selling came first, the story came second."), in two stories; the baseline offers no
  complete line-up there. Either (a) the anchor is "a complete line-up of D's material" and the candidate meets it,
  or (b) a line-up may take a clip from outside its story (a change of the mode's editorial unit: not made). No paid
  launch until the owner says which.
- (1) THE FLOOR: DONE (pp-m1 acfe08b38). m1/lineups.py enumerates clips at or above RUNTIME_FLOOR_S less the tail
  (30.0 s; one definition with m1/episode), and flags a line-up under 36.7 s (short_flag: under 60 s even with the
  longest host line). Every recorded window rebuilt free at its own frozen clock (only the clock frozen; the delivered
  pins as they stood): /home/ultron/pp_m1_out/replays/20261209_E2_floor (GAINS.json). Line-ups, recorded (old floor)
  -> rebuilt (owner's floor), every recorded one kept but 2 at 196-48h/72h: 194-12h 16,816 -> 42,399; 194-24h 19,094
  -> 130,103 (34,224 of them from three stories the decision did not have: pool drift, filtered out); 196-12h 364 ->
  867; 196-24h 37,951 -> 84,958; 196-48h 67,623 -> 149,017; 196-72h 67,723 -> 149,212; 197-12h 1,502 -> 3,053; 197-24h
  55,637 -> 119,240; 198-24h 18,559 -> 35,493; 198-48h 38,289 -> 76,192; 198-72h 52,626 -> 110,651; 186-48h (no record)
  4,706 at the old floor -> 11,894. BUILD 198'S 12 h WINDOW WAS NOT EMPTY BECAUSE OF THE OLD FLOOR: it is empty at the
  owner's floor too (12 stories, no line-up of 30 s).
- (2) THE RANKING: DONE (pp-m1 cd0b01695). editor.ranked_candidates puts first the stories with a recorded-pass
  line-up and, in each story, the line-ups with the most recorded passes (editor.evidence_score: each exact cut's
  passed checks in its role, after its own predecessor), from every m1 seal and screen record clocked before the
  decision (episode.recorded_evidence; the launcher joins each new screen and seal). It orders, it never removes.
- (3) THE CONTROLS: DONE (pp-m1 11e9638f7). editor.control_sample draws 7 % (at most 40) of the line-ups the short
  list leaves out, in strata of evidence band, opener channel and story, by a hash of (seed, key): frozen before any
  label, each probability recorded (a small stratum still has a draw); the launcher records them per window; labels
  come from recorded answers only (no paid label).
- THE FAIR REPLAY AGAIN (baseline: the recorded old-floor enumerations, code ff8e400b7; candidate: the rebuilt
  owner's-floor enumerations kept drift-free, code at cd0b01695+): score/FAIR_REPLAY.md in the folder above.
  Non-refused line-ups in the list, baseline / candidate: 194-12h 3/4, 194-24h 6/11, 196-12h 4/4, 196-24h 6/15,
  196-48h 8/16, 196-72h 8/11, 197-12h 0/2, 197-24h 8/24, 198-24h 4/7, 198-48h 8/13, 198-72h 5/21, 186-48h 22/28; a
  COMPLETE line-up only at 186-48h, in the candidate's list alone (2, see above). Controls labelled from the record:
  none of the drawn ones COMPLETE; the line-ups below the list that no recorded check refuses (mostly UNKNOWN:
  unasked) are estimated at 114-529 a window (each 1/p): an estimate of what is unmeasured there, not of proven viable
  line-ups lost. 198-12h EMPTY in both; 194/197 48-72 h UNKNOWN.
- FOUND AND FIXED BY THE FREE END-TO-END REPLAY of build 198's 24 h window on the new order (before any money):
  every short-list screen manifest failed (write_manifest needs window_h and an editor record), so no screen ran and
  the window passed as "nothing survived": an episode would have abstained on the mode's own defect (pp-m1 d08096e2e:
  the choice carries them, naming no editor; a writer's failure is now an infrastructure failure; a test runs the real
  writer); the replay tool now runs under the launch's $5.00 ceiling (e2ed63b11). Rerun on d08096e2e
  (replays/20261209_smoke_neworder3): the short list (12, evidence 11 down to 0) written and screened by the real
  seal code (6 screens, exit 0, about 32 s each offline), the stop at 6 screens before the editor held; every
  candidate UNMEASURED, none refused: the recorded lock answers are filed under the old decoder (fd616d39386c) and
  the lock service reads only the decoder in force (e5b24187c0e6, A.1), so a live screen asks fresh lock decodes
  (Scribe about $0.01 a span) inside its 30-minute budget. Unknown stayed unknown, never a refusal.

## THE AMENDMENT OF 9 Dec 22:50 ET (after the audit /var/tmp/PULSE_AUDIT_GPT_2026-12-09.md, read whole): PLAN AND STATE (written 9 Dec 2026 22:48 ET)
Where the amendment and the 22:40 ET redesign order differ, the amendment wins. Order of work, each with its tests and
free proof; no paid attempt before H:
- A.1 THE WORD COMPARATOR: DONE. canon.same_words narrowed (with a digit on either side only one written token split
  or not at a digit/letter boundary is the same: '256 k1' = '256k1', '1 am' = '1am' = '1 a.m.'; '5G rates' is not '5
  grates'; changed digits, a negation and '10 5' / '105' differ). m1-release f43d09c6c + pp-m1 8fbd9dda9 (canon.py
  byte-identical; DECODER fd616d39386c -> e5b24187c0e6 in the same commit; the lockstep guard untouched and passing).
  The acceptance test in both trees, must-fail on the 8 Dec rule. Suites: the release's comparison suites 198 passed
  (+1) with the 4 pre-existing GPU-lease errors; tests/m1 + lock + ruling 105: 229 passed. Proof (free,
  /home/ultron/pp_m1_out/replays/20261209_A1_narrow/A1_REPLAY.md): the 72 lock holds on record (63 on 8 Dec + builds
  197-198): none was lifted by the wide rule alone; the one lifted ('1am' / '1 am') is lifted by the narrow rule too;
  29 hold under all three rules. 26 controls (16 meaning-changing, 10 approved variants): the narrow rule right on all.
  Since 8a5a4e0fe / 37a4819b8: 25 lock results that did not hold were filed under the wide rule's decoder; none has a
  digit-bearing difference between the texts it compared, so NO seal or screen passed a pair only because of the wide
  rule (and nothing was delivered). Ruling 135 (b) (letters only, every space removed) is the owner's ruling and not
  part of this finding: unchanged; it shares the property ('a cross' = 'across'): recorded for the owner.
- A.2 THE REFUSAL SCOPE: DONE (pp-m1 8babf6ca1). A refusal refuses the EXACT cut (never its source moment or an
  overlapping span: the 3 Dec (A) rule superseded) in the scope its check judged: step A failing only on a referent or
  a condition refuses the cut as an opener only when judged alone, and only after THOSE words (editor.words_sha of the
  predecessor) when judged after a predecessor; every other refusal (NOT_OWN_SINCERE, RETRACTION, lock holds, out edge,
  cuttability, visual) in every role. Unknown predecessor words: no refusal (unmeasured). A step-A refusal under
  another template version: not applied. The seal records each verdict's predecessor words and template version; the
  screen asks a support after the first lock-confirmed candidate of the slot before it, and with none leaves it
  UNMEASURED, unasked. Tests: test_m1_refusal_scope.py (9; the audit's B-after-A-and-after-C case), 8 fail on the old
  code; two older tests moved to the amendment's rule.
- A.3 THE SELECTOR: DONE (pp-m1 6aeab9860). episode.screened searches every combination of the slots' kept candidates
  (a few dozen) for the best WHOLE line-up (distinct cuts; no shared video or channel, the supply exception kept; the
  runtime band) before any slot is declared empty. Tests: test_m1_selector.py (5; the audit's fixture selects B, C, D
  from ONE screen at the launcher), 4 fail on the old selector. tests/m1 + lock + ruling 105: 243 passed.
- D THE ORDER OF PAID STEPS: DONE (pp-m1 a64f61cc5; 23:08 ET). The code confirmed the audit (line-ups -> editor -> per
  choice: screen -> seal). Now per window: the free filters and the deterministic ranking (editor.ranked_candidates)
  -> the screen on that short list in rank order inside its own budget (SCREEN_BUDGET_S 1800 s a window, never into
  the editor's and a seal's time; the render's share apart as before) until 2 line-ups have every pick PASSED -> only
  then the editor's ONE call, shown the survivors as screened (a filler-completed one included) -> the seal (a
  survivor kept as screened is sealed without another screen). No survivor: no editor call. Unfinished is never a
  refusal. Tests: test_m1_order.py (7; 6 fail on the editor-first code); the episode harness follows the new order.
  tests/m1 + lock + ruling 105: 250 passed.
- B THE PRE-SCREEN, RANKING-ONLY: AS IT STANDS the short list's order is the deterministic baseline (the
  enumerator's rank, the story's size and recency; distinct openers first) and only deterministic facts remove
  (freshness, duplicates, line-up rules, delivered stories, exact-cut recorded refusals scoped by A.2): no model score
  removes anything. NOT BUILT tonight: the in-house model scoring and its benchmark. Found (read only): Heimdall is
  "free" only as uncapped; a reply without usage.cost is booked at list price into the cap's unreported estimate
  (providers.py), so a pool-wide pre-screen could spend the day's room unseen; deepseek v4.1 flash has answered 503
  since 3 Dec; ingestion's Heimdall key gets 401 since 20:48Z while this tree's answered at 02:45Z; the hook bar
  counts Grok only (qwen is a shadow). The benchmark comes after those are settled, ranking-only.
- C THE VISUAL CACHE: no video-level cache was introduced. The seal's visual cache is keyed by the exact span plus the
  sheet settings and hits only on the same sheet bytes (visual_pin); supports are checked in the seal (198's clip 2).
  NOT BUILT tonight: the opener viability before the pick (Grok vision's breaker is open after runaway outputs; the
  qwen fallback is not benchmarked blind as the audit asks). Its cache, when built, is by exact span, sheet hash, crop,
  format and rule version, unknown never a refusal; recorded verdicts count.
- G MONEY: DONE (pp-m1 6cf5f40b3). No paid step starts that the day's room (the ceiling's own basis) could not carry
  to the render: before a short-list screen the room must cover $2.00 (a screen $0.20, the editor $0.60, a seal
  $0.60, the render $0.60, from the records and the stated bounds), before the editor $1.80 (also covering its $1.20
  reservation), before a seal $1.20; short of that the episode stops before the step (an infrastructure outcome at
  "spend room", never a refusal). Near the cap ($1.00 of room) the editor's OpenAI call is refused before it is sent
  and the fallback is not asked (the owner: no failover change). Tests: test_m1_money.py (4), the near-cap case in
  test_m1_editor_reserve.py. tests/m1 + lock + ruling 105: 261 passed. Vendor dollars per attempted episode (the
  ceiling's basis): 190-198 as in docs/m1/ACCEPTANCE.md (196 $2.28, 197 $0.38, 198 $2.10); per delivered episode: none
  delivered; days with zero deliveries: 8 Dec (196, 197) and 9 Dec (198).
- E THE FAIR REPLAY: RUN (m1/tools/fair_replay.py, pp-m1 4016f1012; outputs
  /home/ultron/pp_m1_out/replays/20261209_E_fair/score/FAIR_REPLAY.md). A SCORED replay of the short list each mode
  hands its chooser, each mode on its own code (the baseline: a worktree at ff8e400b7; the candidate: pp-m1 at
  6cf5f40b3), every input frozen at the window's own clock (refusals only from folders clocked earlier), production's
  caps, the line-ups labelled from every recorded answer (later ones score, never choose; the chooser is not
  replayed: the candidate's editor question has no recorded answer, so its choice is UNKNOWN, never a stand-in).
  17 windows: 194 12/24 h (48, 72 h UNKNOWN: never reached), 196 12-72 h, 197 12/24 h (48, 72 h UNKNOWN), 198 12 h
  (EMPTY in both: the genuinely empty control) and 24-72 h, 186 48 h rebuilt free at its own clock.
  * No short list in either mode holds a COMPLETE line-up (every check on record and passed) in any window: the record
    holds the seal's later checks (out edge, exclusion, visual, hook) only for sealed line-ups.
  * Line-ups not refused (PARTIAL), baseline / candidate: 194-12h 3/3, 194-24h 6/6, 196-12h 4/4, 196-24h 6/7, 196-48h
    8/9, 196-72h 8/9, 197-12h 0/0, 197-24h 8/14, 198-24h 4/4, 198-48h 8/17, 198-72h 5/13, 186-48h 22/22; the refused
    ones shown fall to match (198-72h 27 -> 19). Recovered (in the candidate's list, not refused): 0-13 a window (13 at
    198-48h and 198-72h); lost: 1 (194-24h), 3 (197-24h), 4 (198-48h), 5 (198-72h), all PARTIAL, displaced by the
    per-story cap once more line-ups qualify, none refused. Unknowns by cause per window in the report (the seal's later
    checks first). A list takes 0.3-27 s.
  * THE ANCHOR: build 186's line-up D (Simply Bitcoin 31185916, Stephan Livera 842e687c, Swan e767562f; COMPLETE on the
    record) is in NEITHER mode's list at 186's own clock. Its opener is in the pool there and passes the free rules
    in both roles (a free diagnostic at the frozen clock: diag_186_opener.log), and both supports are enumerated (five
    quantum stories), but D's clips run 35.28 s (4.9 + 14.72 + 15.66) and m1/lineups.py enumerates only clips of 36.7
    to 51.5 s (LO_S: the 60 s target less the 14.3 s tail and a 20-word line). Build 186 was hand-built from a
    manifest with a host bridge line. The owner's length rule (ruling 148 (1), 2 Dec: 44.3-60 s ships with the runtime
    flag; episode.RUNTIME_FLOOR_S, which the fillers and the selector already use) would ship D (about 49.6 s with the
    tail). The enumerator's floor is stricter than the owner's rule, in both modes alike: A-D neither lose nor gain D.
- H THE DECISION: NO PAID LAUNCH TONIGHT. A passes in both trees with lockstep, and D and G leave time and budget for
  the seal and the render, but the candidate does not preserve build 186's line-up on the fair replay (no mode can
  offer it), so H's condition is not met. Not launched to have launched.
- NEXT (free work, no launch before H): (1) the enumerator's floor at the owner's length rule (clips >= RUNTIME_FLOOR_S
  less the tail, a host line allowed; under 60 s flagged as the owner ruled), its test, every window's enumeration
  rebuilt at its frozen clock (about 5-12 min each), and E run again with D as the anchor; (2) B's ranking so that a
  line-up with recorded passing evidence reaches the short list (only answers recorded before the window's clock),
  then the in-house benchmark once the Heimdall cost question is settled; (3) F's controls (5-10% of low-ranked
  candidates across bands, channels and roles, drawn before labels, probabilities recorded). Written 23:22 ET.

- H: build 199 (attempt 10 of 12) only after A passes in both trees, the candidate keeps build 186's line-up and the
  corrected cases on the fair replay, and the path leaves time and budget for seal and render. Not to have launched.

## THE EXECUTION OWNER'S ORDER OF 9 Dec 22:40 ET (JUDGMENT BEFORE MONEY): WHERE IT STANDS (written 9 Dec 2026 22:39 ET)
The owner's words (22:09 and 22:17 ET): "just do whatever ... needs to be done in order for me to be able to prompt
ultron and it produce a video on our own system"; on a free pre-screen of the whole pool on the in-house models: "i
like it". A change of ORDER inside the episode, not of any check: (1) a free pool pre-screen on the in-house
back-ends (a rough step A, a hook pre-rating, the free checks already in the code), cached per moment; (2) opener
viability (ruling 93's 9:16 crop) known per video and time region before any pick; (3) the editor shown only a short
ranked list of survivors (in-house shadow answers recorded beside it, never used); (4) the seal exactly as it stands;
(5) every paid verdict written beside the cut's pre-screen score, the agreement in the END summary. Proven free
before any paid launch; one launch tonight only if the proof holds and the room ($2.8956) covers the episode.
STATE: building (nothing launched since build 198).

## BUILD 198: EDITORIAL ABSTENTION (21:10:33-22:37:41 ET; written 22:39 ET)
Attempt 9 of 12; 87.1 min; $2.1015 on the ceiling's basis (the day $2.1044 of $5.00: $0.4622 vendor-reported +
$1.6422 unreported estimates; room $2.8956), $0.0029 in-house; Telegram START 70506, END 70537; restored by itself
(the guard: nothing to do). The editor answered at 24, 48 and 72 h under the new cap ($0.3773, $0.4424, $0.5531).
Every lost line-up fell to a check proper (class (c)), none to the mode: 24 h sealed and refused (the opener Bloomberg
and clip 2 Yahoo Finance at ruling 93's 9:16 crop; clip 1 Scott Melker at step A REFERENT_OUTSIDE asked after the
opener); 48 and 72 h emptied at the screen's opener slot (lock holds on ['ok','okay'] and ['sha','shaw'], step A
NOT_OWN_SINCERE and REFERENT_OUTSIDE judged alone, ruling 162 (1) mid-sentence ends). Details: docs/m1/ACCEPTANCE.md
"Build 198". The 'ok'/'okay' hold: ruling 143 (1) counts "OK" in capitals as a ticker (conservative by design); not
changed, recorded for the owner.

## THE EXECUTION OWNER'S ORDERS OF 9 Dec 20:37 AND 20:40 ET: WHAT WAS DONE, AND THE PLAN (written 9 Dec 2026 20:43 ET)
- Open item 1 (the supporting-clip reading): ANSWERED. The owner, 20:35 ET: "go with your expertise and careful
  assement". The reading stands as recorded, ON TRIAL for the first three delivered videos (docs/m1/OWNER_RULES_2026-
  12-02.md, his words and the time). The trial's listing at every delivery (pp-m1 5f82cdf03): in EPISODE.json
  ("trial") and in a Telegram message of its own after the first comment (the END card names it), each supporting
  clip that passed step A ONLY with the preceding words as context (refused alone, the refusal named; or never asked
  alone), its words and the preceding clip's side by side, the host's bridge line when it sits between them. A
  delivery where no supporting clip relied on the reading says so. 7 tests.
- Item 2 (the editor's reservation): option (b), max_tokens 16000 -> 6000 (pp-m1 eb7a07331). THE NEW RESERVATION:
  $1.1956 on build 197's 24 h prompt (46,691 characters; it was $2.6956 there), $1.2192 on the largest prompt on
  record (50,478, build 196 48 h), $1.0516 on build 197's 12 h prompt (23,653). That is about 44% of the old figure,
  not a third: the reservation is (the prompt's characters / 3 as tokens at $15 a million + the output cap at $120 a
  million) x 1.25; the output part fell from $2.40 to $0.90, the prompt part (about $0.30 on these prompts) is as
  before. The 13 answers on record used 1,244-2,347 output tokens, reasoning included: 6000 is 2.6 times the largest.
  The reservation is released when the call answers and the call is settled at its cost ($0.21-0.49 on record). No
  failover change (gemini-2.5-pro keeps its floor, min_out 8000: $0.12). Test: the real router and spend ceiling at
  build 197's figures ($2.657 of $5.00), the transport stubbed: the call is now reserved within the room and sent; with
  the old cap it is refused before any request, in build 197's own words.
- Item 3 (the attempt limit): 9 -> 12 (pp-m1 6f8e8575e). The reason, in the constant and the commit: 8 of 9 used with
  none delivered (builds 190-197), the last two lost to the mode's own defects and the spend path (196: the screen's
  lock clustering, the editor's 13-minute prompt; 197: the screen's L-y 4 across slots, the editor's $2.70
  reservation), all corrected; one attempt left could not carry the three deliveries. Build 198 is attempt 9 of 12.
- Item 4: unchanged (the bar as it is; the editor is shown each opener's recorded rating and each cut's verdicts).
- Tests: tests/m1 + lock + ruling 105: 228 passed (161 + 48 + 19), exit 0. Records: RUNBOOK (each editor call needs
  about $1.05-1.22 of room when asked), ACCEPTANCE (attempts 8 of 12), OWNER_RULES (the trial): pp-m1 95200106a.
- The dry run (20:42 ET, the old spend day still running): every precondition PASSES but the spend-day boundary (the
  run must end inside its spend day: true once the day turns at 21:10) and the three the start creates (the lock and
  scorer services, the production snapshot); DECODER in lockstep, fd616d39386c both sides; no acceptance-attempt FAIL.
- THE PLAN: at 21:10 ET (spend day D20261209, $5.00 of room) launch build 198 as acceptance episode 1, the one command:
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py episode --build-no 198 --episode-no 1 --ceiling-usd 5.00
  --deadline-s 12600 --telegram`. The overnight order of 8 Dec 19:27 ET stands: on DELIVERED, record it (the trial's
  listing with it) and launch episode 2, then 3, on different stories, while the day's room covers an episode (each
  editor call needs about $1.25 of room when it is asked); on a failure, classify each lost line-up ((a) the mode's
  defect, (b) infrastructure or vendor, (c) a sound refusal), correct (a)/(b) and prove it free with
  m1/tools/replay_episode.py and a test before relaunching; (c): wait 30-60 min for ingestion. The same failure twice
  after a correction: stop launching and write the diagnosis at the top of this file. No cap raised, no ledger
  touched; nothing pushed or published (Telegram review delivery only).

## MORNING SUMMARY (9 Dec 2026, written 00:05 ET; the night of the execution owner's orders of 19:27 and 22:50 ET)
DELIVERED: NONE. The acceptance stands at 0 of 3; 8 of its 9 attempts are used. Nothing was published; nothing pushed.

WHAT RAN
- Build 196, episode 1 (attempt 7), 21:10:55-23:15:18 ET: EDITORIAL ABSTENTION. 124.3 min; $2.2811 on the ceiling's
  basis, $0.0049 in-house; Telegram START 70178, END 70229; restored, production as before. Stories: 12 and 24 h
  "Bitcoin cryptography under AI and quantum threat", 48 h "Developers and industry rally to fix quantum threat", 72 h
  "AI and quantum threats to Bitcoin encryption". Each of its four line-ups fell at the slot that decided it to a check
  proper: 12 h the opener's hook-bar rating (Simply Bitcoin: scroll 2, alone 3); 24 h clip 1 (the render's lock, step
  A); 48 h clip 1 (the second listen not cuttable; step A judged alone); 72 h the opener CoinDesk (ruling 93: the
  9:16 crop would cut the lower third 'NSA WARNING SENDS BITCOIN DOWN' mid-word) and its alternate held by the lock
  (ruling 162). Details: docs/m1/ACCEPTANCE.md "Build 196".
- Build 197, episode 1 (attempt 8), 23:29:41-23:56:22 ET: INFRASTRUCTURE FAILURE at the editor. 26.6 min; $0.3759;
  START 70230, END 70232. 12 h ("Bitcoin developers accelerate post-quantum security upgrades"): your item 2 worked
  live (Bitcoin Magazine 3921f2e0, refused in 196 when judged alone, PASSED asked after the opener; Altcoin Daily and
  Digital Asset News passed in context), but the line-up the screen left paired two cuts of one Bitcoin Magazine video
  and the seal refused it at its own rule (L-y 4, free): the mode's defect, corrected (04621ea94). 24 h: the editor's
  call was refused by the day's ceiling BEFORE it was sent: the router reserves a call's upper bound first ($2.70 for
  gpt-6.1-sol at max_tokens 16000) and the room was $2.34. Nothing was paid for it.
- Spend day D20261208 (21:10 ET 8 Dec to 21:10 ET 9 Dec): $2.6570 of $5.00 spent on the ceiling's basis (vendor-
  reported + unreported estimates), room $2.3430; usd_estimate (list price, xAI about 9x what xAI reports) is shown,
  never the cap. No ledger was edited, reset or stopped.

WHAT CHANGED (local commits; the tags build186b-approved and build186b-approved-m1-release and /home/ultron/pp_reference
untouched; branding untouched)
- pp-m1: d40fd8ee4 the screen's lock asks one segment a video (196: two moments of one video were unreadable);
  9bf44578b the editor's alternates through an index (196's 48 h prompt took 13 min of its 15; now 20 s, the same
  prompt byte for byte); 114581e7e your items 2 and 4 (a supporting clip's step A asked after the clip before it;
  opener-only refusals; each cut's recorded answers shown to the editor); 8a5a4e0fe your item 1's builder side
  (canon.py, DECODER fd616d39386c); e21c3d939 the lockstep guard judges the release copy after the start moves it
  (found by 197's dry run); 04621ea94 the screen's slots respect L-y 4 across slots (197).
- m1-release: 37a4819b8 your item 1 (canon.same_words: a written token split or not is the same with digits too),
  one commit past its tag; decoder_sha fd616d39386c in lockstep. Undo (both sides): docs/m1/RUNBOOK.md "Roll back".
- Proofs (free): every lock hold on record replayed (1 lifts: '1am'; TFTC still holds on 'scp'/'secp'; 'Alpuge' stands:
  three spellings, the letters differ); your three cuts' step-A prompts rebuilt byte-identical alone, the difference
  shown; build 196 replayed on the corrected code (no defect surfaced); build 197's windows replayed with 04621ea94 (270 s): its 12 h screen's answers reproduced, the clashing clip 1 slot now left empty and the same story's fillers tried (none fits once that screen's refusals count), so the choice is refused before any seal instead of a seal refused at L-y 4; the line-up was not recoverable on that record; 24 h has no recorded editor answer (the live call was refused by the ceiling). Today's pool replayed too (00:02-00:11 ET, 497 s, no error; /home/ultron/pp_m1_out/replays/20261209T050231Z_today): stand-in line-ups (no editor answer is recorded for it), their seals stopping at the lock for answers no run has made; the 24 h stand-in plays Simply Bitcoin 8fd4a098 and Yahoo 39d61246 as supporting clips, both refused last night as openers only: the scoping at work. No defect surfaced.
  /home/ultron/pp_m1_out/replays/20261209_items_1_2/, .../20261209T041606Z_b196_fixes/, and the b197 folder there.
- Tests: tests/m1 + lock suites 219 passed; the builder's step-A package suites 581; m1-release's comparison suites
  197 passed (4 pre-existing GPU-lease errors, the same without the change). Every new behaviour has its test and a
  killed mutation.

WHAT IS OPEN (for you)
1. CONFIRM OR CORRECT the reading of your 2 Dec 18:25 ET ruling (docs/m1/OWNER_RULES_2026-12-02.md): a supporting clip's
   step A asked after the clip before it; the opener alone as before; a host line not counted.
2. THE EDITOR'S RESERVATION vs THE $5.00 DAY: every editor call reserves $2.70 before it is sent, while it costs about
   $0.30-0.34; an episode asks it once a window. As the code stands only about one episode fits a spend day (196
   used $2.28). Options I did NOT take tonight (each changes cost or capability): (a) leave it; (b) the editor's
   max_tokens lower (its answers so far: about 1,300-1,900 output tokens, reasoning included; 8000 would reserve about
   $1.4); (c) ask the fallback (Gemini, a lower bound) when the ceiling refuses the OpenAI call (a change to the spend
   path's failover).
3. THE ATTEMPT LIMIT: 8 of the acceptance's own 9 used; build 198 is the last under it. My recorded decision (above,
   19:34 ET): raise it to 12 if it binds before three deliveries while your order calls for a relaunch, unless you
   decide otherwise.
4. Openers keep falling at the opener's own checks (196: the hook bar at 12 h, ruling 93's 9:16 lower third at 72 h);
   the bar is unchanged, as you ordered; the editor now sees each opener's recorded rating.
NEXT: the next spend day starts 21:10 ET 9 Dec ($5.00): `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py
episode --build-no 198 --episode-no 1 --ceiling-usd 5.00 --deadline-s 12600 --telegram` (the dry run passes all but
what the start creates). Until then: free work only.

## THE EXECUTION OWNER'S ORDER OF 8 Dec 22:50 ET: THE PLAN AND WHERE EACH ITEM STANDS (written 8 Dec 2026 23:05 ET)
Build 196 is not interrupted. Everything below is free, built in scratch worktrees (the running tree and the release
are untouched until 196 ends), and lands before the next launch, each with its tests and its free proof.

1. THE LOCK'S COMPARISON (renderer side, decoder lockstep). The holds come from the render's own lock adjudication
   (m1-release pipeline/pinned.adjudicate_lock, ruling 143 (3)) and the pre-check's second listen (lock_precheck.as_spoken);
   both set a pair aside as the same words through canon.same_words (ruling 135 (b): letters compared with every space
   and hyphen gone), which was switched OFF whenever a side held a digit. The correction (m1-release, scratch commit
   37a4819b8): digits too, never where two digit groups meet ('10 5' is not '105'). The exact pairs: '256 k1' = '256k1',
   '1am' = '1 am' (and '1 a.m.'); still different: ['for your','uh 4 year'], ['','2'], ['','that has not seen'],
   ['scp','secp'], and 'Alpuge' / 'Al -Purge' / 'Alpoge' (the decode, the approved text and the second recogniser are
   three different spellings of a name: its letters differ, so under your stated rule that hold STANDS). Test in the
   release's test_canon.py; the release's suites that use the comparison (canon, word_diff, lock_precheck,
   owner_rules, ruling17_lock, render_window): 197 passed with it, 196 without it, the same 4 errors in both (a GPU
   lease in test_word_diff's TestYesterdaysFinal), none new. canon.py is a decoder file: the decoder sha moves
   e72c2b85b4c8 -> fd616d39386c; the builder's canon.py (byte-identical to the release's) and its
   lock_precheck.DECODER move with it, and the launcher refuses any launch out of lockstep. The replay of EVERY lock
   hold on record (63 in pp_m1_out/run/lock_precheck/results, every wording since Nov 13): 31 rest on comparable
   pairs, 12 are law L-v 2 token lists (superseded by ruling 143 on 17 Nov: tokens, not pairs), 20 are not a word
   comparison (the cut, the edges, the OUT edge, ruling 105, the source range). CHANGES: 1 (mlm8r-wv_LE ['1am','1 am']:
   no pair holds). NARROWER: 1 (TFTC 1iR3x5LFGKY: ['256 k1','256k1'] lifted, ['scp','secp'] still holds: the clip still
   holds). Every other hold stands. /home/ultron/pp_m1_out/replays/20261209_items_1_2/HOLDS_REPLAY.md. Rollback: the
   tag build186b-approved-m1-release (31869f24c) stays; the release branch moves forward one commit.
2. STEP A ON A SUPPORTING CLIP. The fact: the approved build 186 seal ALSO judged every clip alone (ask_clip and the
   screen make the same call: package.prescreen -> context_integrity.step_a, one clip in its own video's window, the
   template's "You do not know how the clip will be used"; xai grok-4.20 reasoning, seed 7). So your ruling of 2 Dec
   18:25 ET is applied, narrowly, as the execution owner's reading FOR YOU TO CONFIRM (docs/m1/OWNER_RULES_2026-12-02.md):
   a supporting clip (never the opener) is asked step A (both families) with the words of the clip the video plays
   right before it; a referent or condition those words supply is inside. The opener is asked exactly as before
   (STEP_A unchanged, its cached verdicts stand). A host line is not counted (its own checks may still drop it).
   NOT_OWN_SINCERE, RETRACTION, sponsor words, attribution, a referent the video never supplies: unchanged. A refusal
   that judged a cut only as an opener (the hook bar; step A asked alone failing only REFERENT_OUTSIDE or
   CONDITION_OUTSIDE) now refuses it as an opener only: 21 of the 54 recorded refusals. Proof (free): your three cuts'
   recorded prompts rebuilt by the corrected code come back BYTE-IDENTICAL when asked alone; the difference to what
   would be asked now is the header, the two 'inside' definitions and the <preceding> block with the clip before them
   (/home/ultron/pp_m1_out/replays/20261209_items_1_2/STEP_A_AFTER_PROOF.md). The first answers come with the next
   launch (paid: each such clip a new step-A call). Tests: tests/m1/test_m1_step_a_after.py (9; five mutations, each
   killed); tests/m1 + lock suites 217 passed; the builder's step-A package suites 581 passed.
3. SPEND, RECONCILED. The launcher's ceiling enforces spend_ceiling.spent(): every capped vendor's REPORTED dollars,
   plus every unreported estimate (metered or list price), plus held reservations. usd_estimate is the router's
   list-price figure for every call, the uncapped in-house Heimdall's too. At 22:50 ET: usd_estimate $3.6125 but the
   ceiling's basis $1.4965 ($0.2581 reported + $1.2388 unreported; nothing held, no stop; 74 calls). The gap is xAI:
   22 calls priced at list rates $2.3515, while xAI itself reported $0.2577 for them (cost_in_usd_ticks, 9.1x less). The
   unreported part: OpenAI's editor (3 calls, $1.0069: its API returns tokens, not cost, so list price x tokens is the
   bill) and Scribe (30 calls, $0.2291, metered). Every completed call was settled at the moment it ended by the
   ledger's own settle() (reported where the vendor reports, metered or list where it does not); nothing is left to
   settle, no hand edit, no reset. Room under $5.00 on that basis: $3.50 before 196's last window.
4. THE EDITOR SHOWN WHAT IS ON RECORD. The hook's own-job rating is cached per seal folder (moment, text sha, question
   version), so today almost no cut has one: 196's 12 h opener is the only cached rating among today's opener cuts.
   Each cut's recorded answers (step A, second listen, exclusion, the render's lock, the screen, an opener's hook-bar
   rating and whether it passes) now ride in the editor's --exclude file and are shown on each cut's line ("on record:
   ..."; m1/episode.recorded_verdicts, read from the m1 seal and screen folders: the same sources /home/ultron/pp_record
   reads, which was built at 17:45 ET and holds nothing of 196). The bar is unchanged.
ALSO FOUND IN BUILD 196 (the mode's own, class (a)): (i) the screen put two moments of one video 7 s apart in one lock
request, their answers filed under the video's window could not be read, both UNMEASURED after the full 1200 s
(corrected: one segment a video in every request, 545d5ee4b); (ii) the editor spent 13 min 04 s of its 15 building
the 48 h prompt (corrected: an index built once; 48 h in 20 s, the prompt byte-identical under a fixed hash seed,
788141363).
BUILD 196 ENDED 23:15:18 ET: EDITORIAL ABSTENTION (124.3 min; $2.2811 on the ceiling's basis, $0.0049 in-house; START
70178, END 70229; restored, production as before). Its four line-ups, each lost at the slot that decided it to a check
proper (docs/m1/ACCEPTANCE.md, "Build 196"): 12 h the opener's hook-bar rating (scroll 2, alone 3); 24 h clip 1's
candidates and fillers (the render's lock, step A); 48 h clip 1 (the second listen; step A judged alone); 72 h the
opener's 9:16 lower third (ruling 93) and its alternate's lock hold (ruling 162). Classified: (c) sound refusals at
every deciding slot; (a) the mode's two defects found on the way (corrected, neither decisive); the REFERENT/CONDITION
refusals judged alone are what item 2 now asks in context.
LANDED (23:20 ET, local commits): pp-m1 d40fd8ee4 (one segment a video), 9bf44578b (the editor's index), 114581e7e
(items 2 and 4), 8a5a4e0fe (item 1's builder side, DECODER fd616d39386c); m1-release 37a4819b8 (canon, the release's
decoder_sha fd616d39386c), fast-forward from the approved head 31869f24c (tags untouched). Suites on the real trees:
pp-m1 tests/m1 + lock 217 passed (the lockstep check on the real trees included); the builder's step-A package
suites 581 passed; m1-release's comparison suites 197 passed, the same 4 GPU-lease errors as without the change.
THE FREE REPLAY (23:16-23:29 ET, 778 s; /home/ultron/pp_m1_out/replays/20261209T041606Z_b196_fixes/b196/REPLAY.json):
196's four windows through the corrected code (4cf33ca87: one segment a video, the editor's index, items 2 and 4;
the decoder of the recorded answers), every socket blocked, an empty ledger. It ran through without an error: 12 h
reproduces the live refusal (the opener's hook bar); the screen's requests hold one segment a video (4 requests, 0
with two segments of one video), and the supporting candidates are asked after the clip before them (questions not
yet asked: held, needing a live answer, as designed); at 24, 48 and 72 h the recorded line-ups are not offered under
the current rules and the stand-ins' seals stop at the lock for answers no run has made yet. No defect of the mode
surfaced. THE LOCKSTEP GUARD (found by build 197's dry run, corrected e21c3d939, test, 218 passed): the start's own
preconditions judged the copy build 196 left (e72c2b85b4c8) against the new DECODER and refused, although the start
moves the copy to the m1-release head; now the copy is judged by the launch's preconditions after the start (a
mismatch there still refused before any paid step). The dry run then passed all but what the start creates.
Fresh ingestion: new story files at 23:18 and 23:21 ET (among them "Record ETF outflows drive Bitcoin price down").
LAUNCHED 23:29:41 ET: build 197, episode 1, attempt 8 (`python3 -B m1/launch.py episode --build-no 197 --episode-no 1 --ceiling-usd 5.00 --deadline-s 12600 --telegram`); the claim ATTEMPT_2026-12-08.episode.197.json; Telegram START 70230; the start named the copy 196 left and moved it to m1-release 37a4819b8.
BUILD 197 SO FAR (written 23:55 ET): 12 h, "Bitcoin developers accelerate post-quantum security upgrades" (Anthony
Pompliano, Swan Bitcoin, Altcoin Daily). The screen, item 2 live: Bitcoin Magazine 3921f2e0, refused in 196 when
judged alone (REFERENT_OUTSIDE), PASSED step A asked after the opener; Altcoin Daily and Digital Asset News passed in
context; one segment a video in every lock request (decoder fd616d39386c). The opener Pompliano and Swan failed the
second listen (not cuttable), Bloomberg was held by the lock. THE MODE'S DEFECT (a): the screen made the opener's
alternate (Bitcoin Magazine, gnhGFMVpYWo) the opener and left clip 1 one cut of the SAME video, and the seal refused
the line-up at its rules (L-y 4: one clip a channel and a video; free, before any paid call): the line-up was lost
where the same story's fillers should have been tried. Corrected off the running tree (episode.screened reads each
candidate's channel and video from the screen and never pairs a supporting clip with an earlier pick's; scratch
commit 2e931da1e, test, mutation killed, tests/m1 152 passed); on 197's own 12 h record it now leaves that slot to the
fillers (Swan d020b6f4 and others). It lands after 197 ends. 197 moved on to 24 h at 23:51 ET; spent so far $0.38
(the day's basis $2.66, room $2.34).

## OVERNIGHT 8-9 Dec (the execution owner's order of 19:27 ET): the plan and the log (newest last; written 8 Dec 2026 19:34 ET)
- The plan: at or after 21:10 ET (the spend day D20261208, $5.00, nothing spent) ONE launch of episode 1 as build 196:
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py episode --build-no 196 --episode-no 1 --ceiling-usd 5.00
  --deadline-s 12600 --telegram`. On DELIVERED: record, then episode 2 (build 197) and 3 (198) with the same command,
  each launched only when the ledger's list-price estimate leaves at least $1.50 of the $5.00. On anything else: every
  lost line-up classified (the mode's defect, infrastructure or vendor, a sound editorial refusal); (a)/(b) corrected
  and replayed free with a test before a relaunch; (c) a wait for ingestion (30-60 min) before a relaunch.
- Done before 21:10, free: the dry run of the 21:10 command passes every check it can before the start (the services,
  the production snapshot and the spend day are made by the start itself); the episode's delivery facts and END card
  produced from build 186's and 186b's real delivered runs without an error; RUNBOOK.md has the one command on top
  (544908276); a story THIS acceptance delivered is never shown to the editor again (a5aed3c1f: episodes 2 and 3 on
  a different current story, the assignment's Phase 3; the editor is told; 186/186b stay a preference only).
- The pool at 18:00 ET (12 h): besides the two quantum stories (49 and 46 moments), "Bitcoin price slump and market
  volatility" (18 moments, 7 channels), "Bitcoin adoption and the philosophy of sound money" (10, 5), "Bitcoin
  treasury companies sell amid margin calls" (7, 3), "Institutional Bitcoin treasuries and corporate holdings" (7, 3),
  "Bitcoin crashes to three-year low then partially recovers" (5, 4).
- A DECISION FOR THE OWNER TO SEE: the acceptance's limit of 9 attempts is this session's own (0a54ec645, 3 Dec), not
  an owner rule; 6 are used (190-195), so 196-198 are the last three. If it binds tonight before three deliveries while
  your order calls for a relaunch, I will raise it to 12, recorded here with the reason; the owner's rules stay as they
  are ($5.00 a spend day with retries, the two-failures-at-one-stage stop, the stuck-twice stop).
- The log:
  - 21:10:55 ET: build 196 launched with the command above (episode 1, attempt 7 of the acceptance). Before it: the
    spend day D20261208's ledger did not exist ($0.00 spent, room $5.00, more than the $1.50 an episode needs); no
    other run; GPU0 free. Its preflight passed every check (decoder e72c2b85b4c8 in lockstep, the lock queue empty,
    trees clean at c3a9d8f99); Telegram start message 70178; the claim run/attempts/ATTEMPT_2026-12-08.episode.196.json.
  - 21:14-21:46 ET, 12 h: the Heimdall probe put the health back to heimdall_first (3 answers); two stories with
    line-ups (cryptography under AI and quantum threat: 538; price slump: 190); the editor chose the first (Yahoo
    Finance, Bitcoin Magazine, Bloomberg Television). THE SCREEN FOUND A DEFECT OF THE MODE (mine, from the build 192
    correction): lock_groups put two Bitcoin Magazine moments 7 s apart (gnhGFMVpYWo 129.655-147.955 and
    154.992-170.872) in one lock request; the service answered both at 21:22:37-39 (adopt_spoken, no_difference) on
    the video's 41 s acquisition window, and lock_precheck.answer reads only an answer made on the segment's own
    span (the render's lock): neither was read, both UNMEASURED after the whole 1200 s wait (the screen took 29
    min). Class (a). The rest of the screen: 2 passed, 4 refused by step A's first family (REFERENT_OUTSIDE; one
    also NOT_OWN_SINCERE). The seal (seal_20261209T024613Z, one segment a video, its lock read correctly) then
    lost every slot to checks proper: the hook (Simply Bitcoin) its own-job rating asked alone (ruling 61/115),
    clip 1 (Bitcoin Magazine) step A REFERENT_OUTSIDE, clip 2 (Swan Bitcoin) the exclusion check ('accusation'
    against the WSJ); the hook slot had no alternate left. So this line-up is class (c), a sound refusal: the
    defect cost 20 minutes and one clip asked at the seal instead of the screen, not the line-up.
  - The correction, made OFF the running tree (a detached worktree; build 196's code is untouched): one segment a
    video in every screen request, as the seal's own lock asks (a line-up plays one clip a video, L-y 4). Test: the
    REAL lock_precheck.check against a stub service that files as the release does; with the old clustering it
    reproduces build 196 (UNMEASURED at the lock), with the correction both moments are read back. tests/m1 and
    the lock pre-check suites: 206 passed. It lands on pp-m1 with the free replay of build 196's windows after the
    run ends (the replay reads the run's finished record and its work folder).
  - 21:55 ET: 24 h, the same story (the editor's 24 h choice: Bitcoin Magazine, TFTC, What Bitcoin Did); its
    screen's three lock requests hold one segment a video each, so the defect does not touch it.

## ACCEPTANCE: THE ORDER OF 8 Dec 17:20 ET, DONE BEFORE ANY LAUNCH (8 Dec 2026 18:13 ET)
THE PLAN, in the order given: (1) build 195 stopped and recorded (above); (2) no live launch before 21:10 ET; (3) the free
replay, its findings fixed with a test each; (4) cuttability before the editor; (5) the vision breaker; (6) the delivered
stories shown to the editor; (7) ONE launch of episode 1 (build 196) at or after 21:10 ET, $5.00, this section first.

STEP 3, THE FREE REPLAY (m1/tools/replay_episode.py, b5d1394a6): the CURRENT launch_episode loop with an offline
executor: the recorded enumerations; the editor's RECORDED answers put to the current rules (a stand-in, named so, where
none exists: today's pool); the REAL seal driver for the screen and the seal at each window's recorded clock, every socket
blocked, an empty spend ledger (no unrecorded paid call can even be tried), the lock's answers on file only; the render
never run. Run from a scratch copy (its own breaker and Heimdall-health files; the 2,249 recorded answers copied in).
Nothing was paid. Outputs: /home/ultron/pp_m1_out/replays/20261208T223151Z/ (192 134 s, 194 719 s, today 693 s) and, after the
fix, /home/ultron/pp_m1_out/replays/20261208T230047Z_3d044915e/b194.
- Build 192, 12 h (Yahoo Finance d8dfa032 / What Bitcoin Did 14909da0 / TFTC cd3f56b0): the recorded choice still stands
  under the current rules (4 line-ups shown, 68 without distinct alternates). A correct mode screens it: every one of the
  nine candidates needs a LIVE lock answer (192's own screen never got one: the oversized windows), then step A, the
  second listen and the full seal's paid checks. Nothing on record decides it.
- Build 194, 12 h (What Bitcoin Did a2e4b273 / Simply Bitcoin 8fd4a098 / Yahoo d8dfa032): the screen passes the opener's
  alternates 4cb624ef and 51f80353 on recorded answers and refuses 76df3dcb (step A, REFERENT_OUTSIDE, recorded); the
  seal's line-up (4cb624ef, 8fd4a098, d8dfa032) gets recorded lock answers (pass, pass, adopt) and recorded per-clip
  checks: 4cb624ef refused by the vision check (a burned-in bug the 9:16 crop would cut mid-word), d8dfa032 by step A
  (REFERENT_OUTSIDE), 8fd4a098 passes every per-clip check on record; the same choice once more, without the two,
  meets spans never asked: needs LIVE lock answers (IGEM3SCdpUI, uJzmtGeMXzM, 1iR3x5LFGKY, oR7q_AmvFq4 spans).
- Build 194, 24 h (What Bitcoin Did 14909da0 / TFTC 5fd4b417 / Yahoo 7f688766): the screen refuses, all on record and
  before any seal: the opener (the second listen: not cuttable), five clip candidates (step A: REFERENT_OUTSIDE,
  CONDITION_OUTSIDE) and one held by the lock (ruling 143 (3): 'scp'/'secp'); clip_02 is filled from the same story.
  THE ONE DEFECT THE REPLAY FOUND: the fillers were What Bitcoin Did cuts while the opener's ALTERNATE was What Bitcoin
  Did (had the opener fallen to it, the seal's line-up rules would refuse). Fixed in 3d044915e (a filler never shares a
  video with any candidate of another slot, nor a channel with the other clip's candidates; an opener candidate's channel
  only with the supply exception), test and mutant. Re-run: the fill takes 09983501, the second screen refuses it and
  24c7c06f on recorded step A answers, and the choice dies at the screen, before any seal (it cost a full seal before).
- Today's pool (no recorded editor answer: stand-ins): 12 h 8 line-ups shown, 24 h 14; every candidate needs LIVE answers
  (none was ever asked); the mechanics ran (refusals excluded: 32 known; distinct alternates; per-moment lock requests).
- What a free replay cannot reach, stated plainly: the lock answers a request from its file only when every span in it
  was asked before (one new span sends the whole request again, and offline nothing answers it); and every paid check
  on a span never asked (step A, the second listen, the out edge, exclusion, vision, the hook rating) and every line-up
  check (step A's second family, stand-alone, the blind clips-alone verdict, the lines, coherence).

STEP 4, CUTTABILITY: build 194's "not cuttable" was the SECOND LISTEN's CUTTABLE (ruling C / 7: the paid Scribe
recogniser's word timing at the edges), judged after the lock had passed both spans; the render's own cut placement is
acoustic (it needs the source audio) and the lock service judges it, free in money, first in the screen. No transcript
in hand predicts the second recogniser (the mined moments are whole sentences on the first one). So: recorded lock and
second-listen refusals exclude their moments before the editor; the screen now asks the second listen (about $0.0074 a
span, recorded by the audio's sha256 so the seal's own ask is free) before any costlier check (ad6e3f0e2). On today's
pools (build 194's, 32 recorded refusals): 12 h 134 candidate cuts, the recorded second-listen verdicts remove 4, the
lock holds 18, all recorded refusals 45 (line-up keys 16,816 -> 519); 24 h 150 cuts: 4, 18, 45 (19,094 -> 1,034).

STEP 5, THE VISION BREAKER: what was stale and why: (a) xai_vision:grok-4.7's breaker opened 3 Dec 20:01Z on a runaway
answer (31,337 tokens against 8,000) for 30 minutes; no vision call came for five days, so its one trial was still due on
8 Dec; build 194's first vision call took it and the same seal's parallel calls were refused ("its one trial call is in
flight"); (b) the builder's Heimdall health read plan_b from 16:35:56 ET: a deepseek failure of 3 Dec 20:09Z started its
clock and nothing answered or probed for five days ("no answer of any kind for 7286 minutes"); under plan_b the vision
chain was xai_vision alone, and no Heimdall verdict is asked there, so no probe ever starts. Now (ad6e3f0e2): a call
whose breaker trial is held by its OWN router waits for the trial's answer instead of losing its clip (a trial held by
another run is still refused at once); plan_b's vision chain lists the Heimdall vision models the router already has
(qwen3.8-27b, nemotron-3.5-super-vl): no new vendor; the episode's start runs ruling 87's own probe when the health
reads plan_b (m1/tools/heimdall_probe.py: three answers in a row return heimdall_first). Tests: a real breaker file.

STEP 6: the editor is shown story size and recency (since 491c88311) and, now, the episodes already delivered, most
recent first (2 Dec "Breaking RSA is not breaking Bitcoin", the quantum story, then the six of 12-13 Nov): its own
judgment may prefer a different current story; no rule.

TESTS (3d044915e): tests/m1 135 passed (18 subtests); with the lock and ruling-105 suites 202; tests/package/
test_ledger_router.py and test_medley.py 270 (the router's breaker change). Mutants killed: no own-trial wait; the
screen without the second listen; the filler checking picks only. Commits: ad6e3f0e2, b5d1394a6, 3d044915e.

STEP 7, THE LAUNCH (not yet): at or after 21:10 ET (the spend day of 8 Dec, $5.00, nothing spent), ONE command:
`python3 -B m1/launch.py episode --build-no 196 --episode-no 1 --ceiling-usd 5.00 --deadline-s 12600 --telegram`. Its
start: the preflight (lockstep, queue, production), the Heimdall probe; then the line-ups, the editor (openai:gpt-6.1-sol,
gemini the fallback), the screen (lock per moment, step A, the second listen), the seal, the render, the delivery.

(The previous line 1: FAILED: acceptance episode 1 not delivered yet (0 of 3): build 195 stopped by the execution owner for spend room (17:18 ET, in its free enumeration, nothing paid: not an editorial result); no live launch before the new spend day (21:10 ET) and before the free end-to-end replay of builds 192, 194 and...)

## ACCEPTANCE: BUILD 195 STOPPED; THE EXECUTION OWNER'S ORDER OF 8 Dec 17:20 ET (8 Dec 2026 17:19 ET)
- Build 195 (episode 1, attempt 6), launched 17:16:57 ET on pp-m1 569884a5d, was stopped by SIGTERM at 17:18:36 ET on
  the execution owner's order (spend room), during its free 12 h enumeration: no editor call, nothing paid, not an
  editorial result. Restored 17:18:40 ET: both service sessions stopped, PRODUCTION AS BEFORE; START 70128, END 70129.
- The spend day's ledger (SPEND_D20261207.json, 56 calls): the ceiling's basis $1.6523 (vendor-reported $0.5556 where
  the vendor reports, the list-price estimate where it does not: openai $0.9133, scribe $0.1839); the list-price
  estimate of every call $4.3739 (grok estimated $1.7361 against $0.1911 reported, vision $1.5151 against $0.3640). On
  that conservative estimate the day has $0.63 left: no launch before 21:10 ET.
- The order, in turn: no live launch before 21:10 ET and before the free replay passes; replay builds 192, 194 and 195
  end to end on recorded answers (screen, seal, pin writing) and fix what it exposes, with a test each; cuttability as
  a free filter before the editor; the vision breaker's stale state explained and handled; the editor shown the stories
  already delivered; then ONE launch of episode 1 at or after 21:10 ET, the plan and the replay's results here first.

(The previous line 1: FAILED: acceptance episode 1 not delivered yet (0 of 3): build 194 ended as recorded EDITORIAL ABSTENTION, two of its four line-ups lost to the episode mode's own defect (one cut in two slots, corrected in 3f3f690a5), one to a stale vision circuit breaker, one to the checks (spans not cuttable); the...)

## ACCEPTANCE: BUILD 194 (episode 1, attempt 5) AND ONE CUT IN ONE SLOT (8 Dec 2026 17:16 ET)
- Launched 16:22:02 ET on pp-m1 3cd5fcff3; ended 17:15:01 ET (53.0 min); restored (both services
  stopped; the guard: "ended and restored itself"); START 70126, END 70127. Spend: $1.3771
  capped (the two editor calls $0.6381), $0.0004 in-house; the spend day's ledger $1.6523
  spent, $0 held, room $3.3477, no stop.
- What worked live: the lock asked per moment (75c268407): the screen's requests had windows of 8.7-18.8 s and the
  lock answered (the first screen 566 s, the next 70 s and 20 s on answers already on file); the same-story fill (B)
  filled an emptied clip_02 from a third channel; the queue guard and the snapshot correction passed at start.
- 12 h ("Bitcoin cryptography scare sparks developer emergency response": What Bitcoin Did, Simply Bitcoin, Yahoo
  Finance): seal 1 INDETERMINATE at the clips: the vision check (xai_vision:grok-4.7) was behind its circuit breaker
  (ruling 99), open since 3 Dec 20:01Z after a runaway answer (31,337 tokens against 8,000): it let one trial call
  through at 16:41:57 and refused the other clips' calls; the trial answered and closed it at 16:43:32 ET. The retry
  (seal 2, 614.8 s) and the same choice once more (seal 3, 19.3 s): HARD_REJECTED at the line-up rules: the opener's
  alternates (51f80353 Coin Bureau, 4cb624ef Scott Melker) were also clip_02's fillers, and when the hook pick and its
  first alternate failed (the hook rating; a burned-in bug), the opener fell to 51f80353, which clip_02 held too.
  THE EPISODE MODE'S DEFECT, not the material's.
- 24 h ("Bitcoin developers plan to counter quantum and AI threats": What Bitcoin Did, TFTC, Yahoo Finance): seal 4
  (43.7 s) HARD_REJECTED at the clips: the second listen found the hook's and clip_01's spans not cuttable. The
  episode's four seals were spent: the run recorded EDITORIAL ABSTENTION. Truthfully: one line-up fell to the checks,
  one to a transient breaker, two to the defect.
- THE CORRECTION (3f3f690a5): a cut is a candidate in one slot only. m1/editor.py assign_alternates (a small search: every
  slot one distinct alternate when that exists, two where possible; a line-up is shown to the editor only when it
  exists); a same-story filler is never another slot's pick or alternate; after a screen each cut stays in one slot
  (picks first). Built and proven in a scratch checkout while 194 ran (the live tree untouched), then applied: tests/m1
  130 passed, with the lock and ruling-105 suites 197 passed; mutants (shared cuts in the assignment; per-slot lists
  after the screen) each killed.
- The production key file was written at 17:10:46 ET (7503 -> 7530 bytes; stat only) during 194: the restore's
  "keyfile_stat changed". Not this run (m1 never writes production). As with 192 (16:05:23 ET), recorded, not touched.
- Next: build 195, episode 1 (attempt 6 of the acceptance's 9), the one command, $5.00 ceiling (room $3.3477), the
  deadline inside the spend day (21:10 ET).

(The previous line 1: FAILED: acceptance episode 1 not delivered yet (0 of 3): build 193 refused at its launch preflight (a false 'production process gone': production's lock pre-check runs as a 5-second loop of short processes), nothing paid; corrected in d71ab03fa (the loop tracked by its tmux pane, a long-lived lock p...)

## ACCEPTANCE: BUILD 193 (episode 1, attempt 4): REFUSED AT ITS PREFLIGHT, NOTHING PAID (8 Dec 2026 16:22 ET)
- Launched 16:18:36 ET on pp-m1 02e49ce6f. The start phase passed (the lockstep guard, the empty queue, the ledger
  $0.2751 spent), the services started, then the launch's preflight refused: "[FAIL] production undisturbed since start:
  production process lock_precheck pid 1485153 (started 276798088) is gone or restarted". Restored (the guard: "ended
  and restored itself"); START 70124, END 70125; nothing paid.
- The cause: production's lock pre-check is a shell loop in tmux session pipeline_pp_lockcheck (`while true; do python3
  pipeline/lock_precheck.py once ...; sleep 5; done`). lean_ops.snapshot matched "lock_precheck.py" and so recorded one
  `once` run at start; by the launch check it had ended, as each run does. Production was not disturbed: the loop's
  shell (pane pid 2607642) is the same process before and after. Build 192's start had happened to fall between runs.
- The correction (d71ab03fa): m1/launch.py configure recognises that service by its long-lived form ("lock_precheck.py
  serve"); the loop stays tracked through its session's pane pid. Tested with real processes: an ended `once`-style
  process is no difference, an ended `serve`-style production process is still reported; the old mark as a mutant fails.
- Next: build 194, episode 1 (attempt 5 of the acceptance's 9), the one command, $5.00 for the spend day (room $4.7249).

(The previous line 1: FAILED: acceptance episode 1 not delivered yet (0 of 3): build 192 INFRASTRUCTURE FAILURE at the seal (lock): the screen's one lock request held far-apart moments of two long videos (62- and 25-minute windows, no lock answer); corrected in 75c268407 (the lock asked per moment: 192's candidates now n...)

## ACCEPTANCE: BUILD 192 AND THE LOCK ASKED PER MOMENT (the execution owner, 8 Dec 15:58 and 16:17 ET; done 8 Dec 2026 16:18 ET)
- Build 192 (episode 1, attempt 3), launched 15:10:38 ET on pp-m1 64d78fad8: the lockstep guard passed (builder
  e72c2b85b4c8 = the m1-release worktree = the release copy). 12 h: 28 stories, 2 with line-ups; the editor
  (openai:gpt-6.1-sol answered, $0.2751) chose "Bitcoin's cryptographic security crisis sparks developer response"
  (Yahoo Finance, What Bitcoin Did, TFTC). The screen waited 1219 s and got no lock answer for any candidate; the seal
  (1221.5 s) and its retry (1221.5 s) ended INDETERMINATE at the lock. It ended by itself at 16:15:41 ET (the SIGTERM
  ordered at 16:17 found no process), restored (both service sessions stopped; the guard: "ended and restored
  itself"); END Telegram 70123. INFRASTRUCTURE FAILURE at the seal (lock). The ledger SPEND_D20261207.json: $0.2751
  spent, $0 held, room $4.7249, no stop. The campaign: not stopped (191 an abstention, 192 at 'seal (lock)').
- The restore reported PRODUCTION DIFFERS: production's HEAD unchanged (1fca26acd); its tracked changes moved and its key
  file's stat changed. Found: master_automation.py modified at 16:01:15 ET (the file the stop hook reports as another
  session's uncommitted work) and the key file written at 16:05:23 ET (stat only, never read). Neither came from this
  run: m1 writes no production file (its services run in their own namespaces, writes under /home/ultron/pp_m1_out/run;
  192 never reached the render). Recorded for the owner, not touched.
- THE CAUSE (the execution owner's finding, confirmed in the code and the records): the lock service acquires ONE
  window per video, from the first start to the last end of that video's segments in a request (the release's
  pipeline/lock_precheck.py); the screen of 3 Dec put the opener and every clip candidate in one request, and the
  editor's alternates (other moments, as B requires) came from far apart in two long videos.
- THE CORRECTION (75c268407): m1/seal_manifest.lock_groups: each opener candidate first in its own request; each clip
  candidate into a request only while every video's segments in it stay within 60 s (LOCK_CLUSTER_S), so every window
  is seconds long, as for builds 176-186. The seal's own requests hold one segment a video (its line-ups; tested); the
  render's acquisition is unchanged (only the chosen clips). THE PROOF, free, on build 192's own nine candidates
  (/home/ultron/pp_m1_out/episodes/proof_lock_windows_b192_20261208T210037Z/WINDOWS.md): Total window seconds: as requested 5257.5 s; corrected 128.7 s; the corrected screen's longest window 19.4 s.
- Only this run's requests: the 3 Dec request lines in lockcheck.log were served on 3 Dec (the log has times without
  dates; the result and done/ files are dated 3 Dec 15:34-15:35 ET); today's service served none, its own queue was
  empty. Guard added anyway: start moves any request left in the service's own queue to requests/stale_<stamp>/ (kept)
  before the service starts, and a precondition refuses a launch while one remains.
- Tests (75c268407): tests/m1 125 passed (18 subtests); with the lock and ruling-105 suites 192 passed.
- The editor's pick of build 192 is not reused: an episode asks a fresh pick on the pool as read at its start (the
  router serves a recorded answer only to the same words, and the read's clock is in them).
- Next: build 193, episode 1 (attempt 4), the one command, $5.00 ceiling for the spend day (room $4.7249).

(The previous line 1: FAILED: acceptance episode 1 not delivered yet (0 of 3): build 190 INFRASTRUCTURE FAILURE (the lock pre-check DECODER lockstep, stopped by the execution owner), build 191 EDITORIAL ABSTENTION (four line-ups refused, $1.48); the execution owner's corrections A-D, the lockstep guard and the record E c...)

## ACCEPTANCE: THE CORRECTIONS AFTER BUILDS 190 AND 191 (the execution owner's order of 3 Dec 2026; done 8 Dec 2026 15:10 ET)
- The session: signed out 3 Dec about 02:15 ET before committing; the execution owner committed its episode mode
  (0a54ec645), ran build 190 and 191, fixed the decoder constant (26c2e13e2). This session resumed 8 Dec 14:41 ET.
- 26c2e13e2 reviewed: complete for code (the builder's pipeline/lock_precheck.DECODER and its three test references).
  The one other literal was m1/tools/preconditions.py (2 Dec, build 178's one-off): it now reads the builder's DECODER.
  The rest are notes (docs/audits, a comment). THE GUARD: m1/launch.py decoder_lockstep, a launch precondition: the
  builder's DECODER must equal the release's own lock_precheck.decoder_sha() (run in the m1-release worktree and in the
  release copy), or `start` and the launch are REFUSED before any paid step. Now: builder e72c2b85b4c8 = worktree =
  release copy. Test: tests/m1/test_m1_lockstep.py (a mismatch refuses an episode at preflight, no stage run).
- A: every cut a check refused (a seal candidate FAIL, a lock hold, a screen FAIL; recorded or in this run) goes to
  every later editor call with its source moment, span and reason (m1/episode.py refusals_of, recorded_refusals since
  the seal's present rules, pp-m1 e15bb469e); the editor never shows a line-up or alternate holding it, its moment or an
  overlapping span, and names them in the prompt. A refused seal's choice is cleared of them and tried once more.
- B: an alternate is another moment (never another span of the pick's), one cut a moment, a channel other than the
  pick's first and one a channel before a second; two a slot when two exist (the editor asked for two; software fills).
  A supporting slot with no passing candidate is filled from the same story (episode.fillers): a third channel first,
  else the opener's channel once more with the supply exception recorded (the owner's 3 Dec words), then screened. NOT
  one channel, NOT a shorter line-up: the release's edl_rules R5 (law L-o, fail closed) needs at least two supporting
  clips from two channels, and no check is loosened. The seal (m1/seal_manifest.py) takes the opener's channel once more
  only when the manifest records the supply exception (package.ly_shape's own L-y 4 exception), never two supporting
  clips from one channel.
- C: refusals on record reach the first editor call; every choice's shortlist (picks and alternates) goes through the
  seal driver's new --screen (Run.screen: the free rules, the render's lock with each opener first in its own request,
  step A's first family; recorded answers reused; it never seals and writes no outcome line) before any full seal.
- D: no rule. m1/lineups.py records each story's size (moments, channels, line-ups), its story file's time and its
  playable cuts; the editor shows stories by size then recency, up to 8, with those numbers.
- Tests (491c88311): tests/m1 120 passed (18 subtests); with tests/package/test_lock_precheck.py and test_ruling_105.py 187
  passed. In-memory mutants (A: refusals ignored; B1: another span as an alternate; B2: no filler; C2: the screen's
  refusals ignored; the guard always passing): each killed, the control clean.
- THE REPLAY of build 191 (free: its enumerations and records, no model call, no lock request; the editor's choice is a
  named stand-in): /home/ultron/pp_m1_out/episodes/replay_b191_20261208T200642Z/REPLAY.md. The refused Yahoo moment df6aa6e4 is offered at 24 h: never;
  48 h: never; 72 h: never. At 12 h (nothing refused yet) the
  screen refuses it on step A's recorded answer and the quantum story goes on without it (clip_02 52723fea -> e23b12f6,
  another moment). At 72 h the CoinDesk cut falls at the screen on its recorded lock hold (-> f30ce46c), and 8 stories
  are shown (the price fall among them). What each line-up would meet at the seal: REPLAY.md lists each cut's verdicts on
  record; the line-up's own checks are not on record and a live seal asks them.
- E: docs/m1/ACCEPTANCE.md (builds 190, 191). The count: 0 of 3.
- Spend: the 2 Dec spend day's ledger (SPEND_D20261202.json) holds $1.7427 (190 $0.2608, 191 $1.4801, the OpenAI key
  check $0.0017). Today's spend day (7 Dec 21:10 ET to 8 Dec 21:10 ET) has no ledger yet: $5.00 available.

(The previous line 1: DELIVERED 186b: /home/ultron/pp_m1_out/run/ns/render/upper/runs/pinned_20261203_003727_revision_20261203_045528/out/segment.mp4 and /home/ultron/pp_m1_out/run/ns/render/upper/runs/pinned_20261203_003727_revision_20261203_045528/out/segment_vertical.mp4, 55.542 s and 55.542 s, changes: opening in-point 14320 -> 14380 ms (render source; fade-in 80 -> 20 ms, an 80 ms room-tone pad, the opener 137 fra...)

## ACCEPTANCE (the execution owner's assignment, 3 Dec 2026 01:00 ET; PBX 00:59 ET: "Build 186b is officially OWNER APPROVED")
### Phase 1, FREEZE 186b: DONE (01:21 ET)
- /home/ultron/pp_reference/build186b_2026-12-03: 493 files (3.9 GB), SHA256SUMS verified, read-only: both finals; the whole run folder of build 189
  (pinned_20261203_003727_revision_20261203_045528); the seal folder with every fidelity record (186's, 189's first
  refusal, 189's recheck); the manifest; the branding as used (mark, both outro masters and conformed files with
  ASSETS.json, the credits card's code and three avatars, config.py); ENVIRONMENT.json; the logs of builds 187-189 and
  both candidate checks; both spend-day ledgers; the campaign; RUNBOOK.md, STATUS.md; COMMITS.txt; RESTORE.md.
- Tags (local, annotated): build186b-approved -> pp-m1 f1ef2e7b7 (the delivery: the fidelity recheck and the
  delivery ran it; the render was launched at 1f9eda2d1, which differs only in m1/fidelity.py and two tests);
  build186b-approved-m1-release -> m1-release 31869f24c (the renderer). After the delivery, records only: bf5620cfa,
  ecfc612a0.
- Trees without history: trees/*.tar (git archive of each tag); the credential scan lists hits by file:line only
  (CREDENTIAL_SCAN.txt); excluded from the tars: pp-m1 38 files (6 credential files by
  name: api_keys.json twice, cookies.txt, x_cookies.txt, two dotenv templates; 32 with content hits), m1-release
  32. No bundle, no history archive, nothing copied off the machine.
- RESTORE.md, PROVEN 01:09-01:17 ET from a fresh checkout of both tags (git worktree add --detach, no network):
  tests/m1 74 passed; the release's hook and spend suites 22 passed, 2 skipped; the launcher refuses a detached tag
  checkout (its branch-head precondition: recorded in RESTORE.md with the restore steps); the free candidate check
  driven by the tag checkout's launcher functions on the frozen run: PASS on G3/G3b/G3c/G16/G17/G18 in both formats, and
  the re-rendered finals BYTE-IDENTICAL to the delivered 186b (8bac10fc68794428..., 47a061b73ba04790...); restore:
  PRODUCTION AS BEFORE; the scratch checkouts removed.
- Branding frozen at the tags; build 186's reference untouched (its SHA256SUMS verified again).

## DELIVERED 186b (00:40 ET): build 189, the one full run of the revision of build 186
Read from build 189's records at 00:40 ET: the run /home/ultron/pp_m1_out/run/ns/render/upper/runs/pinned_20261203_003727_revision_20261203_045528 (the namespace's /home/ultron/protocol_pulse/runs/pinned_20261203_003727_revision_20261203_045528), its launch record
logs/b189-20261203T045439Z-m1.launch.json, the seal folder's FIDELITY_b189-20261203T045439Z-m1.json and FIDELITY_b189-20261203T045439Z-m1.recheck.json.
- How it went: launched 23:54:37 ET (override "PBX 2 Dec 2026 20:42 ET: create a revised copy (186b), verify the revised
  outputs and deliver both formats to Telegram for my review; do not publish automatically"); the render exit
  0 after 2568.0 s, every gate run, no HARD row held; then the launcher's fidelity guard REFUSED
  the delivery: FAILED: downstream replaced the plan: ["hook: the cut differs in ['revision_timing']"]: its comparison against 186 did not list revision_timing (the
  record of the opener's 137-frame pad, my bf54d15f3) among the revised opener's fields. Fixed (pp-m1 f1ef2e7b7, a
  must-fail test for that record on any other clip); the guard re-run on 189's records: PASS (no re-render);
  then the launcher's own delivery command for that run (/home/ultron/pp_m1_out/inputs/deliver189.py: prepare_ns,
  env_instance('render'), lean_ops.DELIVER, the label as every caption's first line), 00:39 ET.
- The finals: segment.mp4 h264 1920x1080 + aac, 55.542 s, 31,888,496 bytes, sha256 8bac10fc68794428...;
  segment_vertical.mp4 h264 1080x1920 + aac, 55.542 s, 27,576,686 bytes, sha256 47a061b73ba04790...
- The render's verdict: "CANDIDATE FOR HUMAN REVIEW WITH FLAGS"; "RELEASE STATE: HOLD_FOR_HUMAN_APPROVAL"; release revision 31869f24c; the
  attestation PASS_WITH_FLAGS, deliverable True, blockers {'16x9': {}, '9x16': {}}.
- Telegram, for review only (labelled "186b: revised (opening audio + new branding)"): 68645 video:16x9; 68646 video:9x16; 68647 sheet:16x9; 68648 sheet:9x16; 68649 kit; the delivery log
  "delivered: [68645, 68646, 68647, 68648, 68649]"; START 68642, END 68644. Nothing published.
- Timeline (16:9; 9:16 the same): hook 0.0-5.708, clip_01 5.708-20.958, vo_bridge_01 20.958-25.958, clip_02 25.958-42.333, shoutout 42.333-51.083, outro 51.083-55.542.
- What changed against 186, and only that (the fidelity guard: PASS; against 186:
  PASS, revised {'hook': {'cut_in': [14.32, 14.38], 'fade_in_ms': [80, 20], 'lead_in_pad_s': [0.0, 0.08]}}; differences []):
  the opener's in point 14.32 -> 14.38 s (fade-in 80 -> 20 ms, room-tone pad
  0.0 -> 0.08 s = 2 frames, 137 frames as 186, G17a's measure
  100 ms of genuine lead); the watermark and the credits card's mark (the kit's dimensional mark);
  the credits card's palette; the outro (the cinematic outro, conformed).
- Reused from 186 (the revision's record): clip_01, clip_02, vo_bridge_01, the voice stems, sources, transcripts and the
  layout decisions; regenerated: hook, credits cards (both formats), outro (both formats), concat, watermark, music mix, loudness. Stages and seconds: env 1.8 s; recut 43.0 s; prepare 80.3 s; layout 7.8 s; render 1055.3 s; gates 724.5 s; verify 574.7 s.
- Gates not PASS (class by release_auth): 16:9 {'G10_chyron': ('FAIL', 'MONITORING'), 'G14_av_alignment': ('FAIL', 'SOFT')}; 9:16 {'G4_faces': ('FAIL', 'MONITORING'), 'G10_chyron': ('FAIL', 'MONITORING'), 'G14_audio_offset': ('FAIL', 'SOFT'), 'G14_frame_similarity': ('LIMITED', 'other'), 'G4_faces_per_shot': ('FAIL', 'MONITORING')}. Every HARD row passes.
- The Telegram note sent with the pair (message 68645, verbatim):
  > REVIEW FLAGS:
  > - This video runs 55 seconds, shorter than usual.
  > - No closing line: our writers did not produce one that adds value.
  > - In the 16:9 version, the sound and picture of the opening clip (Simply Bitcoin) and clip 2 (Swan Bitcoin) might be slightly out of sync.
  > - In the 9:16 version, the sound of the opening clip (Simply Bitcoin) and clip 2 (Swan Bitcoin) might be slightly out of sync.
  > HOLD FOR APPROVAL - every HARD gate passed; the soft flags above are yours to judge | 1 MONITORING check(s) NOT passed (not release-deciding)
  > Monitoring (reported, not release-deciding): G10_chyron FAIL
  > pinned_20261203_003727_revision_20261203_045528 | 16x9 1920x1080 | 55.5 s
  > hook passed on the calibrated bar
  > word check settled by two of three readings
  > Story: bitcoin
  > Clips: Simply Bitcoin, Stephan Livera, Swan Bitcoin
- Spend, the 2 Dec spend day (2026-12-02 21:10 ET to 2026-12-03 21:10 ET): $0.000000 counted of the $1.00 cap,
  $0.000000 held, stop None; no paid call made by builds 187-189 (no build, no lock, no voice: the stems
  reused). Outside the cap: Heimdall reported $0.000000 in the ledger; the render's vision checks through the Heimdall
  gateway $0.012097 (VERIFICATION.json); the voice: 0 characters (no ElevenLabs call).
- B5, every asset and reference changed (m1-release; brand/2026-12/ASSETS.json has every sha256):
  assets: segment_v1/brand/2026-12/pp_mark_dimensional_alpha.png (from the kit's
  canonical/signature/heartbeat-dimensional-2048.png); brand/2026-12/pp_cinematic_outro_16x9_2560x1440_master.mp4 and
  _9x16_1440x2560_master.mp4 (byte-for-byte copies); brand/2026-12/conformed/outro_16x9_b244adda2fd1c20a.mp4 and
  outro_9x16_2357fe052d0b49ac.mp4 (-14.00 LUFS; -2.02 / -2.95 dBTP); the builder scripts/brand_2026_12.py.
  references: config.py (resolve_brand / BRAND_MARK, no red fallback; OUTRO_MASTER_*, OUTRO_CACHE_DIR, conform_outro's
  programme levelling); scene_shoutout.py (palette, atmosphere, mark); run_fresh.APPROVED_OUTRO (outro_locked's hashes);
  qa_gates G9 reference = the locked conformed outro's tail luma (12.7562 / 21.0817) with its tests; qa_gates G2 and
  credit_rings (rules unchanged, measured on the new mark and rings, docstrings). Not changed: the frozen legacy
  segment_v1/render_v1x*.py (not on the production path), the live tree's brand/2026-11.
- Commits (local, not pushed): m1-release b6eca05bb (B1), 3c19e2248 (B2-B5 +
  the revision), bf54d15f3 (the 137-frame opener),
  31869f24c (the pad on the 10 ms grid; the cut keeping none of the previous word;
  the candidate check); pp-m1: the launcher's --revise-of / --label, the fidelity comparison, the attempt cap 14, the
  identical sentence_law.py, these docs.

## 186b (owner PBX, 2 Dec 20:42 ET: refine build 186, a revision, not a new episode). In progress (21:20 ET)
- A. Build 186 preserved as delivered: /home/ultron/pp_reference/build186_2026-12-02/ (460 files, 651 MB: both finals,
  seal folder with the pin and M1_RECORD, the manifest as at pp-m1 61086cc80, the whole render run folder, the logs of
  builds 183-186, the 1 Dec ledger, the campaign file, COMMITS.txt); SHA256SUMS verified; read-only. Tags: the two
  branches share one repository, so one name marks one commit: build186-reference -> pp-m1 f55bda328,
  build186-reference-m1-release -> m1-release 7fe4ec15f.
- B1, the cause (two sentences): sentence_law.hook_lead (m1-release pipeline/sentence_law.py, step 2 of the function at
  line 825) moved the opener's planned cut 14.38 to 14.32 to keep 80 ms of lead before "If", 50 ms BEFORE the
  measured pause 14.37-14.40, because neighbour_clear (line 515) passes a kept decay against the valley threshold of a
  join inside the programme (-21.8 dB here). Those 50 ms are the final "s" of "lattices." (-32 to -34 dBFS, 61-82 % of
  the energy above 3 kHz; the pause itself -37 dBFS, "If" from 14.40), heard under the 80 ms fade as the first 80 ms of
  the delivered file (-58 rising to -38 dBFS).
  The fix (m1-release b6eca05bb; pp-m1's identical copy 7f3f97a7a): the hook's in point never sits before the measured
  pause, and only where the first word keeps its onset. On 186: in point 14.320 -> 14.370 s (render source; +50 ms),
  fade-in 80 -> 30 ms inside the silence, plus the existing D1 room-tone pad (0.25 s), so "If" starts whole at
  0.280 s. clip_01 and clip_02 are unchanged.
  Test: pipeline/test_hook_lead_186.py, a measurement on 186's own audio (fixture tests/fixtures/hook_lead_186). It fails
  on the code that rendered 186 ("2.32 not >= 2.37"). Note: the 5 other delivered hooks measured already sit inside
  their pauses and are unchanged.
- The user's span "63.690-71.550" is build 176's opener (0bfe80ed); the delivered opener is moment 31185916 (source
  191.881-196.781 s; render source coordinates 14.32-19.99).
### 186b: the two held passes, measured (23:40 ET; the execution owner's 23:33 ET order: no third full run on a guess)
- Build 187 (launched 21:55:20 ET; run pinned_20261203_003727_revision_20261203_025616; render exit 3): HELD at G18_word_for_word (HARD), both
  formats, on clip 1 (untouched: its prepared file byte-identical to 186's; its A/V alignment 8 of 8): identity
  [['replace', 'mersenne', "uh we're saying"], ['delete', 'a', ''], ['replace', 'are', 'were']]. The final decoded "it actually bitcoin all of bitcoin security is based on what's called a pseudo mersenne prime uh we're saying was m..."; the source span "It actually, Bitcoin, all of Bitcoin security is based on what's called a pseudo Mersenne prime. Mer...".
  Cause: the law's 0.25 s D1 pad made the opener 5.875 s (186: 5.708 s), so every later section, clip 1 included,
  sat 0.167 s later on the music bed; that mix is what the decode misread.
- Build 188 (launched 22:46:08 ET; run pinned_20261203_003727_revision_20261203_034700; render exit 3): the timeline identical to 186's (clip 1
  at 5.708-20.958 s); G18 PASS. HELD at G17_onset_tail (HARD), both formats. The row is G17a AND
  G17b AND G17c (run_fresh.py stage_gates). What each measured on the opener ("hook"):
  - G17a (prepared clip, genuine lead and tail): lead 110 ms (threshold 80 ms), tail 20 ms: PASS.
  - G17b (edge words on each final, threshold 0.85): first word "If" 0.989, last word
    1.0 (16:9; 9:16 the same): PASS.
  - G17c (law L-b: the prepared clip's first and last word, with its decay, within 1.0 dB of the unfaded source, at the
    best of +-2 10 ms hops): FAIL on the opener only. In edge "If", source span [14.4, 14.7]: up to
    6.9 dB off (15 frames compared). Out edge "bitcoin." with
    its decay, [19.52, 19.82]: up to 11.35 dB off (22 frames). Clips 1 and 2: at most
    0.12 dB.
  Cause, measured: the audio itself is right (aligned at 0.0 ms, within 0.2 dB of the source in both edge spans by a
  plain 10 ms RMS). G17c reads the prepared clip in 10 ms frames from its first sample, and the revision's 0.083 s pad
  put every frame 3 ms off the source's 10 ms grid; at the onsets of "If" and the decay of "bitcoin." that reads as
  6.9-11.35 dB. The law's 0.25 s pad (build 187) and no pad (186) are on the grid; there G17c passed.
- Fixes, no gate touched (m1-release 31869f24c): the revision's pad on the 10 ms grid (0.08 s: still 2 frames, ffmpeg's
  tpad rounds 1.92 to 2, so the opener keeps 137 frames); and, for "none of the previous word is kept", the pad goes with
  the cut that keeps 0 ms of "lattices." by neighbour_clear's own measure: 14.38 (the measured end of the word), not
  14.37 (the pause's first frame, which kept its last 10 ms at about -35 dB). No delivered opener changes (none used the
  pad); the delivered-cuts test passes.
- Numbers against the 23:33 constraints, at 137 frames: in point 14.380 s (186: 14.320; +60 ms), a 20 ms fade-in inside
  the pause (14.38-14.40), "If" from 14.40 whole, a 0.08 s room-tone pad (2 frames held), opener 137 frames = 5.708 s
  as 186, so everything after it on the same timeline as 186. A CPU simulation of the re-prepared opener (14.37 then)
  gave G17c 0.18 / 0.05 dB, G16 PASS, G17a 110 ms. The candidate check (replay.py --candidate) is running in the
  render namespace on 188's intermediates: G3, G16, G17, G18, both formats, before any full run.
- THE CANDIDATE CHECK (23:49 ET), the execution owner's step (2): `replay.py <build 188's run> --candidate` inside the
  render namespace under the GPU0 lease (m1-release 31869f24c; `m1/launch.py start`, the driver
  /home/ultron/pp_m1_out/inputs/candidate_run.py through the launcher's own runner, `m1/launch.py restore`: PRODUCTION AS
  BEFORE, ledger $0.0000). The opener re-cut and re-prepared; both finals rendered from 188's intermediates (reused:
  clip_01, clip_02, vo_bridge_01, the credits cards, the outro); then only the four gates by stage_gates' own calls.
  RESULT: PASS, every row, both formats: 16x9: G3_cuts PASS, G3b_cut_out_clean PASS, G3c_acoustic_tail PASS, G16_sentence_boundary PASS, G17_onset_tail PASS, G18_word_for_word PASS; 9x16: G3_cuts PASS, G3b_cut_out_clean PASS, G3c_acoustic_tail PASS, G16_sentence_boundary PASS, G17_onset_tail PASS, G18_word_for_word PASS.
  Measured: in point 14.38 s, fade-in 20 ms, pad 0.08 s = 2 frames; the opener
  137 frames (cut 135 + pad 2), as 186. G17a: lead 100 ms (threshold 80). G17b: "If"
  1.0, last word 0.972 (threshold 0.85; 9:16 the same). G17c: "If" 0.16 dB, "bitcoin."
  0.06 dB (threshold 1.0). G18: no identity difference in any clip, clip 1 included, both formats. G3b
  dissent none, G3c failed edges none. Timeline (16:9; 9:16 the same) hook 0.0-5.708, clip_01 5.708-20.958, vo_bridge_01 20.958-25.958, clip_02 25.958-42.333, shoutout 42.333-51.083, outro 51.083-55.542: identical to 186's.
  Times: prepare + layout 84.8 s, render 187.0 s, gates 88.0 s (402.1 s in all).
  The constraints all hold at 137 frames: no gate threshold or logic changed; "If" whole; none of "lattices." kept
  (neighbour_clear's own measure 0 ms); everything after the opener on 186's timeline. No timing change was needed.
- NEXT: the ONE full run of the revision (step 3), the same command as builds 187/188 with --build-no 189 and an owner
  override; NOT launched yet: the execution owner is reviewing 188's picture (logo, credits, outro) and will send any
  branding corrections to go into that same run.

## DELIVERED (20:43 ET): build 186, the render of the sealed pin f1a76872c37e8db4
Read from the records at 20:43 ET: the render's run folder /home/ultron/pp_m1_out/run/ns/render/upper/runs/pinned_20261203_003727
(inside the render namespace: /home/ultron/protocol_pulse/runs/pinned_20261203_003727), the seal folder /home/ultron/pp_m1_out/seal_20261202T233731Z, the ledger
/home/ultron/pp_spend/SPEND_D20261201.json, the run log /home/ultron/pp_m1_out/run/logs/run_20261203T003639Z.log.

### The video
- segment.mp4: h264 1920x1080 + aac, 55.542 s, 31,753,669 bytes, sha256 b37bd586e389e7a0...;
  segment_vertical.mp4: h264 1080x1920 + aac, 55.542 s, 27,022,121 bytes, sha256 00aa5649a7b06fec....
- The render's verdict (REPORT.md): "CANDIDATE FOR HUMAN REVIEW WITH FLAGS"; "RELEASE STATE: HOLD_FOR_HUMAN_APPROVAL"; release revision 7fe4ec15f (m1-release).
- Telegram, for review only: messages 68629 video:16x9; 68630 video:9x16; 68631 sheet:16x9; 68632 sheet:9x16; 68633 kit (the delivery log: "delivered: [68629, 68630, 68631, 68632, 68633]");
  the run's START 68627, END 68634. Nothing published anywhere.
- Play order (both formats, the fidelity guard's timeline): the opener Simply Bitcoin 0.000-5.708 s; clip 1 Stephan Livera 5.708-20.958 s;
  the owner's cloned voice 20.958-25.958 s ("Bitcoin can change how it signs, but it changes slowly.");
  clip 2 Swan Bitcoin 25.958-42.333 s; the sign-off card 42.333-51.083 s; the outro 51.083-55.542 s.

### The fidelity guard (m1/fidelity.py): RAN, before the delivery, on this resume path: PASS
- Order in the run log: "the render: exit 0", then "the fidelity guard: PASS", then "RUN the delivery". Differences:
  none. The record: /home/ultron/pp_m1_out/seal_20261202T233731Z/FIDELITY.json (read from /home/ultron/pp_m1_out/run/ns/render/upper/runs/pinned_20261203_003727).
- Compared (each must equal the sealed plan, else FAILED "downstream replaced the plan" and nothing is delivered):
  PINNED_DECISION.json (the pin rendered is byte for byte the pin sealed); edl.json (each clip's video, its source span and its
  words in canonical tokens; the host line word for word at its place; the title and the caption); cuts_final.json (each cut's
  first and last words); vo_audio/VO_MANIFEST.json (each voiced host line); qa/concat_manifest_16x9.json and _9x16.json (the parts
  in order, each clip's edge words, each host line's text; the two formats identical).
- Recorded, not judged (the owner's rule for the guard): the spoken sign-off "Big thanks to Simply Bitcoin, Stephan Livera, and Swan Bitcoin for today's clips. Follow them all, links are below." differs in wording from the
  sealed "Clips today from Simply Bitcoin, Stephan Livera, and Swan Bitcoin. Go follow them for more. Links are below.". CORRECTION of my commits m1-release 7fe4ec15f and pp-m1 7c021d377, which said the m1 render
  "speaks the EDL's sealed sign-off": it does not. The EDL carries no sign-off text (edl.json "vo" holds only intro and bridges),
  so with the writer declined (PP_SIGNOFF_FIXED=1) vo.py:136-152 (its fallback) spoke the second of its three rotating templates,
  chosen by the sha256 of the run folder's name ("pinned_20261203_003727": index 1).
  G20_signoff_names_all: PASS / PASS (all three channels spoken).
  Also recorded: the render's own review gemma3:27b@ultron-local: "READY_FOR_RENDER";
  the ages at the render's clock 25.9 / 31.05 / 33.09 h, none time-sensitive.

### Why the closing line was omitted (build 183's seal, M1_RECORD.json run.lines, in the checkers' words)
- Try 1, "A scary headline travels in a day, while a change to Bitcoin takes years of patient argument.": the value check PASSED (xai:grok-4.20-0309-reasoning: "The line adds a novel contrast between fast scary headlines and Bitcoin's slow changes while tying the clips together without directly restating their facts."); REFUSED by the fidelity verdict (heimdall:qwen/qwen3.8-27b), rule COMMENTARY: "host commentary 'while a change to Bitcoin takes years of patient argument' fails fact".
- Try 2, "A bank's math is not Bitcoin's math, and Bitcoin changes its own only after years of debate.": REFUSED by the value check (xai:grok-4.20-0309-reasoning; adds new: no, avoids restating: no): "The line summarizes and rephrases core ideas already presented in the clips without adding novel information or avoiding restatement.".
- Try 3, "An attack on bank encryption is a different problem from Bitcoin, whose changes take years of debate.": REFUSED by the value check (xai:grok-4.20-0309-reasoning; adds new: no, avoids restating: no): "The line summarizes the ideas from clips 1 and 3 without adding new information or avoiding restatement.".
- Try 4: no closing line: the package sealed with no_closing_line flagged and its runtime flagged short (54.58 s estimated; the owner's 2 Dec length rule). The note sent with the video says: "No closing line: our writers did not produce one that adds value."

### The gates (REPORT.md, GATE_REPORT.json, qa/gate_results_*.json, ATTESTATION.json)
The release's classes (pipeline/release_auth.py:31-55): HARD rows refuse; SOFT rows flag in the Telegram note and never refuse;
MONITORING rows are reported with their verdict and do not decide release. ATTESTATION blockers: {'16x9': {}, '9x16': {}}.
- 16:9, not PASS: G10_chyron FAIL, G14_av_alignment FAIL; the other 22 rows PASS.
  - G10_chyron (MONITORING; qa_gates.py:1135-1140: "IMAGE-BASED chyron check on the FINAL output picture ... takes the bottom 12%
    band ... FAIL if edge_density > 0.08 OR white_fraction > 0.25 (chyron text/banner)"): it failed on the OPENER only: near-white
    fraction up to 0.9948 (edge density 0.014, under its limit); the opener's picture is a
    document on screen (0 faces, layout "screenshare"). Clip 1 (white 0.0354, edge 0.0243)
    and clip 2 (white 0.0044, edge 0.0128) pass. The 16:9 note lists it as
    "Monitoring (reported, not release-deciding): G10_chyron FAIL".
  - G14_av_alignment (SOFT): clip 2's verdict FAIL (7 of
    8 conclusive samples matched): at output 37.958 s the 0.5 s of sound matched source 18.415 s where 26.865 s was expected (8,450.1 ms; xcorr peak 0.4654; conclusive from 0.3; tolerance 40 ms).
    The opener: PASS (6 of 6); its first sample at
    0.05 s was held ("inconclusive xcorr (peak=0.148)") and retaken at 0.6 s (PASS).
    Clip 1: PASS (8 of 8).
    The flag sent names the opener AND clip 2 because release_auth._failed_segments names every sample whose status is not PASS,
    the held one included.
- 9:16, not PASS: G4_faces FAIL, G10_chyron FAIL, G14_audio_offset FAIL, G14_frame_similarity LIMITED, G4_faces_per_shot FAIL, V1_visual_checklist FAIL; the other 22 rows PASS.
  - G10_chyron (MONITORING): the opener again (white 0.9972); clips 1 and 2 pass.
  - G4_faces and G4_faces_per_shot (MONITORING): sampled frames with no face found: clip 1 [0, 1, 1, 1, 2, 2], clip 2
    [1, 0, 2, 2, 1, 1] (minimum 1 a frame).
  - G14_audio_offset (SOFT): the same clip 2 sample (8,450.1 ms at output 37.958 s) and the same held,
    retaken opener sample. G14_frame_similarity LIMITED: "not valid for 9:16 crop vs 16:9 source" (a known limitation, non-blocking).
  - V1 visual checklist (SOFT): "no/missing: no_letterbox_on_talking_heads, watermark_present".
  - The 9:16 note (message 68630) lists "Monitoring (reported, not release-deciding): G10_chyron FAIL; G4_faces FAIL; G4_faces_per_shot FAIL".
- The Telegram note sent with the pair (message 68629's caption, the 16:9 video, verbatim; the 9:16 video's caption has the
  same REVIEW FLAGS and HOLD lines):
  > REVIEW FLAGS:
  > - This video runs 55 seconds, shorter than usual.
  > - No closing line: our writers did not produce one that adds value.
  > - In the 16:9 version, the sound and picture of the opening clip (Simply Bitcoin) and clip 2 (Swan Bitcoin) might be slightly out of sync.
  > - In the 9:16 version, the sound of the opening clip (Simply Bitcoin) and clip 2 (Swan Bitcoin) might be slightly out of sync.
  > - In the 9:16 version, the vision check doubted that the talking heads have no black bars and that a watermark is visible on the clips.
  > HOLD FOR APPROVAL - every HARD gate passed; the soft flags above are yours to judge | 1 MONITORING check(s) NOT passed (not release-deciding)
  > Monitoring (reported, not release-deciding): G10_chyron FAIL
  > pinned_20261203_003727 | 16x9 1920x1080 | 55.5 s
  > hook passed on the calibrated bar
  > word check settled by two of three readings
  > Visible sponsor graphics (information, ruling 161: not a flag, not a hold): 16:9 sheet, qwen3.8-27b: Third-party 'AnchorWatch' logo/wordmar ...(see GATE_REPORT)

### Clip 1's on-camera speaker: the records do not show it
- The pin (and PINNED_DECISION.json) for clip 1 (Stephan Livera, video 5igJyvGw0Ws): speaker "unknown": "both the host and the guest speak in this episode, and nothing in or around the clip shows which one this is"; the people
  the source names: Stephan Livera (host, from channel: Stephan Livera); Rob Hamilton (guest, from title: Lattice FUD: Bitcoin Wasn't Broken (with Rob Hamilton)); speaker turns: "no caption record with speaker-change markers".
  The clip's visual record: lower third none, on-screen text none, a channel bug "SLP"; "Only the speaker appears, live on camera".
- One vision row (VERIFY/VERIFICATION.json, info, not a gate): "Third-party 'AnchorWatch' logo/wordmark is visible on the speaker's shirt throughout clip_01 (≈6s–24s); this is not the show's own branding.". It names no person; I have not used it to infer one.

### Spend, 1 Dec spend day (2026-12-01 21:10 ET to 2026-12-02 21:10 ET), from the ledger
- Counted against the $5.00 cap: $0.704301 = the capped back-ends' vendor-reported dollars $0.492974 (xai:grok-4.20-0309-reasoning $0.293404, xai_vision:grok-4.7 $0.199570) + every
  estimate with no vendor figure $0.211327 (elevenlabs_stt:scribe_v1 $0.111465, heimdall:deepseek/deepseek-v4.1-flash $0.024864, google:gemini-2.5-pro $0.024998, xai:grok-3-mini $0.050000; build 176's dead Scribe reservation $0.009909 and build 184's
  timed-out grok-3-mini sign-off call $0.05 were each settled at their full reserved amounts). Held now: $0.000000. Stop:
  None. Build 186 itself added $0 to it (spent $0.7043 at its start and at its end, run log).
- Outside the cap: Heimdall's vendor-reported dollars (in-house, recorded, never capped) $0.008121; the render's four vision checks
  through the Heimdall gateway $0.010021 as reported in the run's VERIFICATION.json (not in the ledger); the owner's cloned voice
  (ElevenLabs eleven_v4; "unpriced: ElevenLabs bills the input text's characters against the plan's monthly quota") 388
  characters over builds 184-186, 170 of them for build 186.

### Bookkeeping, as recorded (not edited)
- The run's outcome line (data/builds/outcomes.jsonl, run seal_20261202T233731Z) reads outcome RENDER_FAILED, stage render:
  set by build 185's killed render; build 186 added render exit 0 (3051.4 s) and delivery exit
  0 (18.3 s) to it without resetting the outcome. So the campaign's build-186 entry reads
  RENDER_FAILED at render and the END message (68634) repeated it, although the pair was delivered.
- The ledger clear of 19:08 ET names the release fix "m1-release 6b6..." (typed by me); the commit is 7fe4ec15f. Not re-edited.
- The restore found one production difference: a tmux session 'secaudit' (created 20:27:26 ET, running claude), not this run's.
- The scheduled 21:11 ET build: cancelled at 18:59:17 ET (my background waiter stopped; its output ends "[killed]"); it launched
  nothing. Checked again at 20:43 ET: no launcher, waiter, render or lean_ops process of mine is running. No further launch tonight.
- How it was made, every command, input, stop and fix: docs/m1/RUNBOOK.md.

# Milestone 1: status

Line 1 is always one of: "STEP n: <state>", "BLOCKED: <blocker>", "DELIVERED: <...>", "FAILED: <stage>: <error>".

## Log
- 2026-12-02 13:23 ET: STEP 0. Worktrees: /home/ultron/worktrees/pp-m1 (branch pp-m1 from a5e264277) and /home/ultron/worktrees/pp-m1-release (branch m1-release from 0ab66236c). Outputs: /home/ultron/pp_m1_out. pp-pathc's uncommitted work is untouched (status unchanged after the worktree add).
- 13:30 ET: STEP 1. docs/m1/CONTRACT.md. Found in the code: pp-ingest's adapter drops every moment 12 h after its video's publish time whatever horizon is asked (ingest/ledger.py:278-284, 337-338), so path C's wider windows were never wider; the takeaway's binding cap is 20 words (B's house style and value verdict), not the release's 30.
- 13:38 ET: STEP 2. B pipeline/package_pin.py: window_h() reads PP_WINDOW_H (unset: 12; a number in (0, 72]; anything else raises, so check_pin_only says NOT READY), window_problems uses it, age_hours(); age_h_at_seal is a SEALED_LATER field and moments_package.freshness rides outside the seal (both only when the package states them, so every earlier pin recomputes). B pipeline/package.py expired() reads window_h(). B pipeline/ledger_build.rows(expiry_h=): the adapter's own 12 h expiry() replaced inside its own process (pp-ingest untouched); measured now: 143 rows / 7 channels at 12 h, 1754 rows / 26 channels at 72 h. R scripts/integrator/check_pin_only.py names window=<h>h on its READY line; R pipeline/run_fresh.py records that line (prov pin_ready). The render's 24 h rule for time-sensitive clips (pinned.py:84) is unchanged.
  Tests: tests/m1/test_m1_freshness.py 14 (must-fail 73 h at 72 h; stub adapter 5/30/71/73 h); R pipeline/test_m1_window.py 4 (the real check_pin_only on the Nov 13 pin re-aged and re-sealed: 73 h NOT READY, 71 h READY window=72h, default refuses 13 h). Release suites test_render_window, test_stand_alone_floor, test_release_auth, test_post_live_prefetch, test_pinned: 118 passed, 3 skipped. Builder: test_ledger_build, test_medley, test_ruling_137 pass when run alone (a combined run with tests/pathc collides on the module name conftest: rig_bar); tests/pathc/test_fetch.py needs pp-m1/.venv (building it with pathc/tools/make_venv.sh).
- 13:53 ET: STEP 3. m1/seal_manifest.py: one manifest -> one sealed pin, or a stop with its reason. It reads the pool at the one window (ledger_build.rows with the adapter's expiry replaced), resolves each manifest clip to a pool moment (or a whole-sentence sub-range of one, judged by the miner's own eligibility) and refuses words that are not the source's; asks the render's lock FIRST (a corrected clip is judged on the audio's words, package.heard); then per clip step A (first family), the second listen and CUTTABLE, the out edge (no recovery: no re-cut), exclusion, vision, and for the opener G17a and the calibrated hook bar; then the second family, STAND_ALONE, the blind clips-alone verdict (a bridge only at a join it flags, with the manifest's own text), the lines (cheap gates, value, fidelity, context, coherence), the inventory, lock_precheck.apply, the second-family seal rule, speakers, the window and each clip's age, both formats, write_pin. Run-local caches: every row is measured in the run. A failed or unanswered clip is replaced by its own slot's next alternate, at most 2 rounds; a required bridge: the manifest's rewrite, then the clip after its join; the closing line: as written, then its 2 rewrites, then none (flagged no_closing_line, only when the clips alone land 60-70 s). Tests tests/m1/test_m1_seal.py (15) with the real assemble / cheap gates / inventory / apply / gate_problems / to_pin; mutations M1-M7 all KILLED.
- 13:53 ET: STEP 4. m1/fidelity.py: after the render, before any delivery: PINNED_DECISION (the sealed pin's bytes), edl.json (videos, order, the pin's spans, the words selected AND the words the lock will play, canonical; the intro and every line after a clip; title, caption), cuts_final (order, edge words), VO_MANIFEST (the voiced lines), both concat manifests (the parts in the plan's order, edge words, line texts, the two formats identical). Any difference: FAILED "downstream replaced the plan". Recorded only: the regenerated sign-off, the render's own review and gate, any lock adjudication. Tests tests/m1/test_m1_fidelity.py (9) on the real 13 Nov delivered run: must-pass unchanged; must-fail order, a word, a line, an extra intro, a part dropped in one format, other pin bytes, a missing record.
- 13:58 ET: STEP 5. docs/m1/PROOF.md: 13 Nov line-up at its clock and 72 h: 817 moments, resolved exactly, free rules pass, the lock request written with exactly the manifest's three segments, then no answer: INDETERMINATE at lock, nothing paid. Control with its own delivery pin listed: all three refused as reused footage, no request. Build 175's software line-up: refused for free (C05's menu words extend past the mined moment; C07 fails the render's topic rule). Fixed after it: a lock answering no segment stops at once (no round burned); a proof writes no outcome line.

## One authority check (the execution owner's question, 2 Dec; answered before any launch)
The driver's calls into the old builder, each: (1) what it does here, (2) can it change, drop, reorder or rewrite a clip
or a host line of the manifest, (3) what was done.

1. `PK.medley` (m1/seal_manifest.py:535; pipeline/package.py:2504-2550).
   (1) The blind clips-alone verdict on the manifest's clips in the manifest's order: a through-line, a 1-5 rating per
   clip after the opener, "followable" per join, the opener's calibrated hook rating.
   (2) The function only returns a verdict; it assigns nothing to the clips. What the driver did with it was the
   problem: it used to DROP an offered bridge where the blind check found the join followable, a model verdict removing a
   manifest line. Its other uses stay: a clip rated under the floor, or a second join no viewer can follow, sends that
   slot to its next manifest alternate (the owner's step 3: replaced from its alternates, re-verified, recorded as an
   amendment; at most 2 rounds); no through-line or an opener under its bar stops the run.
   (3) The drop path is gone (m1/seal_manifest.py:554-574): a manifest line ALWAYS plays; if the blind check does not
   confirm its join, the run stops HARD_REJECTED (the release plays a line before the closing line only with that
   confirmation: R11, R/pipeline/edl_rules.py:798-838), and the editor amends the manifest; a join the check flags with no
   manifest line sends the clip after it to its manifest alternate, else stops. read_manifest refuses more than one line
   before the closing line (R11). Test: OneAuthority.test_a_manifest_line_the_blind_check_does_not_confirm_stops_the_run_
   never_dropped; mutation MA (drop it again) KILLED.
2. `PK.assemble_medley` (was m1/seal_manifest.py:507; pipeline/package.py:603-635).
   (1) Builds the package the seal reads: the clips by the manifest's ids in its order, each host line verbatim at its
   place, the code-written sign-off (the render writes its own again, R/pipeline/vo.py:125-154: recorded by the guard).
   (2) It copies; it does not choose, order or write. But it REFUSES a line before the closing line without a closing
   line (package.py:613-614, ruling 3), so an omitted closing line could never keep a needed line after the opener.
   (3) Replaced in the driver by m1_assemble (m1/seal_manifest.py:145-178, called at 624): the same code without that
   refusal, and equal to assemble_medley whenever a closing line plays (test
   OneAuthority.test_m1_assemble_is_assemble_medley_whenever_a_closing_line_plays); mutation MD (clips reordered) KILLED.
3. `PK.ly_shape` (was the sealed row at m1/seal_manifest.py:590; also inside package.cheap_checks, package.py:3457).
   (1) A shape check, (ok, [why]); it mutates nothing.
   (2) Yes, item G was still live: it REQUIRES a closing takeaway (package.py:3351-3352) and FORBIDS every VO line once
   the closing line is omitted (3348-3350); its L-y rules made it an editorial authority over host lines, against the
   owner's rule (closing line optional and flagged; a host line after the opener allowed).
   (3) Fixed in the driver's use: m1_shape (m1/seal_manifest.py:181-236) keeps its structure (the opener and 2-4 clips;
   at most one line before the closing line, only and always at a join the blind check flagged; its record text / why /
   confirmed_by; <= 20 words; none after an opener ending on a question; one clip a channel) and replaces those two rules:
   the closing line optional, omitted only with its recorded reason and the no_closing_line flag; a confirmed line plays
   with or without it. It is the sealed "ly_shape" row (708) and the row names it (715, M1_SHAPE_BY: never relabelled as
   package.ly_shape); cheap_checks' LY_SHAPE rows are replaced by its own (m1_cheap, 239-244). A closing line that fails
   ONLY the length rules is not the owner's omission case (on_merit, 609-612). Tests:
   test_item_g_the_closing_line_omitted_keeps_the_confirmed_line_after_the_opener (the old ly_shape refuses this
   package; m1_shape passes it; to_pin seals it with the no_closing_line flag), test_a_closing_line_that_is_only_too_long_
   is_not_omitted; mutations MB (takeaway required again), MC, ME KILLED.
4. `import proof_ledger` (m1/seal_manifest.py:874).
   (1) Three functions only: arm_deadline (tests/package/proof_ledger.py:408-417; called at 876), delivered_pins (334;
   the delivered spans for never reused footage; 883), build_router (443-456; the one ledger, its ceiling, the chains;
   895).
   (2) None can touch the manifest: they return a deadline, a list of spans and a router. Its selection (_main; PK.build
   at proof_ledger.py:893, 912, 924) is never called.
   (3) Shown as behaviour: TheEntryPointSealsTheManifestByteForByte runs the driver's REAL entry point (main) with
   stubbed verdicts and PK.build, PK._build, write_takeaway, write_line, search_lineups, lineup_for, check_angles,
   proof_ledger.main and proof_ledger._main wired to raise if touched, and asserts the sealed pin's clips (video, start,
   end: the word ranges' spans), order, words and host lines (edl_vo, title, caption) are byte-equal to the manifest's,
   with and without a line after the opener. Mutation MF (the driver rewording the closing line) KILLED.
After the change: tests/m1 55 passed (mutations MA-MF all KILLED).

## STEP 6 (14:43 ET): the manifest, for the execution owner's review. NOT launched: waiting for "RUN" or changes.
- The page: docs/m1/MANIFEST_TODAY.md (plain words: each clip's channel, age, seconds, full words; the host lines and
  where they play; why this story; what was left out and why; the risks). The driver's input:
  docs/m1/MANIFEST_TODAY.json. The choice and the enumeration it came from: docs/m1/MANIFEST_TODAY.choice.json,
  m1/lineups.py (free: every story's cuts, whole moments and whole-sentence parts, through the driver's own free rules).
- Story S-c2e32941905c541b2d60-3 "Quantum computing fears miss the mark on Bitcoin security": Simply Bitcoin (opener,
  7.86 s) + Stephan Livera (14.79 s) + Swan Bitcoin (15.66 s), 38.31 s of clips, ages 20.6-27.8 h at the 19:20 UTC
  read; one closing line (18 words) and its two rewrites; no line between clips; window 48 h.
- Checked free, with the driver's own code: every combination of picks and alternates lands 60.3-70.0 s with each closing
  line and passes house style, the owner's line rules, R4 and the shape check (the first two rewrites tripped the
  RELATION rule on "agree" and were reworded); the REAL driver, offline with sockets blocked at window 48 (proof clock =
  now), resolved all three picks byte for byte, passed every free rule against all six delivered pins, and wrote the lock
  request with exactly the manifest's segments; it stopped there (no service): nothing paid.
- The launcher's dry run with this manifest (--window-h 48): every check PASS except the five that `start` creates (the
  day's ledger, the release copy, the production snapshot, the two services), as for build 175.
- Regression before steps 6-7: builder tests/m1 55 passed; tests/package 1071, tests/pathc 77, tests/moments 7,
  tests/select_by_id 27 passed (the changes after that run touch m1/ and tests/m1 only); release test_m1_window 4 passed;
  the release's 28 files that import run_fresh or check_pin_only: 484 passed, 51 skipped, 5 FAILED; red-team
  tests/adversarial: 383 passed, 3 skipped, 40 xfailed.
- QUESTION: the 5 release FAILs fail identically on the untouched base 0ab66236c in a fresh checkout (run in a temporary
  detached worktree, removed after): 2 need the untracked references/v2f_2026-11-06 (with it linked: 2 passed; the
  render's namespace overlays it from the live tree), 3 are stale fixtures (test_dec10_edges x2: KeyError 'cut_lo' at
  sentence_law.py:756; test_replay: a tail without edl.json). Reading taken: "zero FAILs" means none caused by these
  changes; these 5 were not touched.
- The one command when the owner replies RUN (detached, no tty, Telegram START and END; one attempt for the spend day):
  `cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 176 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --telegram`
  Timing: the launcher refuses a deadline that ends past the spend day (21:10 ET): a 7200 s run must start by about
  19:00 ET today; started after 21:10 ET it falls on the spend day that opens then (still 2 Dec). The window bounds it too: no
  clip is time-sensitive (pipeline/package.py:362-367), so the render's 24 h hold (release pinned.py:216) does not
  apply; the oldest pick must be sealed by Thu 3 Dec 09:03 ET (48 h less the 1.5 h margin, m1/seal_manifest.py:325),
  so the last launch is Thu 3 Dec 07:03 ET.
- m1/write_manifest.py has no test of its own: its output is held by the driver's own reader (read_manifest) and was
  run through the real driver offline (above). tests/m1 re-run at this commit: 55 passed.

## STEP 7 (15:21 ET): the execution owner's review, and the one live run
- The review: the one-authority answer accepted; the manifest accepted with TWO changes, then RUN.
- Change 1, the closing lines in a new order (the former first line asserted that slow change is a defense; no clip
  says that): 1 "A scary headline travels in a day, while a change to Bitcoin takes years of patient argument."
  (17 words), 2 "Fear runs on headlines, but Bitcoin's defenses run on math and on how slowly its rules can change.", 3 the
  former first line. docs/m1/MANIFEST_TODAY.json, manifest sha256 5590caf728d130d3; the page says the same.
- Change 2, the owner's 2 Dec length rule: a package that ends up with no closing line at 44.3-60 s ships with the
  release's sealed runtime flag. m1/seal_manifest.py:239-276 (OWNER_RUNTIME, m1_short, m1_cheap): such a package is no
  RUNTIME violation; the seal passes m1_short to the inventory (735), so the "runtime" row seals FLAGGED with
  package.RUNTIME_SHORT ("This video runs NN seconds, shorter than usual."), the owner's authority on the row (744) and
  an amendment in M1_RECORD.json. The release side is unchanged and already reads it: edl_rules.flagged_runtime_row
  (R pipeline/edl_rules.py:103), the render's R4 is soft (R run_fresh.py:766) and adds no sentence for a flagged
  runtime (r4_sentences, run_fresh.py:196), and G5 then accepts 44.3-72 s measured (R segment_v1/qa_gates.py:42-70).
  No other gate changed: a package WITH a closing line still needs 60-70 s (its length-only failure still stops the
  run; the owner's change names the no-closing-line case only). Today it cannot arise: every combination lands
  60.3-70.0 s with any closing line.
- Tests (tests/m1/test_m1_seal.py:379, TheOwnersLengthRule): no closing line at 56 s seals FLAGGED, the seal's to_pin
  accepts it, and the RELEASE's own reader (a subprocess in pp-m1-release/pipeline) reads the sealed row as its flag; a
  closing line under 60 s is still refused, never flagged; the 30 s floor, 60 s and a closing line flag nothing. The
  old test "no closing line is never shipped when the clips alone miss the runtime" asserted the stop the owner removed:
  replaced (its 39 s case kept as the must-fail with a closing line). Mutations, each run against the 3 tests: M-a
  never flags, M-b flags with a closing line, M-c no 30 s floor, M-d the cheap checks keep RUNTIME, M-e the seal uses
  package.runtime_short: all 5 KILLED. tests/m1: 57 passed.
- Free checks on the amended manifest: all 7 clips resolve byte for byte; every combination of picks and alternates
  60.3-70.0 s with each closing line, house style clean; with no closing line 52.5-61.8 s (FLAGGED under 60 s). The
  real driver offline at window 48 (network blocked, proof clock now) passed every free rule against the six delivered
  pins and asked the lock for exactly the manifest's three segments; it stopped there (no service): nothing paid.
- The launcher's dry run: every check PASS except the five `start` creates (as before).
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 176 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --telegram

## STEP 8 (written from the records at 15:33 ET): the end. No retry today.
- Build 176 (b176-20261202T202156Z-m1), launched 15:21:56 ET; the build stopped at the lock and the launch ended 15:29:57 ET (build stage 445.1 s, exit 3; the whole launch 479.3 s, inside the deadline: True). Outcome line (data/builds/outcomes.jsonl): INDETERMINATE at lock, pin None. No pin, no render, no voice, no delivery.
- The five items: mp4 paths: none (no render); length: none; channels asked: Simply Bitcoin, Stephan Livera, Swan Bitcoin; clip ages at the build's clock (15:22 ET): Simply Bitcoin 21.6 h, Stephan Livera 26.8 h, Swan Bitcoin 28.8 h; spend actual/reserved: $0.0344 / $0.0099 (the attempt file /home/ultron/pp_m1_out/run/attempts/ATTEMPT_2026-12-01.json; ledger estimates, vendor-reported $0.00).
- The lock pre-check (the render's ruling 72 service in its namespace), request pp-m1.seal_20261202T202231Z.1, its answers (/home/ultron/pp_m1_out/run/lock_precheck/results):
  - hook XqjS9fGZz2c 63.690-71.550: error "the source window did not download (before the lease)" (download 53.0 s, Scribe $0)
  - clip 5igJyvGw0Ws 681.556-696.346: no_difference
  - clip HlJtscjvZqc 223.260-238.920: no_difference
  - its log (/home/ultron/pp_m1_out/run/logs/lockcheck.log), verbatim: L6H7538ogGs: the window did not download (live_status not_live): no whole-stream route | 15:26:33   GPU0 stop, the rest stay pending: LeaseBusy: the GPU0 lease is held by pin-stage clip scorer (integrator, GPU0) (pid 2116124) | XqjS9fGZz2c: the window did not download (live_status not_live): no whole-stream route | 15:29:16   L6H7538ogGs: acquired (youtube_window) | 15:29:35   L6H7538ogGs: acquired (youtube_window) | 15:29:36   pp-m1.seal_20261202T202231Z.1: XqjS9fGZz2c 63.690-71.550: error: the source window did not download (before the lease)
- The manifest gave the opener no alternate (the review page said so); an unanswered check is never a pass, so the driver stopped INDETERMINATE. The record (/home/ultron/pp_m1_out/seal_20261202T202231Z/M1_RECORD.json): rounds [], amendments []: the lock was the first and only step; nothing else was asked (no step A, second listen, out edge, exclusion, vision, hook rating, clips-alone, value, fidelity, context, coherence or speakers).
- Spend, the day's one ledger /home/ultron/pp_spend/SPEND_D20261201.json (read only): $0.03443 in 4 Scribe calls, all by the lock service: this request's two clips 5igJyvGw0Ws.mp4 $0.008808, HlJtscjvZqc.mp4 $0.009205; and L6H7538ogGs.mp4 $0.007808, uaHNzi-Kgr8.mp4 $0.008609 for pp-selectid.ledger_20261114_011253.1, an old request tracked in this branch's tests/package/proof/lock_requests (added by commit a9c9b4e34, 13 Nov), the folder the launcher hands the service as its extra requests (tests/package/lean/lean_ops.py:90, 135). Still held: $0.009909 for 'scribe NtaQGnfWRR8.mp4' (at 2026-12-02T20:29:55Z), left when the restore stopped the service. Room $1.4557 of $1.50. Voice: 0 characters.
- Production as before (the restore's check); both experimental services stopped; Telegram START 68605 and END 68606; the guard found nothing to do. Ingestion (separate, never in the $1.50): see the run log.
- Evidence: /home/ultron/pp_m1_out/run/logs/run_20261202T202155Z.log, /home/ultron/pp_m1_out/run/logs/b176-20261202T202156Z-m1.build.log, /home/ultron/pp_m1_out/seal_20261202T202231Z/ (M1_RECORD.json, LEAN_LAUNCH.json, m1_seal.log), /home/ultron/pp_m1_out/run/lock_precheck/ (results, answered, work), tests/package/proof/lock_requests/pp-m1.seal_20261202T202231Z.1.json (the request, committed with this entry).

## STEP 7, the re-run (16:10 ET): the owner's order of 2 Dec 15:53 ET (it replaces STEP 9 and its addendum)
- The order (PBX): one objective, a finished video today. Acquire the footage first and fix the one component that
  failed; one or two opener alternates, no other manifest change; resume from the point of failure (keep build 176's
  valid lock answers, send the service only this run's request); then run straight through without waiting for RUN;
  at most $5.00 of reservations today in total through the launcher's existing setting; one recorded owner override for
  today's re-run; no new architecture, no weaker check.
- WHY THE WINDOW DID NOT DOWNLOAD. The lock service (lock_precheck.prefetch, R pipeline/lock_precheck.py:181-191) calls
  post_live_prefetch.prefetch, whose first route is select_passages._download_window: the first `yt-dlp` on the tmux
  server's PATH (/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:...): /usr/bin/yt-dlp 2026.08.19, format
  "bestvideo[height<=1080][vcodec^=avc1]+bestaudio[acodec^=mp4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]",
  --download-sections *49-87, 120 s. It DISCARDS the downloader's stderr (capture_output, never logged), so the reason
  of the 15:26 ET failure was never recorded; a video that is not post_live had no second route ("no whole-stream
  route"), and lock_precheck.decode answers "error" when no file is there (lock_precheck.py:199-201).
  Reproduction (download only; the same function, the same binary, a private copy of the cookies so yt-dlp's cookie dump
  never writes into the live tree): at 20:49Z the window downloaded whole in 43 s (h264 1920x1080 + aac, 38.05 s,
  pathc.media_check.validate ok); the same command by hand exited 0; the format list offers avc1 DASH 137+140, so this
  request never reaches the HLS 616 "Premium" stream of pp-pathc's 29 Nov fault. The failure was transient: the same
  service logged the same failure for L6H7538ogGs at its first try and downloaded it at 15:29:16.
- THE FIX, one component (m1-release 4acf8803d, R pipeline/post_live_prefetch.py; not a decoder file, so decoder_sha and
  every recorded lock answer stand: lock_precheck.CODE): when the first route leaves no window for a video that is not
  post_live, (1) the same section with pp-m1's PRIVATE downloader by its explicit path (/home/ultron/worktrees/pp-m1/
  .venv/bin/yt-dlp 2026.10.21) and the no-HLS formats, (2) the WHOLE source by that downloader, the window cut locally
  from the same start (the cut of _post_live_window). A file is accepted only with picture AND sound for the window's
  length; <file>.route.json records every try's exit and stderr; post_live keeps ruling 142 (3)'s route. Tests:
  test_m1_prefetch (4: the retry with the next format, the whole source, no route = no window, audio-only refused);
  test_lock_precheck and test_post_live_prefetch now stub the new routes (the first reached the network through the
  explicit path; the second asserted the old "no second route"): 125 passed with yt-dlp's proxy at a dead port.
- THE FOOTAGE, acquired first (download only, the release's own prefetch, the service's PATH): every manifest window,
  each with picture and sound: hook XqjS9fGZz2c 63.690-71.550 (42 s), clip_01 5igJyvGw0Ws 681.556-696.346 and its
  alternates 619.608-634.328, 612.878-632.668, clip_02 HlJtscjvZqc 223.260-238.920 and its alternates 546.270-563.760,
  546.270-566.110, the opener's alternate XqjS9fGZz2c 191.881-196.781. Forced on the hook's window, both new routes
  worked: the private downloader's section (42 s), the whole source cut (48 s). Kept in /home/ultron/pp_m1_out/sources/
  and seeded into the lock service's work folders (lock_precheck.work_dir, decoder 9326604699a7: a cache hit, no
  download); the two folders holding build 176's files were kept as they are.
- THE OPENER'S ALTERNATE (the only manifest change): Simply Bitcoin 3118591607b0b5f94036 (the same video, 4.9 s), "If
  someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin." With the picks and
  a closing line it lands 57.45-57.85 s, under the 60 s a closing line needs: it seals only beside clip 1's or clip 2's
  second alternate, or with no closing line (flagged). Every other opener of the story fails a free rule or the length
  (the page lists them). docs/m1/MANIFEST_TODAY.json now e316af44186c35fc (MANIFEST_TODAY.choice.json predates this alternate).
- RESUME: the service answers an identical segment (span, window, role, approved text) from its last non-error entry
  under the same decoder code with no decode and no Scribe (lock_precheck.py:520-535), so build 176's no_difference for
  clips 1 and 2 stand; the hook is asked again (its entry is an error, never reused). THIS run's request only:
  m1/launch.py configure() sets lean_ops' REQUESTS to RUN/lock_requests/<UTC stamp>, which the service reads as its
  extra requests (lean_ops.env_instance, PP_LOCK_PRECHECK_EXTRA) and the driver writes to (--lock-requests); the tracked
  tests/package/proof/lock_requests is never handed over (test). tests/m1: 59 passed.
- SPEND: --ceiling-usd 5.00, lean_ops' existing setting (spend_ceiling.cap_usd reads PP_SPEND_CAP_USD, at most 5.00):
  the day's one ledger already holds $0.0344 spent and $0.0099 held from build 176. ONE recorded owner override:
  --owner-override (m1/launch.py owner_override: ATTEMPT_<spend day>.override.json, created atomically, one a spend day,
  the owner's words on it and on its campaign entry; every other campaign control stands) (test).
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 177 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 15:53 ET: run today's re-run straight through, at most \$5.00 of reservations today" --telegram

## BLOCKED (16:20 ET): build 177, the facts
- Launched 16:15:58 ET with --ceiling-usd 5.00 and the owner's override (on ATTEMPT_2026-12-01.override.json and its
  campaign entry); Telegram START 68607 ("Ceiling: $5.00"), END 68608; the build ran 93.1 s; production as before.
- WHAT WORKED (/home/ultron/pp_m1_out/run/logs/lockcheck.log): only this run's requests reached the service
  (pp-m1.seal_20261202T211608Z.1 and .2, from /home/ultron/pp_m1_out/run/lock_requests/); the opener's window came from
  the footage acquired first ("16:17:05 XqjS9fGZz2c: acquired (youtube_window)"); clips 1 and 2 were answered
  "no_difference (reused)" from build 176's entries: no decode, no Scribe.
- WHAT FAILED: the opener's paid second listen (Scribe) was refused: "CeilingRefused: the spend ledger is STOPPED (1
  reservation(s) of a process that ended before it settled (2116051:132f8d7a01): the cost is unknown): no paid call".
  That reservation is build 176's: its lock service (pid 2116051) was answering the old pp-selectid request ('scribe
  NtaQGnfWRR8.mp4', $0.009909, reserved 20:29:55Z) when build 176's restore stopped it. The next reservation by any
  program stops the ledger on it (spend_ceiling.mark_dead, pipeline/spend_ceiling.py:498-506); only the owner clears a
  stop ("The owner's step, never a program's", clear_stop, 556-563), and the dead reservation stays counted (never
  released by anyone), so a cleared stop without it settled stops again at the next reservation. The driver then tried
  the opener's alternate (16:17:31, the same refusal) and stopped INDETERMINATE at the lock. The ledger is unchanged by
  build 177: 4 calls, $0.03443 estimated, $0.009909 held.
- The held reservation was visible before the launch (STATUS STEP 7, the dry run: "held $0.0099"); whether the next
  reservation would stop on it was not checked before the paid stage.
- THE CAMPAIGN stopped at 21:17:41Z: "2 consecutive failures at stage 'lock' (INDETERMINATE, INDETERMINATE)"; only the
  owner clears it (tests/package/lean/controls.py:140 clear_campaign_stop). On a COPY of CAMPAIGN.json: after the clear,
  a $5.00 attempt is refused ("its reservation ceilings would total $11.50, above $10.50", controls.MAX_RESERVED_USD) and
  a $4.00 attempt is allowed. Today's two attempts are used (build 176; build 177, the one override).
- READY FOR THE RESUME (nothing to redo): the fixes are committed (m1-release 4acf8803d, pp-m1 1a6b95657); the footage
  of all 8 manifest windows is in the lock service's work folders; the two clip answers are reused at no cost. The 48 h
  window holds until Thu 3 Dec: the last launch is 07:03 ET.
- THE SMALLEST OWNER DECISION (the two stops are the owner's step by design; the ledgers are outside my boundaries):
  from 21:10 ET (the 2 Dec spend day: a new ledger without that reservation, and its own attempt), clear the campaign
  stop, then run the same command with --ceiling-usd 4.00 and no override:
    python3 -B -c "import sys; sys.path.insert(0, '/home/ultron/worktrees/pp-m1/tests/package/lean'); import controls as CT; print(CT.clear_campaign_stop('/home/ultron/pp_m1_out/run/attempts', 'PBX', 'build 177 was refused by the stopped ledger, not by the lock'))"
    cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 178 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 4.00 --telegram
  Today instead would need three owner steps: settle build 176's reservation and clear the ledger stop on
  SPEND_D20261201.json (spend_ceiling), clear the campaign stop, and a second override today (the launcher takes one).

## Stops cleared 2 Dec (16:35 ET; the execution owner's resume order under PBX's order of 2 Dec 15:53 ET)
1. The dead reservation, settled at its FULL reserved amount, then the ledger stop cleared (spend_ceiling's own
   functions, pp-m1 pipeline/spend_ceiling.py; P = /home/ultron/pp_spend/SPEND_D20261201.json):
   SC.settle("2116051:132f8d7a01", "elevenlabs_stt:scribe_v1", 0.009909, reported=False, role="scribe NtaQGnfWRR8.mp4", path=P)  ->  0.044339
   SC.clear_stop("the execution owner (under PBX's order of 2 Dec 15:53 ET)", "dead reservation settled at its full reserved amount; cleared by the execution owner under PBX's order of 2 Dec 15:53 ET", path=P)
   BEFORE: usd_estimate 0.03443, calls 4, reserved {'2116051:132f8d7a01': 0.009909}, spent 0.034430 + held 0.009909 = 0.044339, stop set (21:17:07Z)
   AFTER:  usd_estimate 0.044339, calls 5, reserved {}, spent 0.044339 + held 0.000000 = 0.044339, stop None, stops_cleared 1 (cleared_at 21:33:02Z)
   The day's spend stays fully counted: nothing released, nothing zeroed.
2. The m1 campaign stop cleared (tests/package/lean/controls.py clear_campaign_stop):
   CT.clear_campaign_stop("/home/ultron/pp_m1_out/run/attempts", "the execution owner (under PBX's order of 2 Dec 15:53 ET)", "build 177 was refused by the stopped ledger, not by the lock; PBX 2 Dec 15:53 ET: the product, not a campaign")
   BEFORE: stopped "2 consecutive failures at stage 'lock' (INDETERMINATE, INDETERMINATE)"; AFTER: stopped None. A $4.00
   attempt: allowed; $5.00: refused ("its reservation ceilings would total $11.50, above $10.50"). The ledger's cap in
   force for build 178 is $4.00 (--ceiling-usd 4.00), so today's TOTAL stays at or under $4.00 (now $0.0443).
   One further recorded override: m1/launch.py owner_override is now one a build (ATTEMPT_<day>.override.<build>.json,
   the owner's words on it and on its campaign entry; the campaign's limits stand) (test).
5. A restore can never again leave a reservation unsettled (pp-m1 ab419a627, m1/launch.py restore / stopped_pids /
   settle_stopped): before lean_ops.restore stops the services and the launch's stages, their process trees are noted;
   after it, every reservation of the day's ledger held by one of those processes that has ended is settled at its FULL
   reserved amount (spend_ceiling.settle, unreported), logged in the run log. Test: a child process reserves and ends
   without settling (a stopped service); the restore settles it at $0.009909; the next reservation is not stopped.
   Mutation (the settle call removed): the test FAILS. tests/m1: 60 passed.
3. The free preconditions, before any paid call (scratchpad step9/preconditions.py, reads only):
   (a) the ledger: stop None; reserved {}; dead reservations []; spent $0.044339, held $0.000000 -> OK
   (b) the GPU0 lease /tmp/pulse_gpu0.lease: holder None; GPU0 compute apps: none -> OK
   (c) all 8 source windows on disk, in the lock service's work folders (decoder 9326604699a7) and as kept copies under
       /home/ultron/pp_m1_out/sources (hook 10712830 bytes, clip_01 6129862, its alternates 6876143 and 7274601,
       clip_02 25759230, its alternates 26660036 and 27758369, the opener's alternate 5609227) -> OK
   (d) only this run's request reaches the service: its own new folder /home/ultron/pp_m1_out/run/lock_requests/<stamp>
       (the service's PP_LOCK_PRECHECK_EXTRA and the driver's --lock-requests); the service's own requests/ holds only
       done/ -> OK
   (e) the two reused answers match the manifest's words: clip_01 5igJyvGw0Ws 681.556-696.346 and clip_02 HlJtscjvZqc
       223.26-238.92: the manifest's words == the request's == the entry's, outcome no_difference, decoder 9326604699a7
       (lock_precheck.latest on the service's own results) -> OK
4. The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 178 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 4.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: resume from the lock, one further override for today" --telegram

## Build 178 and the stop (16:53 ET)
- Launched 16:35:55 ET (--ceiling-usd 4.00; the override on ATTEMPT_2026-12-01.override.178.json); Telegram START 68609,
  END 68610; the ledger at init: spent $0.0443, room $3.9557; the build ran to HARD_REJECTED at the clips stage; no pin,
  no render; production as before; the restore found no reservation of a stopped process (nothing to settle).
- THE LOCK (lockcheck.log): request .1: the opener XqjS9fGZz2c 63.690-71.550 no_difference (its second listen, the run's
  first paid call), clips 1 and 2 no_difference (reused); .2: the opener's alternate 191.881-196.781 no_difference, clip
  2's alternate 1 546.270-563.760 no_difference; .3: clip 2's alternate 2. Every lock answer the next run needs stands.
- ROUND 0 (the clips stage): the opener and clip 2 UNMEASURED: CalledProcessError from the builder's own second listen,
  transcript_truth.audio_window (pipeline/transcript_truth.py:77: "yt-dlp -q --no-playlist -f bestaudio
  --download-sections *59.69-73.05 --force-keyframes-at-cuts ...", check=True, by name, NO cookies). The same command by
  hand at 16:47 ET (/home/ultron/.local/bin/yt-dlp 2026.08.19): "ERROR: [youtube] XqjS9fGZz2c: Sign in to confirm you're
  not a bot. Use --cookies-from-browser or --cookies for the authentication." (HlJtscjvZqc downloaded on that try: the
  check is intermittent). The release's own downloader passes the cookies and was not refused.
- ROUNDS 1-2: the opener's alternate passed; clip 2's alternates d68a1061 and 2b9f5037 (Swan's "suppose Bitcoiners agree
  to a hard cutoff" scenario) both FAILED step A: NOT_OWN_SINCERE (xai:grok-4.20-0309-reasoning); the 2 replacement
  rounds spent: HARD_REJECTED at clips. Those two alternates cannot stand in for clip 2 (a measured verdict).
- THE FIX, one component (pp-m1 cd1941b71, m1/launch.py ytdlp_shim): the build stage's PATH starts with RUN/bin/yt-dlp,
  the private downloader by its explicit path (2026.10.21) with a fresh copy of the cookies for each call (the live
  file only read; yt-dlp writes its jar into the call's own copy). Test (tests/m1 61 passed). Shown on the real data,
  download only: transcript_truth.audio_window through it fetched all 8 manifest windows (the opener's 63.69-71.55 in
  5 s, 13.36 s of audio; /home/ultron/pp_m1_out/step9/truth_shim_215023/).
- SPEND (/home/ultron/pp_spend/SPEND_D20261201.json): $0.299675 spent (vendor-reported $0.21519317), $0.000000 held, 28
  calls, no stop; build 178 added $0.255336.
- THE STOP: the campaign (tests/package/lean/controls.py why_not) sums each attempt's ceiling: $1.50 + $5.00 + $4.00 =
  $10.50, its maximum (MAX_RESERVED_USD): any further attempt is refused ("$11.00, above $10.50" for $0.50). The
  execution owner's order allowed one further attempt inside that maximum; build 178 was it.
- READY TO RESUME (nothing to redo): the footage in the lock service's work folders; the lock answers of the opener and
  both clips stand (reused at no cost); the builder's downloader fixed; the 48 h window holds to Thu 3 Dec 07:03 ET;
  today's spend day ends 21:10 ET (a 7200 s run must start by 19:10 ET).
- THE SMALLEST OWNER DECISION: allow build 179: (1) the campaign maximum: count a spend day's ceiling once for m1 runs
  (today: $5.00; the ledger's cap bounds the day's real total) or raise controls.MAX_RESERVED_USD; (2) one more recorded
  override, build 179 at --ceiling-usd 5.00 (today's total stays at or under $5.00; now $0.2997). Also yours: clip 2's two
  alternates are refused by step A, so a clip 2 failure has no stand-in (a manifest change).

## Build 179's order (17:29 ET; the execution owner under PBX's order of 2 Dec 15:53 ET)
The order: (1) every downloader call site on the m1 path shown resolving to the private downloader with cookies in its own
environment, and a download-only pass through each call site's own function ("no fourth surprise"); (2) the m1 campaign
counts a spend day's ceiling once, one further override for build 179 at --ceiling-usd 5.00; (3) the line-up kept, clip
2's two refused alternates removed, a valid replacement if the pool has one; (4) reuse every answer build 178 paid for
that still matches; (5) run through to Telegram inside $5.00 today.

### 1. The downloader call sites (B = pp-m1, the build stage on the host; R = m1-release 4acf8803d, mounted at
/home/ultron/protocol_pulse in each namespace built as the launcher builds it, lean_ops.in_ns + env_instance)
| call site | stage | how it resolves | result (download only, 2 Dec 17:06-17:28 ET; RUN/verify179) |
|---|---|---|---|
| R pipeline/select_passages.py:112 `_download_window`, the first route of post_live_prefetch.prefetch (and pinned.acquire, pinned.py:278) | lock service (lock_precheck.py:189), render (run_fresh.py:610) | `yt-dlp` by name: the namespace's PATH starts with /home/ultron/pp_m1_out/run/bin/yt-dlp (m1/launch.py env_instance) = pp-m1/.venv/bin/yt-dlp 2026.10.21 with a fresh copy of the cookies (and the release's own --cookies) | lock ns: 7 of 8 windows, picture and sound; render ns: 7 of 8 (each namespace's 8th fell to the next row) |
| R pipeline/post_live_prefetch.py:84 the M1 section route (private downloader, no-HLS formats) | lock service, render | the private downloader by its explicit path + the release's cookies | lock ns: the opener's alternate's window 191.88-196.78 (73 s); render ns: the OPENER's window 63.69-71.55 (80 s): each after the first route left no window; picture and sound; every try in <file>.route.json |
| R pipeline/post_live_prefetch.py:110 the M1 whole-source route | lock service, render | the private downloader by its explicit path + cookies | forced on the opener's window (16:54 ET): ok, 48 s |
| R pipeline/post_live_prefetch.py:40 `live_status` | lock service, render | by name: the PATH above | not_live in both namespaces |
| R pipeline/select_passages.py:63 `_post_live_window` (post_live only) | lock service, render | by name: the PATH above | not reached: every source is not_live |
| R pipeline/run_fresh.py:551 `yt-dlp --version` (provenance only) | render | by name: the PATH above | 2026.10.21 inside the render namespace |
| B pipeline/transcript_truth.py:77 `audio_window` (the second listen: package.py:3585, transcript_truth.py:293; hook_onset.py:85) | build | by name: the build stage's PATH starts with RUN/bin/yt-dlp (m1/launch.py launch) | 8 of 8 windows (the opener's: build 178's failure) |
| B pipeline/transcript_truth.py:59 `whole_stream` (audio_window's fallback; visual_pin.py:204's) | build | by name: the same | the whole audio of all 3 sources: 668 s, 5100 s, 735 s |
| B pipeline/visual_pin.py:195 `fetch` (visual_for, visual_pin.py:539) | build | by name: the same | 8 of 8 windows |
| R the scorer (pipeline/stand_alone_scorer.py, through scripts/lean/serve.py) | scorer service | no downloader call (no subprocess or network call in the file) | its namespace resolves `yt-dlp` to RUN/bin anyway: 2026.10.21 |
Not on the m1 path (grep hits never executed by the build, the services or the render): B/R rank.py, scan.py,
discover.py, avatar_onboard.py, preflight.py, transcript_store._ytdlp (ledger_build reads only segments_sha256),
R word_pass_worker.py, segment_v1/scan_channels*.py, video_pipeline_v3/*; owner_rules.py:338 and story_semantics.py
call model APIs over HTTP, not a downloader.

### 2. The campaign and the override
m1/launch.py why_not_per_day (pp-m1 4b443e6f7, put in place by configure()): the campaign's ceilings counted once a spend
day, the day's largest; the stop, 7 attempts and $10.50 stand (test: three days at $5.00 refused). On the real
CAMPAIGN.json: build 179 at $5.00 allowed (2026-12-01: $5.00 once); the old per-attempt rule would refuse ($15.50). The
override: ATTEMPT_2026-12-01.override.179.json. The ledger: spent $0.2997, cap $5.00, room $4.7003.

### 3. The manifest (1c81620ac80f4a92)
The line-up kept: opener Simply Bitcoin 63.69-71.55 (alternate 3118591607b0b5f94036), clip 1 Stephan Livera
eb89edd78188a482a10b (2 alternates), clip 2 Swan e767562f67f501309265. Clip 2's two alternates (Swan's "suppose
Bitcoiners agree to a hard cutoff", NOT_OWN_SINCERE in build 178) removed. NO replacement: no Swan or third-channel clip
of 15.25-20 s (the length a closing line needs here) is the speaker's own claim, fits the story and passes the free
rules: the closest, Swan ead5a4bc ("There's no agreed date for a quantum upgrade yet ..."), is refused by the render's
STAND_ALONE topic rule (ruling 34: it never says "Bitcoin"); the third-channel clips that pass are off the story (price
outflows, an anecdote, a graph not on screen, a garbled start). Free checks (17:13 ET, window 48 h): all six specs
resolve to their exact words and pass the free rules; with the opener: 60.3-65.8 s with each closing line.

### 4. Reuse
The lock: build 178's answers for the opener 63.690-71.550 (no_difference, request .1), clip 1 and clip 2 stand under
the same decoder code: the service answers them again with no decode and no Scribe (lock_precheck.py:520-535). The
build: the router serves a recorded reply to a call whose role, model, prompt bytes and settings match exactly
(pipeline/providers.py:1599-1606, "cached", never "replayed"); build 178's paid replies are kept in
tests/package/fixtures/replies (untracked), so every verdict on the same words is answered from them.

### 5. The command
cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 179 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: build 179, resume after build 178's downloader fix" --telegram

## Build 179 (17:36 ET): the facts
- Launched 17:29:33 ET (--ceiling-usd 5.00, the override on ATTEMPT_2026-12-01.override.179.json); Telegram START 68612,
  END 68613; the build ran to HARD_REJECTED at the medley; no pin, no render; production as before; no reservation left.
- EVERY DOWNLOAD AND EVERY CLIP CHECK PASSED: the lock answered all three picks from build 178's answers; the second
  listen, the out edge ("1 asked; 1 end a thought" for each clip), exclusion, vision and the hook checks all measured;
  no clip was replaced. The downloader fix held on the run.
- THE STOP: the blind clips-alone verdict (pipeline/package.py medley; xai:grok-4.20-0309-reasoning, the calibrated bar,
  clip floor 3), M1_RECORD.json run.medley: through_line "none"; ratings hook 3, clip_01 1, clip_02 1; joins: "hook ->
  clip_01" not followable ("price timing/narrative unrelated to private key math"), "clip_01 -> clip_02" not followable
  ("key explanation does not lead to upgrade timeline"). Clip 2 has no alternate (removed by this order) and the
  manifest has no line between clips (a line plays only at a join the blind check flags, and at most one: R11), so
  the driver stopped: "clip_02: no alternate left; the blind clips-alone verdict rated ['clip_01', 'clip_02'] under 3".
  The line-up's argument (the selling came before the scare; how a Bitcoin key works; how slowly Bitcoin changes)
  needed host lines to connect; the clips alone do not carry it. The editor's choice (STEP 6) is what failed.
- SPEND (/home/ultron/pp_spend/SPEND_D20261201.json): $0.400085 spent (vendor-reported $0.27384427), $0.000000 held;
  build 179 added $0.100410 (the verdicts not already recorded: the opener's and clip 2's second listens and checks, the
  clips-alone verdict); room $4.5999 of $5.00.
- What stands for any next line-up from these sources: the footage of all 8 windows, the lock answers of the three
  picks and the opener's alternate, and every recorded verdict on the same words (the router serves them unpaid).
- THE OWNER'S DECISION: a line-up whose clips follow one another without host lines (or with one confirmed line at one
  flagged join). This order kept the line-up and changed nothing else, so a new manifest is yours to approve.

## The new line-up and build 180 (17:51 ET; the execution owner's order after build 179, under PBX's order of 2 Dec 15:53 ET)
- The order: change the LINE-UP only: one argument a blind viewer follows; the owner's voice as glue at most at ONE
  join; pay for the blind clips-alone verdict FIRST on up to three candidates; carry forward only one it passes; then
  run straight through inside $5.00 today.
- Composed (free): the question, BTC Sessions a52e1aa99b3af104db6d ("If AI is improving AI, how do we know it won't take
  a day to jump from hacking the banks to hacking Bitcoin?"); the answer, Simply Bitcoin 3118591607b0b5f94036 ("If
  someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin."); the reason,
  Stephan Livera 842e687c887fa8bdcfb4 (Bitcoin's security on pseudo-Mersenne primes; alternate eb89edd78188a482a10b);
  the consequence, Swan e767562f67f501309265 (the 2021 signing upgrade, four years). Every pick and the alternate passed
  the free rules in its role (17:44 ET); BTC Sessions 75b26f46 as an opener was refused (no_bitcoin).
- THE BLIND CLIPS-ALONE VERDICT, PAID FIRST (17:46 ET; package.medley, the driver's own call through the build's router
  and the day's ledger; xai:grok-4.20-0309-reasoning, the calibrated bar, clip floor 3; $0.007542): candidate A PASSED at
  the first ask: through-line "Bitcoin relies on distinct mathematical foundations unlike RSA in banks, with protocol
  upgrades requiring years of debate."; clip 1 5, clip 2 4, clip 3 4; "hook -> clip_01" followable ("directly contrasts
  bank vs Bitcoin math after hook's hacking concern"), "clip_01 -> clip_02" followable ("explains Bitcoin's prime-based
  security after stating it's unlike banks"), "clip_02 -> clip_03" NOT followable ("abrupt shift from primes explanation
  to 2021 signing upgrade with no referent"). Candidates B and C were not asked. The run's own ask is the same prompt:
  the router serves this recorded reply.
- The manifest (docs/m1/MANIFEST_TODAY.json, 81fae534f985e5dc; the page docs/m1/MANIFEST_TODAY.md): the one host line at
  the flagged join, after clip 2: "Bitcoin can change how it signs, but it changes slowly." (rewrite: "Bitcoin has
  changed the way it signs before, and slowly."); the closing line "Breaking a bank's encryption is not breaking
  Bitcoin, and changing how Bitcoin signs takes years of debate." and two rewrites; title "Bank encryption, Bitcoin's
  math, and slow upgrades". Free checks: every spec resolves to its exact words; house style clean; every combination
  67.24-67.31 s with any closing line (59.4-59.5 s flagged without). The real driver offline (network blocked) accepted
  it and asked the lock for exactly its four segments; nothing paid.
- The footage: the opener's new window (Fq2yso3VB7I 19.64-24.50) downloaded through the release's own prefetch (37 s,
  picture and sound) and seeded into the lock's cache; the other windows were already there.
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 180 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: the new line-up, passed by the blind clips-alone verdict; continue without waiting" --telegram

## Build 180 and the line-up D (17:59 ET)
- Build 180 (17:51:51 ET; START 68614): every clip after the opener passed step A and the out edge; the lock answered
  all four (the opener no_difference; Livera adopt_spoken: "Mersain"/"Mersane" are "Mersenne" in the audio; Swan
  reused); STOP HARD_REJECTED at clips: "hook: no alternate left; hook: FAIL {"step_a_first": {"backend":
  "xai:grok-4.20-0309-reasoning", "fails": ["NOT_OWN_SINCERE"]}}": the question opener ("If AI is improving AI, how do we
  know ...") is a rhetorical hypothetical, not the speaker's own claim (the owner asked for own claims, no
  hypotheticals: the editor's miss). Spend: build 180 added $0.0666; today $0.4742 after it.
- The line-up D (free, then the clips-alone verdict second of three; 17:56 ET, $0.008621): Simply Bitcoin 31185916
  (the claim; passed step A, the lock and the hook bar as build 178's opener alternate), Stephan Livera 842e687c (the
  reason; alternates eb89edd7, c9d40eae), Swan e767562f (the consequence). PASSED: through-line "Bitcoin's security depends on specific mathematics unlike RSA and has been updated with new transaction signing methods.";
  clip 1 5, clip 2 3; "hook -> clip_01" followable ("Hook mentions Bitcoin's distinct math security; clip explains Mersenne primes basis."); "clip_01 -> clip_02"
  NOT followable ("Jumps from prime number explanation to unrelated 2021 signing upgrade timeline."): the manifest's one host line plays there, "Bitcoin can change how it signs, but it changes slowly."
- Manifest ced0b758e8bd155f (the page docs/m1/MANIFEST_TODAY.md): free checks clean, 62.38-67.45 s with any closing
  line. Candidate C was not asked.
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 181 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "the execution owner under PBX's order of 2 Dec 15:53 ET: line-up D, passed by the blind clips-alone verdict; continue without waiting" --telegram

## Build 181 and the supply answer (18:04 ET)
- Build 181 (17:59:37 ET; START 68615, END 68616): line-up D; every clip after the opener passed; the lock answered all
  three from earlier today; STOP HARD_REJECTED at "step A, second family": "hook: no alternate left; hook:
  ['NOT_OWN_SINCERE']": Simply Bitcoin's "If someone broke the math under RSA, that's your credit card and that's your
  bank, not your Bitcoin." is a conditional, refused by the second family (the first had passed it in build 178; the
  second was never asked before). Build 181 added $0.0207.
- THE THREE BLIND CLIPS-ALONE VERDICTS (package.medley, paid first, xai:grok-4.20-0309-reasoning, the calibrated bar,
  clip floor 3), in the checker's own words:
  - A (17:46 ET, $0.007542): BTC Sessions a52e1aa9 (question) / Simply Bitcoin 31185916 / Stephan Livera 842e687c / Swan
    e767562f: PASSED: through-line "Bitcoin relies on distinct mathematical foundations unlike RSA in banks, with protocol upgrades requiring years of debate."; clips {"clip_01": 5, "clip_02": 4, "clip_03": 4}; joins hook -> clip_01: followable ("directly contrasts bank vs Bitcoin math after hook's hacking concern"); clip_01 -> clip_02: followable ("explains Bitcoin's prime-based security after stating it's unlike banks"); clip_02 -> clip_03: NOT followable ("abrupt shift from primes explanation to 2021 signing upgrade with no referent"). Its opener was then refused by step A (build 180: NOT_OWN_SINCERE, a rhetorical question).
  - D (17:56 ET, $0.008621): Simply Bitcoin 31185916 / Stephan Livera 842e687c / Swan e767562f: PASSED: through-line "Bitcoin's security depends on specific mathematics unlike RSA and has been updated with new transaction signing methods."; clips {"clip_01": 5, "clip_02": 3}; joins hook -> clip_01: followable ("Hook mentions Bitcoin's distinct math security; clip explains Mersenne primes basis."); clip_01 -> clip_02: NOT followable ("Jumps from prime number explanation to unrelated 2021 signing upgrade timeline."). Its
    opener was then refused by step A's second family (build 181: NOT_OWN_SINCERE, a conditional).
  - F (18:03 ET, $0.007197): Simply Bitcoin 0bfe80ed (an own claim that passed both families, the hook bar and the lock in
    build 179) / Stephan Livera 842e687c (the lock's spoken words) / Swan e767562f: FAILED: through-line "none"; clips {"clip_01": 1, "clip_02": 1}; joins hook -> clip_01: NOT followable ("Hook ends on price action and AI encryption story; clip jumps to unrelated Mersenne prime math with no referent"); clip_01 -> clip_02: NOT followable ("Prime number explanation does not connect to or set up 2021 signing upgrade discussion").
- THE SUPPLY ANSWER: the encryption story's clips carry one argument only behind a conditional or a question; the one
  opener of the story that is the speaker's own unconditional claim (0bfe80ed: the selling came before the story) does
  not lead into the rest; the sell-off argument has no third channel that passes the free rules (its "But" / "And"
  clips need the stand-alone scorer's verdict, which holds none for them; BTC Sessions' 4d03cab5 is time-sensitive and
  past 24 h). Not a component failure: every component held on every build today (downloads, lock, step A, out edge,
  vision, hook bar, the clips-alone verdict).
- SPEND (/home/ultron/pp_spend/SPEND_D20261201.json): $0.502063 spent, $0.000000 held, of $5.00; nothing else paid.

## The owner's ruling (PBX, 2 Dec 18:25 ET) and build 182 (18:29 ET)
- Recorded verbatim in docs/m1/OWNER_RULES_2026-12-02.md. Implemented narrowly in m1/seal_manifest.py
  (conditional_by_ruling, applied in lineup_checks after the second family and honoured by the seal's second-family
  check): a clip the families disagree on only for its conditional form stands as the speaker's own claim, recorded PASS
  BY OWNER RULING, both raw verdicts kept. Tests (tests/m1/test_m1_ruling_1825.py): build 181's two real verdicts on the
  opener (grok own_sincere; gemini-2.5-pro "conditional", the condition inside, certain, no retraction) stand by the
  ruling; the driver seals such a clip with both verdicts on the record; 11 cases outside the line (a rhetorical
  question, an unasserted "suppose", the views hypothetical / quoting / sarcastic / ad_read, both families failing,
  another code, a condition outside the clip, no conclusion, not certain) stay refused. tests/m1: 66 passed.
- Line-up D as written (manifest 3b8f4d269a7b7e22): Simply Bitcoin 3118591607b0b5f94036; Stephan Livera 842e687c887fa8bdcfb4 (the
  lock's spoken words, "Mersenne"); the owner's voice after clip 1: "Bitcoin can change how it signs, but it changes
  slowly."; Swan e767562f67f501309265; the closing line, first choice: "A scary headline travels in a day, while a change
  to Bitcoin takes years of patient argument." (rewrites as listed; none passing = no closing line, flagged). House
  style clean; 62.38 s with the closing line.
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 182 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 18:25 ET: run line-up D now and deliver" --telegram

## Build 182 and the fix (18:37 ET)
- Build 182 (18:29:32 ET; START 68618, END 68619): the owner's ruling held ("hook: PASS BY OWNER RULING ...: xai:grok
  own_sincere, google:gemini-2.5-pro 'conditional' ..."); every clip and the clips-alone verdict passed; the closing line
  passed its value check; STOP HARD_REJECTED at lines: "fidelity of the title / caption: [{'slot': 'title', 'rule':
  'VERDICT_NO', 'detail': \"The video's title references bank encryption, Bitcoin's math, and slow upgrades as its
  topics\"}]": a real accuracy point: no clip says "encryption" (the opener says "the math under RSA ... your bank").
  Build 182 added $0.0540; today $0.5561.
- The fix (the editor's text only): title "Breaking RSA is not breaking Bitcoin"; caption "breaking the math under rsa
  hits your bank, not your bitcoin. bitcoin can change how it signs, but it took years last time." (both in the clips'
  own words; house style clean); manifest 39d74971a1c43af0. Nothing else changed.
- The m1 campaign's attempt cap: the old campaign's 7 (one a day for seven days) is reached by build 182; raised to 10 for
  m1 (m1/launch.py M1_MAX_ATTEMPTS: PBX 18:25 ET "Deliver the video"; the execution owner: "the product, not a campaign",
  a failed component: isolate, fix, resume); the day's $5.00 ledger and the stop after two failures at one stage stand
  (test). tests/m1: 66 passed.
- The command: cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 183 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --owner-override "PBX 2 Dec 2026 18:25 ET: deliver the video; the title fixed after build 182's fidelity verdict" --telegram

## Build 183 (18:53 ET): SEALED; the render held at the voice; the component fixed
- Build 183 (18:37:24 ET; START 68620, END 68621): SEALED /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json
  (f1a76872c37e8db4): the opener stood by the owner's ruling (both verdicts kept); clip 1 on the lock's spoken words
  ("Mersenne"); the owner's voice after clip 1: "Bitcoin can change how it signs, but it changes slowly."; no closing line
  (all three tries failed the value check: "The line summarizes the ideas from clips 1 and 3 without adding new
  information or avoiding restatement."), flagged; the estimate 54.58 s, flagged short (the owner's 2 Dec rule); review
  flags: "This video runs 55 seconds, shorter than usual." / "No closing line: our writers did not produce one that adds
  value."; ages at seal 24.87 / 30.02 / 32.06 h. The build added $0.0982.
- The render (pp-m1-release 4acf8803d, its namespace): "READY (pin only) f1a76872c37e8db4 title='Breaking RSA is not
  breaking Bitcoin' intro='None' bridges after [1] formats=['16x9', '9x16'] window=48h"; preflight all PASS (GPU0,
  ElevenLabs 362,082 characters, Telegram, disk 291 GB); stages env, pinned (the footage), review, validate (R4's runtime
  soft, flagged by the sealed row), cut (all three ACCEPT; every out edge complete), sentence_law (PASS), then voice: HOLD:
  "voice: CeilingRefused: the spend ledger is STOPPED (a production build or render is running (pid 2867548: bash
  scripts/pulse_check_run.sh --pinned /home/ultron/pp_m1_out/seal_20261202T233731Z/MOMENTS_PIN_M1.json --foreground
  --no-telegram) ...". run_fresh exit 3 (262.4 s); not delivered; nothing more spent.
- THE CAUSE: the spend guard (spend_ceiling.ours, one module, byte-identical in every tree and with pp-lean) counts a
  build or render as the launcher's own only when an ancestor's command line names lean_ops.py; m1/launch.py runs lean_ops
  in its own process, so its render read as production and the guard stopped the day's ledger (23:48:52Z). No earlier
  m1 build reached the render.
- THE FIX (pp-m1, m1/launch.py detach_argv): the detached run carries --lean-ops <tests/package/lean/lean_ops.py>
  (it does run lean_ops); spend_ceiling.py untouched (an edit there broke the one-module test against pp-lean; reverted).
  Test; proven live in the render namespace: spend_ceiling.ours(own pid) True with the mark, False without; no production
  running. tests/m1: 67 passed; the release's spend suites: 8 passed.
- TODAY'S LEDGER (SPEND_D20261201.json): $0.654301 spent, $0 held, STOPPED by that false reading (clearing a stop is the
  owner's step). The resume: build 184 at 21:11 ET, the 2 Dec spend day's own attempt on its fresh ledger, the same $5.00
  rule (the owner: "Mind the spend-day boundary at 21:10 ET (same $5 rule on the next day's ledger if the run crosses
  it)"); the 48 h window holds (the oldest clip about 34.6 h then); every paid answer recorded is reused.
- The command (21:11 ET): cd /home/ultron/worktrees/pp-m1 && python3 -B m1/launch.py run --build-no 184 --manifest docs/m1/MANIFEST_TODAY.json --window-h 48 --deadline-s 7200 --ceiling-usd 5.00 --telegram
