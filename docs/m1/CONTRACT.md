# Milestone 1: the `--pinned` contract (read from the code, 2 Dec 2026)

R = pp-m1-release at 0ab66236c (the render). B = pp-m1 at a5e264277 (the builder). Every line below was read in the code;
where the GPT spec differs, the difference is named.

## The entry and its two admissions
- `R/scripts/pulse_check_run.sh --pinned PIN.json` runs `R/scripts/integrator/check_pin_only.py PIN` first (lines 52-57);
  `R/pipeline/run_fresh.py:637-649 stage_pinned` runs it again (`pin_ready`, 613-625), then `pinned.prepare` (997-1029).
- check_pin_only loads B's seal module from a HARD-CODED path, `/home/ultron/worktrees/pp-selectid/pipeline/package_pin.py`
  (line 22), and R's own modules from `/home/ultron/protocol_pulse/pipeline` (line 17). The launcher makes both paths
  point at the m1 trees inside its private mount namespace (`B/tests/package/lean/lean_ops.py:172-197`): the release copy
  at /home/ultron/protocol_pulse, B's `pipeline/` at pp-selectid's path. So the seal rules that admit a pin are B's.
- Admission order (check_pin_only 36-82): type "moments"; stand-alone floor mark; WINDOW (`window_problems`, 12 h,
  B/package_pin.py:205-232); gate inventory (`gate_problems` + `required_gates`); review flags (at most 3 kinds); trim;
  the seal recomputed (`pin_seal`); `pinned.validate_schema`; formats; bar marks; `moments_vo`; `edl_rules.takeaway_value`.

## The pin (B/pipeline/package_pin.py:550-625 `to_pin` writes it; R/pipeline/pinned.py:114-199, 932-994 reads it)
- Top: `schema` "protocol_pulse.pinned_story.v1", `story_id`, `label` "bitcoin", `approved_by` (REVIEW ONLY),
  `approved_at`, `machine_cuts` true, `segments` (index 0 the only `hook`, then `clip`s, in play order).
- Segment: `video_id`, `channel` (registered), `start`/`end` (YouTube seconds), `approved_text` (located by text,
  pinned.py:378-395, similarity >= 0.8), `transcript_sha256`, `time_sensitive` (bool), `source_published_at`
  (`YYYY-MM-DDTHH:MM:SSZ`), `speaker` (speakers.attribute record), `time_coords` "youtube", `source` {"kind": "youtube"};
  when they exist: `visual`, `scorer_verdict`, `attested`, `relisten`, `transcript_corrected`, trim fields.
- `moments_package`: `type` "moments", `shape` "medley", `package_sha256` (= `seal()` over segments, VO, sign-off,
  title, caption, gates, btc_screen, formats), `edl_vo` {intro, bridges[{text, after_clip}]}, `signoff_expected`,
  `title`, `caption`, `hook_first_words`, `vo_jobs`, `bridge` (null or {text, why, confirmed_by}), `btc_screen`
  {pattern, source} (must equal the stand_alone row's screen), `gates`, `review_flags` (only when flagged),
  `checks` {vo_fidelity_ok: true, context_integrity_ok: true}, `runtime_s_estimate`, `sources_30s_before` (one per
  segment), `formats` (absent = both; ["16x9"] = horizontal only, which milestone 1 refuses as a delivery).
- VO slots (pinned.py:976-994; edl_rules R11 798-838): `intro` = the line right after the opener; `after_clip: n` (the
  last clip) = the takeaway; at most ONE line before the takeaway, and it needs `bridge` with that exact text, a `why`
  and `confirmed_by`. Caps: intro/bridge 20 words when it is R11's one bridge, takeaway 30 (R) but 20 (B house style,
  `package.LY_TAKEAWAY_MAX_WORDS`, and the value verdict's own cap): B is the stricter, so 20 binds. One sentence each.

## The evidence the seal demands (medley: 20 rows + `takeaway_value` when a takeaway plays; each exactly PASS,
## `replayed` false; FLAGGED only on a soft gate with plain flags). Producer, and cost:
| row | producer (B) | cost |
|---|---|---|
| vo_fidelity_deterministic, price_now | `vo_fidelity.check_deterministic` via `package.cheap_checks` (3439) | free |
| duplicate, runtime, r4 | `package.duplicates`, `runtime` (371: clips + VO at 2.5 w/s + 1 s a line + 14.3 s, 60-70 s), `r4` (492) | free |
| ly_shape, house_style | `package.ly_shape` (3331), `house_style.lint_lines` | free |
| vo_fidelity_verdict | `vo_fidelity.check` via `package.paid_gates` (3463), off the writer's vendor and family | paid |
| context_a (+ the second family) | `package.prescreen` (873) first family; `package.second_screen` (1116) second; the seal refuses without it (`seal_second_refusal`, 710) | paid (Heimdall first, Grok second) |
| context_b, context_c | `context_integrity.check_contexts` via `paid_gates` | paid |
| exclusion | `package.exclusion_for` (3476) per clip; the ad-read marker screen `ad_read_out` (1493) first, free | paid |
| second_pass, cuttable | `package.truth_for` (3581) -> `transcript_truth.verify_segment` (independent STT) | paid (Scribe) |
| out_edge | `out_edge.pool` via `package.out_edges` (291), recover OFF in m1 (no span change) | paid (Heimdall) |
| visual | `visual_pin.visual_for` (527) per clip (contact sheet + vision) | paid |
| hook_onset | `package.hook_onset_for` (3592), the opener only | free (CPU) |
| stand_alone | `package.stand_alone_check` (1462) with the clip scorer's verdicts when a clip needs them | free here; the scorer service rates on GPU0 |
| medley | `package.medley` (2502): clips alone, joins, the opener's cached hook rating (`hook_ratings` 1265, calibrated rater Grok) | paid |
| coherence | `package.coherence` (2446) | paid |
| takeaway_value | `package.takeaway_value` (3120) on the exact closing line | paid |
| (not a row) speakers | `speakers.attribute_package` (360) | paid |
| (not a row) lock pre-check | `lock_precheck.check` -> the experimental lock service (the render's own lock, Scribe) | paid (Scribe) |

## What the render still does on its own (left as is; the fidelity guard records it)
- It regenerates the sign-off (`R/pipeline/vo.py:125-154`) and re-runs an editorial review on pinned runs
  (`run_fresh.py:691-711`, `main` 2033-2041), the gate (`editorial_gate`) only FLAGS (797).
- It re-anchors the approved words in its own transcript and may adopt the audio's word (`pinned.adjudicate_lock`); a
  meaning swap holds (`run_fresh.py:651-660`).
- Runtime: edl_rules R4 60-70 s estimate is SOFT at render (`EDL_SOFT`, run_fresh.py:177-180); the measured final's G5 is
  HARD: 58-72 s both formats (`R/segment_v1/qa_gates.py:42-44`), 44.3-72 s only with a sealed FLAGGED runtime row.
- Recency: a `time_sensitive` clip over 24 h on the render clock holds (`pinned.py:84, 216-246`): kept.

## Where the spec is wrong or incomplete (the code is followed)
- The spec could not see the ingest adapter: `pp-ingest/pipeline/ingest/ledger.py:278-284, 337-338` drops every moment
  12 h after its video's publish time WHATEVER `horizon_h` is asked; so path C's 24/48/72 h windows were 12 h in fact.
- The takeaway's binding cap is 20 words (B), not the release's 30.
- R5 (`R/edl_rules.py:425-450`) counts the supporting clips only; a three-channel hook + 2 clips passes it unchanged.
