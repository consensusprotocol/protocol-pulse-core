# Sponsor, membership, API and partner pages (design F)

21 templates in `templates/f/`, rebuilt on the shared page frame. Handlers in `core/design_f/plans.py`, switched on by one
`@features.design(...)` line each in `core/routes_pages.py` and `core/routes_auth.py`. Scripts: `static/js/pp-sponsors.js`,
`pp-onboarding.js`, `pp-playground.js`, `pp-apikey.js`, `pp-ask.js`, `pp-curated.js`, `pp-hub.js`.
Prices, forms, field names, checkout addresses and page gates are as they were.

## The pages

| Page | What was done | Figures on the page and where they come from | Open |
|---|---|---|---|
| `/sponsors`, `/advertise`, `/media-kit` | Four packages, where a sponsor appears, and "ask us for the current figures" instead of audience numbers. The button opens the visitor's own mail program, as before, and now says so | Reports in all, since when and in the last 30 days: counted from `articles` on every visit (4,305 since 20 March 2026, 429 in 30 days, on 27 December). Package prices: the old page | See "Places we sell". The packages say "weekly newsletter"; it goes out daily |
| `/sponsor-deck` | Rate card that prints on two pages. Personal deck links still work and are still counted | Seven prices, all from the old page | The bundle costs $2,800, its parts add up to $14,000 (4 × $800, 4 × $1,200, $400, 4 × $1,400). The old card said "~$4,000". One of these is wrong |
| `/sponsor/dashboard/<address>` | Drawn by the server, with a table for every day and a print version. A wrong address gets our 404 page | Impressions and clicks from `ad_impression` and `ad_click`, last 30 days, days in UTC | Nothing on the site reports an impression or a click yet, so a real campaign would show 0. Build that before a sponsor gets an address |
| `/value-stream` | Three plans, one comparison table that lists only what the code opens, and four answers | $0, $29 (what its button charges) and $199. 1,000 requests: `TIER_LIMITS` in `api_key_service.py` | The old $49 was charged nowhere, see "Prices" |
| `/premium` | Three cards that say what each plan opens today, and the way to Commander, which this page never showed | $21 and $210: `monetization_service.py`. Sats and the 7-day guarantee: the old page | The sats fit only a price of $100,000 per bitcoin. At $50,200 they would be about 41,800 and 418,000. Operator opens no member tool |
| `/commander` | What the plan opens, one price, one button. In the sandbox the old handler took 9.7 seconds to answer, the new one takes 0.02 | $29 and 1,000 requests as above. "Last 500 entries": the monitor's log holds exactly that many | |
| `/commander/welcome` | Says which plan the account really has. It greeted everybody as a Commander | none | |
| `/onboarding/commander` | New free accounts land here. It says "Your account is ready" and names the plan. No request to the paid signal address (402) any more | none | The old "brief" choice was saved but used nowhere, so it is gone |
| `/hub` | Nine panels drawn by the server. Order, width and hidden panels are saved with the same requests as before. Operator accounts get a note and no panels. Sovereign members can send the monthly question and see earlier ones | Market and chain readings: `core/design_f/readings.py`, each with its source (Deribit, Coin Metrics, Blockchair, Yahoo Finance, Alternative.me) and its last 90 days. Posts and accounts in the brief: counted in the brief's own file. Alerts: our monitor. Markets: Polymarket, open ones only | The readings are the ones the free Terminal shows. The paid part is the arrangement, the brief and the prediction markets. Max pain, basis and the futures spread of the old hub are not in the shared readings; add them there if members want them |
| `/commander/dashboard` | The morning brief in full, what is unusual today, the newest eight network events, the newest reports. Same gate | As the hub | |
| `/dashboard` | Member tools, API key, a question box for an AI model (labelled as one), account | Price, fee, hashrate, difficulty: the site's network feed (mempool.space). Key: our own key service | No page to change or cancel a plan: `/api/stripe/portal` and `/profile` do not exist |
| `/subscription/success` | Names the plan the account has now, and what to do when the payment has not arrived yet | none | |
| `/subscribe/ghl` | Same form and fields. No call to `/api/subscriber-count`, which never existed. Says where the address is stored | "Each morning": the dispatch log shows a send at 7:00 ET on 24, 25, 26 and 27 December | |
| after that form (`subscribe_success.html`) | Confirms the address and nothing more. Not reachable in the sandbox (it needs the contact software), so checked with a small render test | none | |
| `/api-access` | Prices, the three steps, and which addresses ask for a payment today | Prices and durations: `ENDPOINT_PRICING` in `lsat_service.py` | Two of the four addresses ask for a payment. A real payment was not tested: the sandbox has no Lightning connection |
| `/api/playground`, `/terminal/playground` | Real requests with the demo key; code samples without an outside library. Needs one variable, `demo_key` | 5 a minute, 20 an hour, 1,000 an hour, 50 a minute: `TIER_LIMITS`, `TIER_BURST_LIMITS` | |
| `/api/dashboard` | Use, key, what the key opens. The old text said a replaced key stops at once; it works one more hour | `api_request_log` and the key's own record | A Sovereign key gets 20 requests an hour, not 1,000: the limit table has no entry for that plan |
| `/api/keys/success` | Shows a key only when there is one; otherwise says how to get one | none | Buying a key on its own does not work today (`/api/v1/checkout` answers 500), so our pages offer the key with Commander |
| `/affiliates` | Now "Bitcoin services and tools". The first screen was blank and the page 288 px too wide because the conversion had dropped one style rule: a decorative layer covered the top and stuck out on the right. Only one link earns money, and the page says so next to it | none. Descriptions follow what each company said on its own site on 27 December 2026 | The `/go/…` addresses need repair, so this page links the companies directly. The menu now says "Services and tools" |
| `/curated-mining` | The offer as curatedmining.com describes it, with a note that it is our own offer and not reporting. The calculator shows one day of one machine | Price, hashrate, adjustment: the network feed. 450 BTC a day: 144 blocks × 3.125. Machines: asicminervalue.com, hashrateindex.com. "1 million dollars", no sales, no commission: curatedmining.com | The email address on this page is not the one on curatedmining.com. Which is right? |
| `/launch-console/<number>` (administrators only) | The post, its thread and the prepared replies, each with a copy button | none | "Incoming replies", the score and "Generate" never worked: both requests answer 500. They are gone |

