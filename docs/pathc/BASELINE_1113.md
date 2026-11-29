# BASELINE: the last owner-approved Pulse Check (13 Nov 2026), and its offline replay (29 Nov 2026)

**The video.** Render run `/home/ultron/protocol_pulse/runs/pinned_20261113_211048`, delivered on the pass path at about
17:12 ET (Telegram 67844 16:9, 67845 9:16; `TELEGRAM_DELIVERY.json`). PBX approved it at 18:10 ET ("genuinely
impressed ... publish that"), and it was published as YouTube Short 9Sj7PpFNeCA (`references/pulse_fresh_2026-11-13/
PBX_VERDICT.md`, `YT_POST.json`). It is protected as reference `ref-pulse-fresh-2026-11-13`.
- **Render code:** release `combo-letterbox-quoteonly-v2` at 3395c61fa1e7, clean at launch and unchanged at the end
  (PROVENANCE `code`). Command: `pulse_check_run.sh --pinned data/moments_pins/MOMENTS_PIN_ATTESTED_183302.json`. Tools:
  yt-dlp 2026.08.19, ffmpeg 4.4.2.
- **Pin:** sha256 5dfcbe8f…8c25b, story `moments-ledger_20261113_183302-0c68b589` ("No single owner controls the bitcoin
  network").
  - The build sealed it as 61fd55d0 (pp-selectid 877409bb2).
  - It was re-sealed under ruling 67 as 0c68b589, on the attested text of mKNAcOFMYD4 (code 3b1691b29, pin 4106da2c5).
- **Build:** pp-selectid `tests/package/proof/ledger_20261113_183302` (13:33 ET), code 912370bf (ruling 66,
  `--from-candidate`). Arguments: `--delivered` 4 pins, `--since 2026-11-13T03:01:09Z`, a 72 h window, render clock
  18:33:02Z. It tried ONLY the line-up that had passed in `ledger_20261113_172217`, tried[0]. Spend: $0.05 reported
  ($0.51 estimated), under ruling 48's $12.00 order ledger ($7.36 before the build, $7.44 after).
- **Package:** three clips from three channels, 39.24 s of clips.

  | role | channel | video | clip length | source age at the build / at the render |
  |---|---|---|---|---|
  | hook | Simply Bitcoin | DcUbBkyeh9M | 16.68 s | 67.6 h / 70.3 h |
  | clip 1 | CNBC Television | GXWj2JO9bz8 | 13.76 s | 21.6 h / 24.3 h |
  | clip 2 | Scott Melker | mKNAcOFMYD4 | 8.80 s | 28.5 h / 31.1 h |

  - **Clips-alone scores:** 4, 4, 4. Coherence 4, VO 4.
  - **The one VO bridge, after clip 2:** "No single owner means value tracks what people build together. That is
    liberty, and it keeps working quietly." Written by heimdall deepseek-v4.1-flash; fidelity judged by
    xai grok-4.20 (another family).
  - **Sign-off:** names the three channels.
  - **Voice:** eleven_v4.

## The replay (pathc/tools/replay_1113.sh: no network, /home/ultron read-only, $0)
In the detached worktree `/home/ultron/worktrees/pp-baseline-1113` at 877409bb2 (912370bf plus the build's recorded
replies and caches, no code change), the build's own driver ran with:
- every model call served from its recording (a miss is an outage, never an answer);
- the clock at the build's start + 1 s;
- the scorer verdicts the build read (18:05:46Z);
- the word-pass rows written before the build;
- the build's own audio cache.

**Run 2: REPRODUCED.** Every stage and every verdict matched the original record: 1100 rows, 694 moments on 54
videos, 302 usable, 142 scorer verdicts (16 affirmed), 41 CUTTABLE, 12 hooks rated (2 at 4 or above), 29 clear step
A, clips-alone {4, 4, 4}, the same write, fidelity, caption-alone and coherence verdicts. A field-by-field diff of
package.json shows 5 differences, all expected:
- the result: the original's PACKAGE where the replay records a refusal (tried[0] and candidate);
- usd_reported: $0.0512 against $0.00;
- the word-pass file's path.

The replay seals nothing, **by design**: law L-j says a replayed verdict is never deliverable ("a required gate is not
exactly PASS: replayed").

**What failed to replay, and why:**
1. **Run 1 diverged at the inputs: 492 rows, not 1100.** The old driver reads two live things.
   - **pp-ingest's adapter, in its current code**, which carries rulings 76 + 77: 1324 rows expired 12 h after
     publish.
   - **The render's scorer code now**, which rejects every Nov 13 verdict (scorer_sha ae7f410162d3 against today's).

   Run 2 pins both to their Nov 13 versions: the adapter at pp-ingest a462afda4 (its last commit before the build)
   over the ledger rows mined by the build's start, and the scorer files of release 8a6cfaadf, which hash to
   ae7f410162d3.
2. **The code fingerprint is UNRESOLVED.** The build logged `912370bf+35dee18a4e11` and recorded `+8af9c873138b`.
   code_sha hashes the working tree's diff of `pipeline/` and `tests/package`, and that diff includes caches the builds
   write. The committed post-build caches hash to b2d2a0b63437, which is neither value. Whether any `.py` file was
   dirty cannot be shown from the records.
3. **UNMEASURED:**
   - the ruling-67 re-seal (0c68b589);
   - the render itself: GPU0, the paid voice, the sign-off writer, the Scribe lock and vision would be needed. The
     record of that is the reference check, "REPRODUCED", measured 18:16 ET Nov 13
     (`docs/references/REFERENCE_PULSE_FRESH_2026-11-13.md`);
   - the CURRENT builder on these inputs, end to end: not run.

## What that version did that the current builder (pp-lean f6bb036c0) does not
1. **It used sources up to 70 h old.** Today's rule (ruling 76, `package_pin.WINDOW_H` = 12.0, and in the adapter)
   expires a source 12 h after it is published. **All three clips of the approved video were too old at the build**
   (21.6-67.6 h). PBX: it "would have missed a window"; it was published as an exception, and the rule stands. Run 1
   shows the same pool under today's adapter: 137 moments on 9 videos, 0 hooks at 4 or above, no package.
2. **It re-tried a passed line-up by hand** (ruling 66, `--from-candidate`). A line-up that had passed clips-alone two
   builds earlier was tried alone; its recorded answers were served free, and only the missing calls were paid
   ($0.05 reported). Today the registry does the same on every build (`tests/package/proof_ledger.py:114`,
   CANDIDATES.json). But ruling 76 (pp-selectid 140ebcde6, "the registry expiry") retires a registered line-up with
   its sources at 12 h, so this line-up could not have been kept.
3. **It had fewer gates.** At the pin stage it had no visual check (ruling 70 landed at 16:01 ET, after the build) and
   no lock pre-check before the writes (rulings 68 and 72, 18:04 ET). It had no render-clock 12 h re-check, no
   one-ledger day ceiling (only ruling 48's $12 order ledger), and no deferred second-vendor seal (pp-lean A-F).
   package.py has gone from 2,789 to 5,774 lines.
4. **Its writer answered, and its line came from its own angle.** Heimdall deepseek-v4.1-flash wrote the takeaway; in
   build 172 the same family failed its writer probe (HTTP 503) and was skipped all build (LEAN_173 section 4). Its one
   VO line was a commentary bridge after the last clip. That fits path C's "minimum VO", but its job (OPTIONAL or
   REQUIRED) was never stated. Path C states it per transition.
5. **Its story came from the moment pool.** The angle came from the best line-up's clips (moments-first). Path C picks
   the story first and directs clips into it.

Evidence: `/home/ultron/pp_pathc_out/step2/` (both run logs; the replayed ledger folders, with package.json and
package.log). Harness: `pathc/tools/replay_1113.py` and `replay_1113.sh`.
