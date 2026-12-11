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

**As implemented** (pp-m1 33a6ea565; m1/owner_rulings.py; the ruling's id 71f888e00f97, a sha256 over these words and
the word lists below):
- WHERE IT APPLIES: only to the opener judged alone, in step A's first family (the seal's ask_clip, the screen) and in
  its second family (the seal's line-up checks). It never applies to a supporting clip.
- WHEN IT APPLIES: only when every code of that verdict is REFERENT_OUTSIDE or CONDITION_OUTSIDE.
  - NOT_OWN_SINCERE, RETRACTION, STALE_TIME, UNCERTAIN, SPEAKER_CHANGE and AD_READ all refuse as before.
  - Fidelity and the other integrity rules are untouched.
- IT PASSES THE OPENER only when both hold:
  - every OUTSIDE referent is the speaker or the listener (I, we, you, your, yours, ...) or people in general (others,
    people, someone, ...);
  - every OUTSIDE condition is the setting around the clip: words the clip does not itself say, with no condition on the
    claim (if, unless, assuming, only, until, ...) and no time or self-reference.
- STILL REFUSED, fail closed:
  - a third-person pronoun (it, they, he, his, ...);
  - a demonstrative (this, that, these, those, such);
  - any outside "the ..." (the ruling's "the proposal");
  - time or self-reference (yesterday, today, as we reported, like I said, last week, ...);
  - any word the ruling does not name.
- RECORDED like the 2 Dec ruling:
  - in the seal, checks.step_a_first gets {fails: [], verdict: "PASS_BY_RULING", raw_fails, why, ruling_a};
    run.owner_ruling_a and an amendment are added;
  - in the screen, step_a_verdict / step_a_raw_fails / step_a_ruling_why / step_a_ruling_a are recorded.
  - Every opener judged alone carries ruling_a, the ruling's id.
  - The seal keeps a copy of the verdict in which the ruled words alone are marked inside, so the later gates (the
    second family's seal rule, the context gate) read the pass. The raw verdict stays in the step-A cache.
- EARLIER REFUSALS: an opener refused alone only for REFERENT_OUTSIDE / CONDITION_OUTSIDE before the ruling (its record
  has no ruling_a) refuses nothing now (episode._scoped). It is asked again under the ruling. Every other refusal stands.
- THE PROOF (the order: "#13 must pass; #1, #2, #4, #5, #6, #8, #10, #11 must still be refused; report #3, #7, #9, #12
  as they fall"):
  - Free, on every recorded refusing verdict (tests/m1/ruling_a_recorded_verdicts.json, 20 verdicts): exactly that.
    #3 and #7 stay refused (NOT_OWN_SINCERE); #9 ("others") and #12 ("We") pass.
  - Paid, fresh: step A asked again on all 13, 11 Dec 01:17-01:21 ET (m1/tools/ruling_a_proof.py, $0.1668 of the
    $0.30 allowed; docs/m1/rulings_20261211/ruling_a_proof.json):
    - #13 PASS BY RULING A (its codes REFERENT_OUTSIDE, CONDITION_OUTSIDE: "your", "yours" and "as Bitcoin and Freeze
      chain fight it out over the years to come");
    - #1, #2, #4, #5, #6, #8, #10 and #11 REFUSED ("it", "these", "the proposal", "this", "this" plus a stale time,
      "these folks");
    - #3 REFUSED (NOT_OWN_SINCERE); #7 REFUSED (NOT_OWN_SINCERE, and "They");
    - #9 passed outright (no code in its fresh answer);
    - #12 PASS BY RULING A ("We").
- TESTS: tests/m1/test_m1_ruling_a.py (14; both sides of the line, the 13 openers' recorded verdicts, the seal, the
  screen and the second family). The scope tests carry the mark.
- MUTATIONS: 13, all KILLED (docs/m1/rulings_20261211/mutate_1211.py, mutations_1211.json).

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
- Mutations: 3, all KILLED (mutate_1211.py).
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

**As implemented** (pp-m1 497eb93da; pipeline/providers.py Router._clear_after_late):
- WHAT CLEARS: when a call abandoned at its deadline (R1: its reservation kept, the ledger stopped) answers late, the
  router books that answer, as before. The stop then clears ITSELF only when all of these hold:
  - the stop is that call's own (the same reservation key);
  - the answer carries the vendor's own reported cost;
  - no dollars are held anywhere in the ledger after the booking;
  - the bill is not above what was reserved for the call.
- WHAT IS RECORDED: stops_cleared keeps the stop whole, with cleared_by (the router itself: the abandoned call's own late
  answer, ruling C), cleared_why (the call, its deadline, the vendor's figure, the reservation, nothing held),
  cleared_at and ruling "C". A notice is added too.
- IT STAYS STOPPED, the owner's step (spend_ceiling.clear_stop), when any of these holds:
  - no answer ever arrives;
  - the cost is unreported;
  - anything is still held;
  - the bill is above its reservation;
  - the stop has any other cause: a dead process, a production run, an unknown cost after a call, another call.
- SCOPE: the builder's router (pp-m1: the screens, the seals, the editor). The release's own router (the render's sign-off
  and vision) is the pushed release, unchanged tonight (nothing is pushed).
- spend_ceiling.py is unchanged; it stays byte-identical with the release's copy.
- The D20261209 ledger: no reservation is held, so its abandoned call's late answer was booked. Ruling C acts when an
  answer arrives, though, and this ledger is not edited or cleared by hand (never reset or edit a ledger); that stop
  stays for the owner.
- TESTS: tests/m1/test_m1_ruling_c.py (8):
  - the covered case through a real abandoned call;
  - an unreported cost, no answer, a bill above its reservation, and another call still held: all stay stopped;
  - the rule itself on crafted ledgers, including a stop of another cause and one with no figure held.
  - tests/package/test_ceiling.py's abandoned case now ends cleared, because its stub answer carries the vendor's
    figure.
- MUTATIONS: 5, all KILLED (mutate_1211.py).

## THE EXECUTION OWNER'S NARROW RULING ON SIMPLY BITCOIN 63d4eb7f (11 Dec 2026 06:55 ET)

**Under** the owner's standing ruling of 2 Dec 18:25 ET on semantic disagreements between models ("Exercise ordinary
editorial judgment. Preserve factual accuracy and the speaker's intended meaning... You do not need my permission to
resolve basic semantic disagreements between models."), and the owner's order of 11 Dec ("do not stop").

**The execution owner, verbatim (06:55 ET):** "NARROW RULING on Simply Bitcoin 63d4eb7f only (execution owner, under
the owner's 2 Dec 18:25 ET ruling on semantic disagreements between models; Grok passed it after Bankless): the later
sentence "is not coming from Bitcoin Core per se, but rather from various Bitcoin developers" names who writes the road
map and is consistent with the clip, which says "developers" and never names Bitcoin Core; it is an elaboration, not a
retraction. Record it with its sha and the quoted words, like ruling A. (b) OUR OWN WORDS MUST CARRY THE
CLARIFICATION: the closing line, its rewrites, the title and the caption must not present the proposal as "official"
in our voice and must say it comes from Bitcoin developers ... the speaker's own word "official" stays in his clip
untouched. Put the clarification in the delivery's flags for the owner's review. (c) TFTC 7a8ea45f STAYS REFUSED: "you
never want to rush" followed by "there could be a potential scenario where we do need to move fast" is a real limit on
the claim."

**What it resolves:** both families refused 63d4eb7f for RETRACTION, and their retraction fields quote the same LATER
sentence in the source:
- gemini-2.5-pro (build 207's seal, second family): "The speaker clarifies that the upcoming official road map is not
  coming from Bitcoin Core per se, but rather from various Bitcoin developers."
- grok-4.20 (05:32 ET, after Swan 2ad87158, first family): "not not an official road map coming from Bitcoin Core per
  se, but an official road map coming from various Bitcoin developers".
- Grok passed the same clip after Bankless 365a9543 (05:34 ET).
- (Resolution D of 06:20 ET rested on my wrong note that these refusals pointed at the clip's self-repair. They do not.
  See docs/m1/STATUS.md, build 207's outcome, corrected 06:30 ET.)

**As implemented** (m1/owner_rulings.by_ruling_63d4; the ruling's id 10c9afad2ac3, a sha256 over the words, the clip, the
quoted phrases and the vocabulary below):
- WHERE: step A's first family (the seal's ask_clip, any role) and its second family (the seal's line-up checks).
  m1/tools/step_a_after.py asks both exactly as the seal does.
- ONLY THIS CLIP: cut 63d4eb7f11877b23af1d, or its heard copy "~heard". Never another clip.
- ONLY WHEN: the verdict's ONLY code is RETRACTION, AND its retraction field holds both "Bitcoin Core per se" and
  "from various Bitcoin developers", AND every word of the field is one of the two recorded fields' words. Anything
  more (a number, a negation, a withdrawal, another name, another sentence) is refused as before.
- THE RECORD: the verdict passes as a copy reading retraction "none" and carrying the raw field and the ruling's id.
  - PASS_BY_EXECUTION_OWNER_RULING_63D4 in the clip's step-A record.
  - "owner_ruling_63d4" and an amendment in the seal's record.
  - The sentence below in the delivery's review flags (m1/episode.ruling_flags, the END card).
- THE FLAG: "Clip by Simply Bitcoin: the speaker later says the road map 'is not coming from Bitcoin Core per se, but
  rather from various Bitcoin developers'; step A's RETRACTION on it was passed by the execution owner's narrow ruling
  (11 Dec 06:55 ET) as an elaboration, and our lines say the proposal comes from Bitcoin developers."
- TFTC 7a8ea45f: STILL REFUSED. Its recorded fields ("Granted, there could be a potential scenario where we do need to
  move fast ...") are a real limit; the tests prove both stay refused.
- Tests: tests/m1/test_m1_ruling_63d4.py (11), on the real recorded verdicts (tests/m1/fixtures/retraction_records.json)
  and synthetic real changes that must never pass: a corrected number, a flipped negation, "actually no" and a
  different claim, a changed name, a withdrawal, any other code, any other clip.

## RESOLUTION D: A SPEECH DISFLUENCY IS NOT A RETRACTION (the execution owner, 11 Dec 2026 06:20 ET)

**Under** the owner's ruling of 2 Dec 18:25 ET. The execution owner, 06:55 ET: "Resolution D as written (pure
disfluencies) is implemented afterwards with tests and mutations, lower priority."

**The execution owner, verbatim (06:20 ET):** "A SPEECH DISFLUENCY IS NOT A RETRACTION. When step A (either family, any
role) refuses a clip ONLY for RETRACTION and what it points at is a verbal self-repair that restates the same claim, the
clip passes by this resolution: a repeated word or phrase ("to to act", "rush, rush"), or a restart that completes the
same phrase ("one of biggest or one of Bitcoin's biggest tests"). It stays a RETRACTION, refused as now, whenever the
repair changes or withdraws anything a viewer would take as the claim: a number, a name, a negation or polarity, a
date, an amount, who did what, or "no / actually / I take that back / that's wrong" followed by a different claim. Any
other fail code beside RETRACTION: refused as now. The words on screen and in the cut stay exactly the heard words the
lock adopted; fidelity and every integrity rule are untouched."

**What the record held when it was written:** none of the five RETRACTIONs on record points at a self-repair. Each
quotes a later qualification: 63d4eb7f twice ("not ... from Bitcoin Core per se, but ... from various Bitcoin
developers"); 7a8ea45f twice ("there could be a potential scenario where we do need to move fast"); 06f45654 ("Then he
walked it back"). So the resolution passes none of them, and its tests use the order's synthetic cases.

**As implemented** (m1/owner_rulings.by_resolution_d and self_repairs; resolution id feca17c1da26, a sha256 over the words and
the lists):
- WHERE: step A's first family (the seal's ask_clip, any role; the bank's opener judged alone) and its second family
  (the seal's line-up checks). It runs through one path with the 63d4eb7f ruling (owner_rulings.retraction_ruling).
  The pair tool mirrors the seal.
- ONLY WHEN: RETRACTION is the only code, AND the retraction field quotes words (in double quotes, or single quotes at
  word edges).
- AND every quote is a whole self-repair of the clip's heard words, with at most two of the clip's own words around it.
  The two kinds:
  - a word or phrase said twice in a row;
  - a phrase, a joiner ("or", "uh", "um" or none), and a restart that keeps every word in order and only adds words.
- AND the field's other words only describe a self-repair.
- NEVER: a repair, or the words around it, that adds a number, an amount, a date, a negation, a withdrawal or
  correction marker ("actually", "no", "back", "wrong", "mean", ...), or a second name where the first phrase holds a
  capitalised word. Never any other code.
- THE RECORD: PASS_BY_RESOLUTION_D, the quoted words and the raw field in the clip's step-A record; "resolution_d" and
  an amendment in the seal's record.
- Tests: tests/m1/test_m1_resolution_d.py (12). Mutations: docs/m1/rulings_20261211/mutations_d.json.