## What a membership opens today, checked in the code

- **Commander:** the hub with a saved layout, the Commander dashboard, `/dashboard`, two more tools on Panopticon (open
  prediction markets, the Bitcoin case writer), the monitor's whole log on `/intelligence/alerts` (386 events; everyone else
  sees five), and an API key.
- **Sovereign:** the same, and one research question a calendar month.
- **Operator:** none of these tools.

## Prices: what the pages say and what the checkout charges

| Button | Page says | Checkout charges |
|---|---|---|
| `/join`, `/commander` | $29 | $29 (`/terminal/checkout`, `routes_auth.py`) |
| `/value-stream`, Commander | $29 (the old page: $49 in the card, $29 on its button) | $29 (the same) |
| `/value-stream`, Sovereign | $199 | nothing: the button opens an email |
| `/premium`, Operator | $21 | $21 (`monetization_service.py`) |
| `/premium`, Sovereign | $210 | $210 (`monetization_service.py`) |

So Commander costs $29 wherever it can be bought, and Sovereign has two prices. `services/monetization_service.py` in the
repository root says $49; the site does not load that copy. The amount behind `STRIPE_COMMANDER_PRICE_ID` cannot be seen
from here. `/api/v2/terminal/subscribe` and `/api/subscribe/commander` use it. No page of the new design calls them; the old
Terminal page does.

## One way to pay for Commander

web-rc9 has three checkouts for it. Only `/terminal/checkout` tells Stripe which plan is bought and by which account. The other two
(`/checkout/commander`, `/api/v1/checkout/create-session`) name neither, and the site's signed webhook (`/webhook/stripe`) does nothing
for a payment without a plan. So every Commander button of the new design leads to `/terminal/checkout`, and
`test_a_payment_reaches_the_account` follows one payment to the changed account. It needs a login, so visitors see "Log in and activate";
the login page then tells them to choose Commander again, because web-rc9's login always goes on to the homepage.

Stripe sends people back to `/intelligence?activated=1`. That address led on to the Terminal without a word; it now shows
`/commander/welcome`.

## Places we sell that the site does not have yet

- Banners on article pages, the homepage and the Commander dashboard: no page has a slot for one.
- Performance reports and "analytics": nothing counts an impression or a click yet.
- A logo or a slot in the newsletter: no such field in the newsletter code.
- Podcast and video places: in our copy of the feeds the newest episodes are from February to April 2026.
- Audience figures: our visit counter cannot prove any. It stores no browser name, and almost every session has a single view,
  so programs and people cannot be told apart.
