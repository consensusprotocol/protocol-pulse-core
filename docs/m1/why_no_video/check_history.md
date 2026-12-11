# Each check's history, 2 Dec 2026 to 10 Dec 2026 23:40 ET (git, read-only)

Repositories: pp-m1 (the builder, branch pp-m1, HEAD 19fc21c54) and pp-m1-release (the renderer and the lock, branch
m1-release, HEAD f43d09c6c). Every hash below is as `git log` printed it.

REFERENCE POINT. Builds 179-183 sealed on 2 Dec between 17:29:42 and 18:37:31 ET (seal_20261202T222942Z ...
seal_20261202T233731Z, window 48 h, the hand-written docs/m1/MANIFEST_TODAY.json). Build 183's seal produced the pin
that was rendered as 186/186b. The code those seals ran is pp-m1 at 61086cc80 (committed 2 Dec 18:37:23 ET).
e15bb469e (18:29:31 ET) landed between build 181 (17:59) and build 182 (18:29:41).

WHOLE-TREE COMPARISON, 61086cc80 .. HEAD:
- pipeline/ changed in only seven files: canon.py, context_integrity.py, lock_precheck.py, model_providers.json,
  package.py, providers.py and sentence_law.py (plus test_canon.py).
- An AST comparison of every UPPER-CASE constant (prompts, bars, floors, thresholds) in package.py,
  context_integrity.py, out_edge.py, visual_pin.py, stand_alone.py, hook_bar.py and lineup_bar.py finds one change only:
  STEP_A_SUPPORT and STEP_A_SUPPORT_VERSION are new. Nothing else changed.
- The opener's step-A prompt hashes to 9d43580c729b at both revisions.
- pipeline/hook_calibration.json and lineup_calibration.json were last committed on 15 Nov (da7b1160e, bfd5091d4,
  d039f4c0b), with no local edits.
- model_providers.json changed in one role only: visual_check (see 9).

## 1. Free filters (one cut in one role) and the enumerator's band
FILES
- m1/lineups.py free_why (line 484). It calls the following, all in files whose verdict code is unchanged since 2 Dec
  13:38 or earlier: PK.usable, the window at the render's clock (MARGIN_H 2.0, line 480; package_pin.window_h /
  PP_WINDOW_H), PK.time_sensitive / TIME_SENSITIVE_H, PK.ad_read_out, the hook eligibility, stand_alone.opener (the
  stand-alone hook rule), PK.no_role_on_screen and PK.no_topic.
- m1/seal_manifest.py Run.free (lines 520-551).
- The band: m1/lineups.py LO_S (line 46), LINE_60_S (42), HI_S (49), NO_LINE_S (50).

