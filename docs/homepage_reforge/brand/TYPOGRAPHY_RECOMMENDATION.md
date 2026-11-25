# Typography: Intelligent Optimism (approved 2026-11-25)

**Status: APPROVED by the owner at 12:47 ET on 2026-11-25.** What was approved:
- Space Grotesk 600 with ss02 + ss03 enabled;
- the responsive tracking, from −0.025 em at 56 px tapering to 0 at 17 px;
- Inter 600 for headings below 17 px.

**What stays as it is.**
- Nothing is implemented: prototype E and all of its QA evidence are preserved, and no font has been added to any page.
- The bounded implementation and integration assignment will be authorised separately.
- There will be no further font exploration, logo redesign or Prototype F.
- The corporate wordmark is not part of this decision: GPT V2's outlined sans wordmark and lockups were locked earlier the same day.

**Evidence**, all rendered and measured by `brand/tools/type_compare.py`:
- Sheets: `previews/TYPE_01_comparison_dark.jpg` and `previews/TYPE_02_comparison_light.jpg`, 2000 px wide.
- Every number below: `TYPE_metrics.json`.
- Font sources, versions, licences and sha256 values: `fonts/CANDIDATES.md`.

**What the sheets show.**
- **Sizes.** Each sheet sets the same content at E's own CSS sizes.

  | Element | Desktop | Mobile |
  |---|---|---|
  | Nav lockup | 24 px | 22 px |
  | Hero | 56 px | 28 px |
  | Brand line | 20 px | 15 px |
  | Lead headline | 36 px | 23 px |
  | List headline | 21 px | 17 px |

  The mobile column is a 390 px frame.
- **Pairings.** Every candidate is shown with Fraunces (feature and Library), Inter (standfirst and metadata) and JetBrains Mono (figures).
- **Content.** Headlines, filing times and figures come from E's development snapshot (captured 2026-11-24 15:33 ET), labelled as a snapshot.
- **Faces.** Every face reported `loaded` in Chromium; no look-alike was substituted. All four downloads succeeded, so no candidate is marked NOT RENDERED.

## The locked hierarchy (owner, 12:47 ET)

| Role | Typeface |
|---|---|
| Corporate wordmark | the existing approved GPT V2 outlined lockup, unchanged |
| Hero, major section headings and news headlines | **Space Grotesk 600** (ss02 + ss03, the tracking below; nothing smaller than 17 px) |
| Headings below 17 px | Inter 600 |
| Selective editorial features and the Sovereign Library | Fraunces |
| Interface, metadata and body | Inter |
| Numerical intelligence | JetBrains Mono |

The tuning is part of the recommendation:

| Setting | Value | Why |
|---|---|---|
| Weight | **600 only** | The wordmark is outlined paths, so it needs no font file. At 56 px, 600 already carries the hero. 700 would look heavier still on Forest Charcoal, where light text on a dark ground already reads bolder. |
| Letterforms | **ss02 + ss03 always on** | Space Grotesk's default `y` and `g` end in flat, squared hooks inherited from Space Mono. In the locked line "Money. Technology. Freedom." the two `y`s resemble Cyrillic у at 15–23 px. The alternates give a conventional diagonal `y` and an open `g`. The rest of the face's character is unchanged: squared bowls, flat terminals, the `a`, `G`, `R` and `t`. The sheets show the default forms in a dashed inset for comparison. |
| Tracking | −0.025 em at 56 px, −0.016 at 36, −0.011 at 28, −0.008 at 23, −0.005 at 21, 0 at 17 (linear between) | The face's spacing comes from a monospace ancestor and opens up at display sizes. |
| Line breaks | "The future is / happening." on desktop; one line on mobile | The deliberate desktop break gives "happening." its own line. |
| Smallest size | 17 px | Below 17 px, headings use Inter 600. |

## Why Space Grotesk (the owner's four criteria)