- Reports: none has been published since 16 December 2026, 23:06 ET.

## Removed, in the exact old wording

Bring a line back when there is a record that proves it. Titles, labels and buttons without a claim are not listed; the old
templates are still in `templates/`.

### `sponsors.html`
- Contradicts our own note that the reports are written with AI: “Sponsored article, written by our editorial team” (now: “written by us”)
- No record of the audience: “Bitcoin-First Audience” “Reach thousands of Bitcoin-first builders, investors, and operators.” “Protocol Pulse delivers daily intelligence to thousands of Bitcoiners who build, invest, and influence. Your brand. Their attention.” “Not tourists. Not speculators. Protocol Pulse serves the operators, builders, and capital allocators who run on Bitcoin-standard.”
- No record of these figures: “85%” “Male, 25–55, High Income”; “85% Male”; “25–55”; “High ($100K+)”; “College+”; “US-first, Global”; “Builders / Devs” “35%”; “Investors / VCs” “28%”; “Operators / CEOs” “20%”; “Media / Influencers” “10%”; “Other” “7%”; “Self-custody” “72%”; “Run a node” “41%”; “Use Lightning” “58%”; “Bitcoin-only” “67%”; “Market Intelligence” “91%”; “Technology / Protocol” “84%”; “Macro / Policy” “79%”; “Mining” “61%”
- Not true or not counted: “50+” “Daily Articles” (429 in 30 days is about 14 a day); “Growing” “Monthly Pageviews”; “Growing” “Newsletter Subscribers”
- A quote without a person: “"Protocol Pulse gave us direct access to the Bitcoin builders we couldn't reach anywhere else. The editorial credibility transferred to our brand immediately."” “— Founding Partner · Coming Soon”
- Promises without a basis: “Early Sponsor = Founding Partner Pricing. We're growing fast — reach an elite Bitcoin-first audience before rates scale. Lock in founding rates now.” “All packages include brand-safe placement in a Bitcoin-first editorial environment.” “Your brand woven into credible, high-quality Bitcoin journalism. Not banner ads — real editorial authority.” “CypherPunk'd podcast integrations with host-read ads. Authentic, trusted, non-skippable.” “Pulse Check video series integrations. Pre-roll, mid-roll, branded segments. Production-grade content.” “Direct inbox access to our subscriber list. Curated, opted-in Bitcoin-first readers.” “Real-time dashboards. Impressions, clicks, CTR, engagement. Know your ROI exactly.” “Pay in Bitcoin or Lightning. No intermediaries. We're putting our money where our mouth is.” (payment in bitcoin stays in the custom package)
- About the form: “Fill out the form and we'll respond within 24 hours with a tailored sponsorship proposal.” “Got it. We'll be in touch within 24 hours.” “Check your email for a confirmation.” (the page sends nothing itself) “Request Media Kit” (no such file)
- Events without a date: “Event sponsors get stage time, booth presence, VIP access, and content features across all our platforms.” “Keynote stage time (30 min)” “Sponsor booth — premium location” “VIP networking dinner access” “Content features across all platforms” “Full-day event coverage in Protocol Pulse” “Kennedy Center — Date TBD” “Kennedy Center prestige venue” “Policy & institutional Bitcoin audience” “Keynote and panel opportunities” “VIP reception + networking” “Multi-channel content amplification”

