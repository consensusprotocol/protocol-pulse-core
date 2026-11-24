# 08 — D · The Living Newsroom: build specification (SPEC ONLY — NOT BUILT)

**Status:** **approved for a prototype build** by the owner on 2026-11-24, after GPT's review, with the binding amendments listed in the changelog below.
- D is built as a localhost prototype in `prototypes/D/`, and its QA is in `09_D_QA.md`.
- Integration needs separate authorisation.
- First written 2026-11-24 17:05 EST on branch `homepage-reforge` (local commits only, nothing pushed).

## Changelog

**2026-11-24 17:05 ET:** first version (Amendments 2 and 3); the whole document.

**2026-11-24: owner authorisation following GPT review** (binding, applied before the build):

| # | Change | Where |
|---|---|---|
| A1 | No editorial, Telegram or publication-gate chips anywhere in the public experience. They appear only in internal diagnostics and forced QA states (`?qa=gates`). The public fallback is a concise, polished unavailable-episode card ("Our next Pulse Check is not yet available.") or other previously authorised content. | §3, §5, §7 |
| A2 | **Latest Reporting** shows only items that pass minimum editorial eligibility checks: a working source, Bitcoin relevance, no known false, disputed or misleading material, and basic claim screening. An "unverified" label is not permission to amplify an unsafe claim. Verification covers the headline and the excerpt, not only the body. | §6.4, new §6.5 |
| A3 | Verification needs a **non-empty, sufficiently complete claim inventory**; an empty `claims` array fails. The verification hash covers the headline, the body and all displayed editorial text. | §6.2, §6.3 |
| A4 | **D-Q1 corrected:** the LATEST badge appears only for an authorised episode inside the 36 h freshness window. Older authorised episodes may stay playable, but are never presented as the latest edition. | §5, §10 |
| A5 | Keep the compact hero, the mobile-first editorial hierarchy, direct Books discovery and restrained Protocol Pulse branding. | §2 (already specified; unchanged) |
| A6 | Keep the < 400 KB initial mobile transfer (measured, cold cache, video excluded) and zero paid inference per request. | §7, §8 (unchanged) |
| B1–B6 | Accepted as recommended. | §11 |

**Process:** this workstream owns only `homepage_reforge`, `homepage_preview` and port 5078.

**Inputs:**
- Amendment 2: GPT's design review, with the verdicts recorded in `04_CONCEPTS.md`.
- Amendment 3: binding requirements on acceptance, performance budget and inference.
- The A/B/C sources in `prototypes/_src/`.
- The measured QA in `06_VISUAL_QA.md`.
- The Pulse Check contract, `07_PULSE_CHECK_CONTRACT.md`.
- The audit, `01_AUDIT.md`.

**Rule for every number below:** it comes from a recorded file named next to it. Estimates and unverified points are labelled as such.

## 0. The decision requested

**Approve building prototype D as specified here, after GPT's review.** **Granted on 2026-11-24, with amendments A1–A6** (see the changelog). The rules are the same as for A, B and C:
- the preview runs on localhost only (127.0.0.1:5078);
- no new dependencies, no spending, no paid inference;
- site content comes from the labelled snapshot;
- no production, shared-file or pipeline edits, and no push.

The questions in §11 marked **build** each have a recommended default. "Approved with defaults" is enough to start.

**Not requested here:**
- integration into production;
- the shared-file edits (`02_ISOLATION.md` §3);
- the cross-LLM audit spend;
- the push;
- the Turnstile fix (`SECURITY_FLAG_TURNSTILE.md`).

These are separate approvals, listed in `REPORT.md`.

## 1. What D is

| Source | Role in D | Taken | Left out, and why |
|---|---|---|---|
| **B · Cinematic Newsroom** | **Foundation:** identity, typography, editorial layout | black, white and red identity; masthead thesis; red editorial rules; numbered Intelligence Brief; Latest river; Amplified row; Book shelf; Pulse Check poster | a large thesis stacked above a large lead video; a LATEST badge and active play on a card with no authorised episode; monospace section heads |
| **A · Intelligence Terminal** | **Quantitative layer:** compact instruments and network visuals | live-state count; block strip; fee ladder; difficulty-epoch bar; hashrate sparkline; mempool backlog; the 24 h reference price with its own time | **instrument grid as hero:** it reads as a tool. **Terminal bar and clock:** the strip already covers them. **Lightning tile:** a stale, inconsistent source (`LESSONS.md` L9). **Signal Engine panel:** empty narrative and a flat sentiment component; it stays in `/terminal` |
| **C · Sovereign Superapp** | **Retention:** brings readers back | Since You Were Here (only when it has enough to say), browser-local saves, catch-up on new briefs | **left rail:** duplicates the global nav. **Wallet card:** reads as a personal-finance dashboard. **Pull-to-refresh and the R shortcut:** new interaction surface with no editorial return. **First-visit explainer card** |

**Carried over from A/B/C unchanged:**
- three data states, LIVE / STALE / UNAVAILABLE, with no plausible fallbacks;
- every time in ET;
- snapshots labelled as such in the preview;
- the global nav link set;
- 44 px touch targets;
- no banned hues.

**New with Amendments 2 and 3:**
- the state colour code and less monospace (§4);
- gated Pulse Check (§5);
- featured articles must be verified (§6);
- source time kept separate from polling time, and zero paid inference (§7);
- a < 400 KB budget with a dependency elimination plan (§8);
- the audit's acceptance criteria (§10).

## 2. Section order

### 2.1 Desktop (reference 1440 × 900; 1320 px container, as in B)