| Criterion | Space Grotesk | Sora | Manrope (700) | IBM Plex Sans | Inter, tuned |
|---|---|---|---|---|---|
| **Character** | Authored and technical: squared bowls, monospace rhythm. Its open counters keep it optimistic. Shares ancestry with JetBrains Mono and contrasts cleanly with Fraunces. | Wide and soft-geometric. It was made for the SORA network project (upstream `github.com/sora-xor/sora-font`), the crypto association the brief rules out. | Friendly, open, generic fintech/SaaS. The least recognisable with the logo removed. | Engineered and credible, but IBM's own corporate voice (Reserved Font Name "Plex"). Its cut terminals read cool rather than optimistic. | Crisp but ubiquitous. Hero, UI and wordmark become one family: the generic premium-editorial look the brief wants to leave. |
| **Mobile readability** (390 px frame, 358 px measure) | Hero 318 px on one line. Lead 2 lines, list 2 lines. Smallest x-height (0.486 em), hence the 17 px floor. | Hero 332 px. The list headline fills 349 of 358 px: the widest. | Hero 326 px. Large x-height (0.540 em). | Hero 310 px. x-height 0.522 em. | Hero 304 px: the narrowest. |
| **Dark and light** (stem ÷ x-height at the weight shown) | 0.237: mid-range, holds on both surfaces | 0.262: heaviest, blooms on Forest Charcoal | 0.227 at 700. Its 600 measures 0.194 and looks thin on Warm Ivory. | 0.244 | 0.242 |
| **Transfer** (self-hosted Latin WOFF2, one weight) | **12.7 KB** (smallest) | 14.1 KB | 13.2 KB | 14.7 KB (Google serves 24.3 KB for the same weight) | 18.1 KB for a static Display cut, or +24.5 KB to switch E's Google Inter to the optical-size file |
| **Fallback fit** (Arial Bold `size-adjust` needed) | **101.0%** (closest to 100 %) | 106.0% | 100.4% | 96.6% | 94.1% |

**Distinctiveness depends on the system, not the face alone.** Space Grotesk is freely distributed through Google Fonts, so the face on its own cannot make the site distinctive. What makes it ours is the combination:
- the tuned letterforms;
- the Fraunces and JetBrains Mono pairing;
- the palette;
- the three signatures below.

## Optical reasoning at each size

| Size | Element | Setting | Reasoning |
|---|---|---|---|
| 24 / 22 px | Nav lockup | GPT V2 outlined lockup (locked); nav links stay Inter 500 14 px | No font file is involved. The candidate-set wordmarks on the sheets are for comparison only. Next to Space Grotesk headlines, the Inter Display wordmark is the calmer, corporate voice: two related grotesques with different jobs. |
| 56 px | Desktop hero | 600, −0.025 em, line-height 1.02 (E's) | At display size the spacing inherited from a monospace reads loose, so tracking tightens as size grows. The break after "is" keeps "happening." whole. |
| 36 px | Lead headline (desktop) | 600, −0.016 em, 1.12 | Wraps to two lines on the sheet's desktop column; the longest line is 788 px. E's lead height reservation was tuned with Fraunces, so re-measure it in implementation. |
| 28 px | Mobile hero | 600, −0.011 em, 1.02 (E's) | One line at 318 of 358 px, so the hero costs one line of the first screen. The brief: reporting stays immediately reachable. |
| 20 / 15 px | Brand line | 600, +0.01 em, text-2 colour | The two `y`s are why ss03 matters. Slight positive tracking keeps the three short words apart at 15 px (216 px wide). |
| 23 / 21 px | Mobile lead, desktop list | 600, −0.008 / −0.005 em | Here the default hooks would start to read as other letters. The conventional `y` and `g` keep words whole. |
| 17 px | Mobile list headline | 600, 0 em, 1.25 | This is the floor. At 17 px Space Grotesk's lowercase is about 8.3 px tall (x-height 0.486 em), which still reads comfortably on the sheet. Smaller headings switch to Inter 600, whose text cut has a larger x-height (0.546 em in E's own Inter file) that suits 14–16 px. |

## Transfer cost against E's 291.0 KB mobile load

**Method.**
- **File sizes.** Subsets were made here from the official files:
  - Google's Latin range, unhinted;
  - kerning, ligatures, marks and figure features kept, plus ss02/ss03 for Space Grotesk;
  - repeatable byte for byte.
- **Header allowance.** A self-hosted font adds its file plus response headers. That overhead is 0.6 KB per request, measured on E's own Inter request: 48.4 KB file, 49.0 KB transferred.

| Option | Files added | Bytes added | Projected mobile load | Requests |
|---|---|---|---|---|
| **Space Grotesk 600 (recommended)** | 1 | 12.7 KB + headers | **304.3 KB** | 24 |
| Space Grotesk 600 + 700 (not needed) | 2 | 12.7 + 12.2 KB | 317.1 KB | 25 |
| Space Grotesk variable 600–700 | 1 | 19.6 KB | 311.2 KB | 24 |
| Sora 600 | 1 | 14.1 KB | 305.7 KB | 24 |
| Manrope 700 | 1 | 13.2 KB | 304.8 KB | 24 |
| IBM Plex Sans 600 | 1 | 14.7 KB | 306.3 KB | 24 |
| Inter Display 600, self-hosted | 1 | 18.1 KB | 309.7 KB | 24 |
| Inter via Google's optical-size file (replaces E's Inter file) | 0 | +24.5 KB | 315.5 KB | 23 |

**Every option stays under the 400 KB budget.** The recommendation leaves 95.7 KB of headroom.

