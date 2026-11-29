# STEP 4: PROOFS on recorded material (29 Nov 2026). No paid call; $0.

Anything that needed an answer nobody recorded is UNMEASURED, never a pass. Evidence: `/home/ultron/pp_pathc_out/`
(P1/, P2/, P3/; the local model's replies in llm_cache/).

## Rubric

| | P1: hand-made cut, existing renderer | P2: director blind, build 173's pool | P3: director, build 172's pool |
|---|---|---|---|
| package produced | rendered pair, yes; a path C package, **no** (fails path C's gate, see below) | **no** | **no** |
| outcome | (not a build) | **INDETERMINATE** at director: the plan fails the plan-quality gate | **NO_ELIGIBLE_STORY** at pool |
| clip rejection rate | 1 of 5 picks refused by the renderer's edge-word check (the first clip_02) | 0 verified: the plan never reached verification; diagnostic: 7 of 7 named clips fail R5 | none asked |
| repair rounds | 0 (P1 is a render, not a build) | 0 | 0 |
| final length | 45.75 s (41.29 s before the brand outro tag); clips 35.21 s | none | none |
| channels | 3 (Simply Bitcoin, Bitcoin Magazine, BTC Sessions) | 4 planned (one opener source invented) | 2 per story (3 needed) |
| dollars | $0 | $0 (local model) | $0 |
| minutes | 20.1 (1207 s; downloads, two Whisper decodes, nvenc prerender, both renders); first attempt about 7 | 1.5 (15:27:56-15:29:28 ET; the model 32 s + 54 s) | under 0.1 |

## P1: the hand-made cut, rendered by the existing renderer (`pathc/tools/p1_render.py`, `.sh`)
**The cut (YouTube seconds):**
- **hook:** Simply Bitcoin ohVQyjeedyc 2.04-13.88.
- **clip_01:** Bitcoin Magazine l4GRgbXyQJU 310.61-319.57.
- **clip_02 (the third clip, replaced):** BTC Sessions hirkPEItySE 2904.543-2909.643, build 173's moment 8536b0ee, its
  step A "own_sincere" (host): "Bitcoin is anarchist money. It's libertarian money. There is an ideology behind it
  that's cypherpunk ethos."
- **clip_03:** Bitcoin Magazine l4GRgbXyQJU 446.99-454.25.

The first replacement pick, d99eeada (hirkPEItySE 2890.19-2898.71), was refused by the renderer's own edge-word check.
Its first heard word is "and", and the renderer's decode ends it on "true," (comma). Evidence:
`P1/attempt1_run_clip02_edge_failed/`.

**What ran, all existing code:**
- select_passages._download_window, through path C's pinned yt-dlp by explicit path: 3 sources, each validated whole;
- _whisper_transcribe on GPU0, under the GPU0 lease;
- the cut placed by finding the approved words in that transcript (by text, never by offset);
- run_isolated.prerender_clips (nvenc);
- cut_accept.check_edge_words;
- run_fresh.write_transitions;
- shoutout.build_shoutout;
- render16.render_16x9 and render_vertical.render_9x16.

It ran in a namespace where /home/ultron is read-only except the P1 folder and the model cache.

**Produced (`P1/P1_16x9.mp4`, `P1/P1_9x16.mp4`, ffprobe):** both are h264 yuv420p at 24 fps, AAC 48 kHz stereo
(about 194 kb/s), 45.75 s.

| file | picture | size | video bitrate |
|---|---|---|---|
| P1_16x9.mp4 | 1920x1080 | 11.70 MB | 1.85 Mb/s |
| P1_9x16.mp4 | 1080x1920 | 8.14 MB | 1.23 Mb/s |

Segments: hook 0-11.92, clip_01 -21.17, clip_02 -26.88, clip_03 -35.21, shout-out card -41.29, outro -45.75. Contact
sheets: `P1/SHEET_16x9.jpg`, `P1/SHEET_9x16.jpg`. They show the shout-out card naming all three channels and the
Protocol Pulse outro. The 9:16 is LAW 28's letterbox for every clip; the measured "auto" layout was not run.

**Every clip ends on its sentence (measured):**
- The renderer's own edge-word check (Whisper on each prepared clip) heard the expected first and last word of all 4
  clips: PASS. Heard: "over" / "explanation", "so" / "neutral", "bitcoin" / "ethos", "but" / "months".
- Each approved text ends on a terminal mark ("explanations.", "neutral.", "ethos.", "months.").
- **Measured, not hidden:**
  - The renderer's decode of clip_02 has no full stop after "ethos". The window record has one, and the next words
    are "And we totally lost that...". Whether the thought ends there is the out-edge question: UNMEASURED (no
    recorded answer).
  - The renderer's decode of l4GRgbXyQJU looped ("And I think that's where we're going to be." six times) over
    clip_03. Its cut was placed from the sha-checked window record's word times instead, and the edge-word check heard
    both of its edges.

**No paid VO:** no line was voiced. The sign-off the shout-out card needs is a **placeholder: a 440 Hz tone, 4.3 s**,
labelled in its file name (`vo_signoff_PLACEHOLDER_TONE_NOT_A_VOICE.wav`), in its manifest (voice_id
`PLACEHOLDER-NOT-A-VOICE`) and here. No closing line or bridge was rendered.

**UNMEASURED / not run:**
- the renderer's QA gates G1-G20: the placeholder fails the voice gates by construction, and vision and the lock's
  Scribe are paid;
- the editorial review and gate;
- the lock cut table and G16;
- delivery: none.

**Against path C's rules** (pathc/checks.py at build 173's clock; recorded answers only), **P1 is not a package path C
would make:**
- the opener never names Bitcoin (O_KEYWORD);
- clip_02 is 5.1 s, under R5's 8 s (C_LENGTH);
- every model check is UNMEASURED: no second-family step A, out-edge, hook rating, second listen or lock answer on file
  for these spans;
- the contact sheet shows a burned-in market ticker crawl on both Bitcoin Magazine clips, which ruling 93 makes
  ineligible in any role. The visual check is a paid call, so this is UNMEASURED by the check, but visible.

**Found:** the clip the order flagged as the host reading another person's post (0EemGc9ml5o 291.38-296.06, moment
a8d53e0d) has a first-family step A of **own_sincere** in build 173. The words alone did not show it. The binding
attribution check needs the second family or the picture.