| # | Section | What it shows | Above the fold at 1440 × 900 (estimate) |
|---|---|---|---|
| 1 | Global nav | current link set (`chrome_top.html`) | yes |
| 2 | **Live instrument strip** (thin, ≤ 44 px) | Five items, each with a state dot: BTC/USD with its 24 h change (neutral arrows, §4); block height with "mined X min ago"; next-block fee; hashrate; next difficulty adjustment. At the right end: "4 live · 1 stale · 0 unavailable · checked 16:41:12 ET". | yes |
| 3 | **Hero, two columns (5 / 7)** | **Left column:**<br>• the edition line (ET weekday and date);<br>• the thesis H1 on two lines: "Bitcoin intelligence. / Without the noise.";<br>• a one-sentence standfirst;<br>• "Read today's brief", and "Watch Pulse Check" only when an authorised episode exists;<br>• a text link, "Explore the Book Terminal";<br>• for returning visitors only, the one-line Since You Were Here (§2.3).<br>**Right column:** the Pulse Check slot (§5), i.e. the latest **publicly authorised** episode, otherwise the alternate verified feature, otherwise the designed ABSENT card.<br>Never a large headline stacked above a large video. | yes (hero ≈ 570 px) |
| 4 | **Three editorial developments** (full width, 3 columns) | B's numbered brief laid out horizontally: number, headline, a two-line excerpt cut at a sentence end, "Filed HH:MM ET", and a verification badge. **Verified items only** (§6). Fallback: §6.4. | section head and first lines (estimate) |
| 5 | **Recent intelligence (8/12) with a Network Pulse rail (4/12)** | **Left:** B's Latest river: image, headline, excerpt, Filed time, verification marker, and a "new since your last visit" dot.<br>**Right:** A's compact instruments, stacked: 4-block strip, fee ladder, difficulty epoch, 30-day hashrate sparkline, mempool backlog. Each instrument shows both times (§7). | no |
| 6 | **Amplified** | B's 4-up clip row (channel and its publish date); a podcast row only if the newest episode is ≤ 30 days old | no |
| 7 | **Book Terminal** | B's 6-cover shelf from the Book Terminal feed, linking only to their routes. Covers are labelled PLACEHOLDER until the feed exists. | no |
| 8 | **Saved on this device** (only when n > 0) | C's saved list (title and Filed time), with a "Clear saved" control | no |
| 9 | Newsletter, then footer | B's newsletter box; current footer links | no |

**Why recent intelligence comes before Network Pulse on desktop:** it keeps the page a publication first ("a premium media product, not an internal monitoring tool"). The Amendment lists Network Pulse, Amplified, Book Terminal and recent intelligence below the developments without fixing an order. To put Network Pulse first as a full-width band instead, see question B1.

### 2.2 Mobile (390 × 844, plus SE 375 × 667 and iPad 820 × 1180)

| # | Section | Rule |
|---|---|---|
| 1 | Compact header (56 px: brand, search, menu) | current chrome |
| 2 | **Live market strip** (≤ 52 px) | **Row 1:** BTC with its 24 h change, block, fee, each with a state dot.<br>**Row 2:** the state count and the "checked" time.<br>Hashrate and the adjustment move to Network Pulse. Below 380 px wide, the fee wraps to row 2. |
| 3 | **Thesis on two lines** (~30 px type) | No standfirst and no CTAs on mobile. A returning visitor with enough history gets one expandable Since You Were Here line. |
| 4 | **Pulse Check poster with authorised episode metadata** | full-bleed 16:9 poster. Title, ET date, duration and the play facade appear only for an authorised episode; otherwise the alternate verified feature, or the ABSENT card (§5). |
| 5 | **Intelligence Brief** (the three developments) | **Its head and first headline start inside the initial viewport**, above the 64 px tab bar (checked by D-Q6) |
| 6 | Recent intelligence | headline rows with thumbnails on the right (B mobile) |
| 7 | **Network Pulse** | **below** the primary editorial content (Amendment 2); 2-column tiles; the block strip shows 3 blocks |
| 8 | Amplified (2 × 2), Book shelf (3-up), Saved (if any), newsletter, footer | |
| — | **Persistent five-tab bar** | Home / News / Intel / Media / Books (`chrome_bottom.html`); Books goes to `/media#books`, so the books are always one tap away |

**Initial-viewport estimate, 390 × 844** (CSS px, from the A/B/C component sizes; not a measurement — D-Q6 confirms it):

| Element | Height |
|---|---|
| header | 56 |
| strip | 52 |
| thesis | ~100 |
| poster (390 × 9/16) | 219 |
| caption | ~100 |
| **total** | **~527** |

That leaves ~253 px of the 780 px above the tab bar: the brief's head (~40 px) plus the first development (~110 px). On the SE, only the brief's head is expected to show.

### 2.3 Since You Were Here, catch-up and saves (from C, restrained)

**When it appears.** All three must hold; otherwise it is not rendered at all:
- a stored visit (`pp.hp.v2.visit`, on this device) from at least 30 min and at most 30 days ago;
- at least two of its deltas computable from metrics that are LIVE right now;
- a deliberate first visit gets no explainer card (the "?" tooltip explains it).

**What it says.** Editorial items first, money last:
> Since Tue 09:14 ET · 3 new briefs · new Pulse Check · 147 blocks found · BTC ▲ 2.1 %

- "3 new briefs" filters the river to items filed since the last visit: that is the personal catch-up.
- The price is one neutral item, never a coloured hero chip.

**When a visit is saved.** C saves a visit on every `visibilitychange` to hidden (`prototypes/_src/C.html:311-313`), so switching tabs resets the baseline. D saves on `pagehide` only, after ≥ 10 s visible, at most once every 30 min.

**Saves.**
- A bookmark on every brief and river item.
- The saved list appears only when n > 0.
- Stored on this device only, sent nowhere, with a "Clear saved" control.

## 3. Component list with provenance

