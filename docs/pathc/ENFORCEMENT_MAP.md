# STEP 5: ENFORCEMENT MAP for path C (29 Nov 2026)

**Classes:**
- **OPENER:** the first clip only.
- **SUPPORT:** every other clip.
- **PACKAGE:** the whole plan, its lines and its runtime.
- **RENDER:** the existing renderer, unchanged, which path C hands its package to.
- **MONEY:** spend.
- **HEURISTIC:** a deterministic backstop to a model check, never the only guard.

**Where each rule is enforced:**
- Path C code is in `pathc/`, as file:function.
- RENDER rows are enforced by the renderer's own stages (`pipeline/run_fresh.py`, `release_auth.py`, `gates.py`,
  `segment_v1/qa_gates.py`) when it runs. Path C never skips them: it hands over through `pathc/handoff.py:check`.

**Tests:**
- `tests/pathc/test_pathc.py` (TP), `test_live_seams.py` (LS), `test_fetch.py` (TF);
- `tests/package/test_overshoot.py` (TO), `test_lean_controls.py` (TC), `test_ceiling.py`;
- the renderer's own tests in `pipeline/test_*.py`.

**"Live: seams"** means the live verifier's binding to the existing module is proven with that module stubbed (LS), not
exercised live in this assignment.

## A. The order's hard editorial rules (never weakened)

| rule | class | path C enforcement | proof |
|---|---|---|---|
| Words in the cut match the audio | SUPPORT + OPENER, RENDER | `verify.Live._second_listen` (transcript_truth.verify_segment); `verify.Live.lock` (lock_precheck.check, one request per line-up); RENDER G18 word-for-word, G3b, L-k canon | LS TheClipSeams (a refused second listen FAILs; no answer is UNMEASURED); LS lock seam; pipeline/test_word_diff.py, test_g3b_majority.py |
| A meaning-changing word swap holds the clip | RENDER (lock) | lock_precheck.decide (item 7: meaning_swaps -> hold); `verify.Live.lock` maps hold -> FAIL | tests/package/test_lock_precheck.py; LS lock seam (verdicts other than pass/error FAIL) |
| No clip ends mid-sentence | SUPPORT + OPENER | `plan.snap` (whole sentences; > 3 words from an edge = MID_SENTENCE; window edges; UNFINISHED); RENDER G16 | TP test_7 (snapped or rejected, never covered by a line) |
| No clip ends mid-thought | SUPPORT + OPENER | `verify.Live._out_edge` (out_edge.ask, recover); `verify.Recorded._out_edge`; a bridge never rescues a failed edge (`build._assemble`: clips verified before any line; V_AFTER_QUESTION) | LS TheClipSeams (out-edge FAIL / UNMEASURED); TP test_7 |
| Sponsor words in a clip, or a clip cut from an ad read, refuse (visible sponsor graphics do not) | SUPPORT + OPENER; HEURISTIC | step A `context_integrity.a_failures` -> AD_READ, via `verify.*._context`; `checks.clip_rules` C_SPONSOR (lexicon backstop); visual_pin's sponsor_graphics stays information (ruling 161) | TP test_age_reuse_sponsor_attribution; tests/package/test_ruling_137.py (AD_READ is hard, never soft) |
| Three channels | PACKAGE | `checks.package_rules` P_CHANNELS; `pool.pick_story` (>= 3 channels or NO_ELIGIBLE_STORY) | TP test_three_channels_thirty_seconds_and_the_runtime_with_every_line; P3 |
| At least 30 s of source clips | PACKAGE | `checks.package_rules` P_CLIPS_S; `pool.pick_story` (>= 30 s) | TP (same test) |
| Source at most 12 h old at build time | SUPPORT + OPENER | `checks.clip_rules` C_AGE; `pool.fresh`; equal to `package_pin.WINDOW_H` (tested) | TP test_age_reuse_sponsor_attribution, test_the_age_window_is_the_builders |
| Never reused | SUPPORT + OPENER | `checks.clip_rules` C_REUSE and `pool.delivered_overlap` against the pool's delivered spans; an unreadable span blocks | TP test_age_reuse_sponsor_attribution |
| The closing line passes fidelity AND value from a family other than its writer's, or there is no line; it never names channels | PACKAGE | `build._assemble` step E (attempt always, `CLOSING_REPAIRS` = 2, else `NO_LINE_FLAG`); `checks.line_rules` V_NAMES_CHANNEL, V_ONE_SENTENCE, V_WORDS, V_UNSUPPORTED_NUMBER; `verifier.line(..., writer_family)` | TP test_9 (no line, flagged, 1 + 2 attempts); TP test_6. **See B1**: the live line check is not bound, so live it fails closed (no line) |
| Unanswered hard checks fail closed; pending is never a pass | all | `verify.combine` (PASS only when all PASS); `verify.NoCalls`; UNMEASURED -> INDETERMINATE (`build.classify`) | TP test_10; LS test_no_answer_anywhere_is_never_a_pass |
| A host reading someone else's words needs attribution or is refused | SUPPORT + OPENER; HEURISTIC | step A NOT_OWN_SINCERE from TWO families (`verify.*._context`); `checks.clip_rules` C_ATTRIBUTION (reading words with no named author) | TP test_age_reuse_sponsor_attribution; LS test_answered_refusals_fail. Found (PROOFS P1): one family alone called the flagged post-read own_sincere |