### `sponsor_deck_public.html`
- No record: “970K+” “MONTHLY REACH”; “1,300+” “Daily briefs”; “638+” “Articles live”; “Daily newsletter — 45% open rate (industry avg 22%), Resend delivery.”; “45%” “Newsletter open” “Industry avg 22%. Every send reaches an engaged, opted-in inbox.”; “89%” “Hold Bitcoin” “Self-custody rate far above CEX-heavy general crypto audiences.”; “$500K+” “Avg net worth” “Premium reader base. High disposable income, serious capital decisions.”; “25–65” “Split between builders (25–45 via PP) and allocators (45–65 via Boomers).”; “3.2 min” “Article read time” “Deep engagement, not scroll-past. Ad placements land in-context.”; “US / EU” “~62% US, 22% EU/UK, 16% rest-of-world. English-first intent.”; “B2B” “Decision role” “Founders, CTOs, treasury officers, family-office principals.”; “HNW” “Audience profile”; “55+” “Median age”; “Decision makers”; “Morning intelligence brief — 1,300+ daily readers”
- “Not a generic crypto audience. A concentrated population of Bitcoin-native capital, infrastructure builders, and high-intent operators who convert at 3–5× the industry average.” “No altcoin noise” “Zero "crypto-adjacent" dilution. You are reaching Bitcoiners.”
- “What partners & readers say”, with the founder quoted as a partner: “Protocol Pulse reads like ESPN SportsCenter for Bitcoin. It's the first thing I open in the morning — and the audience quality reflects that. When we sponsored, the reply-to rate tracked higher than any podcast network we'd tested.” “PBX · Founder & EIC”
- About what we make, out of date or not proved: “A dual-property premium Bitcoin media package — reaching the builders who ship the rails and the Boomer/Gen X capital allocators who move the markets.” “Bitcoin-first intelligence for transactors — the daily terminal for builders, operators, and sovereign savers.” “Pulse Check video briefings — daily Bitcoin intelligence broadcast (YouTube + web).” “Daily Pulse Check intelligence broadcast” “Intelligence Terminal — Bloomberg-style live dashboard (mempool, price, signal).” “Commander-tier live dashboard — real-time on-chain signal” “Social distribution — X, Nostr, YouTube shorts, TikTok clips.” “X / Nostr distribution — native sovereign-stack reach” “Premium podcast for Boomer & Gen X Bitcoin holders — the capital class hosting the conversation.” “Weekly” “Release cadence” “Boomers weekly long-form with Lepard / Burnett” “Gary Leland, Lawrence Lepard, Bob Burnett — operators, not influencers.” “Host-read pre/mid/post roll — authentic integrations, never skipped.” “Dedicated episodes — full-length sponsor case studies.” “Apple · Spotify · YouTube · Fountain · RSS — every major surface.”
- About the offer: “AD SURFACES” (7, but the rate card has six) “Q2-2026” “AVAILABILITY” “EFFECTIVE Q2 2026” “Save 30% vs à la carte” “Replaces à-la-carte ~$4,000/mo.” “All placements approved case-by-case — we only run partners who fit the audience.” “Reserve your slot before Q2 fills — we cap active partners per category to keep every read authentic.” “Book a 15-minute call” (the calendar page does not exist)

### `sponsor_dashboard.html`
- “Unique Reach” (it counted every session on the whole site) “Live &mdash; refreshes every 5 min” “Protocol Pulse Campaign Analytics — Real-time data, auto-refreshes every 5 minutes” “No impression data yet — ads will appear as your campaign runs.”

### `value_stream.html`
- A price that nothing charges: “$49/mo” in the Commander card (its button charges $29)
- “SOVEREIGN INTELLIGENCE.” “Deploy sovereign-grade Bitcoin intelligence. Real-time signals, AI analysis, and institutional-grade data — starting free.” “Institutional-grade Bitcoin analysis powered by AI. Real-time signals, on-chain data, and market intelligence delivered to your command center.” “1,300+” “Briefs Published” “Live Oracle” “X Spaces” “Grade A Video” “Most Popular” “Full-spectrum intelligence for serious Bitcoin operators.” “Institutional-grade intelligence with direct analyst access.” “White-glove onboarding”
- Listed as Commander or Sovereign, but free for everyone: “Pulse Terminal (Bloomberg-style)” “On-chain analytics dashboard” “Lightning intelligence” “Lightning Network intel” “Mining intelligence” “Sentiment analysis” “Macro & geopolitical intel”
- Not in the code: “Signal engine + real-time alerts” “Oracle AI (standard)” “Priority Oracle (faster, deeper)” (there is one kind of answer, not two) “Oracle AI briefings” “Daily sovereign video briefings” “Private intelligence reports” “Direct analyst channel” “Price & whale alerts” “Custom alert rules” “1,000/day” and “Unlimited” (API access; the code allows 1,000 an hour, and 20 for Sovereign) “Dedicated” “AI Signal Score” (only a number in the API)
- Still free, but no longer named in the list: “Daily Bitcoin briefs” “Real-time price & mempool charts” “Merchant map & tools” “Community Nostr feed” “Fear & Greed index”
- “Commander is Protocol Pulse's premium intelligence tier. You get the Pulse Terminal (Bloomberg-style real-time dashboard), the AI Signal Engine with live alerts, Priority Oracle access, on-chain analytics, and Lightning intelligence — everything a serious Bitcoiner needs to stay ahead.” “Free Agent gives you daily briefs, basic charts, and standard Oracle access. Commander unlocks the full real-time terminal, the signal engine with push alerts, priority Oracle responses, and advanced on-chain and Lightning data.” “The Oracle is Protocol Pulse's AI analyst. It processes real-time market data, on-chain signals, sentiment feeds, and news to answer your Bitcoin questions with sourced, data-backed analysis. Commander users get priority access with faster, deeper responses.” “Commander Bitcoin payment is coming soon.”
- “Daily intelligence briefs covering every corner of Bitcoin. Never miss a signal.” “Live Oracle 24/7” “AI analyst available around the clock. Ask anything about Bitcoin markets, on-chain, macro.” “Grade A Render Pipeline” “Automated video intelligence graded by multi-LLM consensus. Broadcast quality, daily.” “Join operators running sovereign-grade Bitcoin intelligence.”