Paths are in `docs/homepage_reforge/prototypes/_src/` at commit `46c0efbaa`. Line ranges are given as CSS · markup · JS.

| D component | From | Source (lines) | Change for D |
|---|---|---|---|
| Global nav, mobile sheet | shared | `chrome_top.html:7-59` | none (the link set is frozen); the prototype ribbon `:2-6` stays in the preview only |
| Footer, five-tab bar, toast | shared | `chrome_bottom.html:1-10`, `:11-17`, `:18`; CSS `core.css:100-105,161-171` | none |
| Tokens, font fallbacks | shared | `core.css:4-32` | add `--live`, `--stale`, `--unavail` (§4) |
| Honest data layer | shared | `core.js:50-59` (DEFS), `:62-79` (state, age, source), `:88-107` (refresh, loop, pause when hidden), `:133-148` (QA states), `:160-167` (bindings) | fork to `core_d.js`: two timestamps per record, `expireAfter`, no "updated" label (§7) |
| State styling | shared | `core.css:107-122` | LIVE dot red → green, with no pulse animation; STALE amber; UNAVAILABLE grey ring; ages set in Inter |
| **Instrument strip** | **B** | `B.html` CSS `19-29,117-121` · markup `158-167` · JS `251-279` | five items on desktop, three on mobile. The status text says "checked" (poll time). B's "as of HH:MM:SS ET" prints the browser's clock (`B.html:278`), which is neither a poll time nor a source time; it is removed. |
| Live-state count | A | `A.html` CSS `26-31` · markup `169-173` · JS `299-303` | merged into the strip's right end |
| **Masthead / thesis** | **B** | `B.html` CSS `30-36,122-127` · markup `169-178` · JS `248-249` | becomes the hero's left column; CTAs conditional (§5) |
| Section head with red rule | B | `B.html` CSS `37-41` | heading set in Inter instead of mono (§4) |
| **Pulse Check card** | **B** | `B.html` CSS `42-60,128-137` · markup `180-193` · JS `298-310`; poster `core.css:137-160` | moves to the hero's right column. Play and metadata appear only for an authorised episode; LATEST only inside the 36 h window (§5, A4). The default view is the true state. |
| Unavailable-episode card; gate chips for diagnostics only | B (A and C similar) | `B.html` CSS `58-60` · JS `298,301-304`; `core.css:157-159` | **Public:** "Our next Pulse Check is not yet available." with no gate chips (A1). **`?qa=gates` only:** each gate's real state from the record (none / pending / granted / refused). |
| **Three developments** | **B** | `B.html` CSS `61-71,138-140` · markup `195-199` · JS `284-286` | three columns on desktop; verified only (§6); excerpts cut at a sentence end; category line hidden until a taxonomy exists (AC6) |
| **Recent intelligence river** | **B** | `B.html` CSS `72-79,141-145` · markup `203-206` · JS `287-289` | Filed time; verification marker; "new" dot for catch-up |
| **Network Pulse rail** | **A** | `A.html`:<br>• block strip: CSS `56-63` · markup `210-217` · JS `318-330`<br>• fee ladder: `48-50` · `190-195` · `332-336`<br>• epoch bar: `51-52` · `203-209` · `345-353`<br>• hashrate sparkline: `53-55` · `196-202` · `337-344`<br>• mempool: `218-223` · `354-358` | stacked rail; labels in Inter, values in mono; both times on every item (§7); heights reserved at every breakpoint (A shifts intermittently at 820 px: `06` §6, `A.html:146`) |
| 24 h reference price with its time | A | `A.html` JS `308-314` | kept: "vs $X at Nov 23, 16:41 ET", shown in the strip's detail |
| **Amplified** | **B** | `B.html` CSS `91-102,148-149` · markup `226-230` · JS `290-294` | podcast row only if the newest episode is ≤ 30 days old |
| **Book shelf** | **B** | `B.html` CSS `103-108,150-151` · markup `232-236` · JS `312-316`; cover placeholder `core.css:129-135` | unchanged; PLACEHOLDER until the Book Terminal feed exists |
| Newsletter box | B | `B.html` CSS `86-90` · markup `217-222` | unchanged in the prototype (it posts nothing). At integration it posts only after the Turnstile fix (`SECURITY_FLAG_TURNSTILE.md`) |
| **Since You Were Here** | **C** | `C.html` CSS `41-51` · markup `178-181` · JS `285-313` | one line, editorial deltas first, with the sufficiency rule and visit boundary of §2.3 |
| **Device-local saves** | **C** | `C.html` CSS `88-96` · JS `315-324,337-342`; `core.js:201-207` | a bookmark on brief and river items; the list only when n > 0; storage key `pp.hp.v2.*` |
| Inline icon sprite | shared | `icons.svg` (21 symbols) | none; replaces Font Awesome (§8) |

**Not used** (reasons in §1):

| Source | Component | Lines |
|---|---|---|
| A | terminal bar | `A.html:20-31,165-175` |
| A | Lightning cell | `:224-229,359-363` |
| A | Signal Engine panel | `:88-95,384-390` |
| B | Markets & Network box (replaced by the rail) | `B.html:81-85,208-216` |
| C | wallet card | `C.html:52-67,210-223` |
| C | left rail | `:21-28,153-163` |
| C | pull-to-refresh | `:35-36,369-376` |

**How D is built:**
- A, B and C stay byte-identical: they are the reviewed artifacts.
- D builds from `_src/D.html`, `core_d.css` and `core_d.js` (forked from `core.*` at `46c0efbaa`).
- `build_prototypes.py` gains a per-page core mapping.
- `capture.py`, `cls_probe.py` and `check_brand.py` run on D unchanged.

## 4. Visual system: B's identity, with the Amendment 2 adjustments

