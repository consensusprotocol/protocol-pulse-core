# Why there is still no video (written 11 Dec 2026 00:06 ET)

For the owner's question of 10 Dec 19:50 ET, on the execution owner's order of 23:50 ET. Every number comes from the
records: every seal, screen, hook-bar, blind-verdict and editor record of builds 179-183 (2 Dec, which delivered 186)
and builds 196-204 (8-10 Dec, with the hand route's three choices). Nothing was asked or paid. The extraction is in
docs/m1/why_no_video/ (why_tables.py; every list in why_tables.md; the git history in check_history.md).

## The numbers first

- **Since 8 Dec: 9 builds (196-204), 0 videos.** 7 autonomous, 2 by hand, and a third hand choice stopped before its
  seal. The acceptance: 0 of 3 delivered, 13 of 15 attempts used.
- **No new stories since 9 Dec 16:17 ET.** The last story file with stories held 545 claims and 4 stories. Every file
  since 10 Dec 02:09 ET has 0 stories, and now 0 claims. The pool's newest video was published 10 Dec 12:30 ET. The
  12-hour window has held no line-up since build 198; the 24-hour window held none in build 202.
- **0 of 44 openers passed every opener check.** 10 reached the hook bar and 1 passed it (Swan 2ad87158, 3/4/3); step A
  then refused that one alone. 8 of the 9 refusals scored 2 on "scroll", where the bar is 3.
- **Step A judged alone refused 15 of the 30 openers it read**, 13 as REFERENT_OUTSIDE (they lean on something the clip
  does not explain).
- **4 of 75 supporting clips passed every support check.**
- **0 complete line-ups since 8 Dec.** Three passed the screen, which asks fewer checks, and none would have sealed:
  - Builds 200-201's first survivor: the seal refused it for the opener's out edge and clip 2's lower third.
  - Their second survivor was never sealed. In build 200 the editor broke its own alternates rule (a defect, since
    corrected); in build 201 it was not chosen, and then the day's room ran short.
  - Build 202's survivor: the editor declined it, and its opener has since failed the hook bar (2/4/4).
- **2 Dec, by contrast:** 3 openers and 4 supporting clips, chosen by hand after paid blind pre-checks on three
  line-ups. One line-up (D) passed every per-clip check and sealed (build 183). Its opener passed step A's second
  family only by the owner's ruling of 2 Dec 18:25 ET. Its closing lines all failed on their merits, so it shipped
  without one, at 55 s, flagged short.
- **The opener checks have not changed since before 2 Dec.**
  - The hook bar: prompt, floors 3/4/3, calibration 6978392df37e of 15 Nov, and the xAI grok-4.20 rater at seed 7. Its
    files show no diff since 2 Dec's seal commit 61086cc80.
  - Step A for openers: its prompt hashes to 9d43580c729b then and now.

  What changed is the material.
- **Money:** D20261210 stands at $1.2553 of $5.00. Nothing launches until the execution owner says so; the next spend
  day opens 21:10 ET 11 Dec.

## Why, in plain words

1. **The material stopped arriving.** Since the evening of 9 Dec, every build has drawn on the same 48-72-hour quantum
   and freeze-the-coins material. Ingestion is another session's, and it is untouched.
2. **Openers fail.** Of tonight's 3,781 pool cuts, the free filters leave 585 able to open. Of the openers paid for, the
   hook bar refused 9 of 10, nearly all on their first two or three seconds; step A refused half, nearly all for a
   referent outside the clip.
3. **Lower thirds.** All 6 visual refusals since 8 Dec were lower thirds or channel bugs that the 9:16 crop cuts:
   Bitcoin Magazine 3, CoinDesk, Bloomberg and Yahoo Finance. On record the crop also fails Scott Melker. These
   channels carry most non-quantum stories, including every GameStop opener.
4. **The editor and infrastructure.**
   - The editor made 12 calls. It chose 9 times, and every choice was then refused at the screen or the seal. It
     declined once (build 202). It gave no usable answer twice: the spend limit refused build 197's call, and build
     200's choices broke its own alternates rule.
   - Infrastructure cost two builds: 199 (a screen budget defect, corrected) and 203 (an abandoned xAI call stopped the
     ledger).

## What changed since the period that delivered 186

| check | role | 2 Dec (179-183) | 8-10 Dec (196-204) | did the rule change? (git, 61086cc80 to today) | so the fall is |
|---|---|---|---|---|---|
| hook bar | opener | 2/2 | 1/10 | no: no diff in hook_bar.py or hook_calibration.json; the same bar and calibration id in both periods' records | the material |
| step A judged alone | opener | 2/3 | 15/30 | no: prompt hash 9d43580c729b at both commits; same backend | the material |
| step A | support | 4/4 (judged alone) | 50/80 pairs (after the clip before) | YES, 114581e7e (8 Dec 23:00): a new support prompt, 38cf040c1e78, that counts a referent the previous clip gives as inside, which is more lenient by its own text | the material (the two periods ran different prompts) |
| lock pre-check | opener / support | 3/3, 4/4 | 30/41, 58/72 | slightly: canon.same_words widened 37a4819b8 (8 Dec), narrowed f43d09c6c (9 Dec); net more lenient only for a token split at a digit | the material: 14 of the 25 holds are cuts ending mid-sentence (ruling 162 (1)); 4 are a material word (a number, name or negation) the lock could not settle (ruling 143 (3)) |
| cuttable | opener / support | 2/2, 4/4 | 11/15, 28/37 | no | the material |
| visual 9:16 | opener / support | 2/2, 4/4 | 4/6, 9/13 | refusal rule unchanged (24 Nov); Heimdall fallbacks added after xAI vision (ad6e3f0e2, 8 Dec) | the material: lower thirds on channels not tried on 2 Dec |
| out edge | opener / support | 2/2, 4/4 | 6/7, 15/16 | no (24 Nov) | the material |
| blind clips-alone verdict | line-up | 4/6 | 5/6 (hand pre-checks; no seal since 8 Dec reached it) | no (15 Nov) | - |
| closing line | line-up | 1 sealed without one, after 4 tries | never reached | no; the "fails only the length rules" refusal predates 2 Dec | - |

Period A is 7 hand-picked cuts, so its 100% rates are not a base rate.

Also new since 2 Dec. These decide which checks run and when, not how a check decides:
- **the editor** (3 Dec);
- **the screen** (8-10 Dec);
- **the enumerator's 30 s floor** (acfe08b38, 9 Dec). It lists 30-36.7 s line-ups that the unchanged closing-line rule
  refuses at "lines" (question (d));
- **the cross-story group** (10 Dec).

## The three openers that came closest

| opener | checks passed (of 8) | what stopped it | the words |
|---|---|---|---|
| Simply Bitcoin 8fd4a098 (build 196) | 7 | the hook bar, 2/3/4 | "Over a week ago, we see a 401k provider down. And then what, three days ago, we got this entire fud pointed towards Bitcoin that Bitcoin is broken." |
| Swan Bitcoin c1de0bd4 (build 203) | 7 | the hook bar, 2/2/3 | "The best argument for a freeze is that if a quantum computer can recover an early miner's private key, Bitcoin can't tell his signature from a thief's." |
| Swan Bitcoin b281a3dc (202's screens, the third hand choice) | 6 (exclusion never asked) | the hook bar, 2/4/4 | "The journal told readers that Bitcoin's defenses had been breached without showing a single Bitcoin key that anyone had cracked." |

Coin Bureau 51f80353 was never refused, but it was never asked the hook bar. Swan 2ad87158 passed the hook bar (3/4/3)
but not step A judged alone.

## Why the editor declined build 202's survivor

| slot | clip | the words |
|---|---|---|
| opener | Swan Bitcoin b281a3dc | "The journal told readers that Bitcoin's defenses had been breached without showing a single Bitcoin key that anyone had cracked." |
| clip 1 | Coin Bureau 51f80353 | "AI doesn't need to crack Bitcoin's cryptography to steal billions of dollars worth of crypto, because there's plenty of vulnerable code out there already. A lesson the crypto industry keeps learning on an almost daily basis." |
| clip 2 | What Bitcoin Did a2e4b273 | "Each bit is a doubling, right? ... But if it costs $20 million to run the attack to crack your key, then you can hold 10 Bitcoin in your address and you're fine, right?" |

The editor (OpenAI gpt-6.1-sol, one call, $0.1838) declined the line-up: "A1 offers a clear opener, but the listed
sequence shifts from an unsubstantiated breach report to vulnerable crypto software and then hypothetical key cracking
costs, without a sufficiently clear progression between those distinct risks. The alternatives do not convincingly
repair that sequence while preserving complete, self-contained thoughts. Given the recently delivered cryptography
episode, I would hold rather than publish another treatment without a clearer development and stronger supporting
clips."

## pp_record, refreshed through tonight

Refreshed with its own builder: `python3 build_record.py --as-of now` (exit 0, 112 s, incremental; the old
record.sqlite is kept in the scratchpad).

| table | rows before → after | coverage |
|---|---|---|
| episodes | 39 → 50 | through build 204 |
| seals and screens | 23 → 59 | through screen_20261211T041053Z |
| checks | 678 → 1,453 | |
| editor decisions | 18 → 32 | |
| model calls | 2,239 → 2,488 | |
| moments | 21,139 → 22,249 | |
| videos | 5,551 → 6,034 | |
| stories | 770 → 815 | newest story file 9 Dec 21:09Z |

- **Tests:** 32 passed, exit 0. **Credential scan:** 0 hits.
- **Not committed:** its README keeps record.sqlite out of git, and the regenerated eval sets and COVERAGE.md are left
  as the builder wrote them.
- **Left as found:** it files hand builds 203-204 as outcome OTHER, and its REPORT.md still says 8 Dec.

## Options the owner could rule on (the rules are the owner's; evidence only)

| # | the question | the evidence |
|---|---|---|
| 1 | The hook bar's "scroll" floor (3) | 8 of the 9 refusals since 8 Dec scored scroll 2, and three of them met the other floors (2/4/3, 2/4/4, 2/4/3). Both 2 Dec openers scored 3. Unchanged since 15 Nov. |
| 2 | What counts as REFERENT_OUTSIDE for an opener | It is 13 of the 15 refusals by step A judged alone. By my reading, 4 of the 13 since 9 Dec explain their referent inside the clip, e.g. "the new post-quantum signature scheme". Your 2 Dec ruling covered conditionals only. |
| 3 | Question (d), the length rule as the seal applies it | Under 36.7 s of clips a line-up cannot seal with a closing line, yet a manifest must carry one; the enumerator has listed such line-ups since 9 Dec. Line-up D (35.28 s) sealed only because a bridge line added time and its closing lines failed on their merits. |
| 4 | The 9:16 crop (ruling 93) | All 6 visual refusals since 8 Dec were lower thirds or bugs; those channels carry most non-quantum stories. |
| 5 | Supply (not a rule; for ingestion's owner) | Claims in the story builder's 12-hour window fell from 545 to 0 after 9 Dec 16:17 ET. Should attempt 14 wait for fresh stories? |

## Step A judged alone: the 13 openers it refused since 9 Dec 00:00 ET, with my reading

My reading is an editor's, labelled as such, and changes nothing.

| # | opener (build) | the words (shortened) | step A's codes | my reading |
|---|---|---|---|---|
| 1 | Bitcoin Magazine 34824833 (198) | "I think that it will, there's a lot of doubt ... we're going to be able to say, look, Bitcoin is AI ready. It is quantum ready." | REFERENT_OUTSIDE | refuse: opens on "it will" with no "it" |
| 2 | Bitcoin Magazine c9581ed0 (198) | "As more of these, you know, discoveries come about, I think ultimately it will just make Bitcoin a stronger system ..." | REFERENT_OUTSIDE | refuse as an opener: "these discoveries" is unexplained |
| 3 | Bitcoin Magazine 0a6fbfcc (198) | "Cracking a Bitcoin private key in about 21 seconds would take 13 linked quantum computers, which... Not even one exists today. That's according to Google Quantum AI researchers ..." | NOT_OWN_SINCERE | **pass**: the reporter's own sincere report of a finding, with its source named |
| 4 | Bitcoin Magazine 5716f33c (198) | "Under the proposal, users could move their Bitcoin to a new type of address ..." | REFERENT_OUTSIDE | refuse: "the proposal" is never named |
| 5 | Simply Bitcoin 2ffac6dd (199) | "Even from the NSA debrief, we learned that this isn't an imminent threat ... It's in a few years." | REFERENT_OUTSIDE | refuse as an opener: "this" points outside (fine as a support) |
| 6 | Bitcoin Magazine 96f29542 (199) | a shorter span of #1 | REFERENT_OUTSIDE | refuse, as #1 |
| 7 | Simply Bitcoin 5613a567 (199) | "One, it's not even just a single quantum computer. They have to have 13 of these non-existent computers linked together ..." | NOT_OWN_SINCERE | refuse, though for its dangling "One," and "They", not for sincerity |
| 8 | Scott Melker 2c5c3b2b (200) | "I guess the main point is that there are very serious people ... taking this very seriously ... which we reported on yesterday" | REFERENT_OUTSIDE | refuse: "this" and "yesterday" point outside |
| 9 | Scott Melker 4e280eac (201) | "Clearly, GameStop sold its Bitcoin before the recent developments we've had over the past week or so ..." | REFERENT_OUTSIDE | **pass, borderline**: the claim stands; "the recent developments" is background |
| 10 | Simply Bitcoin 6a6998c3 (201) | a shorter span of #5 | REFERENT_OUTSIDE | refuse, as #5 |
| 11 | Scott Melker d271376d (201) | "I don't believe that all of these folks that have exited won't come back into the space once we've proven ..." | REFERENT_OUTSIDE | refuse: "these folks" plus a double negative |
| 12 | Bankless 365a9543 (202) | "If you don't want to use the new post-quantum signature scheme, you don't have to. That's the beautiful thing. We're just creating a new option ..." | REFERENT_OUTSIDE | **pass**: the clip itself says what the scheme is (new, optional) |
| 13 | Swan Bitcoin 2ad87158 (204) | "I should be able to add quantum protection to my Bitcoin without setting an expiration date on your ability to spend yours." | CONDITION_OUTSIDE, REFERENT_OUTSIDE | **pass**: a complete principle in one sentence |

Of the four I would pass:
- #12 failed the hook bar, at 2/3/3.
- #3 and #9 sit on channels whose crop has refused lower thirds on record: Bitcoin Magazine three times since 8 Dec,
  and Scott Melker. Neither cut's own crop was asked.
- #13 passed the hook bar.

## Tables

The definitions:

- A cut's status for a check is FAILED if any answer refused it, else PASSED if any answer passed it, else UNANSWERED.
- "Cuts asked" counts distinct cuts; for step A on a supporting clip it counts (clip, predecessor) pairs.
- "Answers recorded" counts every recorded answer, the cached ones included.

### Period A: builds 179-183 (2 Dec) and the 2 Dec blind pre-checks

There was no enumerator on 2 Dec; the session chose the line-ups by hand. The seal's own free rules refused none of
the 7 cuts.

| check | role | cuts asked | passed | failed | unanswered | answers recorded | fail codes (cuts) |
|---|---|---|---|---|---|---|---|
| lock pre-check | opener | 3 | 3 | 0 | 0 | 5 | |
| lock pre-check | support | 4 | 4 | 0 | 0 | 11 | |
| second listen | opener | 2 | 2 | 0 | 0 | 4 | |
| second listen | support | 4 | 4 | 0 | 0 | 11 | |
| cuttable | opener | 2 | 2 | 0 | 0 | 4 | |
| cuttable | support | 4 | 4 | 0 | 0 | 11 | |
| step A judged alone | opener | 3 | 2 | 1 | 0 | 5 | NOT_OWN_SINCERE 1 |
| step A (support; judged alone then) | support | 4 | 4 | 0 | 0 | 11 | |
| step A second family | opener | 2 | 1 | 1 | 0 | 4 | NOT_OWN_SINCERE 1 (31185916 in build 181; passed by the owner's ruling in builds 182-183) |
| step A second family | support | 3 | 3 | 0 | 0 | 8 | |
| out edge | opener | 2 | 2 | 0 | 0 | 4 | |
| out edge | support | 4 | 4 | 0 | 0 | 11 | |
| visual 9:16 | opener | 2 | 2 | 0 | 0 | 4 | |
| visual 9:16 | support | 4 | 4 | 0 | 0 | 11 | |
| exclusion | opener | 2 | 2 | 0 | 0 | 4 | |
| exclusion | support | 4 | 4 | 0 | 0 | 11 | |
| hook bar | opener | 2 | 2 | 0 | 0 | 4 | 0bfe80ed 3/4/4, 31185916 3/5/4 |
| blind clips-alone verdict | line-up | 6 asked | 4 | 2 | 0 | 6 | two clips rated under 3 (0bfe80ed's line-ups) |
| closing line | line-up | 5 tries | none voiced | 4 | 0 | 5 | 182: its title failed fidelity (VERDICT_NO); 183: COMMENTARY, then value twice, so the 4th try sealed with no closing line, flagged |
| editor declined | - | no editor before 3 Dec | | | | | |
| lock at the render | the pin | builds 186 and 189 (186b) | both rendered and delivered | | | | |

### Period B: builds 196-204 and the hand route's three choices (8-10 Dec)

| check | role | cuts asked | passed | failed | unanswered | answers recorded | fail codes (cuts) |
|---|---|---|---|---|---|---|---|
| free filters (tonight's 72 h pool) | opener | 3,781 cuts | 585 | 3,196 | 0 | | does not name Bitcoin, or a lead-in (hook eligibility) 1,119; time words from a source over 24 h (L-v 3) 829; opens on a conjunction or pronoun 567; the miner's eligibility screen 496; over 20 s 185 |
| free filters (tonight's 72 h pool) | support | 3,781 cuts | 745 | 3,036 | 0 | | names no Bitcoin and completes no earlier claim (ruling 34) 1,074; L-v 3 829; the miner's eligibility screen 496; opens on and/so/but/because with no scorer verdict 452; over 20 s 185 |
| lock pre-check | opener | 41 | 30 | 11 | 0 | 68 | ends mid-sentence (ruling 162 (1)) 7; material word not adjudicated (143 (3)) 3; text edges not found 1 |
| lock pre-check | support | 75 | 58 | 14 | 3 | 140 | ends mid-sentence 7; text edges not found 3; ruling 73 (the render cannot cut the span) 2; approved text mismatch 1; material word 1 |
| second listen | opener | 15 | 15 | 0 | 0 | 34 | |
| second listen | support | 37 | 35 | 2 | 0 | 74 | not ok 2 |
| cuttable | opener | 15 | 11 | 4 | 0 | 34 | not CUTTABLE 4 |
| cuttable | support | 37 | 28 | 9 | 0 | 74 | not CUTTABLE 9 |
| step A judged alone | opener | 30 | 15 | 15 | 0 | 50 | REFERENT_OUTSIDE 13; NOT_OWN_SINCERE 2; CONDITION_OUTSIDE 1 |
| step A after the predecessor | support | 82 pairs | 50 | 30 | 2 | 108 | REFERENT_OUTSIDE 23; NOT_OWN_SINCERE 12; CONDITION_OUTSIDE 3; RETRACTION 2 |
| step A second family | - | never reached | | | | | |
| out edge | opener | 7 | 6 | 1 | 0 | 12 | runs on past its last word (ruling 162 (1)) 1 |
| out edge | support | 16 | 15 | 1 | 0 | 23 | runs on past its last word 1 |
| visual 9:16 | opener | 6 | 4 | 2 | 0 | 9 | lower third: CoinDesk 6d73140f, Bloomberg 64375f0a |
| visual 9:16 | support | 13 | 9 | 4 | 0 | 17 | lower third: Bitcoin Magazine 3; bug: Yahoo Finance 1 |
| exclusion | opener | 4 | 4 | 0 | 0 | 5 | |
| exclusion | support | 9 | 8 | 1 | 0 | 9 | exclude 1 |
| hook bar | opener | 10 | 1 | 9 | 0 | 11 | see the triples below |
| blind clips-alone verdict | line-up | 6 (hand pre-checks) | 5 | 1 | 0 | 6 | two clips rated 1 (203's first main) |
| closing line | line-up | never reached | | | | | |
| editor declined | the editor | 12 calls | chose 9 | declined 1 | no usable answer 2 | 12 | 197: the spend limit refused the call; 200: the choice broke its own alternates rule |
| lock at the render | - | never reached (nothing sealed) | | | | | |

Hook bar triples (scroll / alone / setup; the bar is 3 / 4 / 3), 8-10 Dec:

| opener | channel | triple | result | where |
|---|---|---|---|---|
| 8fd4a098 | Simply Bitcoin | 2/3/4 | fail | build 196's seal |
| c1de0bd4 | Swan Bitcoin | 2/2/3 | fail | build 203's seal |
| 2ad87158 | Swan Bitcoin | 3/4/3 | **pass** | 204's pre-check |
| 0dfa1780 | Swan Bitcoin | 2/3/4 | fail | 204's pre-check |
| be2cb4cb | Bitcoin Magazine | 2/3/3 | fail | 204's pre-check |
| 365a9543 | Bankless | 2/3/3 | fail | 204's pre-check |
| 8bd34ba1 | Simply Bitcoin | 2/4/3 | fail | 204's pre-check |
| b281a3dc | Swan Bitcoin | 2/4/4 | fail | the third choice's pre-check |
| 0f4aec2e | Simply Bitcoin | 2/4/3 | fail | the third choice's pre-check |
| dda8c68d | Anthony Pompliano | 3/2/4 | fail | the third choice's pre-check |

Supply per build: line-ups landing the runtime, with the stories behind them.

| build (start, ET) | 12 h | 24 h | 48 h | 72 h |
|---|---|---|---|---|
| 196 (8 Dec 21:10) | 181 (2) | 15,070 (9) | 27,336 (29) | 27,393 (30) |
| 197 (8 Dec 23:29) | 584 (3) | 22,111 (12) | - | - |
| 198 (9 Dec 21:10) | 0 | 8,898 (6) | 16,746 (20) | 22,861 (39) |
| 199-201 (10 Dec 00:12-02:26) | 0 | 16,297 (6) | 32,159 (22) (build 201) | - |
| 202 (10 Dec 22:05) | 0 | 0 | 4,688 (5) | 21,296 (20) |