### `premium.html` (the plan lists came from `monetization_service.py`)
- True only while one bitcoin costs $100,000: “~21,000 sats/month” “~210,000 sats/month”
- “Access exclusive research and priority intel alerts.” “After subscribing, premium articles marked with a gold badge and the subscriber tools unlock automatically for your account.” (no article is marked premium) “Absolutely. You can change your plan at any time from your account settings. Upgrades take effect immediately, and downgrades apply at the end of your current billing period.” (there are no such settings)
- Not in the code: “Community access” “Priority intel alerts” “Exclusive deep-dive reports” “Early access to content” “Ad-free experience” “Live X Spaces feed & alerts” “Pro Brief (early + extra signals)” “Weekly exclusive reports” “Whale watcher alerts” “Signal Terminal Pro view”

### `commander.html`
- An invented sample: “What the network saw while you were sleeping.” “Commander operators received this 6 hours ago.” “WHALE ALERT” “72 ACCUMULATING” “Exchange outflows detected across major venues” “X SPACES INTEL” “64 STEADY” “Narrative momentum tracked across KOL network” “MINER SIGNAL” “81 EXPANDING” “Hashrate conviction signal with difficulty adjustment” “Commander operators saw all three in real-time.” “You're seeing this now.”
- “Pay in Bitcoin → coming soon”

### `commander_welcome.html`
- Shown to anybody: “Commander Access Active” “Welcome to the network. You now have full tactical Bitcoin intelligence — Signal Engine, Priority Oracle, and Pulse Terminal are unlocked.”

### `commander_onboarding.html`
- Shown to new free accounts: “SIGNAL ACQUIRED” “Commander access confirmed” “YOU ARE NOW INSIDE” “Your intelligence layer is now active.” “Not a dashboard. An intelligence layer. Built on 80+ sources, distilled by AI, delivered in real time.” “This is what $2,000/month Bloomberg subscribers don't have.” “SIX SIGNALS. ONE COMPOSITE TRUTH.” “LIVE ON-CHAIN COMPOSITE”
- About an assistant and tools: “She knows every block. Every whale move. Every narrative shift.” “She answers in real time. With lip sync. On any device.” “Live AI intelligence. Voice-activated.” “Your morning intelligence delivered by Satomi.” “Congressional trades. Whale wallets. Nation-state signals.” “Real-time composite intelligence score.” “Every Bitcoin voice. One screen.” “Pattern recognition across all data streams.”
- Three kinds of brief that nothing sends: “Pure on-chain signals, mining intelligence, sovereignty focus. No altcoin noise.” “Fed moves, currency wars, BTC vs TradFi correlation. The big picture.” “Everything — on-chain + macro + geopolitical + KOL sentiment. Maximum signal.”

### `subscribe_ghl.html`
- “transactors receiving daily intel” (the number never loaded) “Your data is sovereign. We never share your information.” (the form passes the address to our contact software, HighLevel; the page now says so)
- The email has the price, an AI-written opening, a few network figures and up to three new reports, and none of these sections: “Daily intelligence briefings on Bitcoin network status, mining economics, and sovereign wealth strategies. Written for transactors, not tourists.” “Network analysis, market signals, and protocol updates delivered to your inbox.” “Daily hashrate & difficulty reports” “Mining economics & fee analysis” “Self-custody security updates” “Geopolitical BTC intelligence”
- Quotes without a person: “"The only Bitcoin newsletter I read every single day. Protocol Pulse cuts through the noise with actual signal."” “-- Bitcoin Node Operator” “"Hashrate reports alone are worth subscribing for. Better than any paid service."” “-- Mining Pool Operator”