| Element | A/B/C today | D |
|---|---|---|
| Field and type | black field; Inter and JetBrains Mono | unchanged |
| **LIVE** | red dot with a pulse animation (`core.css:109`, `A.html:29`) | **green** `#22c55e` (`--live`); a static dot, plus "live" or the data's age |
| **STALE** | gold dot, greyed value (`core.css:110-112`) | **amber** `#F8C15C` (`--stale`); value greyed; "stale · last update HH:MM ET" |
| **UNAVAILABLE** | hollow grey ring, value hidden (`core.css:111,113`) | **grey** ring (`--unavail`); no number; the word "unavailable" |
| **Red** | LIVE dots, rules, CTAs, play, LATEST | **brand and meaningful warnings only:** logo accent, red editorial rules, primary CTA, active play (authorised episode only), LATEST (authorised and ≤ 36 h), error and withdrawal notices. **Never a state dot.** |
| 24 h price change | green / red | **neutral** text with ▲ / ▼ and a sign. Green keeps a single meaning (healthy live), and the page does not read as a trading screen (question B3). |
| **Monospace** | section heads, eyebrows, categories, timestamps, footnotes, badges, all values | **numeric data only:** strip values, Network Pulse values, block heights, fees, sizes. Section heads, eyebrows, categories, times and notes move to Inter, with times in tabular figures. |
| Section heads | mono, 13 px caps (`B.html:39`) | Inter 700, 12.5 px caps, tracking 0.16em, under B's 2 px red rule |
| Greyscale | dot colour plus text | still readable without colour: a filled dot plus "live" or an age; a filled dot plus "stale · …"; a hollow ring plus "unavailable" (D-Q3) |
| Contrast and focus | small red text at `#ff4d4d` (6.4:1); A/B/C pass Q1–Q6 | every text colour, small red included, meets WCAG AA; a visible focus ring on every tab stop (AC1, AC2) |

## 5. The Pulse Check slot and the three publication gates

**The gates** are defined in the contract (`07` §4.1). Each is a record `{granted, actor, at, ref}`:
- `editorial_approval`
- `telegram_review_approval`
- `public_publication_authorization`

**When an episode may render:**
- only if `approval_status == "approved"` **and** all three gates are granted, each with an actor and a time;
- if the status and the gates disagree, it does not render (`07` §5 rule 3);
- the record is read on the server, validated, and checked against its checksum (`07` §5 rules 1–2).

**Precedence in the slot** (the thresholds are question B2):

| Situation | The slot shows | LATEST | Play | Episode metadata |
|---|---|---|---|---|
| Authorised episode, `published_at` ≤ 36 h ago | the episode: poster or real thumbnail, title, ET date and time, duration | **yes** | **yes**, via a click-to-load `youtube-nocookie` facade: no YouTube bytes before the click | from the record only |
| Authorised episode, 36 h to 7 days old | the same card, marked "Last authorised episode · Nov 22, 18:42 ET" | no | yes | from the record |
| Authorised episode older than 7 days, **and** a verified feature exists | the **alternate verified editorial feature** (§6): image, headline, standfirst, "Sources checked" badge; plus a one-line "Last Pulse Check: <date>" link | no | no | none |
| Authorised episode older than 7 days, no verified feature | the old episode, with its date | no | yes | from the record |
| No authorised episode (pending, rejected, withdrawn, invalid or absent), verified feature exists | the alternate verified editorial feature | no | no | none |
| **No authorised episode and no verified feature: the true state on 2026-11-24** | the **unavailable-episode card** (A1): the designed poster with no play button and "Our next Pulse Check is not yet available.", plus at most one quiet link to the media hub. **No gate chips and no workflow vocabulary** (editorial, Telegram, authorisation). | **no** | **no** | **none** |

**Never, in any state:**
- a LATEST badge outside the 36 h window, even for an authorised episode (A4);
- an active play button, or a title, date or duration token, without an authorised record;
- a playlist or channel fallback that has not been verified to exist;
- A/B/C's ILLUSTRATIVE card. Illustrative records appear only in forced QA states, labelled FIXTURE (§10).

**Gate diagnostics (A1)** appear only under `?qa=gates`, an internal QA state labelled as such. They show each gate's real state from the record and are never part of the public page.

The hero's "Watch Pulse Check" CTA follows the play rule.

**Today** (`07` §2–3): no record grants all three gates, and gates 2 and 3 have no structured record at all. D therefore opens on the unavailable-episode card, and stays there until a producer exists.

## 6. Verified and unverified articles

### 6.1 Why the database is not enough

From `evidence/editorial_fields.txt` (an immutable read at 16:52 ET; it excludes the WAL):

**The last 200 published articles:**
- all have `source_type = 'rss'` and a `source_url`;
- all are filed in category "Bitcoin";
- `fact_check_passed`, `grok_review_score`, `gemini_review_score`, `quality_tier`, `sentiment` and `narrative_label` are set on **0 of 200**.

**All 3,823 published articles:**
- `fact_check_passed` is NULL on every one;
- `published_at` is NULL on every one, and `/api/articles` substitutes `created_at` (`core/routes_api.py:1913-1914`). Every time shown today is Protocol Pulse's filing time, not the source's publication time.

An RSS `source_url` points to another outlet's report, not to a primary source. Model review scores, even when present, are not a verification either.

### 6.2 The verification record (proposed; owned by editorial)

One record per article, stored in a new table `article_verification` or as `data/editorial/verifications/<article_id>.json` (the choice is question I1):

```json
{
  "schema_version": "1.0",
  "article_id": 3878,
  "content_hash": "sha256 of the canonical JSON {headline, excerpt, body, standfirst, image_alt, image_caption} exactly as displayed, at verification time (A3)",
  "status": "verified | disputed | withdrawn",
  "claims": [
    {"text": "the claim as published",
     "verdict": "supported | partly | unsupported",
     "primary_sources": [{"url": "https://…", "publisher": "…",
                          "kind": "filing | statute | dataset | on-chain | transcript | official statement",
                          "accessed_at": "2026-11-24T16:20:00-05:00"}]}
  ],
  "verified_by": "role or handle (never an email)",
  "verified_at": "2026-11-24T16:25:00-05:00"
}
```

