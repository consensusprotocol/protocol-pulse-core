# Milestone 1 acceptance: three consecutive fresh, usable episodes

The owner (PBX, 3 Dec 2026 00:59 ET): "Produce three consecutive fresh, usable episodes without requiring my
intervention in routine editorial or engineering decisions." An INFRASTRUCTURE FAILURE that does not recover inside its
own run restarts the count; an EDITORIAL ABSTENTION is no delivery and is recorded separately.

Consecutive DELIVERED episodes: 0 of 3 (after build 202; first written at 8 Dec 2026 15:10 ET). The acceptance's
own attempts: 13 used of 30 (raised to 30 by the execution owner, 11 Dec 2026 12:55 ET, R5: "the limit of 15 was mine;
it is now 30"; from 12 to 15 on 10 Dec 2026 02:05 ET, pp-m1 3c8bdb4e7). From tonight, when an attempt delivers, the
next starts at once on a different story, until three in a row are delivered or the day's room is short (then right
after the next 21:10 ET): m1/tools/chain.py.

## PRODUCTION'S OPERATION CHANGED FOR THE WORD PASS (the execution owner's order of 11 Dec 2026 12:45 ET, with the owner's word "do everything required to make this work fully on Ultron"; no production code file edited)
- THE WORKER'S PATH: production's word-pass worker (pipeline/word_pass_worker.py, tmux pipeline_pp_wordpass:2) was
  restarted at 12:51:46 ET (old PID 3119100 since 23 Nov; new 1414336) with PATH starting /home/ultron/pp_wordpass_bin.
  - Its `yt-dlp` shim: yt-dlp 2026.12.6 with deno, without cookies first, the worker's own --cookies only on the last
    call, the shared 4 s pace.
  - Rollback: restart without that entry, the exact command in /home/ultron/pp_wordpass_bin/ROLLBACK.md and STATUS.
