# Milestone 1: known limits of the episode mode (for the owner to weigh after the acceptance)

Recorded by the pp-m1 execution session on the execution owner's order of 10 Dec 2026 00:15 ET. Each is a limit the
mode has by design today, not a defect being corrected; none is changed until the owner decides.

## 1. A line-up never takes a clip from outside its story (the hand route did)
- The episode mode builds every line-up inside ONE story of the pool (m1/lineups.py, story_lineups: an opener and its
  supporting clips all from that story's moments). Build 186, the approved reference, was built by hand across the
  pool: its line-up D (Simply Bitcoin 31185916 / Stephan Livera 842e687c / Swan e767562f) takes its opener from a
  moment that no story of the 48 h story files held at 186's own clock (ledger moment 589501bf, in the pool, in no
  story), while its two supports sit together in four quantum stories (Livera's in a fifth too). Free diagnostics:
  /home/ultron/pp_m1_out/replays/20261209_E_fair/diag_186_opener.log and diag_186_story.log.
- So the mode can never offer line-up D itself, at any runtime floor. The execution owner (10 Dec 00:15 ET) took the
  fair replay's anchor as "a complete line-up of line-up D's material at 186's own clock": the candidate offers one
  (D's two supports with another opener of D's opener's own video, Simply Bitcoin 0bfe80ed, every check on record and
  passed), the baseline none.
- NOT MADE: letting a line-up take a clip from outside its story (a change of the mode's editorial unit, the story).
  For the owner to weigh after the acceptance, against the hand route.
- UPDATE 10 Dec 2026: MADE since, on the owner's order of 07:43 ET and the execution owner's decision of 10:40 ET: the
  cross-story line-ups (section 4). D itself is offered by the enumeration but not short-listed (section 4).

## 2. Other open items recorded tonight (details: docs/m1/STATUS.md, top)
- The in-house pre-screen (B) runs no model: Heimdall replies without usage.cost are booked at list price into the
  cap's unreported estimate; deepseek v4.1 flash answers 503 since 3 Dec; ingestion's Heimdall key gets 401 since
  20:48Z (9 Dec). Settled by the owner before any pool-wide in-house pre-screen.
- The opener's 9:16 viability before the pick (C) is not built: Grok vision's breaker is open after runaway outputs
  and the qwen fallback is not benchmarked blind. The seal still checks every clip.
- Ruling 143 (1) counts "OK" in capitals as a ticker (a material word): the 'ok' / 'okay' hold of build 198's 48 h
  opener stands by that conservative rule.
- Ruling 135 (b) (letters only, every space removed) shares the property the audit found in the 8 Dec digit rule
  ('a cross' = 'across'): the owner's ruling, unchanged.

## 3. Found under the execution owner's order of 10 Dec 2026 03:30 ET (written 04:04 ET)
- THE OUT EDGE'S FREE PART DECIDES NOTHING IN M1 (item 1 (a)). It is computed for every candidate (m1/lineups.py's
  edge_free map; the screen's record) and recorded, but every cut of today's pool is a window record (24 h: 120 of 120;
  48 h: 261 of 261), so out_edge.around never offers an extension, and the m1 seal asks the out edge without an
  extension admitter, so a thought that runs on is refused whether or not the cut could be extended. On the record (100
  measured out-edge verdicts, one rule version) only 4 ran on, and neither extendability nor a next sentence opening with
  'and/so/but' predicted them. What catches it is the out edge's own answer, now asked in the screen.
- THE VISUAL CHECK IN THE SCREEN HAS ONE BACK-END. The visual_check role is xai_vision:grok-4.7 alone; its breaker has
  opened four times on runaway outputs (closed now). An opening during a screen leaves the remaining candidates
  unanswered; since 780b6836f a short list left unfinished for want of answers closes the episode as an INFRASTRUCTURE
  FAILURE ('screen (unanswered)'), never as an editorial abstention. No fallback back-end is added (no new vendor).
- THE BANNER CHANNELS IN 9:16 (item 2, for the owner): ruling 93's crop question, on record, fails Bitcoin Magazine 5 of 6
  (its BMTV lower third and ticker); the other banner channels have too few records to say (Yahoo Finance 2 of 4, Bloomberg
  1 of 1, CoinDesk 1 of 1, CNBC none). The rule is the owner's; nothing is changed.
- HEIMDALL'S BOOKING (item 3, for the owner): a priced reply is booked as reported and uncapped ($0 against the cap: qwen
  92 of 92, qwen@low 131 of 131, gpt-oss 8 of 8, nemotron 1 of 1 on every day ledger since 24 Nov); an UNPRICED reply is
  booked into the cap's unreported estimate at the model's reported rate or list price (glm 2 of 34, gemma 1 of 4), and a
  call abandoned at its deadline at its prompt tokens (deepseek 36 of 36; at 04:0x ET deepseek, minimax and glm gave no
  answer in 60 s). So no in-house scoring runs at pool scale.
- A LINE-UP UNDER 36.7 s OF CLIPS WITH A CLOSING LINE (02:05 ET, open): the seal applies the owner's 2 Dec rule (a closing
  line still lands 60-70 s), so such a line-up seals only with no closing line; the release's ruling 148 (1) would flag
  it. Ranked after the line-ups that can carry a line; no check changed.