### 6.3 The adapter rule

An article is **VERIFIED** only if all of the following hold:
- `status == "verified"`;
- **`claims` is non-empty and complete** (A3). Every factual assertion in the displayed headline, excerpt and standfirst is in the inventory, plus every factual assertion in the body. An empty array fails, and so does an inventory that covers the body but not the headline;
- every claim has the verdict `supported` and at least one primary source;
- `verified_by` and `verified_at` are present;
- the current `content_hash`, computed over the headline, excerpt, body and all displayed editorial text, equals the recorded one. Any edit to displayed text after verification sends the article back to UNVERIFIED.

**Everything else is UNVERIFIED.** `fact_check_passed` and the review-score columns are ignored.

### 6.4 Display

**Featured slots** (the three developments, and the alternate feature in §5):
- take **VERIFIED items only**, ordered by editorial rank once one exists, otherwise newest verified first;
- are never padded with unverified items.

**When fewer than 3 items were verified in the last 72 h:**
- the verified items keep the large numbered treatment;
- the remaining space becomes "Latest reporting", in the smaller river style, with each item marked "Not yet source-checked";
- a one-line note says that featured developments appear once their claims are checked against primary sources;
- with 0 verified items (the true state today), the whole band is "Latest reporting".

**Badges:**
- verified: "✓ Sources checked · Nov 24, 16:25 ET", which opens the list of primary sources;
- unverified: a neutral grey "Not yet source-checked". Never red, never alarming;
- disputed or withdrawn: the article is removed from every homepage slot.

**Times.** "Filed HH:MM ET" is Protocol Pulse's time. The source's own publication time is shown only once ingest records it (question I6).

### 6.5 Latest Reporting eligibility (A2)

An "unverified" marker is not permission to amplify an unsafe claim. An item is shown in Latest Reporting, or anywhere on the homepage, only if it passes **all** of these checks; otherwise it is left out:

| Check | Rule | How it is decided |
|---|---|---|
| E1 Working source | its `source_url` answers HTTP 200 (redirects followed) on the last check, at most 24 h ago | the ingest pipeline or a scheduled checker writes `source_checked_at` and the status; the homepage reads the result |
| E2 Bitcoin relevance | the headline and excerpt are about Bitcoin, its network, markets, policy or companies | an editorial relevance flag. Until one exists, a conservative keyword screen of headline plus excerpt, with the result recorded. Today 5 of the 12 newest "Bitcoin" stories were general AI/tech (`01_AUDIT.md` P1-7). |
| E3 Not known false, disputed or misleading | no `disputed` or `withdrawn` verification record, and not on an editorial block-list | the verification record (§6.2) and a block-list file kept by editorial |
| E4 Basic claim screening | the headline and excerpt carry no unattributed extraordinary claim (for example a hack, insolvency, arrest, ban or price-manipulation allegation) unless the excerpt names its source | a recorded screening pass upstream (local-first pipeline, no paid inference at request time), with the result stored next to the article |

The checks run upstream. The homepage only reads their stored results, with their times. When a check has no stored result, the item is ineligible: no result, no display.

**In the prototype:** the snapshot carries no such results. D therefore applies a recorded keyword screen for E2 and E4 to the snapshot's headlines and excerpts, and shows each item's eligibility in `?qa=eligibility`. E1 is checked by the QA run (AC3) rather than claimed.

## 7. Data adapters: polling time vs source freshness, and zero paid inference

**Zero paid inference** (binding, Amendment 3):
- **No LLM call anywhere in the homepage's request path or page render:** not in `index()`, not in any API the page reads, and not in the browser.
- **AI-generated content is produced upstream.** Any AI-generated content on the homepage (summaries, excerpts, narratives, signal text) is produced by the local-first pipeline. The page reads it as a static artifact that carries its generation time and its producer, and shows that time.
- **Today** (`evidence/llm_request_path_grep.txt`, 17:02 ET): a text search of the `index()` body and of the six API handlers the prototypes read finds no LLM client call. The services those handlers call were **not** traced; the integration review must trace them (AC7).

**Two times on every record:**
- `polled_at`: when the adapter last fetched successfully. `attempted_at` and the last error are kept too.
- `source_as_of`: the time the source says the value describes. `as_of_kind` is `source`, `block` or `none`.

A/B/C keep one time per metric (`core.js:68`: the source time when the API gives one, otherwise the fetch time) under a single word, "updated". D separates the two.

**State rule:**

| State | When |
|---|---|
| **LIVE** | the last poll succeeded, and the value's age is within `staleAfter`. Age is measured from `source_as_of` when `as_of_kind = source`, otherwise from `polled_at`. |
| **STALE** | the last poll failed while a value is held, or the age exceeds `staleAfter` |
| **UNAVAILABLE** | there is no value, or the held value is older than `expireAfter`, in which case the number is withdrawn |

For **block-based** metrics, staleness is judged on `polled_at`: a long gap between blocks is normal and must not turn the strip STALE.

**Network metrics.** Preview source: mempool.space. At integration, a same-origin server cache (question I5).

