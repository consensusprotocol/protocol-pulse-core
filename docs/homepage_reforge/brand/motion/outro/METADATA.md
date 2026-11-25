# Motion identity: cinematic branded outro (vertical), archived master

| | |
|---|---|
| **Category** | motion identity |
| **Classification** | **APPROVED SECONDARY CINEMATIC MOTION IDENTITY.** The owner approved it on 2026-11-25 (relayed by the Pulse Check orchestrator session, 13:05 ET). It is not a replacement for the flat corporate identity, which is unchanged. |
| **Glow** | **An intentional exception for this animated asset only** (`BRAND_GUIDELINES.md` §12, named exception). The no-glow rule stands for every other asset. |
| **Source** | owner-supplied master, described by the owner as GPT-generated. It was staged read-only at `/tmp/homepage_reforge_refs/motion/` at 12:54 ET, and the canonical library copy is `/home/ultron/brand_library/protocol_pulse/motion_identity/pp_cinematic_outro_9x16_1440x2560_master.mp4` (`cmp`: identical). That library's technical record is kept verbatim beside this file as `pp_cinematic_outro_9x16_1440x2560_master.mp4.manifest.json`. |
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
- no horizontal (16:9) version exists;
- no silent (audio-free) version exists;
- the audio is −11.3 LUFS integrated, with a −0.1 dBFS peak (−0.1 dBTP true peak), and needs levelling against programme audio;
- no colour tags are written in the file;
- no layered or alpha source exists;
- it is **not integrated into Pulse Check**, which is separately authorised after pipeline acceptance.

**Observations.** The asset itself is not altered.
- **True peak.** −0.1 dBTP is above the pipeline's −1.5 dBTP target.
- **Loudness.** Integrated −11.3 LUFS is a loud master. A migration would bring it into line with the pipeline's own loudness targets when the outro is mixed into an episode.
- **Generator label.** The container carries an embedded AI-generated-content label: `AIGC` with `ContentProducer` "MiniMax", `ProduceID` `c27f2521b8e97b86e86d8ae8a1bb8d46`, and signed TC260 security data. The owner describes the master as GPT-generated, so the embedded label and that description differ. Before any public use, the owner should confirm which service produced it and its usage terms. This record does not judge either.

## Consistency with the locked identity

**Method.** Measurements were taken on the final frame (106): palette samples, and the tube's geometry against GPT V2's canonical path. Details are in `METADATA.json` → `palette`, `geometry`.

| Check | Result | Evidence |
|---|---|---|
| **Palette: orange on Forest Charcoal** | **FAIL** on exact tokens, at a stated tolerance of ΔE76 ≤ 5. The colour family is consistent: an orange mark on a dark, green-tinted ground with ivory type. | Tube body median `#ED6803` (LCh L* 59.8, C* 82.9, h 55.0°) against Protocol Orange `#F7931A` (L* 70.0, C* 77.2, h 66.9°): ΔE76 20.3, a deeper, redder orange. Ground behind the mark `#000C0C` (L* 2.6, C* 3.4, h 199.4°) and frame edge `#000305` against Forest Charcoal `#141C18` (L* 9.4, C* 5.0, h 161.9°): ΔE76 7.4 / 10.0, darker (near-black with a slight teal-green cast). Glow `#592902`. |
| Ivory type | **PASS** | text median `#FAF0E0` against Warm Ivory `#F6F3EB`: ΔE76 4.9 |
| No cyan, blue or purple | **PASS** | 13 pixels of 3,686,400 in the CIELAB band (chroma > 12, hue 200–330°) |
| **Waveform geometry** | Recognisably the canonical waveform. The right trough is shallower and the tube heavier. | GPT V2's centre line lies **92.8 %** inside the outro's tube; IoU 0.71 at the outro's own stroke (MOTION_02). Details in the table below. |
| **Dimensional treatment** | **Approved as is.** The glow is an intentional exception for this animated asset only (owner, 2026-11-25). | Glossy tube with highlights and a pronounced orange glow. The general definition of the dimensional signature ("restrained highlights and a soft shadow; no glow", `BRAND_GUIDELINES.md` §13) still governs every other asset. The exception is written beside that rule (§12). |
| **Typography** | **Differs** from the locked identity | **Wordmark:** stacked all caps, a wide-tracked "PROTOCOL" over a heavy "PULSE", both ivory. The locked GPT V2 outlined lockup is "ProtocolPulse" in mixed case, with "Pulse" in orange (horizontal or stacked). **Tagline:** "The future is happening." and "Money. Technology. Freedom." in an italic serif. The locked hierarchy sets the brand line in Space Grotesk 600 (or Inter in interface), Fraunces only for features and the Library, and nothing in italic serif. |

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
2. **Information only.** The palette and typography differences above (stacked caps, italic serif, a deeper, redder orange, and a shallower right trough) are recorded for awareness. The owner did not ask for a change.
3. **Derived versions.** A 16:9 version, a silent version and a levelled mix are all to be derived from this archived original, never from a copy. The levelling is against programme audio, with true peak ≤ −1.5 dBTP to match the pipeline.
4. **Provenance.** The embedded AI-content label travels with the file. The owner may want to confirm the generating service's usage terms before publication.