- THE ROWS MOVED: 223 rows of data/editorial/moments/word_pass.jsonl (acquisition failures with "HTTP Error 403" since
  03:00 ET, inside the worker's 12 h age rule) moved to word_pass.jsonl.requeued_20261211.
  - The backup beside it: word_pass.jsonl.backup_20261211_1250ET. 15,548 rows = 15,325 + 223; nothing deleted.
- THE RESULT: 237 rows in the next two cycles, 218 sentence-ready, 0 failed. Today's videos reach the pool again.
- TO BE ORDERED IN PRODUCTION (code, not ours):
  1. a 403 counted as the platform's failure (retried);
  2. the shared ~/.local/bin/yt-dlp (2026.08.19, Python 3.10, no JavaScript runtime), which production's
     transcript_ingest cron also uses.

## OWNER VERDICTS: THE GOLD EXAMPLES (the editorial record: docs/m1/editorial/GOLD_EXAMPLES.json)
- 186b (the owner, PBX, 3 Dec 2026): the approved reference. Tags build186b-approved / build186b-approved-m1-release;
  frozen at /home/ultron/pp_reference/build186b_2026-12-03 (untouched).
- 211 (the owner, PBX chat, 11 Dec 2026 12:54 ET; brought by the execution owner's order of 13:00 ET): OWNER VERDICT,
  APPROVED QUALITY; the hand route; NOT counted toward the three. His words: "I just checked out build 211 and it's
  really good! The one thing I think would make it perfect is one brief little voice sentence at the end. Though it's
  not entirely necessary. Was it intentionally excluded? But overall the video is phenomenal!"
  - The video: 'A quantum upgrade Bitcoin holders can choose', 54 s, 16:9 and 9:16; Swan Bitcoin 2ad87158, Bankless
    365a9543, Simply Bitcoin 63d4eb7f, assembled only from the bank; the sealed pin 503585744d9b4810
    (/home/ultron/pp_m1_out/seal_20261211T121256Z/MOMENTS_PIN_M1.json), rendered in runs/pinned_20261211_122736.
  - The closing line was not excluded on purpose: the value check refused every written line (each restated a clip),
    and the seal ships without one, flagged, rather than with a refused line. The owner wants one: the execution
    owner's amendment 1 to R3 (13:00 ET) makes the writer land one, and build 211 again with a closing line ("211b",
    the hand route, not counted) follows R3 if the day's room allows.

## HAND-ROUTE DELIVERIES (the owner, PBX 10 Dec 2026 07:43 ET; separate from the autonomous count above, which stays 0 of 3)
The build 186 route with the line-up chosen by the pipeline session by hand (`m1/launch.py hand`, pp-m1 bdd5e230e; the
record: docs/m1/hand_20261210/). Never an acceptance attempt and never an acceptance episode.

| Build | Line-up | Outcome | Elapsed | Spend | Telegram |
|---|---|---|---|---|---|
| 203 (10 Dec, 08:35 ET) | the freeze of Bitcoin's old coins against a quantum thief: Swan Bitcoin, Bankless, Altcoin Daily (cross-story; 48 h) | INFRASTRUCTURE FAILURE at the seal's lock: the day's ledger STOPPED at 08:59 ET by an abandoned xAI step-A call (deepseek 503, then xAI past 96 s); nothing delivered | 36.4 min | $0.0968 capped in the run; before it $0.0270 for the blind clips-alone verdicts and about $0.008 for two Heimdall probes | START 70666, END 70668 |
| 204 (10 Dec, 21:19 ET) | optional quantum protection, no deadline on anyone's coins: Swan Bitcoin, Bankless, TFTC; reserve Swan Bitcoin, TFTC, Simply Bitcoin (cross-story; 48 h) | EDITORIAL ABSTENTION: the main and the reserve refused by the checks (both line-ups' opener slot: step A judged alone, then CUTTABLE); nothing delivered | 39.4 min | $0.4030 in the run (main seal $0.2290, reserve seal $0.1740); before it $0.0345 for the probe, the hook bar and the blind clips-alone verdicts; the day $0.4375 of $5.00 | START 70684, END 70686 |
| 205 (11 Dec, 02:02 ET) | quantum protection as an option, no deadline: Swan Bitcoin, TFTC, Altcoin Daily; reserve Swan Bitcoin, Altcoin Daily, Bankless (72 h; the first fresh material since 9 Dec) | EDITORIAL ABSTENTION: main refused at the blind verdict, reserve at the clips; the opener passed every opener check (step A by the owner's ruling A) | 13.8 min | $0.3073 in the run; before it $0.0570 (the hook bar, step A, four blind verdicts); the day $1.7873 of $5.00 | START 70693, END 70694 |
| 206 (11 Dec, 02:39 ET) | AI breaks in everywhere else, yet no Bitcoin key is cracked: Simply Bitcoin, What Bitcoin Did, Coin Bureau; reserve Simply Bitcoin, TFTC, Coin Bureau (72 h; a new Simply Bitcoin video) | EDITORIAL ABSTENTION: both refused at the clips (the opener's visual UNMEASURED: a transient yt-dlp failure; its alternate's hook onset; the supports' step A in context, the lock's mid-sentence edge, a bug outside the 9:16) | 11.2 min | $0.2052 in the run; before it $0.0667 (the hook bar on six, step A on two, four blind verdicts); the day $2.0591 of $5.00 | START 70695, END 70696 |
| 207 (11 Dec, 05:39 ET) | Bitcoin's quantum upgrade is optional: Swan, Bankless, Simply Bitcoin, assembled ONLY FROM THE BANK (every per-clip check on single clips; the lock in play order; step A's first family after each predecessor; the blind verdict 5/4) | EDITORIAL ABSTENTION: refused at step A's SECOND family (clip 2, Simply Bitcoin 63d4eb7f: RETRACTION from gemini-2.5-pro, whose retraction field quotes a LATER clarification in the source: 'the upcoming official road map is not coming from Bitcoin Core per se, but rather from various Bitcoin developers' (corrected 06:30 ET: not the self-repair first written here); no alternate for that slot), a pair-dependent check the pair tool had not asked (now asked: pp-m1 5053616da) | 1.6 min | $0.0221 in the run; before it the bank's runs 1-4 $0.6024 and the pair checks $0.2174; the day $2.7669 of $5.00 | END 70701
| 208 (11 Dec, 06:59 ET) | build 207's line-up relaunched (Swan, Bankless, Simply Bitcoin) under the execution owner's narrow ruling on 63d4eb7f (06:55 ET, ruling 10c9afad2ac3), our words carrying its clarification | EDITORIAL ABSTENTION at the lines: the seal passed 63d4eb7f by the ruling; the value check refused the three closing lines (restating the clips); with no closing line, fidelity refused the TITLE 'An optional quantum upgrade from Bitcoin developers' (COMMENTARY: fails fact); the caption passed | 5.6 min | $0.0792 in the run; the day $2.9392 of $5.00 | END 70703
| 209 (11 Dec, 07:08 ET) | build 208 with one change, the title 'Bitcoin developers expect a quantum proposal soon' | EDITORIAL ABSTENTION at the context gate: with no closing line (the value check again), fidelity PASSED the title, and the context gate refused FALSE_RELATION on hook+clip_01 ('the package makes them look agreeing; they are not one conversation': the title groups the speakers as 'Bitcoin developers' who expect) | 3.1 min | $0.0462 in the run; the day $2.9854 of $5.00 | END 70705
| 210 (11 Dec, 07:12 ET) | the same line-up and words with the execution owner's 06:20 ET title 'A quantum upgrade Bitcoin holders can choose' | SEALED (503585744d9b4810: every seal gate passed, no closing line), then INFRASTRUCTURE FAILURE at the render: HOLD 'EBP-lyQUSTk: source download failed' (YouTube refused the cookie session with 403 and, intermittently, the call without cookies with its bot check; 60 s later the same call downloaded in the render's own namespace) | 7.4 min | $0.0839 (seal and render); the day $3.0693 of $5.00 | END 70707
| 211 (11 Dec, 07:26 ET) | HAND-ROUTE, NOT COUNTED: build 210's sealed pin (503585744d9b4810) rendered: 'A quantum upgrade Bitcoin holders can choose' (Swan Bitcoin, Bankless, Simply Bitcoin; assembled only from the bank) | DELIVERED for the owner's review (CANDIDATE FOR HUMAN REVIEW WITH FLAGS, HOLD_FOR_HUMAN_APPROVAL; not published anywhere): 54 s, no closing line, both formats; flags: shorter than usual, no closing line, the 16:9 watermark doubt, the 63d4eb7f clarification (the execution owner's narrow ruling); and the Simply Bitcoin clip shows a 'Ledn' sponsor logo top-left in the 16:9 for its whole length; the 9:16 crop removes it (the execution owner's review, 08:40 ET; added 08:37 ET) | 48.6 min | $0.0000 more on the capped ledger (no voice); the day $3.0693 of $5.00 | finals 70710-70714, caption 70715, first comment 70716, trial 70717, END 70718. OWNER VERDICT (PBX, 11 Dec 12:54 ET): APPROVED QUALITY, "really good ... phenomenal"; one brief closing voice line would make it perfect (the second gold example beside 186b)