| Metric | Source path | Poll | Source time shown | `staleAfter` / `expireAfter` (proposed) |
|---|---|---|---|---|
| BTC/USD | `/api/v1/prices` | 60 s | `time`, as "as of 16:41:05 ET" | 10 min / 6 h |
| 24 h change | `/api/v1/historical-price?timestamp=now−86400` | 30 min | `prices[0].time`, as "vs $X at Nov 23, 16:41 ET"; when missing, "24 h change unavailable" | 3 h / 24 h |
| Block height and strip | `/api/v1/blocks` | 30 s | each block's miner timestamp, as "mined 6 min ago" (that is block time, not freshness) | 5 min / 6 h, both on `polled_at` |
| Next-block fee and ladder | `/api/v1/fees/recommended` | 60 s | **none**: "checked 16:41 ET · mempool.space gives no timestamp" | 5 min / 1 h (fees are withdrawn after 1 h because readers act on them) |
| Difficulty epoch | `/api/v1/difficulty-adjustment` | 5 min | none: the checked time | 30 min / 24 h |
| Hashrate | `/api/v1/mining/hashrate/1m` | 30 min | `currentHashrate`, labelled "estimate"; for the sparkline, the date of the series' last point | 3 h / 72 h |
| Mempool backlog | `/api/mempool` | 60 s | none: the checked time | 5 min / 1 h |

**Site content.** In the preview, every section is labelled "SNAPSHOT HH:MM ET". At integration, read on the server in `index()`.

