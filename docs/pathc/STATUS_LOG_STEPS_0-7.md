# pp-pathc status log, steps 0-7 (moved verbatim out of STATUS.md at the end of STEP 8; its last line 1 was:
# STEP 8: LIVE RUN build 174 launched 17:57 ET (path C at 1437949f4; story "Miners quit bitcoin for AI as hash rate falls", 2 channels, 12 h window; deadline 7200 s, ceiling $1.50))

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
- 2026-11-29 16:11 ET INCIDENT (my error, disclosed): the first version of the launcher's start and end messages
  (tests/package/lean/controls.send) sent through the real delivery channel whenever no stub sender was given.
  tests/package/test_lean_ops.py builds live launchers without a stub, and that file has no socket guard. During my
  three runs of it (about 15:57-16:02 ET), up to about 30 UNMARKED messages may therefore have gone to the approval
  chat: "PULSE CHECK build 172: STARTED ..." and "PULSE CHECK build 172: <outcome> ...", none of them a real build. I
  cannot confirm which were delivered: the harness logs were temporary, and every precondition for delivery held. They
  should be disregarded. FIXED: controls.send refuses (NotOptedIn) unless lean_ops.main was given `run --telegram`
  (live) or `run --dry-run --telegram-test`. No test passes either flag, and a test proves the refusal. No message was
  deleted: that would need more calls to the channel.
- 2026-11-29 16:21 ET STEP 4 DONE (docs/pathc/PROOFS.md).
  - P1: the hand-made cut rendered by the existing renderer, 16:9 and 9:16, 45.75 s, $0. The third clip is replaced
    by BTC Sessions 8536b0ee: the first pick, d99eeada, failed the renderer's edge-word check. All 4 clips' edge words
    PASS. The sign-off is a labelled placeholder tone.
  - P2: the local director FAILED the plan-quality gate on the first offline run (an invented source id, a malformed
    transition): INDETERMINATE. The paid director is wired as the fallback, refused here.
  - P3: NO_ELIGIBLE_STORY (2 channels per story).
- 2026-11-29 16:21 ET STEP 5 DONE: docs/pathc/ENFORCEMENT_MAP.md. BLOCKED items in it:
  - B1, B2: the live line and hook-rating checks are not bound, so path C fails closed there;
  - B3: cookies and the archive fallback;
  - B4: the cross-LLM audit is owed;
  - B5: no live pool builder.
  None blocks this assignment's steps.
- QUESTION: PIPELINE_LAWS' legacy v3-episode laws (8-15 min, dual host, the Gemini grading loop, the avatar) are
  classed OUT OF SCOPE for the Pulse Check segment. Reading taken: they do not bind path C. The map says so per row.
- 2026-11-29 16:21 ET STEP 6 BUILT.
  - tests/package/lean/controls.py and lean_ops.run: the attempt claimed before start, the campaign, the start and
    end messages.
  - pipeline/overshoot.py + providers._settle: the overshoot policy; lean_ops' builder environment turns it on.
  - The dry run's TEST pair was sent once: Telegram 68509 (start) and 68510 (end).
  - docs/pathc/SPEND_173.md: the $0.052116 difference is Heimdall's reported spend, which the ceiling does not count
    (UNCAPPED). DeepSeek: 503s and missed deadlines only; no identifier error is recorded.
- QUESTION: the live start and end messages need `run --telegram` on the one command; without it they are printed.
  Reading taken: an explicit flag is the only way no test can send (see the INCIDENT).
- QUESTION: "run total <= $0.10" is read as this run's booked overshoots, this one included, at most $0.10.
- 2026-11-29 16:28 ET STEP 6 DONE. Must-fail credit: 13 of 13 mutations killed (docs/pathc/MUTATIONS.md).
- 2026-11-29 16:28 ET FINAL REGRESSION: pathc/tools/suites.sh, one file at a time, each judged by its exit code, network blocked:
  60 of 60 files, 0 failing, 1,303 passed = pp-lean's 1,229 + this branch's 74 new tests
  (docs/pathc/SUITES_FINAL.txt).
- 2026-11-29 16:28 ET PUSH HELD: the credential scan (pathc/tools/credscan.py origin/pp-lean HEAD) found 0 findings in the history
  delta, but 67 in the full tree to be pushed, all inherited from pp-lean: 34 relay-token lines (CONSTITUTION.md among
  them), 23 assigned secrets (STRIPE_SETUP.md, docs/audits/*/AUDIT_PACKAGE.md, data/tweet_study/raw_tweets.json, ...),
  6 OpenAI-style keys, 2 Google keys, 1 private-key block, 1 ElevenLabs key. The order holds the push on ANY finding.
  Evidence (paths and pattern names only): /home/ultron/pp_pathc_out/CREDSCAN.txt.
  SMALLEST OWNER DECISION: allow pushing pp-pathc with these inherited findings (they are on origin already), or
  have them rotated and removed first.
- Worktrees: /home/ultron/worktrees/pp-pathc (branch pp-pathc, local only), /home/ultron/worktrees/pp-baseline-1113
  (detached at 877409bb2; read and replay only; clean). Outputs: /home/ultron/pp_pathc_out/. GPU0 left free (18 MiB,
  no lease held, no model loaded).
- 2026-11-29 17:05 ET STEP 7 started (the owner's order): the director answers only with ids from a menu software builds (8-25 s
  whole-sentence candidates, flags computed free, opener ids pre-filtered), in a fixed slot form from which software
  builds the transitions; one corrective round inside the plan step for a failed deterministic check.
