# THE TABLES (from why_obs.json; every recorded answer, nothing asked)

A cut's status for a check in a period: FAILED if any answer refused it, else PASSED if any answer passed it, else UNANSWERED. Step A on a supporting clip is counted per (clip, predecessor) pair.

## PERIOD A: builds 179-183 (2 Dec; 183's seal is the pin of 186/186b) and the 2 Dec pre-checks

| check | role | cuts asked | passed | failed | unanswered | answers recorded | fail codes (cuts) |
|---|---|---|---|---|---|---|---|
| lock pre-check | opener | 3 | 3 | 0 | 0 | 5 |  |
| lock pre-check | support | 4 | 4 | 0 | 0 | 11 |  |
| second listen | opener | 2 | 2 | 0 | 0 | 4 |  |
| second listen | support | 4 | 4 | 0 | 0 | 11 |  |
| cuttable | opener | 2 | 2 | 0 | 0 | 4 |  |
| cuttable | support | 4 | 4 | 0 | 0 | 11 |  |
| step A judged alone | opener | 3 | 2 | 1 | 0 | 5 | NOT_OWN_SINCERE 1 |
| step A (support) | support | 4 (pairs) | 4 | 0 | 0 | 11 |  |
| step A second family (line-up) | opener | 2 | 1 | 1 | 0 | 4 | ['NOT_OWN_SINCERE'] 1 |
| step A second family (line-up) | support | 3 | 3 | 0 | 0 | 8 |  |
| out edge | opener | 2 | 2 | 0 | 0 | 4 |  |
| out edge | support | 4 | 4 | 0 | 0 | 11 |  |
| visual 9:16 | opener | 2 | 2 | 0 | 0 | 4 |  |
| visual 9:16 | support | 4 | 4 | 0 | 0 | 11 |  |
| exclusion | opener | 2 | 2 | 0 | 0 | 4 |  |
| exclusion | support | 4 | 4 | 0 | 0 | 11 |  |
| hook bar | opener | 2 | 2 | 0 | 0 | 4 |  |

Hook bar (scroll / alone / setup; the bar 3 / 4 / 3), 2 openers rated:

- 0bfe80ed Simply Bitcoin: 3/4/4 PASS (179)
- 31185916 Simply Bitcoin: 3/5/4 PASS (181, 182, 183)

Blind clips-alone verdict, 6 asked:

- 179 seal_20261202T222942Z 0bfe80ed+eb89edd7+e767562f: FAIL clips {'hook': 3, 'clip_01': 1, 'clip_02': 1} ; clip_01 rated under 3; clip_02 rated under 3; join flagged: hook -> clip_01; join flagged: clip_01 -> clip_02
- 182 seal_20261202T232941Z 31185916+842e687c+e767562f: PASS clips {'hook': 3, 'clip_01': 5, 'clip_02': 3} ; join flagged: clip_01 -> clip_02
- 183 seal_20261202T233731Z 31185916+842e687c+e767562f: PASS clips {'hook': 3, 'clip_01': 5, 'clip_02': 3} ; join flagged: clip_01 -> clip_02
- 2 Dec pre-check medley_first.json a52e1aa9+31185916+842e687c+e767562f: PASS clips {'clip_01': 5, 'clip_02': 4, 'clip_03': 4} ; join flagged: clip_02 -> clip_03
- 2 Dec pre-check medley_second.json 31185916+842e687c+e767562f: PASS clips {'clip_01': 5, 'clip_02': 3} ; join flagged: clip_01 -> clip_02
- 2 Dec pre-check medley_third.json 0bfe80ed+842e687c+e767562f: FAIL clips {'clip_01': 1, 'clip_02': 1} ; clip_01 rated under 3; clip_02 rated under 3; join flagged: hook -> clip_01; join flagged: clip_01 -> clip_02

Closing line tries, 5:

- 182 try 1 (62.38 s): FAIL fidelity: VERDICT_NO "A scary headline travels in a day, while a change to Bitcoin takes years of patient argume"
- 183 try 1 (62.38 s): FAIL fidelity: COMMENTARY "A scary headline travels in a day, while a change to Bitcoin takes years of patient argume"
- 183 try 2 (62.38 s): FAIL value "A bank's math is not Bitcoin's math, and Bitcoin changes its own only after years of debat"
- 183 try 3 (62.38 s): FAIL value "An attack on bank encryption is a different problem from Bitcoin, whose changes take years"
- 183 try 4 (54.58 s): PASS  "None"