### `subscribe_success.html`
- “You are now synced with the Protocol Pulse intelligence network. Your first briefing will arrive within 24 hours.” “Check your inbox for the welcome transmission” “Daily briefings on network difficulty & hashrate” “Exclusive transactor intelligence reports” “Early access to AI-generated podcast episodes”

### `subscription_success.html`
- “Your subscription is now active. You've joined an elite group of sovereign-minded individuals committed to understanding Bitcoin at the deepest level.” (shown on the free plan too) “Priority intel alerts enabled” “Exclusive deep-dive reports unlocked” “Ad-free reading experience” “32 intelligence briefs on why Bitcoin wins” “Daily Bitcoin intelligence from the signal” “Watch the live AI briefing with sentiment feed” (the address leads to the front page)

### `api_access.html`
- “Every endpoint returns a Lightning invoice; settle it with any wallet and your next request is authorised.” (two of four do) “LSAT · RFC 9186” (that number belongs to another standard) “NIP-89 DISCOVERABLE” “kind:31990 · NIP-89” (no record that we published it) “/.well-known/lnurlp/protocolpulse” (names an address that answers 404) “The Bitcoin-native answer to x402.”

### `api_playground.html`
- “Try every endpoint with a live demo key.” “// Upgrade for 1,000 req/hr + full access” “Commander tier — 1,000 requests/hour, SSE stream, webhook delivery, entity tracking” (webhooks are not sent; names of people and companies are not in the plan)

### `api_dashboard.html`
- “Your current key will be immediately invalidated. Update all applications before rotating.” “Webhook Delivery” “Receive push notifications when breaking articles are published.” “Payloads are signed with X-PP-Signature:”

### `api_key_success.html` (the plan lists came from `core/blueprints/api_v1.py`)
- “Your key is ready.” (without a key) “API KEY — COPY NOW. SHOWN ONCE ONLY.” “A copy has been emailed to you. If you need to rotate your key, call” “POST /api/v1/keys/rotate” (answers 500)
- Plans that nobody can buy: “100 req/day” “Signals endpoint” “Congress trades” “Whale alerts” “Matrix Orb” “IHX score” “500 req/day” “All Commander features” “PE datastream” “Institutional 13F” “Coalition detection” “Real-time stream” “Unlimited requests” “All Intel features” “Webhook delivery” “Slack alerts” “MCP access” “Priority support”

### `dashboard.html`
- “YOUR INTELLIGENCE FEED” “PULSE CHECK — LATEST” (the playlist it embedded does not exist on YouTube) “Ask Oracle (Claude Haiku + live BTC context)” (now "an AI model") “Direct Oracle line, whale alerts, priority API, and more.” “You have maximum clearance.” “Manage Billing” (the address does not exist)
- “Live BTC signals (price, F&G, hashrate, fees)” “Latest intelligence articles” (they described a key that no address accepts; the page now makes a real one)

### `premium_hub.html` (the alert sentences came from `services/sovereign_context_engine.py`)
- “SSR, MPI, Dormancy Flow, NVT ratio — on-chain pro signals” (NVT used a market value of 1.36 trillion dollars and a price of $68,000 that are typed into `signal_data_fetcher.py`; SSR used a typed-in stablecoin total whenever the source did not answer; MPI was not the index of that name but a guess against a typed-in normal value. Dormancy flow is coin days destroyed in another form, and the hub now shows that figure itself)
- “Dormancy, active addresses, TX volume, accumulation score” (the volume uses the same typed-in price, and the score is built on both; active addresses stayed)
- “5-axis radar: miner, exchange, social, insider, convergence score” (our own scores. The social one stood at 22 in 3,997 of the last 4,000 records, 13 to 27 December, because its two inputs do not move) “Exchange pressure signal + whale alert feed” (54 or 51, rounded, in all of those 4,000 records)
- “Prediction market sentiment and top market” (the list was filled up with typed-in questions and odds) “Dominant narrative, top signal, contrarian view” (from two accounts, April 2026) “Live pattern matches and active intelligence alerts”
- “Put/call ratio, DVOL, max pain, OI distribution” “Funding rate, basis, open interest, mark/index spread” (max pain, the distribution, the basis and the spread are not in the shared readings) “DXY, Gold, S&P, BTC correlations, 10Y yield” (the "BTC / DXY" correlation was the one with the S&P 500 with its sign turned round; the hub now names it rightly)
- Forecasts without any record: “Extreme fear — historically bullish 30-day forward” “DIVERGENCE ALERT — major move probable 24-72h” “Divergence often precedes volatility.” “consensus forming.”