### Build 204, what each check said (written 22:04 ET, from seal_20261211T022011Z and seal_20261211T023907Z/M1_RECORD.json)
- The choice, made again at 20:16-21:17 ET because two of the 11:12 ET picks aged out under L-v 3 (STATUS, the build
  204 section; every reason in docs/m1/hand_20261210/b204/choice_204_*.json). Paid first ($0.0345 with ruling 87's
  probe): the hook bar passed Swan 2ad87158 (3/4/3) and failed four other openers; the blind clips-alone verdict passed
  the main and the reserve, no join flagged.
- THE MAIN, round 0 (Swan 2ad87158, Bankless 365a9543, TFTC 9c1de87d): the opener REFUSED by step A judged alone
  (REFERENT_OUTSIDE, CONDITION_OUTSIDE: 'an expiration date on your ability to spend yours' names a proposal the clip
  never explains); clip 1 REFUSED by step A after it (REFERENT_OUTSIDE: 'the new post-quantum signature scheme'); clip 2
  passed step A and the second listen and was REFUSED as not CUTTABLE. The lock adopted 'right? Like' in clip 1.
- Round 1 (Swan 0dfa1780, Simply Bitcoin 2ffac6dd, TFTC 7a8ea45f): the opener passed step A and was REFUSED as not
  CUTTABLE; 2ffac6dd REFUSED by step A after it (REFERENT_OUTSIDE); 7a8ea45f REFUSED by step A after 2ffac6dd (RETRACTION).
- Round 2, the last of the owner's two (Bitcoin Magazine be2cb4cb, Altcoin Daily d74a9a0b, Simply Bitcoin 972db206): the
  opener passed step A and was REFUSED as not CUTTABLE; d74a9a0b passed every per-clip check (the visual check's soft
  flag: the screen shows 'Cryptocurrency Prices by Market Cap'); 972db206 REFUSED by step A after it (REFERENT_OUTSIDE,
  CONDITION_OUTSIDE). STOP HARD_REJECTED at clips; $0.2290.
- THE RESERVE (Swan 2ad87158, TFTC 9c1de87d, Simply Bitcoin 2ffac6dd): the opener's recorded refusal again; 9c1de87d not
  CUTTABLE; round 1 (0dfa1780 not CUTTABLE); round 2 (be2cb4cb not CUTTABLE) with TFTC 7a8ea45f and Simply Bitcoin
  2ffac6dd passing every per-clip check in that order (step A, the second listen, CUTTABLE, the out edge, the exclusion,
  the 9:16 crop): only the opener slot failed. STOP HARD_REJECTED at clips; $0.1740. Restore: PRODUCTION AS BEFORE.
- Learned for any next choice: the opener must carry its own context, since step A judged alone refuses an allusion to a
  proposal it does not explain even when the hook bar passes it; a support's definite reference ('the new ... scheme')
  must be introduced in the clip before it, word for word; three of five fresh cuts failed CUTTABLE at the second
  listen, so a cut whose edges passed CUTTABLE on record is worth more than an unmeasured one. Not chosen a third time
  tonight: no opener of the 20:16 ET pool on a channel that passes the crop both passes the hook bar and stands alone
  (STATUS, the build 204 section).

