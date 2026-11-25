DONE 79813e6e8

```
2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c  motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4
ab55d9a1c0d29daef19fd8635f5a2c64d08b886a40acf6ed48b313ab1f3099cc  motion/lower_thirds/pp_lower_third_reference_16x9_1672x941.png
61cf4e2ccb106315016b3c8e2e783946feee4ed8d4be78c99ea41e6317f1c7b3  motion/lower_thirds/pp_lower_third_reference_9x16_941x1672.png
```

The three sha256 values were checked at 2026-11-25 13:22 EST: 3 of 3 match the owner's records.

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