### `commander_dashboard.html`
- “Real-time convergence scoring, signal matrix, and AI-driven market intelligence.” “Sovereign Bitcoin intelligence for serious holders.” “Convergence engine analyzing 6 proprietary indices. Regime classification updates every 5 minutes.” (an index that was missing counted as 50) “signal components active. Higher clarity = stronger regime conviction.” “--% accurate” “last 30 signals” (nobody recorded whether a signal came true) “3 alert types active · Updated every 5 min”
- Forecasts and causes without any record: “Miners holding, on-chain accumulation rising, sell pressure declining — historically precedes markup phases.” “Balanced signal state. No strong directional shift detected — trend continuation expected.” “Exchange pressure elevated, insider heat declining — watch for potential trend reversal.” “Sell-side pressure dominant, weak conviction across indices — historically precedes capitulation or reversal.” “Miner-Led Accumulation Phase” “Historically, this pattern precedes significant markup periods” “Distribution Warning” “This pattern has historically preceded further downside” “Miner-Speculator Divergence” “This divergence typically resolves within 14 days, with the direction favoring the miner signal in 70% of historical instances.” “Compression Zone — Volatility Imminent” “This compression pattern historically precedes a >5% price move within 48 hours as the market breaks directionally.” “Signals are in balance. No strong directional bias detected across the six proprietary indices.” “Bullish cascade:” “both strong — accumulation accelerating” “Bearish cascade:” “both elevated — high sell-side pressure” “No divergence or cascade patterns detected. Market in equilibrium.” “Peak Zone”
- “No large movements in last 4 hours” “Monitoring exchanges and large wallets” “detected across major exchanges” (our monitor sees large transactions, not whose they are) “voices sampled” (two accounts, April 2026) “Dune On-Chain Analytics” “LunarCrush Social Signal” (neither has a feed)

### `affiliates.html`
- About us: “These are not products we sell. They are tools we use. Each one removes a dependency, eliminates a counterparty, or protects something that matters. We only recommend what we would hand to a friend.” “Most affiliate pages exist to extract clicks. Ours exists to save you time.” “and we explain exactly why, with no hype and no hidden agendas.” “We do not list products because they pay well. We list them because they work. If a tool stops serving its users, it leaves this page.” “The criteria is the same either way: does this tool make you more sovereign?” “This never influences our selection or editorial coverage. We maintain the same standard regardless of partnership status.” “This never influences our selection criteria. Every tool on this page exists because it makes Bitcoiners more sovereign — not because it pays us to be here.”
- About others. Each text now follows the company's own site; these are the old claims:
  - Meanwhile: “Meanwhile is the first life insurance company denominated entirely in Bitcoin — your death benefit is paid in BTC, not fiat that has lost 98% of its purchasing power since the Fed was created.” “"The point of generational wealth is that it actually reaches the next generation — in the same money you earned it in."” “No forced fiat conversion at any point.” “Without proper planning, your Bitcoin gets liquidated into fiat during probate.” “Meanwhile solves the estate planning gap that no traditional insurer touches.” “Bermuda-regulated.” “Application takes ~10 minutes. Underwriting is human-reviewed.”
  - River and Swan: “Lightning withdrawals standard. No minimum DCA amount. Bitcoin-only — no altcoin distractions.” “IRA accounts available. Advisor network for guided onboarding. Auto-withdrawal to cold storage.”
  - Trezor and Jade: “The original hardware wallet, still one of the best. Fully open-source firmware means anyone can audit the code that secures your Bitcoin. No black boxes, no trust assumptions. Your keys never touch the internet.” “Air-gapped signing options.” “No USB, no Bluetooth, no wireless attack surface.” (Jade has USB and Bluetooth) “Camera-based signing eliminates all wired connections.”
  - Unchained and Casa: “No single point of failure — not even Unchained can move your Bitcoin without you.” “You control the majority of keys. Inheritance planning built in.” “Casa eliminates single points of failure while keeping the UX approachable.” “If Casa disappears, your Bitcoin is still yours.” “No single key compromise risk.”
  - Strike and OpenNode: “The simplest way to send and receive Bitcoin anywhere in the world. Lightning-native from the ground up — payments settle in seconds for fractions of a penny.” “Instant settlement. Global corridors for cross-border payments.” “instantly, globally, with near-zero fees via the Lightning Network.” “Add Bitcoin as a payment rail to any business without rebuilding your commerce stack.”
  - Hodl Hodl: “Your Bitcoin is held in multisig escrow — not on someone's balance sheet. Unlock liquidity without a single KYC form and without sale pressure on your stack.” “No central custodian holds your Bitcoin.”
  - Voltage, Amboss and BTCPay: “Enterprise-grade Lightning node hosting without the DevOps overhead.” “One-click deployment. Enterprise-grade uptime and monitoring.” “route more efficiently and earn more from your Lightning node” “No third party ever touches your money. BTCPay Server is the most sovereign way to accept Bitcoin — you run the server, you control the keys, you answer to no one.” “Zero fees. Complete payment sovereignty.”

