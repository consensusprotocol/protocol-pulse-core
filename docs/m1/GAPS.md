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