## P2: the director blind on build 173's pool (`pathc/tools/run_proof.py`, local model only)
**Story:** "Bitcoin crashes in brutal bear market" (S-6c45e094839bfd6818c3-1): 36 usable moments, 7 channels, 475 s.
The other story, "Miners pivot to AI as energy demand booms", has 2 channels. The director was shown 36 sources (none
left out by the budget), 35,571 characters (14,336 prompt tokens). It was never shown the hand-made cut or
/home/ultron/pp_offline_proof.

**The director:** gemma3:27b on the GPU0 Ollama, under the GPU0 lease (released: GPU0 back to 18 MiB, nothing
loaded). Two attempts (seeds 7 and 8), 769 output tokens each.

**The plan-quality gate: FAIL on the first offline run, recorded.** Both attempts returned the same plan:
- its opener names a source that was never shown (`ohVQyjeedyc@145.720-250.270`; the shown ohVQyjeedyc windows
  start at 182.27, 209.74, 237.17, 263.21 and later);
- it gives 4 transitions for 3 joins, the fourth "support_3 -> null, state null".

Under law L-l that is a failed call: **INDETERMINATE** at "director". The first run's line said HARD_REJECTED; the
classification was corrected and the line re-derived from the recorded reply with no model call
(`P2/replay_recorded_reply/`).

**As the order says, the paid director is wired** as the fallback (`pathc/director.py` PaidDirector;
`pathc/build.py --allow-paid-director`). It refuses to run in this assignment, and was not called.

**Rejected clips:** none reached verification. **DIAGNOSTIC only** (`P2/DIAGNOSTIC_clips.json`, not the outcome):
- every clip the plan named that resolves is 3.66-7.65 s, under R5's 8 s;
- the opener's alternate does not name Bitcoin and ends on a question;
- none of the spans is a moment the build recorded, so every model check would be UNMEASURED.

Its development line reads "Bitcoin experienced a significant price drop amid broader market declines and new
economic pressures." Its closing line reads "Consider how these factors will shape Bitcoin's trajectory in the weeks
ahead." That closing line was never checked.

## P3: the same code on build 172's pool (no tuning to P2)
The stories snapshot the build read (`2026-11-25/stories_175605Z_8e24.json`) had two stories:
- "Bitcoin's long-term monetary thesis remains unchanged": 9 usable moments, 2 channels;
- "Bitcoin slides below $60K on weak inflation data": 3 usable moments, 2 channels.

Neither has 3 channels in the pool, so the outcome is **NO_ELIGIBLE_STORY** at "pool". No director call, $0. Same
code and prompt as P2 (`P3/`).

## What the proofs say about path C
1. **The local director is not good enough as configured.** It invented a source id, broke the transition contract
   and picked clips too short for R5. The gate caught all three, and nothing it said was verified. The fallback is
   the paid director (wired, not called).
2. **Recorded answers do not carry over to a new line-up.** A build records answers only for the spans it chose, so a
   new plan's clips are UNMEASURED offline. Path C cannot be proven end to end without a live run.
3. **Even the strongest recent pool gives one eligible story** (173). 172's gives none.
