# 11 — Prototype E: The Future Is Happening (concept)

**Preview:** `http://127.0.0.1:5078/E/` (localhost only). **Baseline:** prototype D at `268e953ca`, which is unchanged; A, B, C and D rebuild byte-identical. **QA:** `10_E_QA.md`. **Brand kit:** `brand/`.

E is a controlled brand evolution of D, not a new application. It keeps all of D's engineering:
- the instrument strip with honest LIVE / STALE / UNAVAILABLE states;
- source time kept separate from check time;
- the approved-only Pulse Check contract;
- the eligibility screen E1–E4, unchanged;
- browser-local saves and "Since you were here";
- the persistent mobile tab bar and Book Terminal discovery;
- deterministic rendering;
- zero inference per request.

What changed is the voice, the palette, the type, and how the first screen decides what leads.

## 1. What changed from D, and why

| Area | D | E | Why |
|---|---|---|---|
| Thesis | "Bitcoin intelligence. Without the noise." (Inter 800, red second line) | **"The future is happening."** with **"Money. Technology. Freedom."** in Fraunces, plus the standfirst "Independent intelligence on the technologies reshaping money, power and freedom. Our reporting starts with Bitcoin." | The owner's locked copy. The standfirst states the broader territory and says plainly that Bitcoin is where the reporting is today, so no vertical is implied that does not exist. |
| Palette | black, red accent, red section rules | Forest Charcoal / Warm Ivory surfaces, Protocol Orange accent, green only for LIVE, gold for STALE, red only for errors (none appear in any public state) | The owner rejected the crash-red mood. Every colour comes from `brand/tokens.json`, and E's CSS is checked against it (E-Q5). |
| Type | Inter for everything; JetBrains Mono for data | **Fraunces** for the wordmark, thesis and headlines; Inter for interface and body; JetBrains Mono for numbers only | Premium editorial typography. Fraunces is already the Sovereign Library's serif, so the homepage and the Library now share a voice. |
| Logo | red stroke icon plus Inter wordmark | orange heartbeat plus the outlined Fraunces lockup, as an inline SVG (graphic contrast ≥ 3:1 on both surfaces) | The heartbeat stays the principal symbol, in Protocol Orange. |
| Lead slot | the Pulse Check poster always held the hero; with no episode, half the hero said so | the hero holds, in order: an authorised Pulse Check ≤ 7 days old, a verified item, the newest eligible item that passes **P1**, or "The network, right now" | "Do not dedicate half the screen to announcing that a video does not exist." Pulse Check now leads only when it exists; otherwise it is one compact card in "Original & amplified" (E-Q4). |
| Prominence | eligibility only, so the Coldcard theft headline led "Latest reporting" | **P1**: an unverified item with a consequential claim (theft, hack, heist, fraud, seizure, lawsuit, insolvency, vulnerability …) never takes the lead, the latest band or a first screen | The owner: "Do not present unverified consequential claims in prominent homepage positions." E1–E4 are untouched; P1 only decides placement (E-Q1). |
| Lead treatment | n/a | typographic: kicker, Fraunces headline, standfirst, "Not yet source-checked"; a modest thumbnail on desktop, none on phones | The feed's images are automatic stock photographs (the bank-bond story shows people gaming). Enlarging them undermined credibility. |
| Mobile first screen | strip, two-line thesis, a 16:9 poster saying no episode exists, then the brief's head | strip, a one-line thesis with the brand line, the lead headline, then the next band's head, all above the tab bar | Real content in the first viewport (D-Q6 re-run on E). |
| Network | blocks, fees, epoch, hashrate, mempool | the same, plus a **block-cadence** chart: minutes between the last ten blocks against the 10-minute target | A compact network visualisation that is real data, not decoration. |
| Media | "Amplified" clips | "Original & amplified": Pulse Check (ours) first, then picks from other channels, labelled as such | Separates original from amplified media. |
| Library | "The Book Terminal" placeholder shelf | "The Sovereign Library": placeholder covers set in Fraunces, links to `/media#books` only | Book Terminal's serif and editorial identity, kept on the homepage. |
| Themes | dark only | dark and light, both designed (§2) | Owner requirement. |
| Favicon | none in the prototype | the kit's transparent orange SVG favicon, inline | |

**Removed from D:**
- the red glow and grid behind the poster, the skewed outlined "PULSE CHECK" type and the red horizon;
- the big "not yet available" panel in the hero;
- the duplicated "Latest reporting" title.

## 2. Dark and light surfaces

| | Dark: "the instrument at night" | Light: "the morning paper" |
|---|---|---|
| Surfaces | Forest Charcoal `#141C18` with panels a step lighter (`#1E2621`, `#282F2B`). The green undertone reads as calm and deliberate, not the pure black of a trading terminal. | Warm Ivory `#F6F3EB`, lighter cards `#FBFAF7` and a slightly darker strip `#ECE9E2`. It reads like paper rather than a white screen, so long reading is comfortable and the brand feels editorial. |
| Text | ivory, sage secondary (8.3:1) | charcoal (15.66:1), dark-sage secondary `#3F5047` |
| Accents | master Protocol Orange `#F7931A` everywhere (≥ 5.97:1 on every dark surface) | master orange stays only as a fill (buttons, where the label is charcoal). The marks become orange-600 `#C17003` (≥ 3:1) and small orange text orange-700 `#995802` (≥ 4.6:1), because master orange on ivory is 2.07:1. |
| States | green `#67D8A0` LIVE, gold `#F8C15C` STALE | green-600 `#0F9662` LIVE, gold-700 `#886101` STALE; derived so the dots stay legible on ivory |
| Shared | The Pulse Check poster stays dark in both themes, like a video frame. The layout, type and states are identical; only the tokens change. | |

**Choosing the theme.** The page follows the operating-system preference. A header toggle overrides it and is remembered in the browser; `?theme=` forces it for review. The live site already switches `data-theme` on `<html>` with the key `pp-theme` (`templates/base.html:460-475`). E uses the same attribute, and integration should adopt the site's key (`12_INTEGRATION_PROPOSAL.md`).

## 3. Editorial behaviour, unchanged and new

- **Unchanged from D.**
  - Eligibility E1–E4 (`prototypes/_data/eligibility.json`): 7 of 15 snapshot items are eligible.
  - The three publication gates and the approved-only contract.
  - LATEST appears only for an authorised episode up to 36 hours old.
  - No workflow vocabulary in public states.
  - "Verified" means a verification record exists; a Protocol Pulse URL is not evidence.
- **New: P1 (prominence).**
  - Of the 7 eligible items, 2 make unverified consequential claims: "Coldcard's Weak Seeds Led to $242M Bitcoin Thefts" and "North Korea's $247M Binance Heist Routed Through One Mixer".
  - E shows both only as text rows in the lower "More reporting" list.
  - The lead is "UniCredit's Bitcoin Bond: A Game of Patience in Italy", labelled "Not yet source-checked".
  - `?qa=eligibility` shows E1–E4, P1 and where each item was placed.
- **Never a manufactured lead.** With no eligible item in the last 36 hours, the hero says so and shows the live network instead (`?lead=none`).
- **AI and general-technology stories.** They stay hidden, because they fail E2 (Bitcoin relevance). The broader brand does not reclassify them; covering those areas needs its own rules and verification.

## 4. What E does not decide

- **Brand approval.** The brand kit's geometry, wordmark and colours wait for the owner and GPT. E is the homepage candidate that uses them.
- **Integration.** Every shared file it would touch is listed in `12_INTEGRATION_PROPOSAL.md`.
- **Pulse Check.** It is frozen: E only reads the publication record, exactly as D did.
