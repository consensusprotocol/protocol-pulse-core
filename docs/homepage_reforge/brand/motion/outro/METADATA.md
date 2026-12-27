# Motion identity: cinematic branded outro, archived masters (9:16, and 16:9 since 17:47 ET)

**Two masters, both preserved unchanged.**
- **The vertical (9:16)** is recorded first, as archived at 12:54 ET.
- **The 16:9 master** (owner, 17:47 ET) follows in "16:9 master". The two are compared in "The two masters compared". "Production normalisation spec" covers both, as a spec only.
- **Amended 17:49 ET (owner + GPT).** Three named motion-identity exceptions: the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment. "The future is happening." is the preferred sole tagline for future cinematic outro derivatives.

| | |
|---|---|
| **Category** | motion identity |
| **Classification** | **APPROVED SECONDARY CINEMATIC MOTION IDENTITY.** The owner approved it on 2026-11-25 (relayed by the Pulse Check orchestrator session, 13:05 ET). It is not a replacement for the flat corporate identity, which is unchanged. |
| **Glow** | **An intentional exception for this animated asset only** (`BRAND_GUIDELINES.md` §12, named exception). The no-glow rule stands for every other asset. |
| **Source** | **Provenance (owner ruling 3, 16:10 ET): animated with Hailuo/MiniMax from the owner's GPT creative reference.** This matches the embedded AI-content label naming MiniMax. It was staged read-only at `/tmp/homepage_reforge_refs/motion/` at 12:54 ET, and the canonical library copy is `/home/ultron/brand_library/protocol_pulse/motion_identity/pp_cinematic_outro_9x16_1440x2560_master.mp4` (`cmp`: identical). That library's technical record is kept verbatim beside this file as `pp_cinematic_outro_9x16_1440x2560_master.mp4.manifest.json`. |
| **Status** | archived, not integrated. Pulse Check pipeline integration is deferred to the separately authorised video brand migration, after the current pipeline acceptance milestone. |

**Where the numbers come from.** Every value below was read by `brand/tools/motion_record.py` and is recorded in `METADATA.json`.

## Preservation

