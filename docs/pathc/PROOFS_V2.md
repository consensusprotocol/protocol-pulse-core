# PROOFS V2: the candidate menu and the slot form (STEP 7)

Written 2026-11-29 17:41 ET at pp-pathc 47e790f56, from each run's RECORD.json (pathc/tools/proofs_v2.py) and pathc/tools/feasible.py's output (nothing typed by hand). STEP 8 (owner, 17:34 ET) superseded the polish: this is the record as it stands.

## What changed (STEP 7 items 1-4)
- **The menu** (pathc/menu.py): software cuts each in-pool moment of the story into ONE whole-sentence span of 8-25 s, which plan.resolve accepts with no snapping. The spans get ids C01... Hard rules REMOVE a candidate, and each removal is counted: 12 h (C_AGE), reuse, sponsor words or a recorded ad read, attribution, and a current (visual-4) picture ruling. The director sees free flags. Opener-eligible ids come from checks.clip_rules for the opener slot (its O_* rules).
- **The form** (pathc/form.py): only menu ids. An unknown id, an unknown state or a bad shape is a failed plan (INDETERMINATE at the director). Software builds the N-1 transitions. DECISION, stated: join 1 (opener to the first supporting clip) is DIRECT by construction, because the renderer plays no host line there (V_NOT_RENDERABLE). The director fills the joins after it.
- **One corrective round**: any deterministic failure goes back once, as the exact failed checks. These include a menu id its slot refuses (F_OPENER, F_OTHER_CHANNEL, F_TWICE, F_LINE_STATE), C_*, P_RUNTIME 30-45 s with every line and the sign-off, R4 share and room, and the V_* line rules. A second failure ends the plan: HARD_REJECTED at the director, with its own note.
- **The v1 failures are now impossible by construction**: an invented span (the must-fail test), a wrong transition count, and a span under 8 s.
- **Tests**: tests/pathc/test_menu_form.py, 21 tests. Mutations: 13 of 13 killed, with an unmutated control (/home/ultron/pp_pathc_out/MUTATIONS_STEP7.txt).

## Summary
- **Plans that passed the gate: 0.** 7 recorded pools were run with gemma3:27b on GPU0 under the lease, using the committed HEAD 47e790f56. P3v2 (build 172) has no eligible story. P2v2_b170 got a malformed form. The other 5 failed their deterministic checks twice: in 4 of them the final failure is P_RUNTIME only, and in P2v2_nov16_2043 it is F_OTHER_CHANNEL, P_CHANNELS, P_RUNTIME and R4_ROOM. The picks run too long: 3 supporting clips in 7 of the 10 forms. The one 2-clip pool (b171) is infeasible: 0 of its 8 line-ups pass.
- **Feasibility** (line-ups in the menu that pass every deterministic check; all joins DIRECT, a 10-word closing line, the sign-off; no model):
  - P2v2: menu 35, openers 13: 46069 line-ups tried, 379 pass every deterministic check; the shortest: {'opener': 'C18', 'support_1': 'C17', 'support_2': 'C23'} (30.0 s of clips)
  - P2v2_b171: menu 5, openers 2: 8 line-ups tried, 0 pass every deterministic check
  - P2v2_b170: menu 4, openers 1: 1 line-ups tried, 0 pass every deterministic check
  - P2v2_nov24_0244: menu 7, openers 5: 80 line-ups tried, 1 pass every deterministic check; the shortest: {'opener': 'C02', 'support_1': 'C04', 'support_2': 'C06'} (34.0 s of clips)
  - P2v2_nov16: menu 15, openers 9: 3081 line-ups tried, 260 pass every deterministic check; the shortest: {'opener': 'C10', 'support_1': 'C03', 'support_2': 'C12'} (30.0 s of clips)
  - P2v2_nov16_2043: menu 26, openers 8: 4262 line-ups tried, 1 pass every deterministic check; the shortest: {'opener': 'C12', 'support_1': 'C25', 'support_2': 'C26'} (33.1 s of clips)
- **The 12 h rule removed 0 menu candidates in every run**: every pool's adapter had already applied its 12 h expiry upstream (RULING 76), so the in-pool moments were all fresh.
- **UNMEASURED in every run**: every model check (second listen, two-family context, out-edge, lock pre-check, hook rating, package check, line checks, voice). No plan reached verification.