### Build 203, what each check said (written 09:12 ET, from seal_20261210T133527Z/M1_RECORD.json)
- Paid first (08:18-08:25 ET, $0.0270): the blind clips-alone verdict refused the first ordering (no through-line: 'no
  link from coin freezing to quantum qubits') and passed the sealed one (clips 4 and 3, no join flagged).
- Round 0: the lock passed the opener and clip 1 (no_difference) and HELD clip 2, Altcoin Daily's two-sentence part
  0add4dfb (ruling 162 (1): in the audio the speaker runs on past 'crypto,'; the transcript had a full stop there).
- Round 1 (clip 2 -> Simply Bitcoin 2ffac6dd): the opener c1de0bd4 passed step A, the out edge, the exclusion and the
  visual check and was REFUSED by the calibrated hook bar (scroll 2, alone 2, setup 3: 'too technical, assumes context on
  freeze'); clip 1 (Bankless 38225670, Michael Saylor wants the old coins frozen) was UNMEASURED: step A's verdict had no
  answer (Heimdall's deepseek HTTP 503, then xAI past its 96.5 s deadline): ruling 102 held it; that abandoned xAI call
  STOPPED the day's ledger (R1); 2ffac6dd was REFUSED by step A after clip 1 (NOT_OWN_SINCERE, REFERENT_OUTSIDE: it reports
  the NSA debrief's view).
- Round 2, the last of the owner's two (Swan 2ad87158, Pompliano 001d5223, TFTC 7a8ea45f): its lock's Scribe calls were
  refused by the stopped ledger: INDETERMINATE at the lock; the one retry the same; the reserve line-up was not tried (an
  infrastructure failure never moves to the reserve). Restore: PRODUCTION AS BEFORE.
- Learned for the next choice: an opener must stand alone for a stranger (the hook bar's 'alone' is 4); a supporting
  clip must be the speaker's own claim, not a report of someone else's view; a part must end where the speaker's
  sentence ends IN THE AUDIO.

| Episode | Build | Story | Channels | Outcome | Elapsed | Spend | Flags | Telegram | Commits |
|---|---|---|---|---|---|---|---|---|---|
| 1 (attempt 1) | 190 | Experts say Bitcoin's cryptography is not broken (12 h) | Strategy (MicroStrategy), Swan Bitcoin, Yahoo Finance | INFRASTRUCTURE FAILURE at the seal (lock): the builder's lock pre-check DECODER still named the pre-186b decoder 9326604699a7 while the lock service filed its answers under e72c2b85b4c8, so the seal read no answer in 1216 s; stopped by the execution owner (SIGTERM, restored) | 24.8 min | $0.2608 capped; $0.0000 in-house | none (no video) | START 68792, END 68793 | ran 0a54ec645; fixed 26c2e13e2; guarded 491c88311 |
| 1 (attempt 2) | 191 | 12, 24, 48 h: Experts say Bitcoin's cryptography is not broken; 72 h: Bitcoin crashes to two-year low | Swan Bitcoin, Yahoo Finance, Scott Melker; then DataDash, CoinDesk, CNBC Television | EDITORIAL ABSTENTION: four line-ups refused (below) | 46.8 min | $1.4801 capped (the editor $1.1125 of it); $0.0003 in-house | none (no video) | START 68794, END 68795 | ran 26c2e13e2; corrected 491c88311 |
| 1 (attempt 3) | 192 | Bitcoin's cryptographic security crisis sparks developer response (12 h) | Yahoo Finance, What Bitcoin Did, TFTC | INFRASTRUCTURE FAILURE at the seal (lock): the screen sent the opener and every clip candidate in one lock request, and the service acquires one window per video from the first start to the last end, so two far-apart moments of each of two long videos made 62- and 25-minute windows (oR7q_AmvFq4, 1iR3x5LFGKY); the section downloads timed out and whole sources were fetched; no lock answer reached the screen (1219 s) or either seal (1221.5 s each). Preserved: the manifest manifest_w12_1.json, the seal folders, every recorded answer | 65.0 min | $0.2751 capped (the editor $0.2751); $0.0000 in-house | none (no video) | START 70110, END 70123 | ran 64d78fad8; corrected 75c268407 |
| 1 (attempt 4) | 193 | none (refused before the line-ups) | none | INFRASTRUCTURE FAILURE at the launch preflight, nothing started or paid: "production undisturbed since start: production process lock_precheck pid 1485153 ... is gone or restarted", a false difference: the start snapshot recorded one `lock_precheck.py once` run of production's 5-second loop, which ended as each does | 0.4 min | $0.0000 | none (no video) | START 70124, END 70125 | ran 02e49ce6f; corrected d71ab03fa |
| 1 (attempt 5) | 194 | 12 h: Bitcoin cryptography scare sparks developer emergency response; 24 h: Bitcoin developers plan to counter quantum and AI threats | What Bitcoin Did, Simply Bitcoin, Yahoo Finance; then What Bitcoin Did, TFTC, Yahoo Finance | recorded by the run as EDITORIAL ABSTENTION (its four seals spent), but only one line-up fell to the checks proper (24 h: the second listen found the hook's and clip_01's spans not cuttable); one fell to a stale circuit breaker on the vision check (open since 3 Dec, its trial answered during the seal: transient) and two to the episode mode's own defect (one cut in two slots: refused by the line-up rules; corrected 3f3f690a5) | 53.0 min | $1.3771 capped (the editor $0.6381); $0.0004 in-house | none (no video) | START 70126, END 70127 | ran 3cd5fcff3; corrected 3f3f690a5 |
| 1 (attempt 6) | 195 | none (stopped in the free enumeration) | none | STOPPED by the execution owner for spend room (SIGTERM 17:18:36 ET); not an editorial result; restored, production as before | 1.7 min | $0.0000 | none (no video) | START 70128, END 70129 | ran 569884a5d |
| 1 (attempt 7) | 196 | 12 h and 24 h: Bitcoin cryptography under AI and quantum threat; 48 h: Developers and industry rally to fix quantum threat; 72 h: AI and quantum threats to Bitcoin encryption | the 12 h seal: Simply Bitcoin, Bitcoin Magazine, Swan Bitcoin; the 72 h seal: CoinDesk, Anthony Pompliano, Simply Bitcoin | EDITORIAL ABSTENTION: four line-ups, each lost at its deciding slot to a check proper (below); two defects of the mode found on the way and corrected, neither the cause of a loss | 124.3 min | $2.2811 on the ceiling's basis (reported + unreported; reconciled in STATUS); $0.0049 in-house | none (no video) | START 70178, END 70229 | ran c3a9d8f99; corrected d40fd8ee4, 9bf44578b; the owner's 22:50 ET items 114581e7e, 8a5a4e0fe and m1-release 37a4819b8 |
| 1 (attempt 8) | 197 | 12 h: Bitcoin developers accelerate post-quantum security upgrades; 24 h: none judged | the 12 h seal: Bitcoin Magazine, Bitcoin Magazine (one video), Altcoin Daily | INFRASTRUCTURE FAILURE at the editor (24 h): the day's ceiling refused the editor's call before it was sent (spend $2.66 + its upper bound $2.70 > $5.00); the 12 h line-up was lost to the mode's own defect (the screen paired two cuts of one video; the seal refused it at L-y 4, free; corrected 04621ea94) | 26.6 min | $0.3759 on the ceiling's basis (the day $2.6570); $0.0002 in-house | none (no video) | START 70230, END 70232 | ran 0ab2a4bf2; corrected 04621ea94 |
| 1 (attempt 9) | 198 | 24 h: Quantum and AI cryptography threat rattles Bitcoin; 48 and 72 h: Quantum and AI threats to Bitcoin cryptography; 12 h: none (no line-up lands the runtime) | the 24 h seal: Bloomberg Television, Scott Melker, Yahoo Finance | EDITORIAL ABSTENTION: every line-up fell to a check proper, none to the mode (24 h, sealed: the opener and clip 2 at ruling 93's 9:16 crop, clip 1 at step A REFERENT_OUTSIDE asked after the opener; 48 and 72 h, at the screen: no opener candidate left) | 87.1 min | $2.1015 on the ceiling's basis (the day $2.1044 of $5.00, room $2.8956); $0.0029 in-house | none (no video) | START 70506, END 70537 | ran fa74d7c4a |
| 1 (attempt 10) | 199 | 24 h: the short list's first two line-ups (screened before the editor, the new order) | none sealed | INFRASTRUCTURE FAILURE at the screen: the mode's own defect (D's screen budget): line-up #2's screen was given the budget's end as its deadline (743 s), cut off by timeout before it wrote its answers, retried with 71 s, and two screens with no answers ended the episode; line-up #1's screen (1,044 s) had refused it (the opener held by the lock; three cuts at step A, one at the second listen) | 39.5 min | $0.2129 on the ceiling's basis (the day $2.3144 of $5.00, room $2.6856); $0.0025 in-house | none (no video) | START 70542, END 70567 | ran ce3874f2c |
| 1 (attempt 11) | 200 | 24 h: 'Quantum and AI threats to Bitcoin cryptography' (two survivors of the short list's screen) | Scott Melker 167c47af, Bankless 35dbb965, Bitcoin Magazine d38837cd (the editor's choice, not sealed) | INFRASTRUCTURE FAILURE at the editor: the mode's own defect (D): both survivors reached the editor with no alternate in any slot (the screen had refused every alternate), so the editor's rule ('no alternate for every slot') refused its every answer (gpt-6.1-sol twice, gemini-2.5-pro once) | 32.2 min | $0.5100 on the ceiling's basis (the day $2.8244 of $5.00, room $2.1756); $0.0013 in-house | none (no video) | START 70568, END 70573 | ran 3eb9b9287 |
| 1 (attempt 12) | 201 | 24 h: 'Quantum and AI threats to Bitcoin cryptography' (two survivors of the short list's screen; the editor's choice sealed); 12 h: none (no line-up lands the runtime); 48 h: line-ups only | Scott Melker 167c47af, Bankless 35dbb965, Bitcoin Magazine d38837cd (sealed, refused) | the 24 h line-up an EDITORIAL REFUSAL at the seal's clip checks proper: the opener's out edge (ruling 162 (1): 'the thought runs on past its last word and the clip cannot be extended'; its alternates already refused) and clip 2's lower third in 9:16 (ruling 93: 'LIVE ON BMTV: CONNER BROWN / EXECUTIVE DIRECTOR, FINNEY FOUNDATION ...' cut mid-word); then a SPEND-ROOM STOP at 48 h by rule G (room $1.6716 < $2.00), not a defect (the execution owner, 10 Dec 03:30 ET; the run's own record files it INFRASTRUCTURE FAILURE at 'spend room') | 54.9 min | $0.5040 capped (the editor $0.2728 of it) | none (no video) | START 70601, END 70603 | ran 14d32c165 |

## Build 202: the cross-story line-ups' first live run; the editor abstained on the one survivor (written 10 Dec 2026 23:25 ET)
- Launched 22:05:17 ET on pp-m1 921a0b401 (episode 1, attempt 13 of 15; --ceiling-usd 5.00, --deadline-s 12600; the
  cross-story group on, as the execution owner ordered at 10:40 ET); ended 23:13:34 ET (67.9 min); the launcher restored
  itself, production as before; Telegram START 70687, END 70689. EPISODE.json closes it EDITORIAL_ABSTENTION at the
  editorial stage (/home/ultron/pp_m1_out/episodes/episode_b202_20261211T030517Z/).
- 12 h and 24 h: no line-up lands the runtime.
- 48 h: 4,688 line-ups of 5 stories (the cross group: 800); the short list (8 candidates) screened in rank order:
  #1 (story 'Quantum and AI threats to Bitcoin cryptography': Bankless 365a9543, then Scott Melker aaf7e0d9 and
  5716f33c; 1,139.6 s, $0.3172): 1 passed (aaf7e0d9); refused 365a9543 and c663133a (step A, first family), 55997825
  and 6363e856 (the render's lock), 6a6998c3 (the out edge), 5716f33c (the visual check); the opener had no candidate
  left. #2 (opener 1578a3cf, then aaf7e0d9 and c9581ed0; 721.7 s, $0.0473): 0 passed; refused 1578a3cf (the render's
  lock), c9581ed0 (the visual check), f646f954 (step A); one unmeasured. Then the screen's time budget: no editor call.
- 72 h: 21,296 line-ups of 20 stories (the cross group: 800); the short list 31. Screened #1 (story 'Bitcoin
  cryptography under AI and quantum threat': Coin Bureau 51f80353, then What Bitcoin Did a2e4b273 and Yahoo Finance
  39d61246; 949.2 s, $0.1271): passed 51f80353, a2e4b273, Swan b281a3dc and Bitcoin Magazine efc6e828; refused dd081ff4
  and 3613776c (the render's lock), 9e23807a and 54bbd555 (step A), 39d61246 (the second listen: not CUTTABLE); its
  clip 2 then filled from the story (236.5 s, $0.0461: 5408eb7f and c91fc2f7 step A, ac2961cc the lock), nothing left.
  #2 (Swan b281a3dc, then Coin Bureau 51f80353 and What Bitcoin Did a2e4b273; 253.1 s, $0.0739) PASSED (0fcde8c6 the
  lock, 9e23807a the second listen), and #3 (3fdbb949, the same supports; 99.2 s, $0.0084) passed as the same line-up
  once its opener fell to the lock. The screen stopped at six screens, one survivor.
- The editor (OpenAI gpt-6.1-sol, ONE call, $0.1838, 29.3 s) was shown that survivor (41.20 s of clips, about 56 s with
  no closing line) and ABSTAINED: "A1 offers a clear opener, but the listed sequence shifts from an unsubstantiated
  breach report to vulnerable crypto software and then hypothetical key cracking costs, without a sufficiently clear
  progression between those distinct risks. The alternatives do not convincingly repair that sequence while preserving
  complete, self-contained thoughts. Given the recently delivered cryptography episode, I would hold rather than publish
  another treatment without a clearer development and stronger supporting clips."
- CLASS (c), a sound editorial refusal: the survivor's clips name three different risks with no through-line. No mode
  defect, no infrastructure or vendor failure. Every line-up the screen reached was one-story.
- THE MONEY: $0.8038 in the run (six screens $0.6201, the editor $0.1838), in-house $0.0037; the day $1.2414 of $5.00,
  nothing held. Not a delivery and not a failure: 0 of 3; the campaign is not stopped. (The attempt file's actual_usd,
  1.241371, is the day's figure, as written.)

## Build 201: the mode carried cleanly through a full seal; the line-up fell to checks proper (written 10 Dec 2026 03:29 ET)
- Launched 02:26:12 ET on pp-m1 14d32c165 under the execution owner's word of 02:05 ET; ended 03:21 ET (54.9 min), the
  launcher restored itself, production as before; Telegram START 70601, END 70603.
- 12 h: no line-up lands the runtime. 24 h: the short list's screen in rank order: line-up #1 passed (584.5 s, 4 cuts
  passed), #2 passed (751.8 s; 3 passed, 2 refused): two survivors, as in 200. The editor (OpenAI gpt-6.1-sol, ONE
  call, $0.2728) chose survivor #1 in its screened order, two alternates a slot, closing line "A useful Bitcoin
  security debate keeps the scale of the risk in view.", title "Bitcoin's quantum risk is drawing scrutiny".
- The survivor was screened ONCE MORE (821.6 s; 5 passed, 4 refused) instead of going straight to the seal: its
  screened opener alternate 4e280eac had been refused by the second survivor's screen, and episode.slots_refused
  sends a survivor back to the screen when any pick OR alternate is refused since. Not a failure; a redundant screen
  (time, and any new step-A answers), recorded for correction.
- The seal (172.2 s): HARD_REJECTED at the clips: the opener 167c47af's OUT EDGE (ruling 162 (1), heimdall
  qwen3.8-27b@low: "the thought runs on past its last word and the clip cannot be extended (cut inside a sentence, or
  a window record)": the next sentence "And so ..." delivers the conclusion), no opener alternate left; clip 2
  d38837cd's VISUAL (ruling 93, xai_vision grok-4.7: "a lower_third the 9:16 crop would cut through mid-word ('LIVE
  ON BMTV: CONNER BROWN / EXECUTIVE DIRECTOR, FINNEY FOUNDATION ...')"); clip 1 35dbb965 passed. B (the same choice
  without the refused cuts): choice 2 refused before any seal, its opener having no candidate the checks left.
