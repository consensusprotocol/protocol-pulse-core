# Owner rules, 11 Dec 2026 (milestone 1)

The owner (PBX) ruled in chat at 11 Dec 00:55 ET on the options of docs/m1/WHY_NO_VIDEO_2026-12-10.md. The
execution owner's order of 01:05 ET carries the rulings. The owner's own words, verbatim: "I asked for you to not stop
until you build the pipeline to actually work as a true automated pipeline running on ultron".

NOT RULED, left unchanged: the hook bar; ruling 93 (banner channels).

## RULING A: an opener's own complete claim (option 2)

**The owner, verbatim**, on Swan Bitcoin 2ad87158 ("I should be able to add quantum protection to my Bitcoin without
setting an expiration date on your ability to spend yours."): "Yeah that opening is ok"

**As the execution owner stated the ruling (verbatim):** "An OPENER that states a complete claim or principle in its own
words, whose terms a general viewer understands without an earlier clip, is not REFERENT_OUTSIDE or CONDITION_OUTSIDE
merely because the wider debate is not explained inside it. Still refused, unchanged: a dangling pronoun or
demonstrative with no antecedent ("it will", "this", "these folks", "they"), an unnamed definite thing ("the
proposal"), "yesterday"/"as we reported". Record it as an owner ruling the way the 2 Dec 18:25 ET conditional ruling
is recorded (owner rules file, sha, PASS_BY_RULING in the records), scoped to openers judged alone. ... Fidelity,
NOT_OWN_SINCERE and every integrity rule are untouched."

**As implemented:** in progress; this section is completed when the ruling lands.

## RULING B: a line-up under 36.7 s of clips is too short (option 3; question (d))

**The owner, verbatim:** "If pulse check then that is too short"

**As the execution owner stated the ruling (verbatim):** "A Pulse Check line-up under 36.7 s of clips is too short: the
enumerator's floor goes back to LINE_60_S (36.7 s of clips), so every listed line-up can carry its closing line; my 9 Dec
30 s floor is withdrawn. Question (d) closes that way."

**As implemented:**
- The floor is one number, episode.CLIPS_FLOOR_S = 36.7 s, equal to m1/lineups.LINE_60_S (60 s, less the 14.3 s tail,
  less a 20-word host line of 9.0 s). It applies in three places:
  - the enumerator: lineups.LO_S = LINE_60_S, for one-story and cross-story line-ups alike;
  - the fillers (episode.fillers);
  - the screen's band (episode.runtime_band).
- The 9 Dec floor (RUNTIME_FLOOR_S less the tail, 30 s; pp-m1 acfe08b38) is withdrawn. RUNTIME_FLOOR_S itself (44.3 s)
  is still the owner's 2 Dec runtime rule for a package that ends with no closing line (the seal's m1_short); that is
  unchanged.
- The seal is unchanged. A closing line that fails only the length rules is still refused at "lines"; a listed line-up
  can no longer be that short.
- Tests: tests/m1/test_m1_lineups.py. The synthetic openers of the cross-story tests are 2.5 s longer, so their
  line-ups clear 36.7 s; the cases they test are the same.
- Tonight's pools, as build 202 enumerated them, counting every play order:

  | window | line-ups listed before | at or above 36.7 s | distinct line-ups (one-story + cross-story) |
  |---|---|---|---|
  | 48 h | 19,116 | 10,512 | 9,558 → 5,256 (cross-story 400 → 329) |
  | 72 h | 100,214 | 49,528 | 50,107 → 24,764 (cross-story 400 → 161) |

## RULING C: a ledger stop clears itself when the abandoned call's answer is booked (option 6)

**The owner, verbatim:** "Why don't you fix it then?"

**As the execution owner stated the ruling (verbatim):** "The ledger stop clears ITSELF when the abandoned call's late
answer arrives and is booked at the vendor's own reported cost with nothing held; it records who/what cleared it and
why. It stays stopped, owner-only, when no answer ever arrives or the cost is unreported. Tests and mutations (a stop
with a held or unknown cost must never self-clear)."

**As implemented:** in progress; this section is completed when the ruling lands.