Seal outcomes, 5:

- 179 seal_20261202T222942Z (02 Dec 17:29 ET): HARD_REJECTED at ['medley']: clip_02: no alternate left; the blind clips-alone verdict rated ['clip_01', 'clip_02'] under 3
- 180 seal_20261202T225200Z (02 Dec 17:52 ET): HARD_REJECTED at ['clips']: hook: no alternate left; hook: FAIL {"step_a_first": {"backend": "xai:grok-4.20-0309-reasoning", "fails": ["NOT_OWN_SINCERE"]}}
- 181 seal_20261202T225944Z (02 Dec 17:59 ET): HARD_REJECTED at ['step A, second family']: hook: no alternate left; hook: ['NOT_OWN_SINCERE']
- 182 seal_20261202T232941Z (02 Dec 18:29 ET): HARD_REJECTED at ['lines']: fidelity of the title / caption: [{'slot': 'title', 'rule': 'VERDICT_NO', 'detail': "The video's title references bank encryption, Bitcoin's
- 183 seal_20261202T233731Z (02 Dec 18:37 ET): SEALED at ['seal']: sealed f1a76872c37e8db4

FUNNEL: distinct openers tried 3; passed EVERY opener check (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion, hook bar): 2 ['0bfe80ed', '31185916']; never refused by any check asked: 1.
Distinct supporting clips tried 4; passed every support check: 4; never refused: 4.

Openers closest to a full pass (fewest refusals, most checks passed):

- 0bfe80ed Simply Bitcoin: passed 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion, hook bar); refused by none; never asked []: "The low in Bitcoin came days before Elon's replies to an AI threat about cracking encryption. The selling came first, the story came second."
- 31185916 Simply Bitcoin: passed 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion, hook bar); refused by none; never asked []: "If someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin."
- a52e1aa9 BTC Sessions: passed 1 (lock pre-check); refused by ['step A judged alone']; never asked ['second listen', 'cuttable', 'out edge', 'visual 9:16', 'exclusion', 'hook bar']: "If AI is improving AI, how do we know it won't take a day to jump from hacking the banks to hacking Bitcoin?"

## PERIOD B: builds 196-204 and the hand route's three choices (8-10 Dec)

| check | role | cuts asked | passed | failed | unanswered | answers recorded | fail codes (cuts) |
|---|---|---|---|---|---|---|---|
| lock pre-check | opener | 41 | 30 | 11 | 0 | 68 | ruling 162 (1): out edge mid-sentence 7; ruling 143 (3): material word not adjudicated 3; approved text edges not found 1 |
| lock pre-check | support | 75 | 58 | 14 | 3 | 140 | ruling 162 (1): out edge mid-sentence 7; approved text edges not found 3; hold: ruling 73: the render cannot cut this span: locked sen 2; hold: clip uNom7MkJZB8 22.71-40.09: approved_text does not c 1; ruling 143 (3): material word not adjudicated 1 |
| second listen | opener | 15 | 15 | 0 | 0 | 34 |  |
| second listen | support | 37 | 35 | 2 | 0 | 74 | (no code) 2 |
| cuttable | opener | 15 | 11 | 4 | 0 | 34 | not CUTTABLE 4 |
| cuttable | support | 37 | 28 | 9 | 0 | 74 | not CUTTABLE 9 |
| step A judged alone | opener | 30 | 15 | 15 | 0 | 50 | REFERENT_OUTSIDE 13; NOT_OWN_SINCERE 2; CONDITION_OUTSIDE 1 |
| step A (support) | support | 82 (pairs) | 50 | 30 | 2 | 108 | REFERENT_OUTSIDE 23; NOT_OWN_SINCERE 12; CONDITION_OUTSIDE 3; RETRACTION 2 |
| out edge | opener | 7 | 6 | 1 | 0 | 12 | ruling 162 (1): runs on past its last word 1 |
| out edge | support | 16 | 15 | 1 | 0 | 23 | ruling 162 (1): runs on past its last word 1 |
| visual 9:16 | opener | 6 | 4 | 2 | 0 | 9 | ruling 93: burned_in/on_screen_text 2 |
| visual 9:16 | support | 13 | 9 | 4 | 0 | 17 | ruling 93: on_screen_text 3; ruling 93: burned_in 1 |
| exclusion | opener | 4 | 4 | 0 | 0 | 5 |  |
| exclusion | support | 9 | 8 | 1 | 0 | 9 | exclude 1 |
| hook bar | opener | 10 | 1 | 9 | 0 | 11 | scroll 2 < 3; alone 3 < 4 4; scroll 2 < 3 3; scroll 2 < 3; alone 2 < 4 1; alone 2 < 4 1 |

