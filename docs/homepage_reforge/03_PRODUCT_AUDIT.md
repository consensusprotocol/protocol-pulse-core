# 03 — Competitive Product Audit: review packet (homepage)

## Status: automated cross-LLM run **NOT RUN** (owner approval required for spend)

- Per Amendment 1, no paid model call was made: `utils/cross_llm_audit.py` was **not executed** (not even `--help`). It loads the production key file into the environment before argument parsing (`utils/cross_llm_audit.py:1956-1963`), and calls `gemini-2.5-pro` (`:1565`), `gpt-4o` (`:1583`), `grok-3-latest` (`:1604`) and a `claude-sonnet-4-6` synthesis (`:1731,:1902`).
- A run would also need a `homepage_reforge` entry in `FEATURE_MAP` / `EXPLICIT_FILES` (`:32`, `:97`), which is an edit to a shared utility. Estimated footprint per run: 2 cycles × (3 reviewers + 1 synthesis) = 8 paid calls, plus the v2-spec pass.
- Paid frontier vendors have also been frozen since 2026-11-12 05:30 ET "until told otherwise" (project memory, Heimdall reviewers note).
- **Instead:** this file is a packet for an **independent chat-based review**. GPT, Grok and Gemini each receive §1–§3 unchanged, answer §2 independently (Cycle 1), then fill the §5 cross-examination template (Cycle 2). §4 holds this agent's answers, so reviewers can attack them in Cycle 2. **Paste §4 only in Cycle 2**, so Cycle 1 answers stay independent.

---

## 1. Context for reviewers (paste as-is)

Protocol Pulse (protocolpulse.io) is a Bitcoin intelligence platform: daily video briefing (**Pulse Check**), written briefs, a live signal engine, a newsletter, a $29/mo Commander tier, and a Book Terminal (curated Bitcoin library). Brand: black and red (`#CC0000` family); blue, cyan and purple are banned; "Bloomberg Terminal meets freedom tech"; intelligent, confident, not tribal.

What the current homepage does (audited 2026-11-24, see `01_AUDIT.md`):

- Opens on marketing copy ("The network doesn't lie. The chain never sleeps."). On a phone, the first screen holds no market data.
- Shows **hardcoded** network stats (977 EH/s, 146 T difficulty) beside live ones (1,039 EH/s).
- The Pulse Check slot is a YouTube player reading "This video is unavailable".
- Fabricated labels: "Dominant Narrative: Bitcoin fundamentals strong" is a fallback string; "Neutral" sentiment on every card comes from a NULL column; "Top Stories / Highest-signal" are just the newest three.
- 3.65 MB and 62 requests on mobile; 3 console errors and 1 page error on every load.

Data that **truly exists** today (usable by a homepage without new pipelines):

- mempool.space (price, 24 h change via historical price, block height and time, fee estimates, mempool size, hashrate, difficulty-adjustment progress).
- PP signal engine `/api/intelligence/signal/public` (composite 0–100 with five components and `computed_at`).
- Article feed `/api/articles` (title, slug, cover, published_at) and count.
- Bitnodes node count.
- SEC EDGAR caches: 13F filings with BTC-ETF exposure, Form 4.
- Congressional bill tracker.
- Partner media episodes (625 rows from TFTC, Stephan Livera, What Bitcoin Did, Coin Bureau…).
- Book registry (18 books, Book Terminal workstream).

Data that does **not** exist: per-article sentiment, a category taxonomy beyond "Bitcoin", editorial ranking, and any approved Pulse Check publication record.

Benchmarks to compare against (reviewer: use your own current knowledge of each):