## B. The order's path C contract

| rule | class | enforcement | proof |
|---|---|---|---|
| ONE story from the existing grouping; thin pool or none = NO_ELIGIBLE_STORY | PACKAGE | `pool.read_stories` (package.read_stories / in_pool_ids), `pool.pick_story` | P3; TP outcome line |
| The director returns a schema-validated plan; clips ONLY by source + word range; anything invented / unresolvable / malformed / unknown is a plan failure | PACKAGE | `director.validate` (strict, law L-l); `plan.resolve` (UNKNOWN_SOURCE, OUT_OF_SOURCE, MALFORMED, NO_TIMING) | TP test_every_defect_is_a_plan_failure, test_harmless_variations_are_accepted; P2 |
| Software resolves words to cut points (sentence-snapped) and computes timing | PACKAGE | `plan.snap`, `plan.resolve` (law 14c OUT = next word - 60 ms) | TP test_7 |
| Plan-quality gate before any verification | PACKAGE | `build._assemble` step A (`rec["gate"]`); a director plan failure is INDETERMINATE | TP TheFixture; P2 |
| Local model first; the paid director only as fallback (not called here) | MONEY | `build.main` (LocalDirector, then PaidDirector, which refuses unless `--allow-paid-director`) | TP test_the_paid_director_is_wired_but_never_called_here |
| Local model only under GPU owner and lease checks; ingestion not disturbed | MONEY / GPU | `local_model.LocalModel.session` (gpu0.lease wait 0, LocalLLM.start GPU0-only, swap_to, placement, release_all) | TP test_the_local_model_answers_only_inside_its_session; P2 evidence |
| Transitions: DIRECT / OPTIONAL_BRIDGE / REQUIRED_BRIDGE; no classifier model | PACKAGE | `transitions.decide`; the state is the plan's | TP test_1, test_1b, test_2, test_3, test_4, test_5 |
| A required bridge never silently disappears | PACKAGE, RENDER | `handoff.check` (EDL position, measured voice, or a verified straight cut after a recorded repair); `transitions.decide` never DIRECT for a failed REQUIRED | TP test_12 (MUST-FAIL) |
| VO supported, never disguising a defect, never misrepresenting, no invented agreement, no unrelated join | PACKAGE; HEURISTIC + model | `checks.line_rules` (V_UNSUPPORTED_NUMBER, V_AGREEMENT, V_CONTINUES, V_SPEAKER_VOICE, V_HOUSE_STYLE, V_NAMES_CHANNEL); V_AFTER_QUESTION; the package check's "supported" and "coherence"; `verifier.line` | TP test_6, test_7 |
| Minimum VO; R4 one line per change of channel (the closing line counts) | PACKAGE | `build._assemble` (R4 room: REQUIRED, then the closing line, then OPTIONAL); `checks.r4_share` (renderer R4 25 %) | TP test_2, test_4 |
| Finished video 30-45 s INCLUDING all VO, measured duration when audio exists | PACKAGE | `checks.runtime_of` (measured or estimated per line), P_RUNTIME; step F drops an optional line over budget only when its straight cut is verified | TP test_8. QUESTION in STATUS: the brand outro tag is not counted |
| Opener-only rules: hook bar, keyword, opening word | OPENER | `checks.clip_rules` O_KEYWORD (stand_alone.BITCOIN), O_OPENING_WORD (stand_alone.opener "hook"), O_STATEMENT (R1); the hook bar via `verify.Recorded._hook_bar` (calibrated bar, ruling 115) | TP test_opener_rules_apply_to_the_opener_only. Live: the hook rating is not bound (B2) |
| Verification of the plan's clips only: second listen, context by 2 families, out-edge, lock; then ONE package check | SUPPORT + OPENER, PACKAGE | `verify.Live.clip` / `lock` / `package` (PACKAGE_CHECK, strict `parse_package`, off the writer's family) | LS (all six) |
| Repair from alternates, re-checking that clip and the package; 2 rounds shared; then abstain; every rejected clip logged with its reason | PACKAGE | `build._assemble` (`advance`, `spend`, `reject`; `ROUNDS` = 2) | TP test_10, test_5 |
| One outcome line in the existing format | PACKAGE | `build.outcome_line` + outcomes.write_once | TP test_one_line_in_the_existing_format |
| Path C's own downloader by explicit path; a source not whole is refused | SUPPORT + OPENER | `fetch.ytdlp`, `fetch.shim_dir`, `fetch.FORMAT` (no HLS), `media_check.validate` | TF (15) |