| Feed | Source | Time shown per item | Time shown for the feed | Rules |
|---|---|---|---|---|
| Articles | `/api/articles` or the database | "Filed HH:MM ET" (Protocol Pulse's time) | none (comes with the page) | excerpts cut at a sentence end, ≤ 200 characters; today's API cuts mid-word (`04_CONCEPTS.md`, B) |
| Verification | §6.2 | "Sources checked · time" | — | §6.3 |
| Clips | `/api/media/video-feed` | each clip's publish date (YouTube) | "feed checked HH:MM ET" | STALE when the feed is more than 24 h old |
| Podcast | `/api/latest-episodes` | the episode's date | — | row hidden when the newest episode is more than 30 days old (it is 2026-04-10 today: `04_CONCEPTS.md`, data reality 5) |
| Pulse Check | the `07` artifact | `published_at` (ET) and duration | the record's `written_at`, in the detail | §5 |
| Books | the Book Terminal feed (not yet published) | — | — | labelled PLACEHOLDER |

**What each section shows when its adapter degrades:**

| Section | STALE | UNAVAILABLE |
|---|---|---|
| Strip item, Network Pulse item | greyed value, amber dot, "stale · last update HH:MM ET" | grey ring, "unavailable", no number; the sparkline is removed |
| Developments and river | at integration: served from the server's last good read, with "as of HH:MM ET" once it is more than 10 min old | "Briefs are unavailable right now", with a link to `/articles`; no stand-in headlines |
| Amplified | the "checked" time in amber | section hidden |
| Podcast row | — | hidden |
| Pulse Check slot | per §5 | unavailable-episode card (no gate chips) |
| Books | — | hidden at integration when the feed is missing; PLACEHOLDER in the preview |
| Since You Were Here | — | hidden |

**Display rules:**
- **One time on the visible line:** the source time whenever there is one.
- **The detail shows both times and the source URL:** a `title` and `aria-describedby` on desktop, tap-to-expand on mobile.
- **The strip summary says "checked"** (the newest poll), never "as of". This fixes `B.html:278`.
- **Ages are computed from the timestamp they describe,** never from page load.

## 8. Performance budget (binding, Amendment 3)

**Target:** the initial mobile load transfers **under 400 KB**, excluding on-demand video playback. It is **measured with `tools/capture.py`** (mobile 390 × 844, cold cache), not assumed.

**Measured today** (`screenshots/*/metrics.json`, batch of 15:48–15:57 ET; mobile and desktop, cold):

| Target | Viewport | Requests | Transferred | FCP | LCP proxy | CLS proxy | Console errors | Page errors |
|---|---|---|---|---|---|---|---|---|
| Production (current) | mobile | 62 | 3,507 KB | 3172 ms | 3748 ms | 0.0008 | 3 | 1 |
| Production (current) | desktop | 62 | 3,566 KB | 4576 ms | 6088 ms | 0.0214 | 3 | 1 |
| A · Terminal | mobile | 21 | 336 KB | 532 ms | 532 ms | 0.0592 | 0 | 0 |
| A · Terminal | desktop | 21 | 336 KB | 580 ms | 580 ms | 0.0223 | 0 | 0 |
| B · Newsroom | mobile | 23 | 360 KB | 728 ms | 900 ms | 0 | 0 | 0 |
| B · Newsroom | desktop | 23 | 360 KB | 524 ms | 524 ms | 0.0114 | 0 | 0 |
| C · Superapp | mobile | 21 | 422 KB | 616 ms | 1088 ms | 0.0005 | 0 | 0 |
| C · Superapp | desktop | 21 | 422 KB | 196 ms | 1044 ms | 0.029 | 0 | 0 |

**Measured since:**

- **Resumed check** (mobile, 16:29–16:31 ET, `evidence/resume_render_check/`): A 337 KB in 21 requests; B 362 KB in 23 requests; C 424 KB in 21 requests.
- **Production, audit baseline** (14:5x ET): 3.65 MB and 62 requests on mobile (`01_AUDIT.md` P1-2).
- **Production, re-measured with `capture.py`** at 16:58 ET with every request recorded (`evidence/prod_requests_mobile.json`): 62 requests, 3,507 KB, 3 console errors, 1 page error(s), 3 HTTP errors. The table below prices that load by dependency.

**Dependency elimination plan** (production homepage, mobile, cold; bytes as transferred):

| Dependency | Requests | Transferred | Share | D plan |
|---|---|---|---|---|
| Pexels article images | 12 | 1,718.0 KB | 49.0 % | **Resize** to the slot (≤ 2× DPR, as the snapshot already does with `w=640`), lazy-load everything below the first screen, and allow at most one feature image (≤ 120 KB) in the first screen. |
| YouTube embed (player JS, CSS, frames) | 12 | 1,050.0 KB | 29.9 % | **Remove from load:** a click-to-load facade (`07` §5 rule 7), so no bytes until play is pressed. This is on-demand playback and sits outside the budget. Today it loads for a playlist that no longer exists. |
| Font Awesome 6.4.0 (CSS + 2 webfonts) | 3 | 278.9 KB | 8.0 % | **Remove:** the inline SVG sprite (21 icons, inside the page HTML) replaces it. |
| Google Fonts (CSS + font files) | 5 | 202.1 KB | 5.8 % | **Keep** Inter and JetBrains Mono, non-blocking, with metric-matched fallbacks; subset mono to digits at integration. The Roboto file in this group has no recorded initiator; verify that it leaves with the YouTube facade. |
| Logo PNG (`pp_pulse_line_500.png`) | 1 | 95.4 KB | 2.7 % | **Replace** with the inline SVG logo used by A/B/C. This also closes the untracked-asset finding (AC4). |
| Site CSS (`pp-*.css`, `stealth-alpha.css`) | 6 | 45.3 KB | 1.3 % | **D ships one scoped `home-v2.css`.** `pp-main.css` loads twice (`v=9.0` and `v=10.0`); that is a `base.html` issue (shared file, `02` §3). |
| Bootstrap 5.3.0 (CSS + JS bundle) | 2 | 44.2 KB | 1.3 % | **Not used by D's own CSS.** `templates/base.html` loads it on every page, so removing it from the homepage needs a `base.html` block (a shared-file change, `02` §3). |
| HTML document | 1 | 28.4 KB | 0.8 % | D's page HTML ≤ 80 KB uncompressed (A/B/C: 66–74 KB). |
| Cloudflare Turnstile | 2 | 28.3 KB | 0.8 % | **Load only when the newsletter form is used**, and only with a real sitekey (`SECURITY_FLAG_TURNSTILE.md`). Today it loads for an empty sitekey and raises a page error. |
| `sovereign_orb.js` (dead, `01` §1) | 1 | 7.4 KB | 0.2 % | **Remove.** |
| Site APIs and data (browser fetches) | 15 | 7.2 KB | 0.2 % | **Replace** browser polling of site APIs with server-side reads in `index()` (articles, Pulse Check, verification). Network data: ≤ 7 endpoints. |
| Site JS (`main.js`) | 1 | 1.8 KB | 0.1 % | Keep (shared). |
| Third-party data API (alternative.me) | 1 | 0.3 KB | 0.0 % | **Drop:** Fear & Greed is not part of D. |
| Chart.js | 0 | 0.0 KB | 0.0 % | **Not loaded by the homepage:** 0 requests. It is referenced only by the retired `core/templates/` (`01` C1), so there is nothing to remove here. |

Total: 62 requests, 3,507 KB (`evidence/prod_requests_mobile.json`, captured 2026-11-24 16:58:52 EST).

**D budget** (prototype, served uncompressed by `http.server`; integration adds compression):

| Metric | Budget | Basis |
|---|---|---|
| Transferred at initial load, mobile (video excluded) | **< 400 KB** | B 360 KB, A 336 KB; C at 422 KB would fail |
| Requests at load, mobile | ≤ 25 (lazy images below the first screen excluded) | B: 23 |
| Page HTML (inline CSS, JS, SVG) | ≤ 80 KB | A/B/C: 66–74 KB |
| FCP, lab | ≤ 1.0 s on mobile and SE | `06` Q7 |
| LCP, lab | ≤ 1.5 s on mobile; ≤ 2.5 s on `mobile_4g` | B: 0.9 s and 2.0 s |
| CLS | **worst of 3 loads** < 0.05 at every viewport (`tools/cls_probe.py`) | A once measured 0.2838 at iPad size (`06` §6) |
| YouTube before the click | 0 bytes | `07` §5 rule 7 |
| Polling | ≤ 7 endpoints, none more often than every 30 s, paused while the tab is hidden (`core.js:99-107`) | — |
| Images | sized to the slot (≤ 2× DPR); nothing above the fold over 120 KB; the LCP image gets `fetchpriority="high"` | production serves Pexels at `dpr=2&w=940` (`01_AUDIT.md` P1-2) |

## 9. What D will not do

- Edit production, shared files or pipelines.
- Push.
- Add dependencies, spend money, deploy, or open external preview access.
- Read real Pulse Check data from anywhere but the `07` artifact path.
- Mark a real article VERIFIED in the preview. Verified examples exist only as FIXTURE records under a forced QA state.

## 10. Acceptance criteria and QA checklist

**Carried forward from the audit** (binding, Amendment 3). D is not accepted unless every one passes:

| ID | Criterion | Method | Audit finding it closes |
|---|---|---|---|
| AC1 | **WCAG AA contrast on all text**, small red text included (4.5:1 for normal text, 3:1 for large) | a Playwright pass computing the contrast of every text node against its effective background at all 5 viewports, plus a manual check of text over images | `01` §6: small `#CC0000` text at 3.57:1 |
| AC2 | **Visible focus on 100 % of tab stops** | Playwright tabs through every stop and records an outline or box-shadow change on each | `01` §6: 19 of 30 stops invisible |
| AC3 | **Zero dead links**: every `href` returns 200 on the served tree, or is explicitly marked placeholder | GET each unique `href` (read-only), list each non-200 with its element | `01` §3 item 6: `/newsletter`, `/feed*`, `/developers` return 404 |
| AC4 | **Every image asset tracked in git**: no untracked logo or local image | for each local image referenced by the page and its CSS, `git ls-files --error-unmatch` | `REPORT.md` P1: the nav logo PNG is untracked |
| AC5 | **Zero console errors and zero page errors at all 5 viewports** (plus `mobile_4g`) | `capture.py shoot` (Q1, Q2) | `01` P0-4: 3 console errors and 1 page error on every load |
| AC6 | **Category filters either populated from real data or absent**: no filter UI unless the taxonomy has at least 2 categories with live items | DOM check against the feed | `01` §1: the Markets/Mining/Layer 2/Regulation/Macro filters are always empty |
| AC7 | **Zero paid inference**: no LLM call in any homepage request path | trace the services called by `index()` and the read APIs; the static search is in `evidence/llm_request_path_grep.txt` | Amendment 3 |
| AC8 | **< 400 KB initial mobile transfer**, video excluded | `capture.py shoot --viewports mobile` | Amendment 3 |

**Checks specific to D**, in addition to all of `06` §5 (Q1–Q12):

| ID | Check | Method | Pass |
|---|---|---|---|
| D-Q1 | Pulse Check states | `?pulse=` with `approved`, `stale`, `old`, `pending`, `rejected`, `withdrawn`, `invalid` and `absent`, each against a FIXTURE record (labelled), plus the default (the true state) | **LATEST appears only for `approved`**, an authorised episode ≤ 36 h old (A4). Play and metadata appear for `approved`, `stale` and `old`, and `stale` and `old` are never presented as the latest edition. Every other state shows the feature or the unavailable-episode card, with no play control and no gate chips; gate chips appear only with `?qa=gates`. The FIXTURE label is visible. |
| D-Q2 | Only verified items are featured | the default view (0 verified, the true state) and `?verify=fixture` | the featured slots hold fixture-verified items only; with 0, the band reads "Latest reporting" with a marker on each item |
| D-Q3 | State colours | computed style of every state dot under `?demo=mixed` | live is green, stale amber, unavailable a grey ring; no red dot; still distinguishable in a greyscale render |
| D-Q4 | Two times | DOM check: every `[data-state]` element has a detail naming the source time (or "no timestamp") and the checked time | 100 % |
| D-Q5 | Monospace scope | computed `font-family` of every text node | JetBrains Mono only inside the numeric-data allowlist |
| D-Q6 | Mobile first screen | bounding boxes at 390 × 844 | strip, two-line thesis and Pulse slot fully visible; the brief's head above 844 − 64 px |
| D-Q7 | Network below editorial on mobile | DOM order | Network Pulse comes after the developments and the river |
| D-Q8 | Since You Were Here | four cases: first visit; returning after < 30 min; returning, seeded (`?demo=returning`, labelled); a metric forced STALE | hidden; hidden; shown; that delta omitted |
| D-Q9 | CLS | `cls_probe.py --runs 3` at every viewport | worst < 0.05 |
| D-Q10 | Use of red | colour scan of state elements, plus a manual review of the contact sheets | red only on brand and warning elements |
| D-Q11 | Navigation and books | every `href` | nav link set unchanged; books link only to Book Terminal routes |
| D-Q12 | Eligibility (A2) | `?qa=eligibility` lists every candidate article with its E1–E4 results | items that fail any check, or have no recorded result, do not appear |
| D-Q13 | No workflow vocabulary in public | text search of the default view and every non-`qa` state for "editorial approval", "Telegram", "authoriz" and "gate" | 0 hits outside `?qa=` states (A1) |

**Deliverables once approved:**
- `prototypes/D/index.html` and its sources;
- `screenshots/D/` and the forced D states;
- contact sheets `B,D` and `current,B,D`;
- `09_D_QA.md`, with tables generated from the records;
- an updated `REPORT.md`.

Scale: about one session (an estimate).

## 11. Open questions

**Needed to build D.** Unanswered questions take the recommended default.

| # | Question | Decision |
|---|---|---|
| B1 | Desktop order below the developments: the river with a Network Pulse rail (§2.1), or Network Pulse as a full-width band first? | **river with rail** (accepted by the owner, 2026-11-24) |
| B2 | Pulse Check thresholds: LATEST for ≤ 36 h; the feature takes the slot after 7 days | **as stated** (accepted) |
| B3 | 24 h price change: neutral arrows, or green / red? | **neutral** (accepted) |
| B4 | Signal Engine on the homepage? | **no**, terminal only (accepted) |
| B5 | Lightning capacity? | **no** (accepted; L9) |
| B6 | Since You Were Here: a 30 min to 30 day window; items are new briefs, new Pulse Check, blocks found, BTC change | **as stated** (accepted) |

**Needed before integration** (these do not block the prototype):

| # | Question |
|---|---|
| I1 | Who verifies articles (which role)? What counts as a primary source? Is the record (§6.2) a table or JSON? Does anyone backfill? |
| I2 | The Pulse Check producer and its gate records (`07` §7), including the fixes to pp_publisher's gate (owner id required, nonce checked) before its receipts can count |
| I3 | A category taxonomy, so the developments can carry real section labels (AC6) |
| I4 | A Book Terminal feed with `cover_url` and `href` |
| I5 | Network data at integration: a same-origin server cache (no third-party calls from readers' browsers), or the browser calling mempool.space directly? |
| I6 | Recording the source's publication time at ingest (`published_at` is NULL on every published row today) |
| I7 | The site-wide component inventory (`05` §2) is not complete; finish it before porting D's CSS |
| I8 | The Turnstile fail-open (`SECURITY_FLAG_TURNSTILE.md`, P0 pending verification) must be resolved before D's newsletter form posts anywhere |

## 12. What this specification does not judge

- **Real devices, Safari and screen readers.** As with A/B/C, D would be checked in Chromium emulation only.
- **Copy** beyond the thesis and the state labels.
- **Commercial placement**, such as the Commander CTA.
- **Light mode.**
- **Whether a model verdict may count as editorial approval.** That is the owner's decision (`07` §7, question 2).