- 48 h: the line-ups (free); then rule G: the day's room $1.6716 cannot finish a line-up from the screen on ($2.00).
- The execution owner (10 Dec 03:30 ET): "the first run the mode carried cleanly from the short list through the
  screen, the editor and a full seal ... Record it exactly so: the 24 h line-up an editorial refusal, the stop a
  spend-room stop (not a defect)." The run's own record (EPISODE.json) files the episode INFRASTRUCTURE FAILURE at
  "spend room", the mode's class for a G stop; it is left as written.

## Build 200: two survivors, refused by the editor's own alternate rule: the mode's defect (written 10 Dec 2026 01:54 ET)
Launched 01:21:31 ET on the execution owner's order of 01:25 ET (attempt 11 of 12); every precondition passed. 12 h
empty. 24 h: 16,297 line-ups, the short list 15 (evidence 7 x6, 5 x2, then 0), 40 controls. Screens (199's answers
reused): line-up #1 (932 s) PASSED all three picks (Scott Melker 167c47af; Bankless 35dbb965 after it; Bitcoin
Magazine d38837cd after Bankless; 48.49 s) and refused every alternate (two lock holds, three at step A, one not
cuttable); #2 (about 90 s) and #3 (about 10 min) gave a second survivor (Scott Melker aaf7e0d9 as the opener). THE
MODE'S DEFECT (class (a), D, pp-m1 a64f61cc5/cd0b01695): the survivors went to the editor as screened, with NO
alternate in any slot (the screen refuses the alternates it fails; the survivor keeps only what passed), and the
editor's own rule (the owner: a manifest without an alternate for every slot is refused before any paid step) refused
its every answer: gpt-6.1-sol chose survivor #1 with a closing line, title and caption, twice, and gemini-2.5-pro
once; "unusable" ended the episode at the editor. 32.2 min; $0.5100 on the ceiling's basis (the day
$2.8244, room $2.1756). Corrected free (below); no attempt 12 without the execution
owner's word.