## C. PIPELINE_LAWS.md, every section

Rows marked **OUT OF SCOPE** belong to the legacy `video_pipeline_v3` daily episode (8-15 min, dual host, grading
loop, avatar). Path C makes the Pulse Check segment that LAW 24-28 govern. QUESTION in STATUS: does the owner agree
these are out of scope?

| law | class | enforcement for path C | proof |
|---|---|---|---|
| Pixel zones, colour palette, preserved elements, watermark | RENDER | render16 / render_vertical brand layers; G2 watermark (MONITORING) | P1 contact sheets; pipeline/test_safe_frame_colour.py |
| Audio targets (-14 LUFS ±1, true peak <= -2 dBTP, 48 kHz, 192k) | RENDER | G5_tech (REQUIRED) | pipeline/test_dec1_calibration.py |
| TTS voices and speed (Eryn / PBX), the voice lock (HmUVvDlHsEz0m3eUGLgu), solo host | RENDER | run_fresh.stage_voice (HOLD unless the v2f voice / model) | pipeline tests of stage_voice. **CONFLICT, recorded, not resolved:** the approved 13 Nov render used voice cbQ4bUP6OYwI7yEUTYaM (eleven_v4, "matches_v2f_voice") while LAW: VOICE LOCK names HmUVvDlHsEz0m3eUGLgu; path C changes neither |
| FFmpeg timeouts; concat rules; AV sync diagnosis | RENDER | render16 / render_vertical / gates G14 | pipeline/test_g14_g15.py, test_g14_sampling.py |
| Timing spec (episode 8-15 min); production rules (debug overlays, cold open) | OUT OF SCOPE (v3) / RENDER | the segment renderer has no debug overlay; cold open = the opener | - |
| LAW 14c OUT point | SUPPORT + OPENER, RENDER | `plan.resolve` (next word - 60 ms); RENDER sentence_law / G3b final-700 ms check | TP test_7; pipeline/test_g3b_majority.py |
| Audio mix; host default; TTS fallback banned (never silence) | RENDER; PACKAGE | renderer mix; path C never invents a voice: TTS failure omits an optional line or repairs or abstains a required one | TP test_9 |
| Gemini grading, two-pass grading, critical failure gating, 10 consecutive A, render-improvement loop | OUT OF SCOPE (v3 grading loop) | - | - |
| Preflight mandatory | RENDER, MONEY | run_fresh preflight; lean_ops.preconditions | tests/package/test_lean_ops.py ThePreflight |
| JSON retry (3 attempts, repair) | PACKAGE | `director.LocalDirector.plan` (2 attempts, strict; never repaired into a pass) | TP director contract. Deliberate difference: no free-text repair of a reply (L-l) |
| yt-dlp cookies; clip archive fallback | SUPPORT | **NOT enforced** on path C's own fetch: it uses no cookies, because yt-dlp writes back into the file it is given, and has no archive fallback | **BLOCKED item B3** |
| Clip minimum (3 clips from 2 channels) | PACKAGE | superseded by this order's 3 channels (P_CHANNELS) | TP |
| Episode schedule, avatar uptime, Oracle tests, session discipline | OUT OF SCOPE | - | - |
| GPU isolation (cuda:0 pipeline only) | MONEY / GPU | gpu0.lease and require; LocalLLM GPU0-only; P1 under the GPU0 lease | TP local model test; P1 / P2 evidence (GPU0 18 MiB after) |
| Freeze frames at source | RENDER | clip prerender; freezedetect gates | pipeline tests |
| Cross-LLM audit before any code change | PROCESS | **NOT DONE**: paid models are forbidden in this assignment | **BLOCKED item B4** (before any merge) |
| QWEN FIRST (cost law: local first) | MONEY | local director first; the paid director only as fallback, refused here | TP paid-director test |
| Anti-hallucination in audits | PROCESS | the director prompt: "Never guess" | prompt text (`director.prompt`) |
| Content lock (iterate on assembly) | RENDER | path C freezes a plan per build; the renderer re-runs from it | - |
| G-1..G-6 (900 s cap, true peak, noise banned, PBX sole host, grade target, grading mandatory) | OUT OF SCOPE (v3 episodes) / RENDER (true peak via G5) | G5 | pipeline/test_dec1_calibration.py |
| LAW 15 VO pre-roll 1.0 s | RENDER, PACKAGE | renderer (G6); `checks.vo_seconds` counts it | TP runtime tests |
| LAW 17 QA gates mandatory | RENDER | run_fresh.stage_gates + release_auth (L-j) | pipeline/test_release_auth.py |
| LAW 18 / 19 / 21 / 23 / 28 vertical layout, face count, stage budgets, parity, letterbox | RENDER | stage_layout, render_vertical, G4s, G8-G12, G14 audio offset | pipeline/test_vertical_layout.py and others |
| LAW 20 gate thresholds are law constants | RENDER | the gates (unchanged by path C) | pipeline tests |
| LAW 22 the EDL is the single source of truth | RENDER, PACKAGE | `handoff.edl` writes the EDL; the renderer reads cut points only from it | TP test_11 |
| LAW 24 parameterised pipeline | RENDER | the renderer unchanged; path C adds `pathc/` only | - |
| LAW 25 R1-R8 EDL rules | PACKAGE, RENDER | `handoff.check` runs edl_rules.validate_edl (R1-R6, R8; R7 / R9 / R10 when given tables and transcripts); R1 = O_STATEMENT; R3 = V_AFTER_QUESTION; R4 = `checks.r4_share` and the R4 room; R5 = C_LENGTH | TP test_11 |
| LAW 26 L-a sign-off names all | RENDER, PACKAGE | `checks.signoff_text` (every channel in play order); run_fresh.stage_voice and G20 | pipeline/test_g20_signoff.py |
| L-b edge words whole, L-c dissent | RENDER | sentence_law.edge_fades, G17c; stage_gates | pipeline/test_edge_words.py |
| L-d protected preview, L-e punctuated before read | RENDER, PACKAGE | regression step 6; path C reads only `whisper_words_punct` window records (ledger_build.window_source checks law L-e) | pipeline/test_punct_word_pass.py |
| L-f channels first, L-i the claim is the event | PACKAGE | path C's story comes from the receipts session's grouping, built from the channels' statements | - |
| L-g written forms, L-h text read as spoken, L-k one canonical form | SUPPORT + OPENER, RENDER | eligibility.spoken (transcript_store.read_text) for every clip text; canon in the renderer's checks; P1 located words with read_text + canon | pipeline/test_canon.py, test_caption_entities.py |
| L-j release authorised on these bytes | RENDER | release_auth; path C delivers nothing itself | pipeline/test_release_auth.py, test_telegram_delivery.py |
| L-l a model reply counts only whole | PACKAGE | `director.validate`, `verify.parse_package` | TP director contract; LS package seam |
| LAW 27 commentary must earn its place | PACKAGE | minimum VO (the director's rules), REQUIRED / OPTIONAL states, the value check on the closing line | TP |
| LAW 26 (never rationalise a failed gate) | all | an UNMEASURED or FAIL is never turned into a pass anywhere in `pathc/` | TP test_10; LS |

## D. The Definition of Done gate inventory

Every REQUIRED row is the renderer's, and runs unchanged when the renderer runs:
- G3b, G3c, G4s, G5, G8, G9, outro_locked;
- G12, G14 (16:9), G14 audio offset (9:16), G15, G16, G17, G18, G19, G20;
- V1, vertical_silent_fallback.

Their must-fail fixtures are those listed in the DoD (pipeline/test_*.py). Path C adds none and removes none. The MONITORING rows stay
monitoring. The DoD's "Rule → check → proof" table (sentence edges, locks, edge timing, credits, transitions,
layout, 1080p, word-for-word, "the finished video LOOKS right") is the renderer's and is unchanged.

