# Display-font candidates: evaluation copies (2026-11-25)

**Purpose.** The "Intelligent Optimism" art direction of 2026-11-25 authorised these downloads for the typography comparison only. No candidate is added to prototype E or to any page. Results: `brand/TYPOGRAPHY_RECOMMENDATION.md`, `brand/previews/TYPE_0*.jpg`, `brand/TYPE_metrics.json`.

**Source.** The official Google Fonts library repository, `github.com/google/fonts`, folder `ofl/`, downloaded at 12:06 ET with `curl` (no package manager). Every file was checked twice: against the repository's git blob id when it was listed, and again at the commit that last changed its folder. Result: 12 of 12 files match.

**Storage.**
- The TTF binaries stay local; `brand/.gitignore` excludes `fonts/candidates/**/*.ttf`.
- Each folder's `OFL.txt` and `METADATA.pb` are committed.
- To restore a binary, fetch its permalink below and compare the sha256.

## Fonts

| Candidate | Version (name ID 5) | Axes | Designer | Upstream | File | Bytes | sha256 |
|---|---|---|---|---|---|---|---|
| **Space Grotesk** | Version 2.000 | wght 300–700 | Florian Karsten | https://github.com/floriankarsten/space-grotesk | `SpaceGrotesk[wght].ttf` | 136,676 | `acad6de1fc93436f5c0f1f4137751ef04f1aea3063e7036535970ffcfbd79f72` |
| **Sora** | Version 2.000 | wght 100–800 | Jonathan Barnbrook, Julián Moncada | https://github.com/sora-xor/sora-font | `Sora[wght].ttf` | 111,400 | `84ff7096ae3ec6c8be47d906d1a0ba4de7f2ce78c615275c77301964a316e16c` |
| **Manrope** | Version 4.505 | wght 200–800 | Mikhail Sharanda | https://github.com/googlefonts/manrope | `Manrope[wght].ttf` | 164,700 | `3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6` |
| **IBM Plex Sans** | Version 3.201 | wght 100–700, wdth 75–100 | Mike Abbink, Bold Monday | https://github.com/googlefonts/plex | `IBMPlexSans[wdth,wght].ttf` | 537,244 | `3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3` |

## Licence: SIL Open Font License 1.1