Hook bar (scroll / alone / setup; the bar 3 / 4 / 3), 10 openers rated:

- 8fd4a098 Simply Bitcoin: 2/3/4 FAIL (196)
- c1de0bd4 Swan Bitcoin: 2/2/3 FAIL (203)
- 2ad87158 Swan Bitcoin: 3/4/3 PASS (204 pre-check)
- 0dfa1780 Swan Bitcoin: 2/3/4 FAIL (204 pre-check)
- be2cb4cb Bitcoin Magazine: 2/3/3 FAIL (204 pre-check)
- 365a9543 Bankless: 2/3/3 FAIL (204 pre-check)
- 8bd34ba1 Simply Bitcoin: 2/4/3 FAIL (204 pre-check)
- b281a3dc Swan Bitcoin: 2/4/4 FAIL (third choice pre-check)
- 0f4aec2e Simply Bitcoin: 2/4/3 FAIL (third choice pre-check)
- dda8c68d Anthony Pompliano: 3/2/4 FAIL (third choice pre-check)

Blind clips-alone verdict, 6 asked:

- 203 pre-check blind_main.json 0dfa1780+38225670+21fa01df: FAIL clips {'clip_01': 1, 'clip_02': 1} ; clip_01 rated under 3; clip_02 rated under 3; join flagged: clip_01 -> clip_02
- 203 pre-check blind_second.json c1de0bd4+38225670+21fa01df: PASS clips {'clip_01': 4, 'clip_02': 3} 
- 203 pre-check blind_A3.json c1de0bd4+38225670+0add4dfb: PASS clips {'clip_01': 4, 'clip_02': 3} 
- 203 pre-check blind_RESERVE.json 2ad87158+7a8ea45f+2ffac6dd: PASS clips {'clip_01': 4, 'clip_02': 5} ; join flagged: hook -> clip_01
- 204 pre-check blind_204_main.json 2ad87158+365a9543+9c1de87d: PASS clips {'clip_01': 5, 'clip_02': 4} 
- 204 pre-check blind_204_reserve.json 2ad87158+9c1de87d+2ffac6dd: PASS clips {'clip_01': 5, 'clip_02': 4} 

Closing line tries, 0:


The editor's calls, 12:

- 196 12 h choices_w12.json: PASS (candidates 8) 
- 196 24 h choices_w24.json: PASS (candidates 14) 
- 196 48 h choices_w48.json: PASS (candidates 32) 
- 196 72 h choices_w72.json: PASS (candidates 32) 
- 197 12 h choices_w12.json: PASS (candidates 8) 
- 197 24 h choices_w24.json: UNANSWERED (candidates None) SpendLimit: spend (reported) 2.66 USD + reserved 0.00 + this call's upper bound 2.70 > the limit 5.0 USD
- 198 24 h choices_w24.json: PASS (candidates 12) 
- 198 48 h choices_w48.json: PASS (candidates 28) 
- 198 72 h choices_w72.json: PASS (candidates 32) 
- 200 24 h choices_w24.json: UNANSWERED (candidates None) no usable choice: ['line-up #1: no alternate for every slot without one cut in two slots (refused before any paid step)']; no usable choice: ['line-up #1: no al
- 201 24 h choices_w24.json: PASS (candidates 2) 
- 202 72 h choices_w72.json: DECLINED (candidates 1) A1 offers a clear opener, but the listed sequence shifts from an unsubstantiated breach report to vulnerable crypto software and then hypothetical key cracking 

Seal outcomes, 10:

- 196 seal_20261209T024613Z (08 Dec 21:46 ET): HARD_REJECTED at ['clips']: hook: no alternate left; hook: FAIL reasoning asked alone at seed 7 (calibration 6978392df37e)", "source": "the hook's cached own-job rating
- 196 seal_20261209T040854Z (08 Dec 23:08 ET): HARD_REJECTED at ['clips']: hook: no alternate left; hook: FAIL tem": "bug", "in_9x16": "out"}, {"kind": "burned_in", "text": "NEXO", "item": "bug", "in_9x16": "out"}],
- 197 seal_20261209T045051Z (08 Dec 23:50 ET): HARD_REJECTED at ['line-up rules']: clip_01: no alternate left; clip_01: one clip a channel and a video (L-y 4)
- 198 seal_20261210T023951Z (09 Dec 21:39 ET): HARD_REJECTED at ['clips']: hook: no alternate left; hook: FAIL er_third", "in_9x16": "out"}], "formats": null, "backend": "xai_vision:grok-4.7", "why": null, "block": 
- 199 screen_20261210T055157Z (10 Dec 00:51 ET): UNANSWERED at ['no SCREEN.json: no answers written']: None
- 201 seal_20261210T081035Z (10 Dec 03:10 ET): HARD_REJECTED at ['clips']: hook: no alternate left; hook: FAIL "the thought runs on past its last word and the clip cannot be extended (cut inside a sentence, or a win
- 203 seal_20261210T133527Z (10 Dec 08:35 ET): INDETERMINATE at ['lock']: the render's lock answered no segment: Kqc2cptD07w 498.937-507.857: no verdict: outcome 'error' CeilingRefused: the spend ledger is STOPPED 
- 203 seal_20261210T140230Z (10 Dec 09:02 ET): INDETERMINATE at ['lock']: the render's lock answered no segment: Kqc2cptD07w 498.937-507.857: no verdict: outcome 'error' CeilingRefused: the spend ledger is STOPPED 
- 204 seal_20261211T022011Z (10 Dec 21:20 ET): HARD_REJECTED at ['clips']: the 2 replacement rounds are spent; still failing: hook: FAIL : {"backend": "xai:grok-4.20-0309-reasoning", "fails": [], "after": null, "aft
- 204 seal_20261211T023907Z (10 Dec 21:39 ET): HARD_REJECTED at ['clips']: the 2 replacement rounds are spent; still failing: hook: FAIL : {"backend": "xai:grok-4.20-0309-reasoning", "fails": [], "after": null, "aft

FUNNEL: distinct openers tried 44; passed EVERY opener check (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion, hook bar): 0 []; never refused by any check asked: 5.
Distinct supporting clips tried 75; passed every support check: 4; never refused: 19.

Openers closest to a full pass (fewest refusals, most checks passed):

- 51f80353 Coin Bureau: passed 6 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16); refused by none; never asked ['exclusion', 'hook bar']: "AI doesn't need to crack Bitcoin's cryptography to steal billions of dollars worth of crypto, because there's plenty of vulnerable code out there already. A les"
- 51ca17d5 Simply Bitcoin: passed 4 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "A quantum safe transaction has already gone through on Bitcoin's main network with no rule change. Galaxy figures more than half of all Bitcoin could move to ne"
- aaf7e0d9 Scott Melker: passed 4 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "I do think that the attention was hyper -focused on Bitcoin and crypto assets."
- af9a251d CoinDesk: passed 4 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "Your Bitcoin custodian is quantum ready. So I think everyone should know that, that custodians, institutional custodians use. address best practices, and can be"
- d131ca8a Bitcoin Magazine: passed 4 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "The fundamental quantum threat has not suddenly changed. No one has presented evidence that Bitcoin's cryptography has been broken or that a cryptographically r"
- 8fd4a098 Simply Bitcoin: passed 7 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion); refused by ['hook bar']; never asked []: "Over a week ago, we see a 401k provider down. And then what, three days ago, we got this entire fud pointed towards Bitcoin that Bitcoin is broken."

## PASS RATES SIDE BY SIDE (answered cuts only: passed / (passed + failed))

| check | role | A passed/answered | A rate | B passed/answered | B rate |
|---|---|---|---|---|---|
| lock pre-check | opener | 3/3 | 100% | 30/41 | 73% |
| lock pre-check | support | 4/4 | 100% | 58/72 | 81% |
| second listen | opener | 2/2 | 100% | 15/15 | 100% |
| second listen | support | 4/4 | 100% | 35/37 | 95% |
| cuttable | opener | 2/2 | 100% | 11/15 | 73% |
| cuttable | support | 4/4 | 100% | 28/37 | 76% |
| step A judged alone | opener | 2/3 | 67% | 15/30 | 50% |
| step A (support) | support | 4/4 | 100% | 50/80 | 62% |
| step A second family (line-up) | opener | 1/2 | 50% | 0/0 | - |
| step A second family (line-up) | support | 3/3 | 100% | 0/0 | - |
| out edge | opener | 2/2 | 100% | 6/7 | 86% |
| out edge | support | 4/4 | 100% | 15/16 | 94% |
| visual 9:16 | opener | 2/2 | 100% | 4/6 | 67% |
| visual 9:16 | support | 4/4 | 100% | 9/13 | 69% |
| exclusion | opener | 2/2 | 100% | 4/4 | 100% |
| exclusion | support | 4/4 | 100% | 8/9 | 89% |
| hook bar | opener | 2/2 | 100% | 1/10 | 10% |

## THE FREE FILTERS ON TONIGHT'S POOL

Pool read 2026-12-11T04:24Z, window 72 h (the render's clock 3 h later): 719 moments, 3781 cuts (whole moments and sentence parts).

| role | cuts | left by the free filters | refused | refusals by rule (cuts) |
|---|---|---|---|---|
| opener | 3781 | 585 | 3196 | does not name Bitcoin, or a lead-in before the hook (hook eligibility) 1119; time-sensitive words from a source over 24 h old (L-v 3) 829; opens on a conjunction or a pronoun (the stand-alone hook rule) 567; the miner's eligibility screen (start case / opener / no Bitcoin / not a statement) 496; longer than 20 s (L-u) 185 |
| support | 3781 | 745 | 3036 | names no Bitcoin and completes no earlier claim (the render's STAND_ALONE topic rule, ruling 34) 1074; time-sensitive words from a source over 24 h old (L-v 3) 829; the miner's eligibility screen (start case / opener / no Bitcoin / not a statement) 496; opens on and / so / but / because with no clip-scorer verdict (fail closed) 452; longer than 20 s (L-u) 185 |

Distinct moments with at least one cut free to open: 233 of 719.

## OPENERS RANKED BY CHECKS PASSED (period B)

- 8fd4a098 Simply Bitcoin: passed 7 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion); refused by ['hook bar']; never asked []: "Over a week ago, we see a 401k provider down. And then what, three days ago, we got this entire fud pointed towards Bitcoin that Bitcoin is broken."
- c1de0bd4 Swan Bitcoin: passed 7 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16, exclusion); refused by ['hook bar']; never asked []: "The best argument for a freeze is that if a quantum computer can recover an early miner's private key, Bitcoin can't tell his signature from a thief's."
- 51f80353 Coin Bureau: passed 6 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16); refused by none; never asked ['exclusion', 'hook bar']: "AI doesn't need to crack Bitcoin's cryptography to steal billions of dollars worth of crypto, because there's plenty of vulnerable code out there already. A lesson the crypto industry keeps learning on an almost daily basis."
- 64375f0a Bloomberg Television: passed 6 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, exclusion); refused by ['visual 9:16']; never asked ['hook bar']: "Now, Bitcoin is paring some losses as Anthropic moves to restrict its models from breaking cryptography."
- 6d73140f CoinDesk: passed 6 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, exclusion); refused by ['visual 9:16']; never asked ['hook bar']: "When you send Bitcoin, your private key creates a digital signature. That's how the network knows you've authorized the payment. A powerful enough quantum computer could one day work backward from an exposed public key and produce a signature, the network would accept. Someone could spend your Bitcoin even if you'd never shared your private key."
- b281a3dc Swan Bitcoin: passed 6 of 8 (lock pre-check, second listen, cuttable, step A judged alone, out edge, visual 9:16); refused by ['hook bar']; never asked ['exclusion']: "The journal told readers that Bitcoin's defenses had been breached without showing a single Bitcoin key that anyone had cracked."
- 51ca17d5 Simply Bitcoin: passed 4 of 8 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "A quantum safe transaction has already gone through on Bitcoin's main network with no rule change. Galaxy figures more than half of all Bitcoin could move to new quantum safe addresses in about half an hour of full blocks."
- aaf7e0d9 Scott Melker: passed 4 of 8 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "I do think that the attention was hyper -focused on Bitcoin and crypto assets."
- af9a251d CoinDesk: passed 4 of 8 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "Your Bitcoin custodian is quantum ready. So I think everyone should know that, that custodians, institutional custodians use. address best practices, and can be considered a quantum ready already."
- d131ca8a Bitcoin Magazine: passed 4 of 8 (lock pre-check, second listen, cuttable, step A judged alone); refused by none; never asked ['out edge', 'visual 9:16', 'exclusion', 'hook bar']: "The fundamental quantum threat has not suddenly changed. No one has presented evidence that Bitcoin's cryptography has been broken or that a cryptographically relevant quantum computer exists today."