| date | commit | what changed | class |
|---|---|---|---|
| 02 Dec 13:38 | d38d8e944 | PP_WINDOW_H setting (default 12 h, max 72 h) | THRESHOLD (setting), before 179 |
| 02 Dec 13:49 | 621bfb688 | Run.free created (the driver's free rules) | RULE, in force for 179-183 |
| 02 Dec 14:20 | 2d3b0fde3 | m1/lineups.py and free_why created; band 36.7-51.5 s of clips | RULE; free_why's body unchanged since (git log -L) |
| 08 Dec 15:09 | 491c88311 | refusals on record excluded before the editor; stories' size/recency | NONE for a cut's verdict (scope of what is offered) |
| 08 Dec 19:33 | a5aed3c1f | a story this acceptance already delivered is never shown again | RULE (scope) |
| 09 Dec 22:56 | 8babf6ca1 | a recorded refusal excludes only that exact cut, role, predecessor and rule version | RULE (scope, narrower exclusions) |
| 09 Dec 23:27 | acfe08b38 | enumerator floor 36.7 s -> 30.0 s of clips (LO_S = RUNTIME_FLOOR_S - TAIL); under 36.7 s carries short_flag | THRESHOLD (wider) |
| 10 Dec 08:50-10:41 | 53e1663ef, 604afdfb3, f6eec330b, 8d1096c6b (merged e09b3e350); d19675fa0 | cross-story line-ups (RELATED_W 12.0, NEWS_DAY_H 24, CROSS_MAX 400, CROSS_ON True), placed after the one-story stories | RULE (scope added) |

On 2 Dec, PP_WINDOW_H for the seals was 48 h. The episode walks 12/24/48/72 h (WINDOWS, 0a54ec645, 3 Dec). The window
is a launch setting, not a code change.

## 2. Lock pre-check (the builder's free lookup of the lock service's filed answers)
FILES
- pp-m1 pipeline/lock_precheck.py: DECODER at line 66. Answers are read only under that decoder.
- The release's pipeline/lock_precheck.py is unchanged since 24 Nov (2f0a432f0).

| date | commit | what changed | class |
|---|---|---|---|
| 03 Dec 14:48 | 26c2e13e2 | DECODER 9326604699a7 -> e72c2b85b4c8 (follows 186b's sentence_law change) | NONE for verdicts; answers filed under the old decoder are no longer read (cache scope) |
| 08 Dec 15:09 | 491c88311 | decoder lockstep made a launch precondition | NONE-plumbing |
| 08 Dec 16:21 | d71ab03fa | production's pre-check loop tracked by its loop | NONE-plumbing |
| 08 Dec 23:05 | 8a5a4e0fe | DECODER -> fd616d39386c (canon change, see 3) | cache scope |
| 09 Dec 22:46 | 8fbd9dda9 | DECODER -> e5b24187c0e6 (canon narrowed, see 3) | cache scope |

61086cc80..HEAD changes nothing else in this file but the DECODER line.

## 3. Lock (the render's lock: pass / adopt / hold)
FILES
- The release's decoder files, CODE = select_passages.py, punctuation.py, pinned.py, sentence_law.py, canon.py,
  gpu0.py (release pipeline/lock_precheck.py:82; decoder_sha() :94).
- RULES string at :84 (rulings 17, 72, 73, 84, 103, 105, 131, 135, 139, 142, 143, 146).
- Ruling 162 lives in lock_precheck.py and owner_rules.py, both last changed 24 Nov.
- select_passages.py, punctuation.py, pinned.py and gpu0.py have no commit since 2 Dec.

| date | commit | what changed | class |
|---|---|---|---|
| 02 Dec 16:09 | 4acf8803d (release) | the lock service's window acquisition (post_live_prefetch; not a decoder file) | NONE-plumbing, before 179 |
| 02 Dec 21:19 / 22:44 / 23:39 | b6eca05bb, bf54d15f3, 31869f24c (release) = 7f3f97a7a, 0e2a0c12c, 0e91d55af (pp-m1) | sentence_law.hook_lead, hook_lead_at, lock_cut: the hook's render in point only inside the measured pause, first word kept whole; the ruling-146 fallback's clean cut. Hunks touch only those three functions (edge_plan and head_tail untouched) | RULE for the render's cut placement of the opener (186b's revision, after 183's seal); not the lock's pass/hold rules. Moves decoder_sha 9326604699a7 -> e72c2b85b4c8 |
| 08 Dec 16:17 | 75c268407 | the seal asks the lock per moment; only this run's requests served | NONE-plumbing |
| 08 Dec 21:56 | d40fd8ee4 | the screen's lock: one segment a video per request | NONE-plumbing |
| 08 Dec 22:46 | 37a4819b8 (release) / 8a5a4e0fe (pp-m1) | canon.same_words: digit-bearing pairs compared with spaces removed ('256 k1' = '256k1', '1 am' = '1am'), never two digit groups | RULE, more lenient (fewer holds) |
| 09 Dec 22:44 | f43d09c6c (release) / 8fbd9dda9 (pp-m1) | narrowed: with a digit, only a digit/letter boundary joins ('5G rates' is not '5 grates') | RULE, stricter than 8 Dec, still more lenient than 2 Dec for digit/letter splits |

Uncertain: the lock service's own process code outside the decoder files was not traced beyond post_live_prefetch.py.

## 4. Second listen and CUTTABLE (ruling 38)
FILES
- pipeline/package.py truth_for / lv2_settled (Scribe, elevenlabs_stt:scribe_v1).
- pipeline/sentence_law.py edge_plan (lines 353-395, the cuttable flags).

| date | commit | what changed | class |
|---|---|---|---|
| 08 Dec 17:29 | ad6e3f0e2 | the second listen also asked in the screen; recorded by the audio's sha so the seal's ask is served free | NONE (order and cost) |

Nothing else. package.py's second-listen code is unchanged (its only change is 114581e7e's step-A hunks). The 2 Dec
sentence_law commits did not touch edge_plan.

## 5. Step A judged alone (the opener form)
FILES
- pipeline/context_integrity.py STEP_A; package.STEP_A_VERSION = 9d43580c729b at 61086cc80 and at HEAD (computed).
- package.prescreen; role context_verdict, chain unchanged.

| date | commit | what changed | class |
|---|---|---|---|
| 08 Dec 23:00 | 114581e7e | STEP_A unchanged. New scope: a cut that fails alone only on REFERENT_OUTSIDE / CONDITION_OUTSIDE is refused as an opener only (episode.OPENER_ONLY) and may still support | NONE for the verdict (scope) |
| 09 Dec 22:56 | 8babf6ca1 | refusals keyed by exact cut, role, predecessor words, rule version | NONE (scope) |

Prompt, backend and codes are unchanged since before 2 Dec.

## 6. Step A after the predecessor (the supporting-clip form)
| date | commit | what changed | class |
|---|---|---|---|
| 08 Dec 23:00 | 114581e7e | NEW PROMPT STEP_A_SUPPORT (38cf040c1e78), made from STEP_A by three asserted replacements: the clip is asked with `<preceding>` (the previous clip's words), and a referent or condition those words give counts as inside. On 2 Dec every supporting clip was judged ALONE with STEP_A (9d43580c729b), as the opener is. Cached under its own key (store_key) | PROMPT + RULE |
| 09 Dec 20:41-20:45 | 5f82cdf03, fa74d7c4a | delivery listing of clips that passed only after their predecessor | NONE (record) |

## 7. Step A, second family (on the line-up)
FILES
- package.second_screen: prescreen with kind step_a_second, off the first verdict's vendor and family, failover chain.
- m1/seal_manifest.py lineup_checks (912-1001) and conditional_by_ruling (381-411).

| date | commit | what changed | class |
|---|---|---|---|
| 02 Dec 18:29 | e15bb469e | the owner's ruling (PBX 2 Dec 18:25 ET): a conditional refused by one family only for its form passes as the speaker's own claim | RULE (lenient); in force from build 182, not for 179-181 |
| 08 Dec 23:00 | 114581e7e | supports in the second family asked in the support form (prescreen reads m['preceding']) | PROMPT (as 6) |
| 10 Dec 02:10 | 603d2981c | a test holds it | NONE |

lineup_checks has had no other change since e15bb469e.

## 8. Out edge (ruling 162 (1))
FILES
- pipeline/out_edge.py: ROLE "out_edge" (line 36); BEFORE_N 2, AFTER_N 3 (line 37). It loads the release's
  pipeline/owner_rules.py at the release revision.
- out_edge.py last changed 24 Nov (275499e30); owner_rules.py 24 Nov (5b22d2a1a).
- The seal's call OE.pool(..., recover=False) is identical at 61086cc80 and HEAD.

| date | commit | what changed | class |
|---|---|---|---|
| 10 Dec 03:49 | 660635d0c | also asked in the screen; recorded answers reused first (key: span, rules sha, texts); edge_free recorded (orders nothing) | NONE (order and cost) |

## 9. Visual 9:16 (ruling 93)
FILES
- pipeline/visual_pin.py layout_block / hook_block / visual_for, last changed 24 Nov (0c8630c50).
- The seal's block rule (`layout_block or formats == ["16x9"]`) is identical at 61086cc80 and HEAD.
- model_providers.json roles.visual_check.chain.

| date | commit | what changed | class |
|---|---|---|---|
| 08 Dec 17:29 | ad6e3f0e2 | after xai_vision:grok-4.7, fallbacks heimdall:qwen/qwen3.8-27b and heimdall:nvidia/nemotron-3.5-super-vl (and in plan_b routing); a breaker trial held by the router's own call makes its other calls wait | BACKEND (fallback only) |
| 10 Dec 03:49 | 660635d0c | asked in the screen (VISUAL_PER_SLOT = 2); a verdict on the very sheet bytes is reused (Run.recorded_visual) | NONE (order and cost) |

## 10. Hook bar (ruling 115; ruling 61)
FILES
- package.hook_ratings (HOOKS_PROMPT, HOOK_VERSION, HOOK_SEED), hook_own (line 2062), can_open.
- pipeline/hook_bar.py, last changed 15 Nov (bfd5091d4).
- pipeline/hook_calibration.json: floors scroll 3, alone 4, setup 3; rater xai:grok-4.20-0309-reasoning at seed 7;
  last commit 15 Nov.
- The hook onset (G17a): hook_onset.py, last changed 13 Nov (6c1bfce5b), on sentence_law.edge_plan / head_tail, both
  untouched.

No change to the prompt, floors, calibration or rater since 15 Nov. Related, but not the bar itself:
- 114581e7e (8 Dec 23:00): the editor is shown each opener's recorded rating.
- 8babf6ca1: a hook-bar refusal refuses the cut as an opener only.
- The hand route's pre-check hooks_first.py is not in git (/home/ultron/pp_m1_out/inputs/hand_20261210/hooks_first.py,
  10 Dec 09:14). It calls the same hook_ratings and hook_own.

## 11. Blind clips-alone verdict (package.medley)
FILES
- package.medley: MEDLEY_PROMPT, MEDLEY_VERSION; joins via JOINS_PROMPT.
- pipeline/lineup_bar.py and pipeline/lineup_calibration.json (floors; clip 3), last commit 15 Nov (d039f4c0b).
- The seal's lineup_checks.

| date | commit | what changed | class |
|---|---|---|---|
| 02 Dec 14:31 | c8053d7a4 | a manifest's line before the closing line always plays or the run stops (never dropped by the blind verdict) | RULE, before 179 |
| 02 Dec 21:55 | 36e3e1c1a | m1/tools/clips_alone_first.py committed (the pre-check as used on 2 Dec) | NONE (tool) |

Prompt and calibration are unchanged since 15 Nov. lineup_checks is unchanged since e15bb469e (2 Dec 18:29).

## 12. Closing line (value, fidelity, context, coherence; the length rules)
FILES
- m1/seal_manifest.py: lines() (1015-1109), m1_short (413), m1_cheap (430), CLOSING_TRIES = 3 (line 57).
- package: TAKEAWAY_VALUE_PROMPT, cheap_checks, RUNTIME_S 60-70, R4_WPS / R4_PREROLL_S. Fidelity, context and
  coherence prompts are in package.py and context_integrity.py.

| date | commit | what changed | class |
|---|---|---|---|
| 02 Dec 14:31 | c8053d7a4 | the closing line optional and flagged; "every closing line failed only the length rules: not the owner's omission case" | RULE, before 179 |
| 02 Dec 15:17 | f270c33d7 | m1_short: no closing line at 44.3-60 s seals with the runtime flag | RULE, before 179 |

Nothing since: lines() was last changed by c8053d7a4, and the package constants are unchanged. Builds 179-183 ran
exactly today's closing-line rules. Interaction since 9 Dec: acfe08b38 now enumerates 30-36.7 s line-ups, which these
unchanged rules refuse at "lines" whenever any closing line is given.

## 13. The editor (m1/editor.py)
FILES
- EDITOR_CHAIN, line 30: openai:gpt-6.1-sol, then google:gemini-2.5-pro.
- ATTEMPTS (42), MAX_TOKENS (38), PER_STORY / MAX_STORIES / ALTS_SHOWN / ALTS_WANTED / MAX_CHOICES (44).
- Prompts: STANDARD (around 478), INSTRUCTIONS, JOINS.

The editor did NOT exist on 2 Dec (first commit 0a54ec645, 3 Dec 14:21); 2 Dec's line-ups were written by hand.

| date | commit | what changed | class |
|---|---|---|---|
| 03 Dec 14:21 | 0a54ec645 | created: STANDARD sha12 32df6adfdc2a, MAX_TOKENS 16000, MAX_STORIES 6 | (new) |
| 08 Dec 15:09 | 491c88311 | STANDARD, INSTRUCTIONS and JOINS rewritten: the opener is "the speaker's own claim", conditional assertions legitimate; the blind check described as "one current story with a through-line a stranger can follow ... never repeats"; a host bridge only at a join the blind check flags. Now dfa3dbf6f8da, unchanged since. MAX_STORIES 6 -> 8, ALTS_WANTED 2; refused cuts left out | PROMPT + THRESHOLD + RULE (scope) |
| 08 Dec 17:16 | 3f3f690a5 | a cut is a candidate in one slot only | RULE (scope) |
| 08 Dec 17:29 | ad6e3f0e2 | prompt names the episodes already delivered | PROMPT |
| 08 Dec 19:33 | a5aed3c1f | delivered stories never shown | RULE (scope) |
| 08 Dec 22:34 | 9bf44578b | alternates index built once | NONE-plumbing |
| 08 Dec 23:00 | 114581e7e | each cut's recorded answers shown ("on record: ...") | PROMPT |
| 09 Dec 20:41 | eb7a07331 | max_tokens 16000 -> 6000 | BACKEND (call parameter) |
| 09 Dec 22:56 | 8babf6ca1 | refusal scope (exact cut, role, predecessor, rule version) | RULE (scope) |
| 09 Dec 23:07 | a64f61cc5 | the editor is shown only the screen's survivors (one call) | RULE (order) |
| 09 Dec 23:30 / 23:33 | cd0b01695, 11e9638f7 | ranking by recorded passing evidence; controls sample | RULE (selection) |
| 10 Dec 01:56 / 01:58 | 7a2b5ff7b, b1b711005 | survivors carry screened alternates; fallbacks at the seal | RULE (scope) |
| 10 Dec 08:51 / 10:41 | 604afdfb3, d19675fa0 | the cross-story group shown, after the one-story stories | RULE (scope) |

## 14. The screen (before the editor)
FILES
- m1/seal_manifest.py Run.screen (616-724); m1/launch.py _screen_short_list.
- m1/episode.py: MAX_SCREENS 8, SCREEN_BUDGET_S 1800, SURVIVORS_WANTED 2, VISUAL_PER_SLOT 2, SEAL_NEED_S 900,
  EDITOR_NEED_S 300.

The screen did NOT exist on 2 Dec (Run.screen is absent at 61086cc80).

| date | commit | what changed | class |
|---|---|---|---|
| 08 Dec 15:09 | 491c88311 | Run.screen created: free rules, the render's lock, step A first family; never seals; MAX_SCREENS 8 | (new; ORDER) |
| 08 Dec 17:29 | ad6e3f0e2 | second listen added | ORDER |
| 08 Dec 21:56 | d40fd8ee4 | lock request shape | plumbing |
| 08 Dec 23:00 | 114581e7e | supports asked after the previous slot's pick | PROMPT (as 6) |
| 08 Dec 23:53 | 04621ea94 | slots respect L-y 4 | RULE (scope) |
| 09 Dec 22:58 | 6aeab9860 | selector takes the best whole line-up | RULE (selection) |
| 09 Dec 23:07 | a64f61cc5 | short-list screen before the editor (SCREEN_BUDGET_S 1800, SURVIVORS_WANTED 2) | ORDER |
| 09 Dec 23:18 | 6cf5f40b3 | G: no paid step the room cannot carry to the render | spend rule |
| 10 Dec 00:55 | 75693e3b4 | the budget gates only starting a screen | ORDER |
| 10 Dec 03:49 | 660635d0c | out edge and visual added | ORDER |
| 10 Dec 04:03 | 780b6836f | an unanswered short list closes as INFRASTRUCTURE FAILURE | classification |

None of these changes how a check decides; they change which checks run before the editor, and when.

## 15. The seal's replacement rounds and shape
- ROUNDS = 2 (m1/seal_manifest.py:56) and CLOSING_TRIES = 3 (:57): unchanged since 621bfb688 (2 Dec 13:49).
- Run.run changed in 491c88311 (alternates are other moments; fillers; the supply exception) and 114581e7e (step A
  asked again when the predecessor is replaced). Class: RULE (scope of re-asks), not a threshold.
- m1_shape: 491c88311 (8 Dec 15:09). Two channels are allowed with a recorded supply_exception (the owner, 3 Dec 00:59
  ET); two supporting clips from one channel are still refused (R5). Class: RULE, more lenient.

## SUMMARY: what changed between the 2 Dec seals (179-183) and now

CHANGED (verdict-making rule, prompt, backend or threshold):
1. Step A for supporting clips, in the first family and in the second family's supports: judged ALONE with STEP_A
   (9d43580c729b) on 2 Dec; judged after the predecessor with STEP_A_SUPPORT (38cf040c1e78) since 114581e7e (8 Dec
   23:00). PROMPT + RULE.
2. Step A second family: the owner's conditional ruling e15bb469e (2 Dec 18:29). Applied to 182 and 183, not to
   179-181. RULE.
3. Lock comparison: canon.same_words 37a4819b8 (8 Dec, more lenient) and f43d09c6c (9 Dec, narrowed). Net: more
   lenient than 2 Dec only for one token split at a digit/letter boundary. RULE.
   The decoder moved four times (26c2e13e2, 8a5a4e0fe, 8fbd9dda9, after 186b's sentence_law hook-lead change of 2 Dec
   21:19-23:39), so lock answers filed under an older decoder are not read again (cache scope, not a verdict rule).
4. Visual: backend fallbacks added (ad6e3f0e2, 8 Dec). BACKEND.
5. Enumerator floor 36.7 -> 30.0 s of clips (acfe08b38, 9 Dec). THRESHOLD. Cross-story group (53e1663ef ...
   d19675fa0, 10 Dec). Scope.
6. Seal shape: two channels with a supply exception (491c88311, 8 Dec). RULE, lenient.
7. The editor (new 3 Dec): prompt 491c88311, ad6e3f0e2, 114581e7e; max_tokens eb7a07331; scope and order commits.
8. The screen (new 8 Dec, extended to 10 Dec): order only.

UNCHANGED since before 2 Dec 17:29 (code, prompts, bars, calibrations, backend chains):
- step A opener form (prompt 9d43580c729b, chain, codes);
- second listen and CUTTABLE (truth_for, edge_plan, Scribe);
- out edge (out_edge.py and owner_rules.py, 24 Nov);
- visual's refusal rule (visual_pin.py, 24 Nov);
- hook bar (prompt, floors 3/4/3, calibration 15 Nov, rater xai grok-4.20 at seed 7) and hook onset (13 Nov);
- exclusion (moments_gate_adapter 14 Nov; package unchanged);
- blind clips-alone verdict (MEDLEY prompt, line-up calibration 15 Nov);
- closing-line rules (lines() c8053d7a4, m1_short f270c33d7, CLOSING_TRIES 3, RUNTIME_S, R4);
- replacement rounds (ROUNDS 2);
- free_why's body (2d3b0fde3) and the pipeline rules it calls.

Uncertain: the lock service's process code outside the six decoder files and post_live_prefetch.py; the scorer
service's verdict files that the stand-alone hook rule reads (operational inputs, not traced).