| Family | Copyright line (OFL.txt) | Reserved Font Name | OFL.txt sha256 |
|---|---|---|---|
| Space Grotesk | Copyright 2020 The Space Grotesk Project Authors (https://github.com/floriankarsten/space-grotesk) | none | `564ce565c371c5e5bbf286006565a7c9aa55a9f56e7ca58d56e05d649dd61a72` |
| Sora | Copyright 2019 The Sora Project Authors (https://github.com/sora-xor/sora-font) | none | `ba0b9729c9428ba79a0459ab8ec575791b51509dbec213e383d0316d37fec299` |
| Manrope | Copyright 2018 The Manrope Project Authors (https://github.com/googlefonts/manrope) | none | `58172e0c0fac2cda8a37b348164bb55e44b0e69051e557e92b1d3f6910141f7b` |
| IBM Plex Sans | Copyright © 2017 IBM Corp. with Reserved Font Name "Plex" | **Plex** | `7e6b2818edbd8f6a01ae80641cc8f16a51080d08fb4e532be3a0b6f74adb07da` |

- **What the OFL allows.** Subsetting, converting to WOFF2 and self-hosting.
- **Reserved Font Name.** A modified copy must not carry a Reserved Font Name. Of these candidates, only IBM Plex Sans has one ("Plex").
- **Licence file.** Ship `OFL.txt` with any self-hosted copy.

## Permalinks (pinned commits)

- **Space Grotesk** at commit `00a38a53f92aef923b9353f40128e8f4552ddae4`:
  - `METADATA.pb`: https://raw.githubusercontent.com/google/fonts/00a38a53f92aef923b9353f40128e8f4552ddae4/ofl/spacegrotesk/METADATA.pb (sha256 `3713adf5c1a21affdbede103b6bb23f551d4195771fa8bc1b91ce813bd1623ee`)
  - `OFL.txt`: https://raw.githubusercontent.com/google/fonts/00a38a53f92aef923b9353f40128e8f4552ddae4/ofl/spacegrotesk/OFL.txt (sha256 `564ce565c371c5e5bbf286006565a7c9aa55a9f56e7ca58d56e05d649dd61a72`)
  - `SpaceGrotesk[wght].ttf`: https://raw.githubusercontent.com/google/fonts/00a38a53f92aef923b9353f40128e8f4552ddae4/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf
- **Sora** at commit `a926665019d3f7f25c8b1212cecbfa871e70de82`:
  - `METADATA.pb`: https://raw.githubusercontent.com/google/fonts/a926665019d3f7f25c8b1212cecbfa871e70de82/ofl/sora/METADATA.pb (sha256 `02662b9eb0e843a22cd88d3574b76a209b152ab90ec6945f406ee36d893401ab`)
  - `OFL.txt`: https://raw.githubusercontent.com/google/fonts/a926665019d3f7f25c8b1212cecbfa871e70de82/ofl/sora/OFL.txt (sha256 `ba0b9729c9428ba79a0459ab8ec575791b51509dbec213e383d0316d37fec299`)
  - `Sora[wght].ttf`: https://raw.githubusercontent.com/google/fonts/a926665019d3f7f25c8b1212cecbfa871e70de82/ofl/sora/Sora%5Bwght%5D.ttf
- **Manrope** at commit `b31870aff700ab7a1d74fa0c6887d95beb9e0037`:
  - `METADATA.pb`: https://raw.githubusercontent.com/google/fonts/b31870aff700ab7a1d74fa0c6887d95beb9e0037/ofl/manrope/METADATA.pb (sha256 `fb204147a7c16d009d4fa53248b6075bc941d7adfa450a825bc5d4cef2f9ded9`)
  - `Manrope[wght].ttf`: https://raw.githubusercontent.com/google/fonts/b31870aff700ab7a1d74fa0c6887d95beb9e0037/ofl/manrope/Manrope%5Bwght%5D.ttf
  - `OFL.txt`: https://raw.githubusercontent.com/google/fonts/b31870aff700ab7a1d74fa0c6887d95beb9e0037/ofl/manrope/OFL.txt (sha256 `58172e0c0fac2cda8a37b348164bb55e44b0e69051e557e92b1d3f6910141f7b`)
- **IBM Plex Sans** at commit `0b58fb370093f9a9f4ff785d94405710b79de67c`:
  - `IBMPlexSans[wdth,wght].ttf`: https://raw.githubusercontent.com/google/fonts/0b58fb370093f9a9f4ff785d94405710b79de67c/ofl/ibmplexsans/IBMPlexSans%5Bwdth%2Cwght%5D.ttf
  - `METADATA.pb`: https://raw.githubusercontent.com/google/fonts/0b58fb370093f9a9f4ff785d94405710b79de67c/ofl/ibmplexsans/METADATA.pb (sha256 `85f7e73668461cfacc4d9ecf94a7b67dd14dc24a71c0ae2cecd36215f0ca856c`)
  - `OFL.txt`: https://raw.githubusercontent.com/google/fonts/0b58fb370093f9a9f4ff785d94405710b79de67c/ofl/ibmplexsans/OFL.txt (sha256 `7e6b2818edbd8f6a01ae80641cc8f16a51080d08fb4e532be3a0b6f74adb07da`)

To verify a restored file: `curl -sL '<permalink>' | sha256sum` gives the value in the table above.

## Faces rendered from Google Fonts (already used by the site, not downloaded here)

| Face | How it was rendered | Version served |
|---|---|---|
| Inter | Chromium loading `fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..700`. This is the family E already uses, requested with its optical-size axis so the tuned candidate can use the Display cut. | `fonts.gstatic.com/s/inter/v20` |
| JetBrains Mono | same, `JetBrains+Mono:wght@600` | `jetbrainsmono/v24` |
| Fraunces | same, `Fraunces:opsz,wght,SOFT,WONK@36,600,0,0`, E's own request | `fraunces/v38` |

The served versions above are taken from the font URLs Chromium loaded (`TYPE_metrics.json`, `faces_loaded`). Every face on both sheets reported `loaded`, so no look-alike or system fallback is shown.