## Build 199: the first live run of the new order, ended by the mode's own defect (written 10 Dec 2026 00:53 ET)
Launched 00:12:51 ET on the execution owner's order of 00:15 ET (H met); every precondition passed (DECODER
e5b24187c0e6 in lockstep on all three; the release copy at f43d09c6c). 12 h: no line-up lands the runtime. 24 h:
16,297 line-ups over 6 stories at the owner's floor; the short list 15 (evidence 7, 6, 6, 6, 6, 6, 5, 4, then 0); 40
controls drawn.
- Line-up #1, screened (1,044 s): the opener a53341c9 held by the render's lock; 2ffac6dd, 96f29542 and 5613a567
  refused at step A; 38ad512b not cuttable (the second listen); passed: 167c47af, 2c5c3b2b (Scott Melker: refused in
  198 only after Bloomberg's opener, passed here after another: A.2's scope live), 35dbb965, d38837cd. Not a survivor.
- Line-up #2: THE MODE'S DEFECT (class (a), D's screen budget, pp-m1 a64f61cc5): the screen was given the
  budget's end as its deadline (743 s left of the window's 1,800 s), was cut off by timeout (exit 124) before it wrote
  its answers, ran once more with 71 s, and "wrote no answers twice" ended the episode as an infrastructure failure.
  A budget must stop STARTING screens, never cut one off, and an unfinished screen is neither a refusal nor a failure
  of the episode. Corrected free (below); no relaunch tonight (the execution owner, 00:15 ET).