## The runs

### P2v2: ledger_20261126_021125 (build 173; build clock 2026-11-26T02:11:25+00:00)

- **Stories:** 2; failing ONLY the 3-channel rule: **0**.
  - S-6c45e094839bfd6818c3-1 "Bitcoin crashes in brutal bear market": 36 usable, 7 channel(s), 475.02 s (CHOSEN)
  - S-752779eac7860c586ec7-1 "Miners pivot to AI as energy demand booms": 2 usable, 2 channel(s), 21.21 s (not reached)
- **Menu:** **35** candidates on 7 channels, from 36 in-pool moments of the story. Opener-eligible: **13** (C03, C06, C07, C15, C16, C18, C19, C20, C26, C27, C29, C34, C35).
- **Removed:** {"attribution (C_ATTRIBUTION)": 1}. **The 12 h rule removed 0 menu candidate(s).**

**Round 1: the form as first answered.**

- opener: **C03**, Altcoin Daily, 12.3 s: "Bitcoin is on. It's one, two, three, four, five, six, seven, eight week, eighth week in a row. of down. Nine weeks is the record and we're at eight in a row." (alternates: none)
- join 1: **DIRECT**
- support_1: **C13**, Anthony Pompliano, 20.0 s: "There's a reason why traditional markets don't trade at the weekends. It's because the liquidity is not there. And I think we saw two weekends ago mass waves of selling. triggered by stock loss orders into a thin market. And that's the weekend, I think it was two Saturdays ago, when Bitcoin went from 74 to 60." (alternates: none)
- join 2: **OPTIONAL_BRIDGE**: "These losses are impacting investor sentiment and potentially creating a bottoming process."
- support_2: **C06**, Altcoin Daily, 17.7 s: "Bitcoin investors are underwater at historical capitulation levels. So let's double click on this. We see, if you're still holding Bitcoin, You probably bought your Bitcoin or got your cost basis of your Bitcoin at a higher price, meaning if you were to sell, you're underwater." (alternates: none)
- join 3: **DIRECT**
- support_3: **C21**, Digital Asset News, 22.2 s: "But like I've said before, Q4 is going to be bumpy and nobody knows where the low is. Of course, moving forward, we thought Q4 would be the low, but we're not for sure if it's... November 25th or it's December 1st or December 18th or heck, it might even go into January of Q1 of 2027. Nobody is for sure." (alternates: C20)
- closing line: "Consider how long-term fundamentals will balance against ongoing market pressures."
- alternates dropped: opener.alternates: C28 dropped (may not open (not in the OPENER IDS)); supporting[0].alternates: C04 dropped (is from the opener's channel); supporting[1].alternates: C07 dropped (is from the opener's channel)
- **The deterministic checks:** F_OTHER_CHANNEL (supporting[1]): C06 is from the opener's channel; P_RUNTIME: 89.5 s with every host line (estimated: measured [], estimated ['bridge_2', 'closing', 'signoff']), 30.0-45.0

**Round 2: the corrected form.**

