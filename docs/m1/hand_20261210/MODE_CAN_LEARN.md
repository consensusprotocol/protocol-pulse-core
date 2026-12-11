# What the hand choice of 10 Dec did that the episode mode could not (a list the mode can learn from)

Written while build 203 ran (the owner's hand route, PBX 10 Dec 2026 07:43 ET). Each item: what the session did by hand,
what the mode does today, and the record that shows it.

1. CHOSE ACROSS THE WHOLE POOL. The line-up's opener (Swan Bitcoin, Kqc2cptD07w) and its last clip (Altcoin Daily,
   FWkW7jDjDlc) are in no story file; only the middle clip (Bankless) is in the freeze stories. The mode builds a line-up
   inside one story only, so it could never have offered this one (nor build 186's line-up D). Job 2 adds cross-story
   candidates under a tested relatedness rule (pp-m1b).
2. PAID THE BLIND CLIPS-ALONE VERDICT FIRST, ON ORDERINGS, BEFORE ANY PER-CLIP CHECK. Four asks, $0.0270 in all: the first
   ordering had no through-line ("no link from coin freezing to quantum qubits": nothing said quantum before the last
   clip); the opener that names both the freeze and the quantum thief passed. The seal asks this verdict LAST, after the
   lock, step A, the out edge, the visual and hook checks on every clip; the mode's screen never asks it. A cheap
   sequence check before the paid per-clip checks would have spared builds 179 and 198-201 the per-clip money on
   line-ups whose sequence a blind viewer could not follow.
3. READ THE SENTENCE AFTER EACH CUT. The out edge decides on the words after the cut; the free part the mode computes
   (edge_free: ends a sentence, a window record, not extendable) cannot see that the next sentence is the speaker's own
   conclusion. By hand: Altcoin Daily's one-sentence part ended one sentence before "We are still years away from quantum
   cracking crypto."; the two-sentence part 0add4dfb (19.03 s) ends on it and its next sentence starts a new point. The
   mode ranks a moment's parts by the miner's rank and seconds, never by where the thought ends.
4. KEPT TO SOURCES THAT PASS THE VERTICAL CROP, BY CHANNEL. No pick is from a banner channel (Bitcoin Magazine 1 of 6 in
   9:16, Bloomberg, CoinDesk, Digital Asset News, What Bitcoin Did 0 of 1); the mode's evidence is per exact cut, so an
   unscreened cut from a banner channel ranks as unknown, the same as an unscreened cut from Swan (1 of 1) or Altcoin
   Daily (5 of 5). The per-channel record (VISUAL_BY_CHANNEL.json) could order the unknowns.
5. ORDERED THE ALTERNATES BY THEIR OUT EDGES AND THEIR FIT, not by rank: Simply Bitcoin 2ffac6dd (its next sentence a new
   point) before TFTC 7a8ea45f (followed by a caveat, "Granted, there could be a potential scenario where we do need to
   move fast").
6. PUT A HOST LINE EXACTLY WHERE THE BLIND VERDICT FLAGGED A JOIN (the reserve line-up: opener -> clip 1), knowing the
   seal refuses a manifest line at a join the verdict finds followable and replaces the clip after a flagged join that has
   no line. The mode's editor writes its lines before any blind verdict exists.
7. PREFERRED TODAY'S MATERIAL TO RECORDED EVIDENCE WHEN THE EVIDENCE WAS OLD, OFF-ANGLE OR POINTLESS: the
   evidence-complete trio (Pompliano 44a3f8c1, Simply Bitcoin 51ca17d5, Coin Bureau 51f80353: every per-clip check on
   record and passed) was 47-63 h old, on the angle 186 already took, with no single point. The mode's evidence_score
   would rank it first.
8. CHOSE THE WINDOW BY THE MATERIAL: 48 h, the narrowest that holds a voice for each side (12 h: 6 moments on 2 channels;
   24 h: no voice for the freeze). The mode walks 12 -> 24 -> 48 -> 72 h and spends at each window it reaches.
9. NAMED WHAT IT COMPARED AND REJECTED (the BIP 361 explainer at 62 h; Bitcoin Magazine's property-rights and
   three-options cuts; GameStop's sale through two channels whose bugs fail 9:16; the "media declares Bitcoin dead" price
   call), in the manifest's own record.

## Added for build 204 (the hand route's second attempt, chosen again at 20:16-21:17 ET)

10. RATED THE CANDIDATE OPENERS ON THE HOOK BAR BEFORE ANY SEAL, AND KEPT TO THE ONE THAT PASSES. Five openers for
    $0.0202 (hooks_first.py: the seal's own call and calibrated bar): Swan 2ad87158 3/4/3 passed; Swan 0dfa1780 2/3/4,
    Bitcoin Magazine be2cb4cb 2/3/3, Bankless 365a9543 2/3/3 and Simply Bitcoin 8bd34ba1 2/4/3 failed. Build 203's opener
    c1de0bd4 failed the same bar (2/2/3) only at the seal, after the per-clip money. The mode's screen asks the lock and
    step A's first family, never the hook bar; its editor picks an opener the seal may refuse on the hook alone (build
    196's 12 h line-up). (Build 204's opener then fell at the seal to step A judged alone, REFERENT_OUTSIDE and
    CONDITION_OUTSIDE: the hook bar does not judge whether an opener's words carry their own context, so both
    are needed before a seal: the hook bar and step A alone.)
11. USED THE RECORDS OF SIBLING CUTS, NOT ONLY OF THE EXACT CUT. Swan's c1de0bd4 (the same video as 2ad87158) passed the
    lock, step A alone, CUTTABLE, the out edge, the exclusion verdict and the 9:16 crop in build 203's seal: good evidence
    for 2ad87158's own checks. TFTC's whole moment 47da84be was refused CUTTABLE on record because it opens on the window
    file's first spoken word (ruling 38), which tells that EVERY span of that moment from sentence 0 fails the same way,
    so the pick plays from sentence 1 (9c1de87d). The per-channel crop record decided the alternates (Scott Melker's
    'Wolf' bug, Bitcoin Magazine's BMTV lower third, Yahoo Finance's bug fail; Swan 2/2, Simply Bitcoin 3/3, Bankless 1/1
    pass). The mode's evidence (fair_replay.evidence) is keyed by the exact cut: a sibling span or another moment of the
    same video or channel gets neither credit nor debit.
12. RE-READ THE FREE RULES AT THE RENDER'S CLOCK AFTER A DELAY, AND CHOSE AGAIN FROM WHAT THEY REFUSED. Two picks of the
    11:12 ET choice aged out by 20:16 ET under L-v 3 (time-sensitive words only from a source at most 24 h old at the
    render's clock): Swan 569a922e ('last week') and Altcoin Daily 21fa01df ('today'). The replacements carry no
    time-sensitive words, so the 48 h window keeps them through the night. (The mode re-reads its free rules at its own
    clock every run; the lesson is for any line-up held for hours before its seal.)
13. ORDERED THE SUPPORTS SO EACH ONE'S REFERENT IS IN THE CLIP BEFORE IT. Bankless 365a9543 ('the new post-quantum
    signature scheme') plays right after the opener that names quantum protection (its one step A FAIL on record,
    REFERENT_OUTSIDE, was after a clip that names no scheme); Simply Bitcoin 2ffac6dd ('this isn't an imminent threat')
    plays in the reserve right after TFTC's 'the actual threat ... is pretty modest'. Both blind verdicts then passed with
    no join flagged, so neither line-up needs a host line.