## STEP A JUDGED ALONE: OPENERS REFUSED SINCE 9 DEC 00:00 ET

1. 34824833 Bitcoin Magazine (builds 198; first screen_20261210T022216Z (09 Dec 21:22 ET)): ['REFERENT_OUTSIDE']: "I think that it will, there's a lot of doubt, there's a lot of concern about Bitcoin being slow moving. And like I said, I think that what we're going to be looking at is it seems like in the next few months, we're going to be able to say, look, Bitcoin is AI ready. It is quantum ready."
2. c9581ed0 Bitcoin Magazine (builds 198; first screen_20261210T022216Z (09 Dec 21:22 ET)): ['REFERENT_OUTSIDE']: "As more of these, you know, discoveries come about, I think ultimately it will just make Bitcoin a stronger system and really push upgrades that we've been contemplating for a while."
3. 0a6fbfcc Bitcoin Magazine (builds 198; first screen_20261210T025346Z (09 Dec 21:53 ET)): ['NOT_OWN_SINCERE']: "Cracking a Bitcoin private key in about 21 seconds would take 13 linked quantum computers, which... Not even one exists today. That's according to Google Quantum AI researchers. Google says those machines would need capabilities beyond today's hardware, and the 21 second clock only starts after preparation once the public key is revealed."
4. 5716f33c Bitcoin Magazine (builds 198; first screen_20261210T032503Z (09 Dec 22:25 ET)): ['REFERENT_OUTSIDE']: "Under the proposal, users could move their Bitcoin to a new type of address that supports... different security methods. One of those methods uses a stronger elliptic curve known as P521. The other uses a different mathematical approach known as hash -based signatures designed to resist quantum attacks."
5. 2ffac6dd Simply Bitcoin (builds 199; first screen_20261210T052314Z (10 Dec 00:23 ET)): ['REFERENT_OUTSIDE']: "Even from the NSA debrief, we learned that this isn't an imminent threat, that there is no threat to Bitcoin tomorrow. It's in a few years."
6. 96f29542 Bitcoin Magazine (builds 199; first screen_20261210T052314Z (10 Dec 00:23 ET)): ['REFERENT_OUTSIDE']: "I think that it will, there's a lot of doubt, there's a lot of concern about Bitcoin being slow moving. And like I said, I think that what we're going to be looking at is it seems like in the next few months, we're going to be able to say, look, Bitcoin is AI ready."
7. 5613a567 Simply Bitcoin (builds 199; first screen_20261210T052314Z (10 Dec 00:23 ET)): ['NOT_OWN_SINCERE']: "One, it's not even just a single quantum computer. They have to have 13 of these non -existent computers linked together to try to break Bitcoin signatures."
8. 2c5c3b2b Scott Melker (builds 200; first screen_20261210T062502Z (10 Dec 01:25 ET)): ['REFERENT_OUTSIDE']: "I guess the main point is that there are very serious people, these people who built Bitcoin in the first place, basically, right, who are taking this very seriously and we already have active proposals and you have some of the largest institutions on the planet already supporting, which we reported on yesterday, whatever they decide."
9. 4e280eac Scott Melker (builds 201; first screen_20261210T074306Z (10 Dec 02:43 ET)): ['REFERENT_OUTSIDE']: "Clearly, GameStop sold its Bitcoin before the recent developments we've had over the past week or so. And then you have others that... have taken into account the information we got, perhaps reacted too early and exited."
10. 6a6998c3 Simply Bitcoin (builds 201; first screen_20261210T075647Z (10 Dec 02:56 ET)): ['REFERENT_OUTSIDE']: "Even from the NSA debrief, we learned that this isn't an imminent threat, that there is no threat to Bitcoin tomorrow."
11. d271376d Scott Melker (builds 201; first screen_20261210T075647Z (10 Dec 02:56 ET)): ['REFERENT_OUTSIDE']: "I don't believe that all of these folks that have exited won't come back into the space once we've proven as a as a Bitcoin community and a crypto community more broadly that this quantum AI threat is not insurmountable."
12. 365a9543 Bankless (builds 202; first screen_20261211T030840Z (10 Dec 22:08 ET)): ['REFERENT_OUTSIDE']: "If you don't want to use the new post -quantum signature scheme, you don't have to. That's the beautiful thing. We're just creating a new option for people. And I think that's important for people who want to store their Bitcoin for another decade and not have to look at it again."
13. 2ad87158 Swan Bitcoin (builds 204; first seal_20261211T022011Z (10 Dec 21:20 ET)): ['CONDITION_OUTSIDE', 'REFERENT_OUTSIDE']: "I should be able to add quantum protection to my Bitcoin without setting an expiration date on your ability to spend yours."

