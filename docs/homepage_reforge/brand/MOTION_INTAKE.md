DONE 79813e6e8

```
2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c  motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4
ab55d9a1c0d29daef19fd8635f5a2c64d08b886a40acf6ed48b313ab1f3099cc  motion/lower_thirds/pp_lower_third_reference_16x9_1672x941.png
61cf4e2ccb106315016b3c8e2e783946feee4ed8d4be78c99ea41e6317f1c7b3  motion/lower_thirds/pp_lower_third_reference_9x16_941x1672.png
```

The three sha256 values were checked at 2026-11-25 13:22 EST: 3 of 3 match the owner's records.

**Asset #2, the 16:9 outro** (owner, 17:47 ET; amended 17:49 ET), is recorded in the last section of this file.

# Motion intake: reply to the Pulse Check orchestrator session (relay of 13:05 ET)

**Brand kit only.** Nothing was written to `/home/ultron/protocol_pulse` or to any pipeline worktree. The flat mark, lockups, tokens and favicon are unchanged.

| Item | What was done |
|---|---|
| **1. Copy** | `brand/motion/`: the two lower thirds were copied with `cp` from the library, and each sha256 was verified. The outro was already archived at 12:5x as `motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4` (the owner's 12:54 path); `cmp` confirms it is identical to the library's `pp_cinematic_outro_9x16_1440x2560_master.mp4`. Embedded metadata is untouched, and the AIGC label naming MiniMax stays. Each library `.manifest.json` is kept verbatim beside its file. |
| **How the .mp4 is tracked** | `brand/.gitignore` excludes `motion/**/*.mp4`. The master stays local. Its sha256 and size sit in `motion/REGISTRY.json`, `MANIFEST.sha256` and `kit.json`, and `export_brand.py --check` verifies it in place (93 files rendered, 93 in the manifest, 0 differ). The two PNGs are committed. |
| **2. Manifest and kit** | All three are in `MANIFEST.sha256` and in `kit.json` → `motion_identity`, with their classification, status and records. The technical records are `motion/outro/METADATA.md`/`.json` and `motion/lower_thirds/METADATA.md`/`.json`, plus the library records. |
| **3. Classification** | The outro is an **approved secondary cinematic motion identity**. Its glow is written as a **named exception for this animated asset only**, beside both no-glow rules (`BRAND_GUIDELINES.md` §12, §13), so the rule stays true everywhere else. The same classification appears in `FINAL_ASSET_MANIFEST.md` §1 and §3.5. |
| **4. Migration list** | `BRAND_GUIDELINES.md` §14 and the outro record list the open items: no 16:9 version; no silent version; audio −11.3 LUFS integrated with a −0.1 dBFS peak, needing levelling against programme audio; no colour tags; no layered or alpha source. The outro is not integrated into Pulse Check. |
| **5. Lower thirds** | They are **creative references, not production-approved overlays**, with the owner's implementation wording. Your measurements are confirmed: panel boxes 2.8 / 3.4 / 70.1 / 5.7 % and 4.0 / 3.6 / 88.5 / 1.7 %; panel alpha 253; stray alpha ≤ 3; no text; not production resolution. The vertical panel sits in the bottom 11.5 %. |
| **6. Heartbeat (one correction)** | Measured against the **locked canonical master**, which is GPT V2's (`FINAL_ASSET_MANIFEST.md` §2, locked 2026-11-25). The horizontal icon **matches it**: stroked aspect 1.43 against 1.416, stroke 1.02 × the canonical, IoU 0.89, 100 % of GPT V2's centre line inside the icon. The vertical icon is close (IoU 0.769, measured from 102 px). The "aspect 1.4–1.5 against 1.73, about half the stroke" finding compared the icon with `master/heartbeat.svg`, which is this kit's superseded v1 eye-drawn path (aspect 1.73). A production overlay must still render the canonical vector. |

**The tool and its outputs.** `tools/lower_third_record.py` (the same functions as `COMPARE_metrics.json` and the outro record) writes `motion/lower_thirds/METADATA.json` and the preview `previews/MOTION_03_lower_thirds.jpg`.

# Motion intake #2: the 16:9 outro (owner, 17:47 ET; amended by the owner and GPT, 17:49 ET)

```
b244adda2fd1c20aff73bac79954a6674a461dd5500e58f9b7edf1f47dd3ed17  motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4
2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c  motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4
```

Both outro masters were re-checked at 2026-11-25 18:40 EST: unchanged, and the 16:9 matches the owner's record (sha256 and 1,123,405 bytes).

**Brand kit only.** The 16:9 intake ran after F's QA, the REPORT update and the prerequisites were committed, as instructed.
- **Not written to:** `/home/ultron/protocol_pulse`, any pipeline worktree, or the owner's library, which was read only.
- **Not done:** nothing was normalised, regenerated or integrated.

| Item | What was done |
|---|---|
| **1. Preserve** | `cp` from `/tmp/homepage_reforge_refs/motion/`, then `sha256sum -c` and `cmp`: identical.<br>**Stored as** `motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4`, local only (gitignored), like the vertical, and tracked by sha256 in `motion/REGISTRY.json`, `MANIFEST.sha256` and `kit.json` (94 files rendered, 94 in the manifest, 0 differ).<br>**Records:** this kit's manifest JSON, and the library's record (added 17:51 ET), kept verbatim. The library's own copy is `cmp`-identical.<br>**Contact sheet:** `previews/MOTION_04_outro_16x9_frames.jpg`. |
| **2. Record** | `motion/outro/METADATA.md`, section "16:9 master", from ffprobe, volumedetect and ebur128.<br>**Pre-read:** every item confirmed (2560 × 1440; 4.458 s; 24 fps; H.264 High `yuv420p` at 1,871 kb/s; AAC-LC 32 kHz stereo at 132 kb/s; mean −14.0 / max −0.5 dB).<br>**Added:** integrated −12.0 LUFS, true peak −0.5 dBTP.<br>**What the file says:** an embedded label naming MiniMax (`ProduceID` `3267fa12bd167b1612b7ee24fe5fa507`), consistent with the stated provenance. |
| **3. Consistency** | **Duration and frame rate:** identical.<br>**Heartbeat complete:** f34 · 1.42 s against f37 · 1.54 s.<br>**Wordmark fully visible:** f58 · 2.42 s against f48 · 2.00 s.<br>**Waveform:** IoU 0.687 against GPT V2, with peak position 0.505 against 0.502; IoU 0.947 against the vertical's final frame.<br>**Typography:** stacked all-caps wordmark and only "The future is happening." in italic serif; "Money. Technology. Freedom." absent (confirmed).<br>**Palette:** within ΔE76 2.0 of the vertical, glow ring 3.5.<br>**Loudness:** 0.7 LU quieter than the vertical. |
| **4. Normalisation spec** | `motion/outro/METADATA.md`, "Production normalisation spec": loudness, format, timing, end card, colour and versions. Spec only; both masters are unchanged. |
| **5. Manifest** | `FINAL_ASSET_MANIFEST.md` §0.1, decision 13 and §3.5; `BRAND_GUIDELINES.md` §3, §7, §12 and §14; this file. |
| **Amendment (17:49 ET)** | **Masters:** both preserved.<br>**Sole tagline:** "The future is happening." recorded as the preferred sole tagline for future cinematic outro derivatives.<br>**Named exceptions:** the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment, in the guidelines and the manifest.<br>**Amended wording:** the earlier lines that read as a correction (`METADATA.md` typography row and migration notes; `12_INTEGRATION_PROPOSAL.md` §3). A search of every document found no recommendation to composite the web lockup or Space Grotesk over the end card; the amended lines now say not to.<br>**Boundary:** the lower-third notes keep Space Grotesk for pipeline-rendered names. That is live overlay text, not the outro end card, so the amendment does not reach it.<br>**Spec additions:** a full-duration version and a ~2-second evaluation. |

**Where this differs from the library record** (`pp_cinematic_outro_16x9_2560x1440_master.mp4.manifest.json`, 17:51 ET):
- **True-peak target.** It lists "at or below -1 dBTP". The spec uses the owner's −1.5 dBTP.
- **The open question it asks** ("decide whether the 16:9 end card needs the 'Money. Technology. Freedom.' line") is answered by the 17:49 amendment: the sole tagline is preferred.
- **Timing.** Its timings are approximate; the measured definitions are set beside them in `METADATA.md`.

**Found, for the owner.** A ~2-second short-form derivative with the sole tagline cannot be cut from the 9:16 master. Its second line begins 3 frames after the tagline is fully visible, which leaves no hold, so a sole-tagline 9:16 needs a regenerated end card (not authorised now). The 16:9 master yields one by the stated rule.