| Benchmark | What it is best at (agent's summary from general product knowledge; not a fresh visual audit) |
|---|---|
| Bloomberg.com | Editorial hierarchy: lead story, secondaries, a thin markets strip; typographic authority; live TV entry point |
| Linear.app | Polish: spacing system, typography, restrained motion, dark UI that feels fast |
| mempool.space | Every number live and verifiable; blocks as the visual metaphor; fee estimates front and centre |
| Bitcoin Magazine | Bitcoin-native editorial voice, video, events |
| CoinDesk | Price strip, indices, breaking news cadence, newsletters |
| The Block | News plus data dashboards; research gating |
| Clark Moody dashboard | Maximum density: ~100 live Bitcoin metrics in one disciplined grid |
| bitbo.io | Clean live stats and charts; approachable dashboard |

---

## 2. The 8 brutal questions, adapted to the homepage (Cycle 1, answer independently)

> You are auditing the **homepage** of Protocol Pulse. Your job is not to validate it. Challenge it. What would make this the front page serious Bitcoin holders open every morning, and the one institutions trust? Be specific and concrete. Disagree with the brief where it is wrong.

1. **KILLER ELEMENT GAP.** What one homepage element is missing that would make Protocol Pulse's front page irreplaceable, something none of the benchmarks' homepages has? A concrete element, not "better UX".
2. **WHAT MAKES SOMEONE BOUNCE.** Which current or planned homepage section is padding? Cut it or replace it with something sharper.
3. **THE SCREENSHOT MOMENT.** What specific thing on the homepage would make a Bitcoiner screenshot it and post "this is insane"? Design for that moment, using only data that exists.
4. **AUTHENTICITY CHECK.** Does the page feel built by Bitcoiners for Bitcoiners, and credible to institutions? Or does it feel like crypto media with Bitcoin branding? Be brutal about the fake numbers.
5. **THE FIRST 10 SECONDS ON A PHONE.** What should a visitor learn in 10 seconds that they cannot get faster from mempool.space + X + CoinDesk? Would you bookmark it?
6. **TECHNICAL EDGE.** Which data source, feed or editorial asset could Protocol Pulse surface on its homepage that competitors can't or won't, so its front page is genuinely superior?
7. **RETENTION MECHANIC.** What makes someone open this homepage every day? Not a notification: a genuine pull.
8. **YOUR WILDCARD.** One idea outside the brief. Bold, possibly crazy, possibly the thing that defines the product.

Answer format: one heading per question, each answer ≤ 150 words, then "TOP 3 MUST-BUILD" and "TOP 3 CUT".

---

## 3. Constraints reviewers must respect

- No glitch effects, no particle backgrounds, no Three.js, no blue/cyan/purple.
- Every number is LIVE (with "updated Xs ago"), STALE (greyed, "last update HH:MM ET") or UNAVAILABLE (no number). Never a plausible fake.
- Mobile is a premium native-app feel: bottom tab bar (Home / News / Intel / Media / Books), ≥ 44 px targets, skeleton under 1 s.
- Pulse Check renders only when its publication gates are all approved (`07_PULSE_CHECK_CONTRACT.md`).
- No new dependencies; the global nav link set is not being redesigned.

---

## 4. This agent's answers (paste only in Cycle 2)

1. **Killer element gap: the "since you were here" ledger.**
   - On a return visit, the top strip reads: *"Since 14 h ago: +86 blocks · BTC −3.1 % · next-block fee 4 → 12 sat/vB · difficulty epoch 82 % → 91 % · 2 new briefs · new Pulse Check."*
   - Computed entirely on the device from a `localStorage` timestamp and live APIs. No account, no tracking: sovereign by construction.
   - No benchmark homepage answers "what changed for **me**" without a login. Cheap to build: every input is already in the three-state data layer.

2. **Bounce: cut the Intelligence Tools grid and the stats counters.**
   - The eight-card tools grid is a sitemap pretending to be content.
   - The counters are the fake numbers.
   - Also cut the hero slogan block: one thesis line at most.
   - Replace them with the live instrument rail and the ranked brief.
   - The Commander CTA survives as a single compact line.

3. **Screenshot moment: "SOLO BLOCK" and epoch events.**
   - When mempool.space attributes a new block to a solo miner, the rail flashes a restrained red "SOLO BLOCK FOUND · height · 18 s ago" card linking to Solo Slayers. These moments already go viral on X.
   - Secondary: on difficulty-adjustment day, one big honest number (e.g. "+8.75 %") with its timestamp.
   - Both are real data with provenance.

4. **Authenticity: today it fails, because Bitcoiners verify.**
   - A hardcoded 977 EH/s beside a live 1,039 EH/s on the same page is exactly the tell that says "fintech template". So are slogans in a hero and "Neutral" badges from nulls.
   - Fix it with provenance: every number names its source and time; every ranked story says who ranked it.
   - Institutions read the same signals as rigour: ET timestamps, no hype adjectives, editorial hierarchy.

5. **First 10 seconds.** In order:
   1. Price and 24 h change, with age.
   2. Block height and time since the last block.
   3. Next-block fee.
   4. Today's Pulse Check: title, duration, ET time, play.
   5. The #1 development in one line.

   mempool.space gives 1–3 but not 4–5; X gives 5 but unverified; CoinDesk gives 1 and 5 with ads. The bookmark-worthy part is 4 + 5 sitting next to verified 1–3.

6. **Technical edge:**
   - Pulse Check itself: a daily video editorial on five partner clips (nobody else cuts the day's Bitcoin video conversation into one briefing).
   - The PP signal engine with its five components and `computed_at`.
   - SEC EDGAR caches: 13F filers with BTC-ETF exposure, Form 4.
   - The congressional bill tracker.

   A small "Filings & Bills" line in the brief (e.g. "3 new 13F filers disclosed BTC-ETF exposure this week") is data competitors' homepages do not show. *Proposal only: not built in this workstream.*

7. **Retention: a daily edition with a known publication time.**
   - "Today's Pulse" goes out at a fixed ET time.
   - Before publication, the homepage shows the last approved episode, clearly dated, plus "Next Pulse Check expected ~HH:MM ET" (only if the pipeline's schedule is real).
   - Pair it with the since-last-visit ledger. No streaks, no gamification.

8. **Wildcard: Verify Mode.**
   - Press **V**, or tap the shield on mobile, and every element on the homepage reveals its provenance:
     - the source endpoint;
     - the fetched-at time in ET;
     - for Pulse Check, the three approval gates with actor and time;
     - for ranked stories, who ranked them;
     - for the signal score, its five inputs.
   - "Don't trust, verify" as a UI.
   - It is on-brand, screenshot-worthy, and nearly free, because the three-state data model must carry this metadata anyway.

**TOP 3 MUST-BUILD:** live instrument rail with honest states · gated Pulse Check centrepiece · ranked three-item brief with provenance.
**TOP 3 CUT:** hardcoded counters + Today's Signal rotation · tools grid · dead orb/feed/heartbeat code.

---

## 5. Cycle 2: cross-examination template (to be filled in chat by each reviewer)

> You have read the other two reviewers' Cycle-1 answers and the agent's answers (§4). Fill every field. Quote the idea you are judging.

```
REVIEWER: [GPT | Grok | Gemini]          DATE/TIME (ET):

1. BEST IDEA FROM THE OTHERS
   Idea (quote):
   From: [reviewer]
   Why it is the best:

2. WEAKEST IDEA FROM THE OTHERS
   Idea (quote):
   From: [reviewer]
   Why it fails (data that does not exist? banned? not mobile? padding?):

3. CHALLENGE TO THE AGENT'S ANSWERS (§4)
   Strongest answer:
   Weakest answer and the better alternative:

4. SYNTHESIS
   MUST BUILD (3):           1.            2.            3.
   CUT / DEPRIORITISE (3):   1.            2.            3.

5. WHICH DIRECTION (A Terminal / B Newsroom / C Superapp), AND WHY
   (only after reviewing the screenshots in screenshots/contact/)

6. ONE THING
   If the owner changes only one thing about the chosen direction:
```

## 6. Consensus sheet (owner / GPT fills after Cycle 2)

| Item | GPT | Grok | Gemini | Agent | Consensus |
|---|---|---|---|---|---|
| Must build 1 | | | | live rail + honest states | |
| Must build 2 | | | | gated Pulse Check centrepiece | |
| Must build 3 | | | | ranked brief with provenance | |
| Cut 1 | | | | fake counters / Today's Signal | |
| Cut 2 | | | | tools grid | |
| Wildcard worth testing | | | | Verify Mode | |

The v2 homepage spec is written only after this sheet is complete.