### `curated_mining.html`
- The offer: “MINE BITCOIN.” “OWN YOUR FUTURE.” “White-glove Bitcoin mining setup. LLC protection, Section 179 tax deduction, passive BTC income. We handle everything — you stack sats.” “From consultation to live miner — we handle every detail.” “We assess your budget, power situation, and tax position. One call, full clarity.” “We source, configure, and deploy your ASICs. Facility, power, network — completely handled.” “Bitcoin flows to your wallet. 24/7, 365 days a year.” “Built for the serious Bitcoin investor who demands more than speculation — and structures their wealth accordingly.” “Dedicated account management and 24/7 proactive monitoring” “If a miner goes down, we know before you do — and we're already fixing it.” “Detailed reports on hashrate performance, earnings, difficulty adjustments, and network forecasts. You always know exactly where you stand.” “Most clients are mining within 30–60 days.” “Same hardware institutional miners use — at scale pricing.” (curatedmining.com says it sells no machines) “Top Pick 2026”
- Tax and law: “$1.16M” “Section 179 Cap” “$1,160,000” “Maximum Section 179 Deduction — Year One” “The IRS hands you a weapon — we show you how to use it.” “The IRS allows businesses to deduct the full purchase price of qualifying mining equipment placed in service during the tax year. A $300K mining build could reduce your taxable income by $300K — in the same year you deploy.” “giving you full liability protection, pass-through taxation, and estate planning flexibility” “100%” “Asset separation from personal liability”
- Power and custody: “We access institutional power rates unavailable to retail miners. Lower electricity cost is the single most powerful lever in mining economics.” “~12¢/kWh” “~4.5¢/kWh” “No exchange, no custodian, no counterparty risk. Pure sovereign accumulation at the protocol level.”
- The old calculator (network speed, machine prices and hosting factors were typed in): “Real hardware specs, tax optimization, 3-year projections.” “Bonus + Section 179 — 100% Year 1” “Estimated Tax Savings” “First Year ROI” “3-Year Total Profit”

### `launch_console.html`
- “CRITICAL WINDOW” “ACCELERATION PHASE” “MOMENTUM PHASE” “WINDOW CLOSED” (a clock that started when the page was opened) “Target: 3-5 replies by minute 5” “They'll appear here in real-time.” “+75 pts” “+12 pts” “these trigger substantive engagement multipliers” “Space replies 2-3 minutes apart (avoid robotic detection)” “Pin this post if velocity score exceeds 150 by minute 15”
- Fixed sample replies: “Difficulty: 146.47T. Hashrate: 1000+ EH/s. These aren't opinions - they're settlement layer reality. The network doesn't lie.” “The hashrate-to-difficulty ratio tells the real story. Miners are deploying capital at levels that only make sense with a higher terminal value thesis.”

## Checks
Page checker at 390, 768 and 1440 px in both themes, in every state that shows something different (signed out, free,
Operator, Commander, Sovereign, with an API key, administrator): 0 hard findings, no console errors, 93 to 145 KB on first load.
Clicked through: arranging, hiding, dragging and resetting the hub's panels with a reload in between, the monthly question,
creating, replacing and turning off an API key, the playground, the calculator, the copy buttons and the printed versions.
The member gates answer as before: signed out to the login page, free from `/hub` to `/premium` and from
`/commander/dashboard` to `/commander`. The sponsor dashboard and launch console were checked with test rows in the sandbox.