- 39.5 min; $0.2129 on the ceiling's basis this episode (the day $2.3144 of $5.00, room $2.6856), $0.0025 in-house;
  Telegram START 70542, END 70567; restored by itself (the guard: nothing to do).

## Build 198: the line-ups and why each fell (from its seal and screen records; written 9 Dec 2026 22:39 ET)
Launched 21:10:33 ET on the new spend day (D20261209, $5.00); every precondition passed; the Heimdall health read
plan_b and ruling 87's probe (free) brought it to heimdall_first. The editor answered all three windows it reached
under the new cap (24 h $0.3773, 48 h $0.4424, 72 h $0.5531; each reserved about $1.2 before it was sent, at the old
cap $2.70). Every lost line-up fell to a check proper (class (c)); no defect of the mode surfaced:
- 12 h: no line-up lands the runtime (free; the pool too thin at 12 h).
- 24 h, "Quantum and AI cryptography threat rattles Bitcoin" (the editor's one choice). The screen (1,052 s): the
  opener pick 348248330 and the alternate c9581ed0 refused at step A (judged alone, as an opener is), Bloomberg
  Television 64375f0a passed; clip 1's pick 47da84be not cuttable (the second listen), its alternate Scott Melker
  2c5c3b2b passed (asked after the screen's slot-0 pick); clip 2 Yahoo Finance 9d443ea7 passed; two alternates held by
  the lock. THE SEAL (312 s) asked all three, each after the clip actually before it, and refused all three: the opener
  Bloomberg 64375f0a at ruling 93 (the 9:16 crop would cut two lower thirds mid-word: 'RBNZ RESUMES RATE-HIKES',
  'CRYPTOGRAPHY BREAKING BAD?'; xai_vision grok-4.7); clip 1 Scott Melker 2c5c3b2b at step A REFERENT_OUTSIDE asked
  after the opener (the reading applied: the opener's words do not supply what "this" refers to); clip 2 Yahoo
  Finance 9d443ea7 at ruling 93 (the 'yahoo/finance' bug cut mid-word; heimdall qwen vision). Re-screened free: no
  opener candidate left.
- 48 h, "Quantum and AI threats to Bitcoin cryptography". The screen (1,036 s): the opener slot emptied: Simply
  Bitcoin 42651be3 held by the render's lock (ruling 143 (3): the two audio readings disagree on ['ok', 'okay'], which
  ruling 143 (1) counts as material because "OK" written in capitals reads as a ticker; the rule is conservative by
  design and was not changed: recorded for the owner), Bitcoin Magazine 0a6fbfcc at step A NOT_OWN_SINCERE, Simply
  Bitcoin a19d0f65 held at ruling 162 (1) (it ends mid-sentence, 'okay'). The supporting slots had survivors (Fox
  Business bacd6922, Scott Melker 167c47af, Bitcoin Magazine d38837cd and c9581ed0: the last refused at 24 h as an
  opener only, passed here as a supporting clip: the 22:50 ET scoping live).
- 72 h, the same story. The screen (754 s): the opener slot emptied: Bitcoin Magazine 5716f33c at step A
  REFERENT_OUTSIDE (alone), Bankless d123fd20 held by the lock (['sha', 'shaw']: two different words), Scott Melker
  618d1030 held at ruling 162 (1) (ends mid-sentence, 'technology'). Survivors in the supporting slots (Simply Bitcoin
  2ffac6dd, Scott Melker aaf7e0d9 and 4e280eac, Bankless 35dbb965); Fox Business bacd6922 refused NOT_OWN_SINCERE.
- The trial (the supporting-clip reading): no delivery, so no listing. Live evidence: Scott Melker 2c5c3b2b passed
  step A after one opener (the screen's) and was refused after another (the seal's): the check reads the words before.

## Build 197: what happened (from its records)
- 12 h, Bitcoin developers accelerate post-quantum security upgrades (Anthony Pompliano, Swan Bitcoin, Altcoin Daily;
  the editor shown each cut's recorded answers). The screen (one segment a video, decoder fd616d39386c): the opener
  Pompliano 47540091 and Swan 3a9d749c not cuttable by the second listen (sound); Bloomberg dd8739bd held by the lock
  (its approved text not the transcript in that range: sound); the opener's alternate Bitcoin Magazine d131ca8a,
  Bitcoin Magazine 3921f2e0 (refused in 196 when judged alone; now asked after the opener: PASSED), Altcoin Daily
  8a334da9 and Digital Asset News 6806e890 (asked in context: PASSED). The line-up the screen left: Bitcoin Magazine
  d131ca8a, Bitcoin Magazine 3921f2e0 (the same video gnhGFMVpYWo), Altcoin Daily: the seal refused it at its own rules
  (one clip a channel and a video, L-y 4), before any paid call. The mode's defect: episode.screened built the slots
  from cut ids alone (corrected 04621ea94: a slot whose only cut clashes is empty, so the same story's fillers are
  tried; on this record the fillers offered are Swan d020b6f4 and others).
- 24 h: the editor's call was refused by the spend ceiling before it was sent: the router reserves a call's upper
  bound first (gpt-6.1-sol, max_tokens 16000: $2.70), and the day's room was $2.34. The launcher asked once more, with
  the same answer, and closed the episode as an infrastructure failure at the editor. Nothing was paid for it.

## Build 196: the four line-ups and why each fell (from its seal and screen records)
- 12 h, Bitcoin cryptography under AI and quantum threat (the editor's choice: Yahoo Finance, Bitcoin Magazine,
  Bloomberg Television). The screen: the openers Yahoo 39d61246 and Simply Bitcoin 9e23807a refused by step A's first
  family (REFERENT_OUTSIDE: an opener stands alone, sound), Bloomberg aa8b325d (NOT_OWN_SINCERE, REFERENT_OUTSIDE);
  both Bitcoin Magazine candidates UNMEASURED: the mode's defect (two moments of one video in one lock request,
  corrected d40fd8ee4). The seal (Simply Bitcoin 8fd4a098, Bitcoin Magazine 3921f2e0, Swan Bitcoin 01b49dac): the
  opener's own-job rating scroll 2, alone 3 under the hook bar (sound; the bar stays), clip 1 step A REFERENT_OUTSIDE
  judged alone (now asked in context: the owner's item 2), clip 2 the exclusion check ('accusation' against the WSJ,
  sound). The opener slot had nothing left: the line-up fell to the hook bar.
- 24 h, the same story (Bitcoin Magazine, TFTC, What Bitcoin Did): clip 1 had no candidate left (TFTC 3110d367 held by
  the render's lock, its edges not words near the range; Scott Melker ecf86d34 NOT_OWN_SINCERE and CONDITION_OUTSIDE;
  TFTC a85e01a6 NOT_OWN_SINCERE, REFERENT_OUTSIDE, CONDITION_OUTSIDE); the same story's fillers (Scott Melker x3) held
  by the lock twice (a 1.9 s span's edges; ruling 73's OUT edge) and refused once by step A (REFERENT_OUTSIDE alone).
  Checks proper; the REFERENT/CONDITION-only refusals judged alone are what item 2 now asks in context.
- 48 h, Developers and industry rally to fix quantum threat (Simply Bitcoin, Bloomberg Television, Bitcoin
  Magazine): clip 1 had no candidate left (Bloomberg 3dd92a2d not cuttable by the second listen: sound; Natalie
  Brunell a7f15539 REFERENT_OUTSIDE judged alone: item 2); no other playable clip of the story fit the slot.
- 72 h, AI and quantum threats to Bitcoin encryption (CoinDesk, Anthony Pompliano, Simply Bitcoin): every pick passed
  the screen; the seal refused the opener CoinDesk 6d73140f at the visual check (ruling 93: a lower third, 'NSA
  WARNING SENDS BITCOIN DOWN', that the 9:16 crop would cut mid-word: sound) and its one alternate, Scott Melker
  b1ac4a14, was held at the screen by the render's lock (ruling 162 (1): the span ends mid-sentence: sound).
Also found (the mode's, neither a cause of a loss): the 48 h editor spent 13 min 04 s of its 15 building its prompt
(corrected 9bf44578b: 20 s, the same prompt byte for byte under a fixed hash seed).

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