## E. Money (STEP 6)

| rule | enforcement | proof |
|---|---|---|
| One attempt a spend day, claimed atomically before any paid call; a second start refused even after the first exits | `controls.claim` (O_CREAT / O_EXCL), called in `lean_ops.run` before `start` | TC TheDailyAttempt; TC test_live_the_attempt_is_claimed_before_start_and_a_second_start_is_refused |
| Campaign: at most 7 attempts, $10.50 of ceilings, a stop after 2 consecutive failures at one stage | `controls.why_not`, `controls.close` | TC TheCampaign |
| Overshoot: book only if <= 15 %, <= $0.03, run <= $0.10 and the completion reserve still fits; flag and raise that back-end; never clear a stop | `overshoot.decide` + providers.Router._settle (ceiling mode, PP_OVERSHOOT_POLICY=1 from lean_ops.env_builder) | TO (11: each branch, through the router) |
| Start and end messages through the existing channel; a dry run sends one TEST pair; nothing else sends | `controls.start_message` / `end_message` / `send` (refused without lean_ops main's --telegram / --telegram-test) | TC TheMessages (MUST-FAIL: no opt-in reaches no channel); the dry run's TEST pair, Telegram 68509 / 68510 |
| The day's ceiling, one paid call in flight, the input bound | spend_ceiling + providers (unchanged) | tests/package/test_ceiling.py |

## BLOCKED items (a binding rule with no enforcement point on path C)

1. **B1: the live closing-line and bridge checks are not bound.** `verify.Live.line` always answers UNMEASURED: the
   bindings to `vo_fidelity.check` and `package.takeaway_value` are not written. Live, path C would play no host
   line: fail closed. The rule is never weakened, but path C cannot narrate until they are bound and tested.
2. **B2: the live hook rating is not bound.** `verify.Live.clip` answers the opener's hook bar UNMEASURED. Live, path C
   can open with no clip until it is bound.
3. **B3: yt-dlp cookies and the clip-archive fallback** (PIPELINE_LAWS) are not used by path C's own fetch.
4. **B4: the 2-cycle cross-LLM audit** (CROSS_LLM_AUDIT_LAW, PIPELINE_LAWS) has not run: no paid model is allowed in
   this assignment. It is owed before any merge.
5. **B5: path C has no live pool builder.** `pathc.build` reads a recorded inputs.json; a live build needs
   `ledger_build.build_inputs` (as proof_ledger does) and its live verifier wired into `lean_ops`' build stage. Not
   done: no live build is authorized.
