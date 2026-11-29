# Must-fail credit: 13 mutations, 13 killed (2026-11-29 16:25 ET)

**How it was run:**
- `git archive` of pp-pathc at c9329ef7e into a scratch folder, with path C's .venv linked in;
- every target test file installs its own socket guard, and the proxies were dead;
- the harness is scratchpad/mutrun/mutate.py.

**Control:** the unmutated control passed (65 passed) before the mutations and after them. Each mutation was applied
alone, matching exactly once, and judged by the NAMED test failing on its own assertion, never on a crash.

| # | mutation | killed by |
|---|---|---|
| M1 | pathc/handoff.py: the REQUIRED-line invariant skipped | test_pathc test_12 (MUST-FAIL): "HandoffRefused not raised" |
| M2 | pathc/transitions.py: a failed REQUIRED line omitted | test_pathc test_12: the contract assertion |
| M3 | tests/package/lean/controls.py: send without the launcher's opt-in | test_lean_controls test_must_fail_nothing_is_sent_without_the_launchers_opt_in: "the channel was reached" |
| M4 | pathc/fetch.py: an audio-only download accepted | test_fetch test_an_audio_only_download_that_exits_0_is_refused |
| M5 | pathc/fetch.py: HLS streams allowed | test_fetch test_without_avc1_it_still_never_takes_hls: '616:m3u8_native' selected |
| M6 | pipeline/overshoot.py: no run-total rule | test_overshoot test_on_the_run_total_stops |
| M7 | pipeline/providers.py: an overshoot booked over an existing stop | test_overshoot test_it_never_clears_an_existing_stop |
| M8 | pathc/verify.py: UNMEASURED combined as PASS | test_pathc TheCombineRule and test_live_seams test_no_answer_anywhere_is_never_a_pass |
| M9 | pathc/checks.py: the opener rules applied to every clip | test_pathc test_opener_rules_apply_to_the_opener_only |
| M10 | pathc/plan.py: any mid-sentence edge snapped | test_pathc test_7 |
| M11 | pathc/build.py: no flag when the closing line fails | test_pathc test_9 |
| M12 | pathc/pool.py: two channels enough | test_pathc TheStoryPick |
| M13 | pathc/director.py: an unknown source accepted | test_pathc test_every_defect_is_a_plan_failure |

**M8's first run survived**, against test_10 only: its scripted verifier sets clip statuses itself and never reaches
verify.combine. TheCombineRule was added, and M8 was judged again: killed by it and by the live-seam test that
already existed.
