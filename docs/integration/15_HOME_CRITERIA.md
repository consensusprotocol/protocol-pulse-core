# Homepage: the 47 criteria, measured

Written by `tests/release/qa/home_qa.py` on commit `689054e2b`, 27 Dec 2026, 23:15 ET, 60 page loads. The 44 criteria of Prototype F (AC, D, E, B, F)
come first, then three from the brief (G). Sizes: mobile 390 x 844, se 375 x 667, ipad 820 x 1180, desktop 1440 x 900, desktop_xl 1920 x 1080.
**Result: 47 of 47 pass.** The checker itself was tested with planted faults: 27 of 27 were found.

| ID | Criterion | Result | Measured |
|---|---|---|---|
| AC1 | WCAG AA contrast on all text, both themes | **PASS** | mobile dark: 206 texts, 0 below AA; mobile light: 206 texts, 0 below AA; se dark: 206 texts, 0 below AA; se light: 206 texts, 0 below AA; ipad dark: 206 texts, 0 below AA; ipad light: 206 texts, 0 below AA; desktop dark: 266 texts, 0 below AA; desktop light: 266 texts, 0 below AA; desktop_xl dark: 266 texts, 0 below AA; desktop_xl light: 266 texts, 0 below AA |
| AC2 | Visible focus on every tab stop, both themes | **PASS** | mobile dark: 71/71; mobile light: 71/71; se dark: 71/71; se light: 71/71; ipad dark: 71/71; ipad light: 71/71; desktop dark: 87/87; desktop light: 87/87; desktop_xl dark: 87/87; desktop_xl light: 87/87 |
| AC3 | No dead link | **PASS** | 60 addresses opened, 0 failing []; in-page targets missing: [] |
| AC4 | Every asset inline or tracked in git | **PASS** | 10 files loaded from /static, not in git: [] |
| AC5 | No console, page or HTTP error in any state | **PASS** | 60 loads, 0 with an error [] |
| AC6 | Topic filters from real data, or none | **PASS** | the homepage has no filter; the News page takes its topics from the database (tests/release/design) |
| AC7 | No paid inference per request | **PASS** | hosts the browser contacted: 127.0.0.1, challenges.cloudflare.com, i.ytimg.com, images.pexels.com, mempool.space; on the server: test_design_requests.py::test_no_model_is_called |
| AC8 | Phone: under 400 KB cold, fonts included, page scrolled to the end | **PASS** | dark: 349 KB in 28 requests, fonts 116 KB; light: 317 KB in 27 requests, fonts 84 KB |
| D-Q1 | Pulse Check: LATEST only within 36 h; playable only when every gate is granted; otherwise the plain sentence | **PASS** | approved: latest=True play=True hero=True; old: latest=False play=True hero=False; stale: latest=False play=True hero=True; pending: latest=False play=False hero=False; rejected: latest=False play=False hero=False; withdrawn: latest=False play=False hero=False; one gate closed: latest=False play=False hero=False; changed after approval: latest=False play=False hero=False; not json: latest=False play=False hero=False; absent: latest=False play=False hero=False |
| D-Q2 | Source-checked only with a verification record; everything else says it is not yet checked | **PASS** | 822 headlines without a record in 36 loads, all marked not yet checked; with records: lead and 3 brief items marked, section named “The Intelligence Brief” |
| D-Q3 | State dots: live green, stale gold, unavailable an empty ring; never red or orange | **PASS** | 366 dots in states ['live', 'stale', 'unavailable'], wrong colour: 0 [] |
| D-Q4 | Two times for every number: the source's and ours | **PASS** | 7 entries; first: “BTC / USD — https://mempool.space/api/v1/prices — source time 23:10 ET — checked 23:14 ET” |
| D-Q5 | Monospace only for figures | **PASS** | 0 other texts [] |
| D-Q6 | Phone, first screen: thesis, brand line and the lead headline above the tab bar (at 390 px also the next section's head) | **PASS** | mobile dark: thesis to 169, lead headline 270–325, next section head to 437, tab bar at 780; mobile light: thesis to 169, lead headline 270–325, next section head to 437, tab bar at 780; se dark: thesis to 169, lead headline 270–325, next section head to 437, tab bar at 603 |
| D-Q7 | Phone: network numbers below the reporting | **PASS** | river ends at 2068, network starts at 2096 |
| D-Q8 | “Since you were here” only with something to say | **PASS** | first visit: “”; back after 10 min: “”; back after 2 h: “Since 21:14 ET · 12 blocks found · BTC ▲ 1.0%”; back after 2 h, network stale: “Since 21:14 ET · nothing new to report yet” |
| D-Q9 | Layout shift under 0.05, worst of 3 loads | **PASS** | mobile dark: 0.0004; mobile light: 0.0009; se dark: 0.0007; se light: 0.0007; ipad dark: 0.0001; ipad light: 0.0008; desktop dark: 0.0004; desktop light: 0.0004; desktop_xl dark: 0.0002; desktop_xl light: 0.0002 |
| D-Q10 | Red only for errors and negative states | **PASS** | 40 loads, elements in Signal Red: 0 [] |
| D-Q11 | Main links complete; books link only to the library | **PASS** | 29 header and tab links, main ones present: True; 6 books, all to /books#… |
| D-Q12 | Only reports that pass the four eligibility checks are shown (checked with the original word lists) | **PASS** | 914 headlines checked, not eligible: []; a report put on the block-list disappears: True |
| D-Q13 | No workflow words in public | **PASS** | 40 loads: none |
| E-Q1 | No unchecked serious claim in the lead, the latest band or any first screen | **PASS** | found: []; kept behind a click: 4 reports, e.g. “AI Hackers Hit Nuclear Labs, NASA, and 24 States. Bitcoin Doesn't Care.” |
| E-Q2 | Locked wording in every state | **PASS** | 40 loads |
| E-Q3 | The lead is never made up: newest eligible report, else the live network, else an authorised Pulse Check | **PASS** | no report in 36 h: network; fresh report: “Strive CEO: Bitcoin's Quantum Upgrade Is a Buy, Not a Sell”; approved episode: pulse |
| E-Q4 | Without an episode, Pulse Check is one small card outside the hero | **PASS** | 74 px high |
| E-Q5 | Colour tokens equal the brand kit in both themes | **PASS** | 20 tokens × 2 themes, different: [] |
| E-Q6 | Favicon and app icons are the brand kit's | **PASS** | 10 of 10 files identical to the kit []; ICO [(16, 16), (32, 32), (48, 48)] |
| E-Q7 | No section claims a desk we do not have | **PASS** | sections: ['Latest reporting', 'More reporting', 'Network Pulse', 'Original & amplified', 'Pulse Check · latest edition', 'Pulse Check · previous edition', 'Recent reporting', 'Saved on this device', 'The Intelligence Brief', 'The Sovereign Library', 'The morning read.', 'The network, right now', 'Verification records'] |
| B-1 | The heartbeat is the kit's path, point for point | **PASS** | 40 loads |
| B-2 | Icons and share image have their platform sizes | **PASS** | share image (1200, 630); {'icon-180': 180, 'icon-192': 192, 'icon-512': 512, 'icon-maskable-192': 192, 'icon-maskable-512': 512} |
| B-3 | Every colour pair of the kit meets its contrast | **PASS** | 22 of 22 (kit.json); on the page: AC1 |
| B-4 | The site's brand files are copies of the kit, not redrawn | **PASS** | 10 files compared by SHA-256 |
| B-5 | Kit files present in the tree match its manifest | **PASS** | 38 of 115 listed files are in the tree, 0 differ |
| B-6 | Favicon transparent, 16, 32 and 48 px | **PASS** | 188 transparent pixels at 16 px |
| B-7 | Platform sizes documented with their source | **PASS** | docs/homepage_reforge/brand/PLATFORM_SPECS.md (unchanged) |
| B-8 | Origin of the mark measured against the old ribbon | **PASS** | docs/homepage_reforge/brand/COMPARE_metrics.json (unchanged) |
| F-Q1 | Type roles as approved, Space Grotesk never below 17 px | **PASS** | wrong roles: []; too small: []; headline 53.28px at -1.27872px on desktop, 28px at -0.308px on a phone; section heads 20px / 18px |
| F-Q2 | Signal Marker: at most three, own output only, hidden from screen readers, never animated or in a chart | **PASS** | default: ['Recent reporting', 'Network Pulse', 'Pulse Check']; breaking the rule: 0 |
| F-Q3 | Evidence line under every headline: source, time, check, topic, always in this order | **PASS** | 1079 headlines in 40 loads, wrong: [] |
| F-Q4 | A badge always opens a complete record; a source address alone gives none; amber only for a recorded update | **PASS** | badges only in: ['verified', 'verified updated']; amber marks: 12; record without claims: 0 badges |
| F-Q5 | Block intervals are the source's own; LIVE, STALE and UNAVAILABLE honest | **PASS** | 10 live loads equal an independent read, wrong: []; later reads failing: STALE, “stale · last update 23:14 ET”; source down: UNAVAILABLE, 0 bars |
| F-Q6 | Name and mark drawn from the kit, flat | **PASS** | 3 of 3 outlines of the kit's lockup in the page; glow: ['none', 'none'] |
| F-Q7 | Fonts from our own server, preloaded, with their licences | **PASS** | font hosts: ours only; loaded: ['Fraunces Fallback/100 900', 'Fraunces/600', 'Inter Fallback/100 550', 'Inter/100 900', 'JBM Fallback/normal', 'JetBrains Mono/400 800', 'Space Grotesk/600']; preload in the page head: True |
| F-Q8 | Place for the later motion mark: still, on desktop only | **PASS** | desktop [118, 86] px, phone hidden: True |
| G-1 | Source down: no old number shown as current (brief, G) | **PASS** | [('mobile', [], '0 live · 0 stale · 5 unavailable'), ('desktop', [], '0 live · 0 stale · 5 unavailable')] |
| G-2 | No sideways scroll, touch targets 44 px, headings in order, nothing of the old look (brief, F) | **PASS** | 10 loads: clean |
| G-3 | Desktop: the list of reports ends within 260 px of the numbers beside it; phone and tablet: eight reports at most | **PASS** | mobile dark: 8 reports; mobile light: 8 reports; se dark: 8 reports; se light: 8 reports; ipad dark: 8 reports; ipad light: 8 reports; desktop dark: 15 reports, difference 106 px; desktop light: 15 reports, difference 106 px; desktop_xl dark: 15 reports, difference 106 px; desktop_xl light: 15 reports, difference 106 px |