**Nothing else changes.**
- Fraunces (18.6 KB) stays, for the Sovereign Library captions and future features.
- Inter and JetBrains Mono are unchanged.

## Metric-compatible fallback

The values are computed against Liberation Sans Bold, which shares Arial Bold's metrics:
- `size-adjust` matches advance widths over the locked copy and a headline;
- the overrides then reproduce Space Grotesk's vertical metrics.

```css
@font-face{font-family:'Space Grotesk';src:url(/static/fonts/space-grotesk-600-latin.woff2) format('woff2');
  font-weight:600;font-style:normal;font-display:swap;unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Space Grotesk Fallback';font-weight:600;
  src:local('Arial Bold'),local('Arial-BoldMT'),local('Liberation Sans Bold'),local('LiberationSans-Bold');
  size-adjust:101.0%;ascent-override:97.4%;descent-override:28.9%;line-gap-override:0%}
:root{--display:'Space Grotesk','Space Grotesk Fallback',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif}
.display{font-family:var(--display);font-weight:600;font-feature-settings:'ss02','ss03'}
```

**Loading.**
- Preload the one file on pages whose hero uses it: `<link rel="preload" as="font" type="font/woff2" href="…" crossorigin>`.
- `swap` plus the width-matched fallback minimises reflow when the font arrives. CLS must still be measured in the implementation pass.
- This is the same pattern E already uses for Inter and Fraunces (`core_e.css` lines 2–5).

## Licence

Space Grotesk is under the **SIL Open Font License 1.1**: "Copyright 2020 The Space Grotesk Project Authors", with **no Reserved Font Name**.
- **Permitted:** subsetting, converting to WOFF2 and self-hosting.
- **Obligations:**
  - keep the copyright notice;
  - ship `OFL.txt` beside the font file;
  - never sell the font file on its own.
- **Record:** `fonts/CANDIDATES.md` (version 2.000, google/fonts commit, sha256).

## What would change in E (proposal only)

The owner's instruction is not to touch E's prototype files, so none of this is done. In a bounded implementation pass, the changes would touch E-only files. No shared production CSS, global navigation or base template is involved.

| Where (E-only) | Now | Proposed |
|---|---|---|
| `core_e.css` `:root` and `@font-face` | `--serif` (Fraunces) drives all headings | Add the two `@font-face` rules and `--display` above; keep `--serif` |
| `E.html` `.hero h1` | Fraunces 600, clamp(40px, 3.7vw, 56px) / 1.02, −0.022 em; 28 px mobile | `--display` 600, same sizes; −0.025 → −0.011 em; ss02/ss03; desktop break after "is" |
| `.tagline` | Fraunces 600, 17–20 / 15 px, +0.02 em | `--display` 600, +0.01 em |
| `.lc h3` (lead) | Fraunces 600, 28–38 / 23 px | `--display` 600, −0.016 / −0.008 em |
| `.dv h3`, `.rows h3`, `.nlbox h3`, `.ps__title`, `.pcc h3` | Fraunces 600, 17–26 px | `--display` 600, tracking from the table above |
| `.dv__n` (ordinals 02, 03…) | Fraunces 600, 40 px, mark colour | `--display` 600, tabular figures. Ordinals are not data, so not JetBrains Mono. |
| `.poster__word` (Pulse Check poster) | Fraunces 600, 28–46 px | `--display` 600 |
| `.sh h2` (section headings: "Recent reporting", "The Sovereign Library" and the rest) | Inter 700, 12.5 px, capitals, +0.16 em | Space Grotesk 600 at 17 px or more (the locked hierarchy names major section headings; at 12.5 px the floor would make them Inter). Proposed: 20 px desktop, 18 px mobile, sentence case, keeping the 2 px mark-colour rule. The lettered-capitals style stays for kickers, in Inter. |
| `.clipc .ti` (video titles) | Fraunces 600, 16 / 14.5 px | Inter 600: below the 17 px floor, and these are third-party titles |
| `.shelf .cap`, `.cover-ph .t` (Sovereign Library) | Fraunces | **unchanged** |
| Fonts | Google Fonts Fraunces, Inter, JetBrains Mono | unchanged. Add `/static/fonts/space-grotesk-600-latin.woff2` (12.7 KB) and its `OFL.txt` |

**Unchanged:** tokens and colours, live/stale/unavailable states, publication gates, the P1 screen, mobile navigation, scripts and layout.

**Re-run E's QA after the change.** The checks: the throttled CLS probe (the lead and river height reservations were tuned with Fraunces), the a11y runs, the mobile transfer budget and the 36 checks in `10_E_QA.md`.

**Copy.** One phrase found while drafting the Evidence Strip (below) breaks the "no internal workflow language" rule. E's text reads "these items passed the eligibility screen and are not yet source-checked"; the reader-facing version would be "not yet source-checked" alone.