- ANTHROPIC IN THE VERDICT CHAINS (02:2x ET, open): step A's and the blind verdict's chains carry anthropic:claude-opus-5-5
  behind the API vendors (the builder's configuration since 186b); never reached on any day ledger; the 3 Dec order kept
  the Anthropic API out of the editor's choice.

## 4. Cross-story line-ups (Job 2), merged under the execution owner's decision of 10 Dec 2026 10:40 ET (written 10:44 ET)
- WHAT THE MODE DOES NOW: m1/lineups.py also makes cross-story line-ups (pp-m1b's Job 2, merged at e09b3e350; its report
  /home/ultron/pp_m1_out/replays/20261210_job2_cross/REPORT.md): an opener of any pool moment (one that no story holds
  included) with supporting clips of other stories, under the relatedness condition (shared topic terms weighing 12 or
  more, pool-common words never counted; every clip within 24 h of the opener; every existing rule), ranked by the weakest
  link and capped at 400 keys a window, under one story key, CROSS. Since d19675fa0 the group is placed AFTER every
  one-story story, whatever its evidence: it fills only a story slot the one-story stories leave free under MAX_STORIES
  (8), never a slot beyond it, so the one-story list is what it was and the list never grows past 8 x 4. The switch:
  lineups.CROSS_ON (False: the one-story line-ups only, as --no-cross).
- LINE-UP D AT 186's CLOCK: offered (rank 42 of the 400 kept keys), not short-listed: (a) no opener alternate (no other
  kept cross key has D's two supports; the owner's rule: no manifest without alternates), (b) short (35.28 s of clips,
  under 36.7 s: the walk puts it after the line-ups that can carry a closing line). With the placement it is not listed
  either: 186's 48 h list is full with 8 one-story stories.
- OPEN QUESTION FOR THE EXECUTION OWNER (pre-existing; both rules unchanged): THE SCORER AND THE SHORT LIST DISAGREE ON A
  STEP A FAIL JUDGED ALONE ON A REFERENT OR A CONDITION ONLY (REFERENT_OUTSIDE, CONDITION_OUTSIDE). The short list refuses
  such a cut as an OPENER only (editor.refused_index's "opener" scope: the owner's A.2 of 9 Dec 22:50 ET; a supporting clip
  is judged after the words before it), while the fair replay's label (m1/tools/fair_replay.py, label(): a supporting
  clip's step A rows are those asked alone OR after its own predecessor) counts that same alone row against a supporting
  clip in any position and labels the line-up REFUSED. So the short list shows line-ups the replay calls REFUSED: the
  report's section 7.5 counts 16 cross line-ups of that kind on record at their clocks, and many one-story ones (201-48h:
  14 in both the baseline's list and the candidate's). Which rule should the replay's label follow for a supporting clip:
  the short list's (unmeasured after its predecessor, so PARTIAL) or the scorer's (REFUSED)? Nothing is changed until you
  rule.
- NOT BUILT (the report's section 11, left as written under the 10:40 ET decision): opener alternates for a cross line-up
  drawn from the one-story line-ups of a story that holds all of its supports (D's case); the walk's treatment of short
  line-ups; K2 (pipeline/package_pin.py writes a pin's story_id as "moments-{run}-{sha8}", so the acceptance-series rule
  and its cross version never match a pool story id in production); the group placed by the best evidence of the
  line-ups it can show (superseded by the placement after every one-story story).
- WHAT THE CONDITION GUARANTEES, AND NOT: the topic (through the story files' clustering: a cut's topic terms include its
  stories' headlines, for a moment no story holds those of its passage; D is related through headlines only, word for
  word its clips share only the pool-common "bitcoin") and the news day; never that the sequence holds when heard: that
  stays the seal's blind clips-alone verdict, unchanged.
