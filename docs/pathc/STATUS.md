STEP 4: IN PROGRESS (proofs P1-P3 on recorded material; STEP 3 code and tests committed)

# pp-pathc status log (newest last; all times ET)
Line 1 is the one-line state. Nothing below it is the state.

- 2026-11-29 14:11 ET STEP 0: worktree /home/ultron/worktrees/pp-pathc, branch pp-pathc, cut from pp-lean f6bb036c0 with
  `git -C /home/ultron/worktrees/pp-lean worktree add -b pp-pathc ...` (clean checkout; none of pp-lean's uncommitted
  run files carried).
- STEP 0 DONE: execution test tests/pathc/test_status_line.py, 2 passed; committed locally 913f4721f.
- QUESTION: CROSS_LLM_AUDIT_LAW.md requires a 2-cycle Gemini + GPT + Grok audit before any merge, and this assignment
  forbids every paid call. Reading taken: pp-pathc is never merged under this assignment, and that audit is owed
  before any merge.
- 2026-11-29 14:47 ET STEP 1 DONE. Cause: the FORMAT REQUEST, not the downloader version. The first cut's and cut2's requests
  select itag 616 (a "Premium" VP9 stream offered only over HLS). A section download of it gives 0 video packets, and
  yt-dlp still exits 0 with an audio-only mp4. Both downloaders (system 2026.08.19, private 2026.10.21) select it and
  fail identically; cut3's request selects 137+140 and is whole on both. The renderer's own fetch
  (select_passages._download_window, PIPELINE_LAWS section 4) and visual_pin.fetch + sheet are whole on ohVQyjeedyc,
  l4GRgbXyQJU and 0EemGc9ml5o with both downloaders (picture, sound, duration, timestamps measured).
  Fix: pathc/fetch.py runs path C's own pinned downloader by explicit path (.venv/bin/yt-dlp 2026.10.21), with an
  HLS-free request, and refuses any file that pathc/media_check.py does not find whole. Report:
  docs/pathc/STEP1_SOURCE_PICTURE.md. Evidence: /home/ultron/pp_pathc_out/step1/.
- QUESTION: the order calls visual_pin.py FORMAT "the renderer's own fetch path". In the code, the renderer (run_fresh
  --pinned -> pinned.prepare:278) fetches with select_passages._download_window, and visual_pin.fetch is the
  builder's contact-sheet fetch. Reading taken: both were run through their own code.
- 2026-11-29 14:58 ET STEP 2 DONE. The baseline is run pinned_20261113_211048 (pin 0c68b589, release 3395c61fa, built by
  pp-selectid 912370bf). Replayed offline in the detached worktree pp-baseline-1113 (877409bb2), with no network and
  /home/ultron read-only. Result: REPRODUCED, every stage and verdict, $0; the seal is refused by law L-j (replayed
  verdicts are never deliverable). It failed to replay at first because the old driver reads today's adapter (rulings
  76 + 77) and today's scorer code; run 2 pins both to their 13 Nov versions. UNRESOLVED: the code fingerprint.
  UNMEASURED: the render, and the re-seal. The main difference from today: all three approved clips were 21.6-67.6 h
  old at the build, and today's 12 h rule expires them. Report: docs/pathc/BASELINE_1113.md.
- 2026-11-29 15:26 ET STEP 3 BUILT (pathc/: pool, director, local_model, plan, checks, transitions, verify, build, handoff).
  Tests tests/pathc: test_pathc.py (the order's 12 behaviours, the director contract, the deterministic checks, the
  outcome line) and test_live_seams.py, with sockets blocked; 48 passed.
- QUESTION: does "finished video 30-45 s INCLUDING all VO" count the fixed brand outro tag? The 13 Nov video is
  62.96 s, of which about 8.7 s is outro. Reading taken: every clip and every host line (bridges, the closing line, the
  sign-off), each with its 1.0 s pre-roll, count; the fixed outro tag does not.
- FINDING (enforced, not changed): the renderer's R4 allows one host line per change of channel between the
  supporting clips, and the closing line counts as one (edl_rules.rule_r4; the pin contract pinned.moments_vo plays
  no line between the opener and the first supporting clip). Add R5 (every clip 8-25 s) and 30-45 s including the
  sign-off: an opener and two supporting clips have room for ONE host line besides the sign-off. Path C gives that
  room to a REQUIRED bridge first, then the closing line (flagged "No closing line: the one host line this video has
  room for was needed for context."). An OPTIONAL line yields first, and only once its straight cut is verified.