## Signatures (text and wireframe only; nothing built)

**Approved by the owner as design directions,** subject to real supporting data and the established editorial integrity requirements.

### A. The Signal Marker

```
 -^v-  LATEST REPORTING                                              All reporting →
 ────────────────────────────────────────────────────────────────────────────────────
 UniCredit's Bitcoin Bond: A Game of Patience in Italy
 …
 MORE REPORTING                                                      (no marker here)
 ────────────────────────────────────────────────────────────────────────────────────
```

- **Form.** The canonical heartbeat's compact one-spike form (the 16 px favicon simplification), 12–14 px tall.
  - Colour: Protocol Orange on Forest Charcoal; #C17003 on Warm Ivory.
  - It sits before the section label, `aria-hidden`; the label carries the meaning.
- **Functional reason.** It marks what Protocol Pulse itself produced, so a reader learns at a glance which sections are ours:
  - original reporting;
  - our own network measurements;
  - our own show (Pulse Check).

  Clips, podcasts and the Library are amplified or curated, so they get no marker. It also makes the page recognisable without the logo.
- **Rules.**
  - At most three per page.
  - Never on every divider.
  - Never used as a chart line (GPT V2's README: "Do not use the mark as a data chart").
  - Never animated: the animated heartbeat is GPT's separate assignment.

### B. The Evidence Strip

```
 UniCredit's Bitcoin Bond: A Game of Patience in Italy                 ← Space Grotesk 600
 PROTOCOL PULSE · Filed Nov 24, 11:14 ET · ◌ Not yet source-checked · Bitcoin    ← Inter 500, 12.5 px
                                                       │
    only with a verification record: ✓ Source-checked · 3 claims checked ↗   (green; the link opens the record)

 Amplified item:  VIA <PUBLISHER> · Published Nov 24 · Bitcoin
```

- **Functional reason.** Readers judge provenance from the same four fields in the same order under every headline:
  - source;
  - filing time (ET);
  - verification state;
  - topic.

  Recognisable consistency is the trust signal, and a recognisable brand element.
- **The verification rule (owner, 2026-11-25).** A verification badge requires actual supporting verification evidence: a verification record with checked claims.
  - The record lists each claim checked, the source it was checked against, and who checked it and when.
  - The badge links to that record.
  - **A source URL alone is not verification.** It earns attribution ("Source: …"), never a badge.
  - With no record, the strip says "Not yet source-checked".
- **Rules.**
  - Absence is stated neutrally ("Not yet source-checked", text-3 grey), never as an alarm.
  - Amber is reserved for genuinely stale or updated-after-filing states that a record supports.
  - Times use Inter with tabular figures. JetBrains Mono stays for quantities.
  - No internal terms in public copy: eligibility screen, P1, gate, fixture.
  - One line on desktop; it wraps to two at 390 px.

### C. The Network Instrument

```
 -^v-  THE NETWORK, RIGHT NOW                                  ● Live · checked ‹hh:mm:ss› ET
 Minutes between the last 12 blocks (dashed line: the protocol's 10-minute target)
  20 ┤                    ▇
  10 ┼ ─ ─ ─ ─ ─ ▇ ─ ─ ─ ─ ▇ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─      (schematic bars)
   0 ┤ ▃  ▅  ▇  ▂  ▇  ▇  ▃  ▅  ▂  ▇  ▃  ▅
      ‹height − 11›                       ‹height›
 Median ‹m› min · Next-block fee ‹f› sat/vB · Hashrate ‹h› EH/s (1-month estimate) · Source: mempool.space
```

- **Functional reason.** It answers "is the network behaving normally right now?" against the protocol's own scale: the 10-minute target. One meaningful chart replaces several decorative numbers.
- **What it builds on.** E's existing block-cadence chart and live/stale/unavailable states. The signature standardises its typography and caption; it is not a rebuild:
  - Space Grotesk title;
  - Inter labels;
  - JetBrains Mono figures;
  - a one-line plain-language caption.
- **Rules.**
  - Authentic data only.
  - Development fixtures carry the "Snapshot" badge, as on the TYPE sheets.
  - No sparkline without a labelled scale.
  - Stale turns the status amber with "last checked" time.
  - Unavailable shows the word "Unavailable", never an empty or invented chart.

## Not judged here

- **Platforms.** Rendering was Chromium on Linux only. iOS Safari and Windows were not checked, and the subsets are unhinted.
- **Scripts.** Only Latin was checked.
- **Reading.** Long-form reading was not tested; body text stays Inter.
- **Layout effects.** Real CLS and the lead's height with the new face. E's probes must run in the implementation pass.
- **Sizes.** Candidate tracking is a reasonable tuning per face, not a final spec. Only Space Grotesk's values are recommended.
