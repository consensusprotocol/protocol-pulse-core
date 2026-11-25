# Motion identity: cinematic branded outro (vertical), archived master

| | |
|---|---|
| **Category** | motion identity: a secondary cinematic brand asset, not a replacement for the flat corporate identity |
| **Source** | owner-supplied master, described by the owner as GPT-generated; staged read-only at `/tmp/homepage_reforge_refs/motion/` on 2026-11-25 at 12:54 ET |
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

**Observations for the later video migration.** The asset itself is not altered.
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
| **Dimensional treatment** | Appropriate in role: a motion outro is exactly the secondary expression's intended use (brand hierarchy, decision 3). | Glossy tube with highlights and a pronounced orange glow. The owner's own definition of the dimensional signature (`BRAND_GUIDELINES.md` §13) reads "restrained highlights and a soft shadow; **no glow**, no plastic look". The glow here goes beyond that wording: an observation for the migration, not a defect in this asset's role. |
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

**Recommendation for the separately authorised video brand migration.** None of this is done now; the asset is not edited.
1. **Keep this master as the archived source of the cinematic heartbeat.** The animated draw-on and the dimensional tube suit intros and outros.
2. **End card.** Composite the locked GPT V2 lockup (outlined, stacked) and the brand line in the approved typography (Space Grotesk 600) over the final frames, instead of the generated stacked caps and italic serif. If the owner prefers a regenerated outro, brief it with:
   - the canonical path (§2 of `FINAL_ASSET_MANIFEST.md`), including the deeper right trough;
   - Protocol Orange `#F7931A` on Forest Charcoal `#141C18`;
   - restrained glow, as in the dimensional-signature definition.
3. **Audio.** Master the audio to the pipeline's targets (true peak ≤ −1.5 dBTP) during the migration. Transcode only from this archived original, never from a derived copy.
4. **Provenance.** Resolve the generator question (MiniMax label or GPT) and the usage terms before publication.
