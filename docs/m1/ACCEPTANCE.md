# Milestone 1 acceptance: three consecutive fresh, usable episodes

The owner (PBX, 3 Dec 2026 00:59 ET): "Produce three consecutive fresh, usable episodes without requiring my
intervention in routine editorial or engineering decisions." An INFRASTRUCTURE FAILURE that does not recover inside its
own run restarts the count; an EDITORIAL ABSTENTION is no delivery and is recorded separately.

Consecutive DELIVERED episodes: 0 of 3 (after build 194; first written at 8 Dec 2026 15:10 ET).

| Episode | Build | Story | Channels | Outcome | Elapsed | Spend | Flags | Telegram | Commits |
|---|---|---|---|---|---|---|---|---|---|
| 1 (attempt 1) | 190 | Experts say Bitcoin's cryptography is not broken (12 h) | Strategy (MicroStrategy), Swan Bitcoin, Yahoo Finance | INFRASTRUCTURE FAILURE at the seal (lock): the builder's lock pre-check DECODER still named the pre-186b decoder 9326604699a7 while the lock service filed its answers under e72c2b85b4c8, so the seal read no answer in 1216 s; stopped by the execution owner (SIGTERM, restored) | 24.8 min | $0.2608 capped; $0.0000 in-house | none (no video) | START 68792, END 68793 | ran 0a54ec645; fixed 26c2e13e2; guarded 491c88311 |
| 1 (attempt 2) | 191 | 12, 24, 48 h: Experts say Bitcoin's cryptography is not broken; 72 h: Bitcoin crashes to two-year low | Swan Bitcoin, Yahoo Finance, Scott Melker; then DataDash, CoinDesk, CNBC Television | EDITORIAL ABSTENTION: four line-ups refused (below) | 46.8 min | $1.4801 capped (the editor $1.1125 of it); $0.0003 in-house | none (no video) | START 68794, END 68795 | ran 26c2e13e2; corrected 491c88311 |
| 1 (attempt 3) | 192 | Bitcoin's cryptographic security crisis sparks developer response (12 h) | Yahoo Finance, What Bitcoin Did, TFTC | INFRASTRUCTURE FAILURE at the seal (lock): the screen sent the opener and every clip candidate in one lock request, and the service acquires one window per video from the first start to the last end, so two far-apart moments of each of two long videos made 62- and 25-minute windows (oR7q_AmvFq4, 1iR3x5LFGKY); the section downloads timed out and whole sources were fetched; no lock answer reached the screen (1219 s) or either seal (1221.5 s each). Preserved: the manifest manifest_w12_1.json, the seal folders, every recorded answer | 65.0 min | $0.2751 capped (the editor $0.2751); $0.0000 in-house | none (no video) | START 70110, END 70123 | ran 64d78fad8; corrected 75c268407 |
| 1 (attempt 4) | 193 | none (refused before the line-ups) | none | INFRASTRUCTURE FAILURE at the launch preflight, nothing started or paid: "production undisturbed since start: production process lock_precheck pid 1485153 ... is gone or restarted", a false difference: the start snapshot recorded one `lock_precheck.py once` run of production's 5-second loop, which ended as each does | 0.4 min | $0.0000 | none (no video) | START 70124, END 70125 | ran 02e49ce6f; corrected d71ab03fa |
| 1 (attempt 5) | 194 | 12 h: Bitcoin cryptography scare sparks developer emergency response; 24 h: Bitcoin developers plan to counter quantum and AI threats | What Bitcoin Did, Simply Bitcoin, Yahoo Finance; then What Bitcoin Did, TFTC, Yahoo Finance | recorded by the run as EDITORIAL ABSTENTION (its four seals spent), but only one line-up fell to the checks proper (24 h: the second listen found the hook's and clip_01's spans not cuttable); one fell to a stale circuit breaker on the vision check (open since 3 Dec, its trial answered during the seal: transient) and two to the episode mode's own defect (one cut in two slots: refused by the line-up rules; corrected 3f3f690a5) | 53.0 min | $1.3771 capped (the editor $0.6381); $0.0004 in-house | none (no video) | START 70126, END 70127 | ran 3cd5fcff3; corrected 3f3f690a5 |
| 1 (attempt 6) | 195 | none (stopped in the free enumeration) | none | STOPPED by the execution owner for spend room (SIGTERM 17:18:36 ET); not an editorial result; restored, production as before | 1.7 min | $0.0000 | none (no video) | START 70128, END 70129 | ran 569884a5d |

## Build 191: the four line-ups and why each fell (from its seal records)
- 12 h (seal_20261203T195030Z): Swan Bitcoin af2ef781 (opener), Yahoo Finance 52723fea, Scott Melker 3ba31ec0. clip_01
  refused by step A's first family (xai:grok-4.20-0309-reasoning: NOT_OWN_SINCERE, CONDITION_OUTSIDE); its one
  alternate 06f45654 is the same Yahoo moment (df6aa6e4), longer: NOT_OWN_SINCERE, RETRACTION. No alternate left.
- 24 h (seal_20261203T200646Z): the same story; the editor picked 06f45654 again (alternate 52723fea): the same answers.
- 48 h (seal_20261203T201354Z): the same story; 9d7a9029, a third span of the same moment (REFERENT_OUTSIDE), alternates
  52723fea and 06f45654: the two replacement rounds spent.
- 72 h (seal_20261203T203105Z): DataDash 32d5b861, CoinDesk 9fb08414, CNBC Television 26147e5c, one alternate for all
  three (Scott Melker 269daa80). CoinDesk held at the render's lock (ruling 143 (3): lock text not adjudicated, the
  '1am' reading), replaced by 269daa80, which held too (ruling 72/84 under 143: 'for your' read as 'uh 4 year'). No
  alternate left.
The execution owner read the words: the refusals are sound (a host's question is not a claim). The defects were the
episode mode's (corrections A-D, pp-m1 491c88311): proven on these four windows by the free replay /home/ultron/pp_m1_out/episodes/replay_b191_20261208T200642Z/REPLAY.md.