| | |
|---|---|
| File | `brand/motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4` |
| sha256 | `2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c` (matches the owner's record: yes) |
| Size | 1,557,621 bytes (matches: yes) |
| How it was preserved | `cp`, then `sha256sum -c` and `cmp` against the staged file: identical. No transcoding, re-muxing or editing. The hash was re-checked after every read. |
| Storage | **local only.** `brand/.gitignore` excludes `motion/**/*.mp4` (`EVIDENCE_RETENTION.md` §2: large media stays out of git; hash, size and metadata are committed). Archiving to the artifact path in that proposal awaits its approval. |
| Previews (committed) | `previews/MOTION_01_outro_frames.jpg`: frames 0, 26, 53, 80 and 106 of 107. `previews/MOTION_02_outro_waveform_vs_gpt_v2.jpg`: the geometry overlay. |

## Technical record (ffprobe, ffmpeg volumedetect and ebur128)

| Property | Value | Operator's pre-read |
|---|---|---|
| Container | MP4 (ISO base media; ffprobe format `mov,mp4,m4a,3gp,3g2,mj2`) (major brand `isom`, compatible `isomiso2avc1mp41`, written by `Lavf58.76.100`) | — |
| Resolution / aspect | 1440 × 2560, square pixels (no sample aspect tag), **9:16** | 1440 × 2560 (9:16): **confirmed** |
| Duration | container 4.459 s; video 4.458 s (107 frames); audio 4.458 s | 4.458 s: **confirmed** |
| Frame rate | 24 fps, constant (`r_frame_rate` = `avg_frame_rate` = 24/1) | 24 fps: **confirmed** |
| Video | H.264 / AVC, profile High, level 5.0, `yuv420p`, 2,651.1 kb/s, B-frames 2. Colour range and space untagged. | H.264 High, yuv420p, ~2.65 Mb/s: **confirmed** |
| Audio | AAC LC, 32,000 Hz, 2 channels (stereo), 131.0 kb/s | AAC-LC, 32 kHz, stereo, ~131 kb/s: **confirmed** |
| Overall bit rate | 2,794.6 kb/s | — |
| Loudness | mean −11.4 dB, max −0.1 dB (volumedetect). Integrated −11.3 LUFS, loudness range 0.7 LU, **true peak −0.1 dBTP** (ebur128). | mean −11.4 / max −0.1 dB: **confirmed** |

**Requirements for the future video brand migration** (owner, 2026-11-25). They are recorded here and not acted on:
- ~~no horizontal (16:9) version exists;~~ **superseded 17:47 ET:** the owner supplied a 16:9 master ("16:9 master" below);
- no silent (audio-free) version exists;
- the audio is −11.3 LUFS integrated, with a −0.1 dBFS peak (−0.1 dBTP true peak), and needs levelling against programme audio;
- no colour tags are written in the file;
- no layered or alpha source exists;
- it is **not integrated into Pulse Check**, which is separately authorised after pipeline acceptance.

**Observations.** The asset itself is not altered.
- **True peak.** −0.1 dBTP is above the pipeline's −1.5 dBTP target.
- **Loudness.** Integrated −11.3 LUFS is a loud master. A migration would bring it into line with the pipeline's own loudness targets when the outro is mixed into an episode.
- **Generator label.** The container carries an embedded AI-generated-content label: `AIGC` with `ContentProducer` "MiniMax", `ProduceID` `c27f2521b8e97b86e86d8ae8a1bb8d46`, and signed TC260 security data. It is consistent with the ruled provenance: Hailuo/MiniMax animation from the owner's GPT creative reference.

## Consistency with the locked identity

**Method.** Measurements were taken on the final frame (106): palette samples, and the tube's geometry against GPT V2's canonical path. Details are in `METADATA.json` → `palette`, `geometry`.

| Check | Result | Evidence |
|---|---|---|
| **Palette: orange on Forest Charcoal** | **FAIL** on exact tokens, at a stated tolerance of ΔE76 ≤ 5. The colour family is consistent: an orange mark on a dark, green-tinted ground with ivory type. | Tube body median `#ED6803` (LCh L* 59.8, C* 82.9, h 55.0°) against Protocol Orange `#F7931A` (L* 70.0, C* 77.2, h 66.9°): ΔE76 20.3, a deeper, redder orange. Ground behind the mark `#000C0C` (L* 2.6, C* 3.4, h 199.4°) and frame edge `#000305` against Forest Charcoal `#141C18` (L* 9.4, C* 5.0, h 161.9°): ΔE76 7.4 / 10.0, darker (near-black with a slight teal-green cast). Glow `#592902`. |
| Ivory type | **PASS** | text median `#FAF0E0` against Warm Ivory `#F6F3EB`: ΔE76 4.9 |
| No cyan, blue or purple | **PASS** | 13 pixels of 3,686,400 in the CIELAB band (chroma > 12, hue 200–330°) |
| **Waveform geometry** | Recognisably the canonical waveform. The right trough is shallower and the tube heavier. | GPT V2's centre line lies **92.8 %** inside the outro's tube; IoU 0.71 at the outro's own stroke (MOTION_02). Details in the table below. |
| **Dimensional treatment** | **Approved as is.** The glow is an intentional exception for this animated asset only (owner, 2026-11-25). | Glossy tube with highlights and a pronounced orange glow. The general definition of the dimensional signature ("restrained highlights and a soft shadow; no glow", `BRAND_GUIDELINES.md` §13) still governs every other asset. The exception is written beside that rule (§12). |
| **Typography** | **Differs** from the static identity, by design: a **named motion-identity exception** (owner + GPT, 17:49 ET) | **Wordmark:** stacked all caps, a wide-tracked "PROTOCOL" over a heavy "PULSE", both ivory. The locked GPT V2 outlined lockup is "ProtocolPulse" in mixed case, with "Pulse" in orange (horizontal or stacked). **Tagline:** "The future is happening." and "Money. Technology. Freedom." in an italic serif. The locked hierarchy sets the brand line in Space Grotesk 600 (or Inter in interface), Fraunces only for features and the Library, and nothing in italic serif. **Amended 17:49 ET:** that hierarchy governs static and web typography. The outro's stacked wordmark and italic tagline are named exceptions and are not replaced with website typography. |

**Waveform features.** Values are fractions of the centre-line width, both normalised to the same ends and flat baseline:

| Feature | Outro (frame 106) | GPT V2 master |
|---|---|---|
| peak height | 0.43 | 0.432 |
| trough depth | 0.195 | 0.26 |
| left hump | 0.168 | 0.155 |
| right hump | 0.168 | 0.155 |
| left dip | 0.13 | 0.145 |
| peak position (share of width) | 0.507 | 0.502 |
| trough position | 0.649 | 0.652 |
| flat end, left | 0.061 | 0.107 |
| flat end, right | 0.076 | 0.098 |
| stroke ÷ width | 0.0626 | 0.0465 |

**Notes for the separately authorised video brand migration.** None of this is done now; the asset is not edited.
1. **Approved as is.** The owner approved this outro as the secondary cinematic motion identity, glow included.
2. **Information only.** The palette and typography differences above (stacked caps, italic serif, a deeper, redder orange, and a shallower right trough) are recorded for awareness. The owner did not ask for a change. **Amended 17:49 ET (owner + GPT):** the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment are named motion-identity exceptions, not differences to correct. No web lockup or Space Grotesk is to be composited over the end card.
3. **Derived versions.** ~~A 16:9 version, a silent version and a levelled mix are all to be derived from this archived original, never from a copy.~~ **Amended 17:47 ET:** the 16:9 version is its own owner-supplied master (below), not a derivative of this file. A silent version and a levelled mix are derived from the archived masters, never from a copy. The full spec is in "Production normalisation spec". The levelling is against programme audio, with true peak ≤ −1.5 dBTP to match the pipeline.
4. **Provenance (settled, ruling 3).** Hailuo/MiniMax animation from the owner's GPT creative reference. The embedded label travels with the file.

## 16:9 master (motion identity asset #2; owner, 17:47 ET)

| | |
|---|---|
| **Category** | motion identity |
| **Classification** | **APPROVED SECONDARY CINEMATIC MOTION IDENTITY**, the 16:9 counterpart of the vertical. GPT reviewed this file and approves its creative direction (owner + GPT, 17:49 ET). |
| **Named exceptions** | The stacked cinematic wordmark, the italic tagline and the restrained luminous treatment, glow included (`BRAND_GUIDELINES.md` §12, §14). |
| **Source** | **Provenance:** Hailuo/MiniMax animation from the owner's GPT creative reference (owner, 17:47 ET).<br>**What the file says:** an embedded `AIGC` label with `ContentProducer` "MiniMax", `ProduceID` `3267fa12bd167b1612b7ee24fe5fa507` and signed TC260 security data. That is consistent with the stated provenance, and it is a separate generation from the vertical (`ProduceID` `c27f2521b8e97b86e86d8ae8a1bb8d46`).<br>**Where it came from:** staged read-only at `/tmp/homepage_reforge_refs/motion/`. The owner's library added the same bytes at 17:51 ET as `pp_cinematic_outro_16x9_2560x1440_master.mp4` (`cmp`: identical). That library record is kept verbatim beside this file. |
| **Status** | Archived and preserved unchanged. Not normalised, not regenerated, not integrated into Pulse Check. |

**Where the numbers come from.** `brand/tools/motion_pair_record.py` reads both masters without modifying them and writes `METADATA_16x9.json`.

**Preservation**

| | |
|---|---|
| File | `brand/motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4` |
| sha256 | `b244adda2fd1c20aff73bac79954a6674a461dd5500e58f9b7edf1f47dd3ed17` (matches the owner's record: yes) |
| Size | 1,123,405 bytes (matches: yes) |
| How it was preserved | `cp` from the staged file, then `sha256sum -c` and `cmp`: identical. No transcoding, re-muxing or editing. The hash is re-checked after every read; last checked 2026-11-25 18:40 EST. |
| Storage | Local only, like the vertical: `brand/.gitignore` excludes `motion/**/*.mp4`. |
| Records (committed) | `METADATA_16x9.json` (every measurement, with per-frame values); `Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4.manifest.json` (this kit's asset record); `pp_cinematic_outro_16x9_2560x1440_master.mp4.manifest.json` (the library's, verbatim) |
| Previews (committed) | `previews/MOTION_04_outro_16x9_frames.jpg`: frames 0, 26, 53, 80 and 106. `previews/MOTION_05_outro_pair.jpg`: waveform overlays and timing. |

**Technical record (ffprobe, ffmpeg volumedetect and ebur128)**

| Property | Value | Operator's pre-read |
|---|---|---|
| Container | MP4 (`mov,mp4,m4a,3gp,3g2,mj2`), major brand `isom`, written by `Lavf58.76.100` | — |
| Resolution / aspect | 2560 × 1440, square pixels (no sample aspect tag), **16:9** | 2560 × 1440: **confirmed** |
| Duration | container 4.459 s; video 4.458 s (107 frames); audio 4.458 s | 4.458 s: **confirmed** |
| Frame rate | 24 fps, constant (`r_frame_rate` = `avg_frame_rate` = 24/1) | 24 fps: **confirmed** |
| Video | H.264 / AVC, profile High, level 5.0, `yuv420p`, 1,871.1 kb/s, B-frames 2; colour range and space untagged | H.264 High, yuv420p, ~1.87 Mb/s: **confirmed** |
| Audio | AAC LC, 32,000 Hz, 2 channels (stereo), 131.9 kb/s | AAC-LC, 32 kHz, stereo, ~132 kb/s: **confirmed** |
| Overall bit rate | 2,015.5 kb/s | — |
| Loudness | mean −14.0 dB, max −0.5 dB (volumedetect). **Integrated −12.0 LUFS**, loudness range 0.8 LU, **true peak −0.5 dBTP** (ebur128). | mean −14.0 / max −0.5 dB: **confirmed**. Integrated loudness and true peak added. |

## The two masters compared (measured)

**Method.** Both masters are decoded so the waveform has the same pixel width. Each key moment is the first frame from which its condition holds to the end. The definitions are in the docstring of `brand/tools/motion_pair_record.py`, and every per-frame curve is in `METADATA_16x9.json` → `pair`.

| Check | 16:9 | 9:16 | Result |
|---|---|---|---|
| **Duration and frame rate** | 4.458 s, 107 frames, 24 fps | 4.458 s, 107 frames, 24 fps | **identical** |
| **Heartbeat complete** (≥ 99 % of the final waveform's centre band lit, at the best scale and position) | f34 · 1.42 s | f37 · 1.54 s | the 16:9 is 3 frames earlier |
| Final look (glow settled: normalised shape IoU ≥ 0.9 with the final frame) | f51 · 2.12 s | f62 · 2.58 s | — |
| Settled (no further movement: raw IoU ≥ 0.95 with the final frame) | f96 · 4.00 s | f79 · 3.29 s | the 16:9 keeps drifting almost to the end |
| **Wordmark fully visible** (PROTOCOL and PULSE at ≥ 97 % of their final brightness) | f58 · 2.42 s | f48 · 2.00 s | the 16:9 is 10 frames later |
| "The future is happening." fully visible | f56 · 2.33 s | f56 · 2.33 s | — |
| "Money. Technology. Freedom." | **absent** | begins f59 · 2.46 s, fully visible f64 · 2.67 s | — |
| Audio level per frame (RMS) | loudest f46 · 1.92 s (−5.5 dBFS), at the reveal; −76.0 dBFS on the last frame | loudest f4 · 0.17 s (−4.4 dBFS), an opening hit; −5.4 dBFS at the reveal; −72.6 dBFS on the last frame | different sound designs; both fade out |
| Loudness | −12.0 LUFS, true peak −0.5 dBTP | −11.3 LUFS, true peak −0.1 dBTP | the 16:9 is 0.7 LU quieter |

**How each animates.** The frame sheets (`MOTION_01`, `MOTION_04`) show the motion; the numbers are the curves in `MOTION_05`.
- **16:9.** The waveform is faintly visible from frame 0 (observed) and lights up in place from left to right: the lit share rises from 0 to complete at f34 · 1.42 s.
  - The wordmark and tagline fade in together and reach full brightness by f58 · 2.42 s.
  - The picture keeps drifting slightly and settles only at f96 · 4.00 s.
- **9:16.** The line is drawn in from the left edge, with the camera about 1.22–1.48 × closer than at the end (registration scale), and completes at f37 · 1.54 s.
  - A flash runs along the baseline around frame 42 (observed), and the mark then pulls back as the wordmark (f48 · 2.00 s), the tagline (f56 · 2.33 s) and the second line (f64 · 2.67 s) arrive.
  - It is still from f79 · 3.29 s.
- **The library record's estimates** (17:51 ET; approximate values) agree once the definitions are set side by side:
  - it has the type fading in "~1.5 to 2.0 s"; measured, the fade begins about then and reaches 97 % brightness at f58 · 2.42 s;
  - it has the vertical "still from ~3.6 s"; measured, the vertical's mark matches its final frame at IoU ≥ 0.95 from f79 · 3.29 s and at ≥ 0.995 from f89 · 3.71 s. The 16:9 reaches 0.995 only at f104 · 4.33 s.

**Waveform geometry** (final frames, normalised to the same ends and flat baseline; fractions of the centre-line width):

| | 16:9 | 9:16 | GPT V2 master |
|---|---|---|---|
| IoU with GPT V2 at the outro's own stroke | 0.687 | 0.71 | — |
| GPT V2's centre line inside the tube | 92.1 % | 92.8 % | — |
| peak position (share of width) | 0.505 | 0.507 | 0.502 |
| peak height | 0.421 | 0.43 | 0.432 |
| trough depth | 0.191 | 0.195 | 0.26 |
| flat end, left / right | 0.087 / 0.072 | 0.061 / 0.076 | 0.107 / 0.098 |
| stroke ÷ width | 0.0598 | 0.0626 | 0.0465 |

- **Between the two masters:** IoU **0.947**. They carry the same waveform.
- **Against GPT V2:** both differ from it in the same ways, a shallower trough, shorter flats and a heavier tube, as first recorded for the vertical.

**Typography (operator observation confirmed).**
- **Lines measured.** The 16:9 end card has 3 light lines below the mark: the stacked all-caps "PROTOCOL" and "PULSE", then "The future is happening." in italic serif. There is no fourth line, so **"Money. Technology. Freedom." is absent**. The vertical has 4 lines, with that line in sage.
- **The same design at the same scale.** Measured as line height ÷ waveform width, the 16:9 is 0.072 / 0.26 / 0.096 and the 9:16 is 0.074 / 0.268 / 0.099 / 0.098.
- **Orange rule.** The 16:9 keeps a short orange rule under the tagline; in the vertical it fades out (library record; observed).

**Palette** (final frames, medians; ΔE76 between the masters):

| Sample | 16:9 | 9:16 | ΔE76 |
|---|---|---|---|
| tube core | `#EE6C06` | `#ED6803` | 1.7 |
| glow ring | `#602A02` | `#592902` | 3.5 |
| ground behind the mark | `#000809` | `#000C0C` | 1.5 |
| frame edge | `#000005` | `#000305` | 1.6 |
| light type | `#F7ECDF` | `#FAF0E0` | 2.0 |

**Against the static tokens.** Both masters depart from them in the same way. Tube against `#F7931A`: ΔE76 18.6 (16:9) and 20.3 (9:16). Ground against `#141C18`: 8.6 and 7.4. Type against `#F6F3EB`: 4.4 and 4.9.

## Production normalisation spec (both masters, for the separately authorised video brand migration)

**Spec only.** Nothing here has been rendered, normalised or integrated, and the Pulse Check pipeline was not read or touched.
- Both masters stay byte-identical: sha256 re-checked 2026-11-25 18:40 EST.
- Every derivative is made from a master, never from another derivative. Each is recorded with its own sha256 beside its source master's.

**1. Loudness: −14 LUFS integrated, true peak ≤ −1.5 dBTP** (the pipeline targets the owner stated, 17:47 ET).

| Master | Measured (ebur128) | Static gain to −14 LUFS | True peak after the gain |
|---|---|---|---|
| 16:9 | −12.0 LUFS, LRA 0.8 LU, TP −0.5 dBTP | −2.0 dB | −2.5 dBTP: meets ≤ −1.5 |
| 9:16 | −11.3 LUFS, LRA 0.7 LU, TP −0.1 dBTP | −2.7 dB | −2.8 dBTP: meets ≤ −1.5 |

- **Static gain is enough.** One fixed gain reaches both targets, so no limiter or compression is needed and the sound design is unchanged.
- **Measure on the final encode.** Re-measure integrated loudness and true peak there: resampling to 48 kHz and the AAC encode both move the true peak.
- **Peak target.** The library record lists "true peak at or below -1 dBTP". This spec uses the owner's −1.5 dBTP, the stricter of the two.

**2. Format.** These come from the pipeline laws, §2–§3, as loaded in this session; the migration re-reads them before it starts.
- **Frame and codec.** 16:9 → 1920 × 1080 and 9:16 → 1080 × 1920; H.264 `yuv420p`, AAC 48 kHz stereo, with the §3 encoder settings. Each is normalised as a part file before any concat (§2).
- **Frame rate.** The masters are 24 fps and the pipeline is 30 fps CFR, so convert once, when the derivative is made. Frame repetition keeps every generated frame and is the conservative default; motion interpolation invents in-between frames and is a quality decision for the migration.
  - At 30 fps the 4.458 s run becomes 134 frames. Trim or pad the audio to the video and check AV sync (`check_av_sync` < 0.03 s, §6).
  - This conversion belongs to the derivative, not to `render_clip.py`, which must never get `fps=30` (CLAUDE.md).
- **Audio.** Both masters are 32 kHz: resample to 48 kHz.
- **Colour.** Neither master carries colour tags, so tag the derivatives BT.709, limited range, and confirm with ffprobe.
- **AI-content label.** The masters keep it. Whether derivatives keep or strip it at export is an owner decision (it is open in the library record).

**3. Duration and timing.** Both masters run 107 frames at 24 fps (4.458 s): **identical**.

| Moment | 16:9 | 9:16 |
|---|---|---|
| heartbeat complete | f34 · 1.42 s | f37 · 1.54 s |
| wordmark fully visible | f58 · 2.42 s | f48 · 2.00 s |
| last end-card line fully visible | f58 · 2.42 s | f64 · 2.67 s |
| hold of the complete end card to the last frame | 49 frames (2.04 s) | 43 frames (1.79 s) |

- **Own timing.** The full-duration version keeps each master's own timing, with no retiming. Retiming a generated animation is a creative change, not normalisation.
- **One shared cue.** If a pipeline needs a single "end card ready" time for both aspect ratios, it uses the later wordmark time: 2.42 s.

**4. End card (amended 17:49 ET, owner + GPT).**
- **Named exceptions.** The stacked cinematic wordmark, the italic tagline and the restrained luminous treatment are named motion-identity exceptions. No derivative composites the web lockup or Space Grotesk over the end card, and none resets its type.
- **What alignment means.** "Alignment to the locked identity" therefore means one end card in both aspect ratios: the stacked PROTOCOL / PULSE with "The future is happening." as the **sole tagline**.
- **Measured.** The two end cards are already the same design at the same scale relative to the mark (line height ÷ waveform width: 0.072 / 0.26 / 0.096 against 0.074 / 0.268 / 0.099 / 0.098).
- **The 9:16 needs a decision.** Its master ends on a second line, "Money. Technology. Freedom.", which begins at f59 · 2.46 s, only 3 frames after the tagline is fully visible. A cut before it leaves no hold.
  - A sole-tagline 9:16 therefore needs a new 9:16 render. That is regeneration, which is not authorised now.
  - Until the owner decides, the 9:16 master is used with its end card as supplied, or not at all.
- **The homepage is unaffected.** Its locked copy shows both lines (E-Q2); the sole-tagline preference covers cinematic outro derivatives only.

**5. Colour between the pair.** No matching is specified.
- **Measured.** ΔE76 between the masters' final frames: tube core 1.7, ground 1.5, frame edge 1.6, light type 2.0, glow ring 3.5.
- **Why none is needed.** Every sample except the glow ring is below 2.3, about one just-noticeable difference. The glow-ring sample follows the glow's state in the sampled frame.
- **The cinematic grade.** Both masters depart from the static tokens in the same way (a deeper orange, a near-black ground). That has been recorded as information since 12:54 ET, and this spec does not change it.

**6. Versions for the migration (spec only).**
- **(a) Full-duration cinematic version** of each master: all 107 frames, normalised per sections 1–2, in its own timing, with the end card as supplied.
- **(b) A tighter ~2-second derivative for short-form retention.** This is an evaluation, not a decision.
  - **The evaluation rule.** A 48-frame (2.00 s) window opens on the first complete-waveform frame, so there is no dark lead-in, and it contains the reveal. It ends after a hold of the complete end card of at least 0.75 s (proposed for the owner's review). Its audio is faded in and out at the cuts, and its loudness is measured on the derivative itself.

  | Master | Window | Contains | Hold of the complete end card | Audio at the cuts (RMS) | Verdict on paper |
  |---|---|---|---|---|---|
  | 16:9 | f34–f81 | the complete waveform, the reveal (loudest f46 · 1.92 s), the wordmark f58 · 2.42 s | 24 frames (1.00 s) | −10.8 / −24.9 dBFS: needs a fade-in and a fade-out | viable |
  | 9:16 | f37–f84 | the complete waveform, the flash, the wordmark, the tagline and the second line (f64 · 2.67 s) | 21 frames (0.88 s) | −23.3 / −20.1 dBFS: needs fades | viable only **with** the second line |
  | 9:16, sole tagline | must end before f59 · 2.46 s | the tagline alone | 3 frames | — | **not viable** from this master: needs a regenerated 9:16 end card |

  - **The alternative.** Compressing the whole run to about 2 s (× 2.23) keeps the full arc, but it changes the motion and needs audio time-stretching. That is a creative change for the owner's review.
  - **How it is evaluated.** The migration session renders the candidates, the owner reviews them, and the chosen derivative is recorded with its source frames and hashes. Nothing is rendered now.
