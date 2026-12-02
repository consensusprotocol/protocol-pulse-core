STEP 7: THE ONE LIVE RUN (build 176) launching at 15:21 ET: manifest 5590caf728d130d3 (as amended by the execution owner), window 48 h, deadline 7200 s, ceiling $1.50, Telegram START and END; result pending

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