- opener: **C03**, Altcoin Daily, 12.3 s: "Bitcoin is on. It's one, two, three, four, five, six, seven, eight week, eighth week in a row. of down. Nine weeks is the record and we're at eight in a row." (alternates: none)
- join 1: **DIRECT**
- support_1: **C13**, Anthony Pompliano, 20.0 s: "There's a reason why traditional markets don't trade at the weekends. It's because the liquidity is not there. And I think we saw two weekends ago mass waves of selling. triggered by stock loss orders into a thin market. And that's the weekend, I think it was two Saturdays ago, when Bitcoin went from 74 to 60." (alternates: none)
- join 2: **OPTIONAL_BRIDGE**: "Long-term perspectives contrast with current price challenges."
- support_2: **C15**, Bitcoin Magazine, 20.0 s: "Last year, we had the first central bank buying Bitcoin. We've seen major platforms like Morgan Stanley and Wells Fargo and others embrace this asset. So I think it's long -term share of market is still solid. All that tells me that the short -term price challenges that we're facing don't deter the long -term target." (alternates: C16)
- join 3: **DIRECT**
- support_3: **C21**, Digital Asset News, 22.2 s: "But like I've said before, Q4 is going to be bumpy and nobody knows where the low is. Of course, moving forward, we thought Q4 would be the low, but we're not for sure if it's... November 25th or it's December 1st or December 18th or heck, it might even go into January of Q1 of 2027. Nobody is for sure." (alternates: C20)
- closing line: "Watch whether market conditions shift as uncertainty persists."
- alternates dropped: opener.alternates: C28 dropped (may not open (not in the OPENER IDS)); supporting[0].alternates: C04 dropped (is from the opener's channel)
- **The deterministic checks:** P_RUNTIME: 89.57 s with every host line (estimated: measured [], estimated ['bridge_2', 'closing', 'signoff']), 30.0-45.0

- **The gate:** PLAN FAILURE (the corrected form still fails its checks).
- **Outcome:** **HARD_REJECTED** at director: Our director's plan still broke the video's rules after one correction, so the build stopped.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

### P3v2: ledger_20261125_180553 (build 172; build clock 2026-11-25T18:05:53+00:00)

- **Stories:** 2; failing ONLY the 3-channel rule: **2**.
  - S-ca53f420672d20d4ff92-1 "Bitcoin's long-term monetary thesis remains unchanged": 9 usable, 2 channel(s), 180.61 s (2 channel(s) < 3)
  - S-d2326c8fc2185735e9a6-2 "Bitcoin slides below $60K on weak inflation data": 3 usable, 2 channel(s), 34.84 s (2 channel(s) < 3)

- **The gate:** not reached.
- **Outcome:** **NO_ELIGIBLE_STORY** at pool: There were not enough usable clips from three different channels to make a video.

### P2v2_b171: ledger_20261124_175601 (build 171; build clock 2026-11-24T17:56:01+00:00)

- **Stories:** 4; failing ONLY the 3-channel rule: **1**.
  - S-24ac0f93c9291a8733a5-1 "Bitcoin crashes to 60K on liquidity crunch": 5 usable, 3 channel(s), 76.56 s (CHOSEN)
  - S-7de8da046f71e63ca3a7-1 "Banks and funds pile into Bitcoin ETFs": 5 usable, 2 channel(s), 98.27 s (not reached)
  - S-629a421fb5058452ac9f-1 "Binance hack: billions stolen, funds frozen": 0 usable, 0 channel(s), 0 s (not reached)
  - S-e083d6e6e0198c49f30e-1 "Self-custody still the best way to hold Bitcoin": 5 usable, 3 channel(s), 158.79 s (not reached)
- **Menu:** **5** candidates on 3 channels, from 5 in-pool moments of the story. Opener-eligible: **2** (C02, C03).
- **Removed:** none. **The 12 h rule removed 0 menu candidate(s).**

**Round 1: the form as first answered.**

- opener: **C02**, Coin Bureau, 13.3 s: "In late October, Bitcoin traded over $80,000. As I make this video, it's around 65K. Over those few weeks, the same cash crunch has hit Bitcoin roughly three times as hard as gold." (alternates: C03)
- join 1: **DIRECT**
- support_1: **C03**, CoinTelegraph, 22.7 s: "I was talking to another analyst a couple of days ago, and he was basically saying that his view on crypto and Bitcoin was much bear, much more bearish than the one on stocks because so companies generate revenue, they have earnings while. Bitcoin and crypto basically relies on liquidity. When there is no liquidity, the price goes down." (alternates: none)
- join 2: **OPTIONAL_BRIDGE**: "Both analysts suggest price drops are more impactful for Bitcoin than for traditional assets."
- support_2: **C05**, Natalie Brunell, 10.0 s: "And if you would have told me. in 2024 that we'd be sitting at like 70,000, I wouldn't have believed you. I would have said, well, something's going wrong." (alternates: none)
- closing line: "Consider how sustained liquidity will affect future price stability."
- alternates dropped: supporting[0].alternates: C01 dropped (is from the opener's channel)
- **The deterministic checks:** P_RUNTIME: 62.96 s with every host line (estimated: measured [], estimated ['bridge_2', 'closing', 'signoff']), 30.0-45.0; R4_ROOM: the form plans 2 host line(s) (bridges and the closing line); the renderer has room for 1 here (R4: one per change of channel between the supporting clips)

**Round 2: the corrected form.**

- opener: **C02**, Coin Bureau, 13.3 s: "In late October, Bitcoin traded over $80,000. As I make this video, it's around 65K. Over those few weeks, the same cash crunch has hit Bitcoin roughly three times as hard as gold." (alternates: C03)
- join 1: **DIRECT**
- support_1: **C03**, CoinTelegraph, 22.7 s: "I was talking to another analyst a couple of days ago, and he was basically saying that his view on crypto and Bitcoin was much bear, much more bearish than the one on stocks because so companies generate revenue, they have earnings while. Bitcoin and crypto basically relies on liquidity. When there is no liquidity, the price goes down." (alternates: none)
- join 2: **DIRECT**
- support_2: **C05**, Natalie Brunell, 10.0 s: "And if you would have told me. in 2024 that we'd be sitting at like 70,000, I wouldn't have believed you. I would have said, well, something's going wrong." (alternates: none)
- closing line: "Consider how sustained liquidity will affect future price stability."
- alternates dropped: supporting[0].alternates: C01 dropped (is from the opener's channel)
- **The deterministic checks:** P_RUNTIME: 55.87 s with every host line (estimated: measured [], estimated ['closing', 'signoff']), 30.0-45.0

- **The gate:** PLAN FAILURE (the corrected form still fails its checks).
- **Outcome:** **HARD_REJECTED** at director: Our director's plan still broke the video's rules after one correction, so the build stopped.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

### P2v2_b170: ledger_20261124_171223 (build 170; build clock 2026-11-24T17:12:23+00:00)

- **Stories:** 2; failing ONLY the 3-channel rule: **0**.
  - S-24ac0f93c9291a8733a5-1 "Bitcoin slides in six straight red weeks amid liquidations": 4 usable, 3 channel(s), 43.32 s (CHOSEN)
  - S-01a67b9e1fd8b137473e-1 "Exchange hacks fuel security fears": 1 usable, 1 channel(s), 22.94 s (not reached)
- **Menu:** **4** candidates on 3 channels, from 4 in-pool moments of the story. Opener-eligible: **1** (C02).
- **Removed:** none. **The 12 h rule removed 0 menu candidate(s).**

- **The gate:** PLAN FAILURE (a malformed form).
- **Outcome:** **INDETERMINATE** at director: Our director did not return a usable plan for the video, so the build stopped without a decision.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

### P2v2_nov24_0244: ledger_20261124_024458 (build None; build clock 2026-11-24T02:44:58+00:00)

- **Stories:** 3; failing ONLY the 3-channel rule: **2**.
  - S-4d00bb89dcb4451d0029-1 "Washington turns on Bitcoin and the Clarity Act dies": 13 usable, 2 channel(s), 192.07 s (2 channel(s) < 3)
  - S-964d430f6df15f994101-1 "Kraken Bitcoin flash crash in Canadian dollars": 8 usable, 3 channel(s), 135.6 s (CHOSEN)
  - S-044af5f4157e472620ed-1 "Strategy stock plunges as company plans a Bitcoin bank": 5 usable, 2 channel(s), 45.41 s (not reached)
- **Menu:** **7** candidates on 3 channels, from 8 in-pool moments of the story. Opener-eligible: **5** (C01, C02, C03, C05, C07).
- **Removed:** {"a known ad marker": 1}. **The 12 h rule removed 0 menu candidate(s).**

**Round 1: the form as first answered.**

- opener: **C01**, BTC Sessions, 22.2 s: "We had... Crack and let Bitcoin trade at $17,000 after CAD, Canadian dollar, the shitty loony, flash crash. It was, the dislocation began around 20 UTC on November 20th and lasted to roughly 10 UTC on November 21st, creating a window of approximately 14 hours that bottomed out at 71 % global spot." (alternates: C03)
- join 1: **DIRECT**
- support_1: **C06**, Yahoo Finance, 15.2 s: "So that was obviously 70 % below Cracken's Bitcoin USD market after currency conversion. They estimate approximately 245 Bitcoin traded during intervals with average prices below. 50,000 Canadian." (alternates: C05)
- join 2: **DIRECT**
- support_2: **C04**, Simply Bitcoin, 10.6 s: "So allegedly, here's like a good little tweet about someone sold 330 Bitcoin into Cracken's Bitcoin CAD book overnight like a cron jump." (alternates: none)
- join 3: **OPTIONAL_BRIDGE**: "The price difference created a temporary buying opportunity."
- support_3: **C03**, Simply Bitcoin, 18.9 s: "You could literally buy Bitcoin on Crackin for a few hours at $27,000 Canadian, which is way cheaper than the price of Bitcoin. I think that was like $16,000 in American dollars. If I... Remember the conversion correctly." (alternates: none)
- closing line: "Consider how exchange discrepancies may affect future trading strategies."
- **The deterministic checks:** V_HOUSE_STYLE (closing): hedge: 'may' (say it plainly or not at all); P_RUNTIME: 81.64 s with every host line (estimated: measured [], estimated ['bridge_3', 'closing', 'signoff']), 30.0-45.0; R4_ROOM: the form plans 2 host line(s) (bridges and the closing line); the renderer has room for 1 here (R4: one per change of channel between the supporting clips)

**Round 2: the corrected form.**

- opener: **C01**, BTC Sessions, 22.2 s: "We had... Crack and let Bitcoin trade at $17,000 after CAD, Canadian dollar, the shitty loony, flash crash. It was, the dislocation began around 20 UTC on November 20th and lasted to roughly 10 UTC on November 21st, creating a window of approximately 14 hours that bottomed out at 71 % global spot." (alternates: C03)
- join 1: **DIRECT**
- support_1: **C06**, Yahoo Finance, 15.2 s: "So that was obviously 70 % below Cracken's Bitcoin USD market after currency conversion. They estimate approximately 245 Bitcoin traded during intervals with average prices below. 50,000 Canadian." (alternates: C05)
- join 2: **DIRECT**
- support_2: **C04**, Simply Bitcoin, 10.6 s: "So allegedly, here's like a good little tweet about someone sold 330 Bitcoin into Cracken's Bitcoin CAD book overnight like a cron jump." (alternates: none)
- closing line: "Exchange discrepancies can create opportunities for informed traders."
- **The deterministic checks:** P_RUNTIME: 57.86 s with every host line (estimated: measured [], estimated ['closing', 'signoff']), 30.0-45.0

- **The gate:** PLAN FAILURE (the corrected form still fails its checks).
- **Outcome:** **HARD_REJECTED** at director: Our director's plan still broke the video's rules after one correction, so the build stopped.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

### P2v2_nov16: ledger_20261116_203702 (build None; build clock 2026-11-16T20:37:02+00:00)

- **Stories:** 3; failing ONLY the 3-channel rule: **1**.
  - S-53eddc2d347266222612-1 "Mining pool hack redirects miners' rewards": 16 usable, 1 channel(s), 413.78 s (1 channel(s) < 3)
  - S-533ed7f7feb11c29a769-1 "Bitcoin falls below 70K in weekend sell-off": 15 usable, 8 channel(s), 122.1 s (CHOSEN)
  - S-e2c15c212bae07b1a64b-3 "Anthropic IPO drains liquidity from Bitcoin": 8 usable, 3 channel(s), 126.6 s (not reached)
- **Menu:** **15** candidates on 8 channels, from 15 in-pool moments of the story. Opener-eligible: **9** (C01, C02, C04, C07, C09, C10, C12, C13, C14).
- **Removed:** none. **The 12 h rule removed 0 menu candidate(s).**

**Round 1: the form as first answered.**

- opener: **C04**, Bloomberg Television, 11.2 s: "We did see Bitcoin fall off a cliff in the weekend. Now we see Asian markets really weak here, especially Taiwan. Taiwan's having a spectacularly big move for a market that is pretty quiet." (alternates: C01)
- join 1: **DIRECT**
- support_1: **C13**, Yahoo Finance, 15.5 s: "Billions of dollars in liquidations, as always, I believe $2 billion on Bitcoin alone just Saturday and Sunday. And further proof that sometimes when market sentiment is generally bad, Bitcoin can really take it on the chin because it's open 24 -7, 365." (alternates: C09)
- join 2: **OPTIONAL_BRIDGE**: "These events show increased market sensitivity."
- support_2: **C07**, Fox Business, 10.3 s: "Bitcoin taking a hit over the past week, reaching its lowest level since July as investors face a growing list of setbacks, one being political uncertainty." (alternates: C06)
- join 3: **DIRECT**
- support_3: **C08**, Scott Melker, 8.1 s: "And then I just pointed out my favorite leading indicator is down 7 % overnight. I'm sorry, from Friday's close. It's Bitcoin. I expected to continue to trade lower." (alternates: C05)
- closing line: "Consider how broader market trends will affect this asset's near-term trajectory."
- **The deterministic checks:** P_RUNTIME: 60.77 s with every host line (estimated: measured [], estimated ['bridge_2', 'closing', 'signoff']), 30.0-45.0

**Round 2: the corrected form.**

- opener: **C04**, Bloomberg Television, 11.2 s: "We did see Bitcoin fall off a cliff in the weekend. Now we see Asian markets really weak here, especially Taiwan. Taiwan's having a spectacularly big move for a market that is pretty quiet." (alternates: C01)
- join 1: **DIRECT**
- support_1: **C13**, Yahoo Finance, 15.5 s: "Billions of dollars in liquidations, as always, I believe $2 billion on Bitcoin alone just Saturday and Sunday. And further proof that sometimes when market sentiment is generally bad, Bitcoin can really take it on the chin because it's open 24 -7, 365." (alternates: C09)
- join 2: **OPTIONAL_BRIDGE**: "These events show increased market sensitivity."
- support_2: **C07**, Fox Business, 10.3 s: "Bitcoin taking a hit over the past week, reaching its lowest level since July as investors face a growing list of setbacks, one being political uncertainty." (alternates: C06)
- join 3: **DIRECT**
- support_3: **C08**, Scott Melker, 8.1 s: "And then I just pointed out my favorite leading indicator is down 7 % overnight. I'm sorry, from Friday's close. It's Bitcoin. I expected to continue to trade lower." (alternates: C05)
- closing line: "Watch whether buyers return before further price discovery unfolds."
- **The deterministic checks:** P_RUNTIME: 59.9 s with every host line (estimated: measured [], estimated ['bridge_2', 'closing', 'signoff']), 30.0-45.0

- **The gate:** PLAN FAILURE (the corrected form still fails its checks).
- **Outcome:** **HARD_REJECTED** at director: Our director's plan still broke the video's rules after one correction, so the build stopped.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

### P2v2_nov16_2043: ledger_20261116_204348 (build None; build clock 2026-11-16T20:43:48+00:00)

- **Stories:** 4; failing ONLY the 3-channel rule: **2**.
  - S-f25da6ae206cab55c67f-1 "Fear and apathy signal a contrarian bottom": 32 usable, 2 channel(s), 453.91 s (2 channel(s) < 3)
  - S-c2c67d219240abd93dab-1 "Institutions and treasury companies keep buying Bitcoin": 26 usable, 5 channel(s), 433.21 s (CHOSEN)
  - S-977130e132493ceeacf1-1 "Mining software hack redirects miner rewards": 14 usable, 1 channel(s), 345.12 s (not reached)
  - S-e2c15c212bae07b1a64b-3 "Bitcoin selloff tied to Anthropic and SpaceX IPOs": 7 usable, 3 channel(s), 109.24 s (not reached)
- **Menu:** **26** candidates on 5 channels, from 26 in-pool moments of the story. Opener-eligible: **8** (C03, C08, C09, C12, C15, C16, C20, C21).
- **Removed:** none. **The 12 h rule removed 0 menu candidate(s).**

**Round 1: the form as first answered.**

- opener: **C14**, Bitcoin Magazine, 21.6 s: "There's now 175 companies, 34 different countries now hold Bitcoin on their balance sheet. And so I think it's important to acknowledge that this is no longer just a U.S. movement, you know. Out of those 175, more than 100 of those companies are outside of the U.S. And so what started here in America with micro strategy has now become global." (alternates: C20)
- join 1: **DIRECT**
- support_1: **C07**, Bitcoin Magazine, 13.8 s: "Because 2,000 institutions have recently reported that they're holding Bitcoin ETFs. And, you know, the biggest banks in the world are included on that list. Wells Fargo's on there. Morgan Stanley's on there. So they're saying one thing." (alternates: C18)
- join 2: **DIRECT**
- support_2: **C10**, Bitcoin Magazine, 10.3 s: "And now the answer is, well, there are federally chartered trust banks, and that objection no longer exists. And so the easier it gets for companies to do this, the more companies are going to do it." (alternates: none)
- join 3: **OPTIONAL_BRIDGE**: "These actions demonstrate a growing confidence in Bitcoin's long-term viability."
- support_3: **C15**, Bitcoin Magazine, 15.9 s: "Companies continuing to approach us asking us how they can get involved even through the depths of the bear market is another sign that, you know, this is a sentiment. temporary sentiment, a condition for Bitcoin, but that the institutions are here and they're not going anywhere." (alternates: none)
- closing line: "Consider how continued adoption impacts Bitcoin's future as a global asset."
- alternates dropped: supporting[1].alternates: C11 dropped (is from the opener's channel)
- **The deterministic checks:** F_OPENER (opener): C14 may not open (not in the OPENER IDS); F_OTHER_CHANNEL (supporting[0]): C07 is from the opener's channel; F_OTHER_CHANNEL (supporting[1]): C10 is from the opener's channel; F_OTHER_CHANNEL (supporting[2]): C15 is from the opener's channel; O_OPENING_WORD (opener): hook opens on the pronoun 'there' and no clip-scorer verdict is available (fail closed); P_CHANNELS: 1 channel(s), at least 3; P_RUNTIME: 75.97 s with every host line (estimated: measured [], estimated ['bridge_3', 'closing', 'signoff']), 30.0-45.0; R4_ROOM: the form plans 2 host line(s) (bridges and the closing line); the renderer has room for 1 here (R4: one per change of channel between the supporting clips)

**Round 2: the corrected form.**

- opener: **C21**, Simply Bitcoin, 19.5 s: "In 2021, you didn't have the largest banks in the United States of America offering services for Bitcoiners. You didn't have these massive publicly traded big companies having Bitcoin on their balance sheet. You didn't have any of that." (alternates: C08)
- join 1: **DIRECT**
- support_1: **C18**, Simply Bitcoin, 19.1 s: "They also reported a $14.48 million increase in their Bitcoin ETF through, of course, Black Rock's Ibit. So it went up from $1.72 million as of June 30th to $14 million as of September 30th." (alternates: C02)
- join 2: **DIRECT**
- support_2: **C11**, Bitcoin Magazine, 19.8 s: "And so, yeah, the OCC, which is the federal bank regulator, granted national charters to several different custodians, more still pending. And this is huge for a board that it's considering this. You know, it gives them that level of comfort to say like, you know, it's a bank, just like any other bank, I guess they're going to hold it." (alternates: C06)
- join 3: **OPTIONAL_BRIDGE**: "These companies are evaluating Bitcoin as a potential asset."
- support_3: **C05**, Bitcoin Magazine, 9.7 s: "And so people look at that and they say, well, look, SmarterWeb got in. Yellow Cake is out. Microstrategies out. Metaplanets out. But it's not about Bitcoin. Look, this is a neutral rule." (alternates: C04)
- closing line: "Watch how these trends shape Bitcoin's role in the broader economy."
- **The deterministic checks:** F_OTHER_CHANNEL (supporting[0]): C18 is from the opener's channel; P_CHANNELS: 2 channel(s), at least 3; P_RUNTIME: 83.25 s with every host line (estimated: measured [], estimated ['bridge_3', 'closing', 'signoff']), 30.0-45.0; R4_ROOM: the form plans 2 host line(s) (bridges and the closing line); the renderer has room for 1 here (R4: one per change of channel between the supporting clips)

- **The gate:** PLAN FAILURE (the corrected form still fails its checks).
- **Outcome:** **HARD_REJECTED** at director: Our director's plan still broke the video's rules after one correction, so the build stopped.
- **UNMEASURED:** every model check. The plan never reached verification, so second listen, context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the voice were not asked.

## Earlier records (kept)
/home/ultron/pp_pathc_out/P2v2_run1_strict_form, /home/ultron/pp_pathc_out/P2v2_run2_partial_record and the *_pre8440 folders: the same replies, produced by code before 8440f5bee.
