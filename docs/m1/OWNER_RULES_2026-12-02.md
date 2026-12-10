# Owner rules, 2 Dec 2026 (milestone 1)

## PBX, 2 Dec 2026 18:25 ET (verbatim)
"Conditional assertions are legitimate claims. Rejecting a statement solely because it begins with 'if' is not an integrity check. Exercise ordinary editorial judgment. Preserve factual accuracy and the speaker's intended meaning. Proceed. You do not need my permission to resolve basic semantic disagreements between models. Deliver the video."

### As implemented (the execution owner's order, 2 Dec, narrowly; m1/seal_manifest.py conditional_by_ruling)
When step A's two families DISAGREE on a clip's own sincere view and the failing family's stated reason is only the
sentence's form (its view "conditional": a conditional the speaker asserts, with its conclusion inside the clip), the
clip stands as the speaker's own claim: recorded as PASS BY OWNER RULING (PBX, 2 Dec 2026 18:25 ET), both raw verdicts
kept (M1_RECORD.json run.second_family.owner_ruling, and an amendment). It does NOT cover: a rhetorical question, a
hypothetical scenario the speaker does not assert, quoting or reading someone else, sarcasm, an ad read, any other code
beside it, a condition outside the clip, a claim not certain, or any case where both families fail
(tests/m1/test_m1_ruling_1825.py). The general rule for such disagreements from now on: ordinary editorial judgment, the
reasoning recorded, both verdicts kept; never where accuracy or the speaker's meaning is in doubt.

### The execution owner's reading under this ruling (8 Dec 2026 22:50 ET), FOR THE OWNER TO CONFIRM (answered 9 Dec 2026 20:35 ET: ON TRIAL, below)
Step A's first family judged every clip alone (the template: "a clip that may be shown on its own ... You do not know
how the clip will be used"), the approved build 186 seal included (m1/seal_manifest.py ask_clip -> package.prescreen
-> context_integrity.step_a, one clip in its own video's window), so a SUPPORTING clip that rests on what the clip
before it in the video has just said was refused REFERENT_OUTSIDE or CONDITION_OUTSIDE (build 194/196: Yahoo 76df3dcb
"the Avengers of Bitcoin coming together ... to fix this problem"; Yahoo 7f688766 "the silver lining ... it has
catalyzed the entire Bitcoin developer community"; Simply Bitcoin 05ef1109 "Now there is a concerted effort to upgrade
Bitcoin to be post quantum proof."). The reading, applied narrowly:
- For a SUPPORTING clip (not the opener), a referent or a condition that the video itself has already supplied, in
  the words of the clip played right before it, is inside, not outside: step A (both families) is asked with those
  words as context (context_integrity.STEP_A_SUPPORT, version 38cf040c1e78: STEP_A with the header and the two
  "inside" definitions extended to the words inside <preceding>; package.prescreen keys such a verdict by those
  words). The seal asks each supporting clip after the clip actually before it in that round (asked again when that
  clip is replaced); the screen asks a supporting candidate after the previous slot's pick.
- A host line between the clips is NOT counted as context: its own checks may still drop it after step A.
- The OPENER is asked exactly as before, alone (STEP_A unchanged, version 9d43580c729b; its cached verdicts stand).
- Unchanged: NOT_OWN_SINCERE, RETRACTION, sponsor words, attribution, a stale time word, and a referent the video
  never supplies (outside <preceding> and outside the selection): each still refuses.
- After it, as before: step A's second family, the blind clips-alone verdict, the lock and the fidelity guard decide.
- A refusal that judged a cut only as an opener (the hook bar; step A asked alone that failed only REFERENT_OUTSIDE or
  CONDITION_OUTSIDE) now refuses it as an opener only: it may still be offered as a supporting clip, asked in context.
- The renderer asks no step A (it requires the pin's context_integrity_ok): no renderer change for this.

### The owner's answer: the reading ON TRIAL (9 Dec 2026)
The execution owner put the supporting-clip reading above to the owner with what it risks. The owner (PBX), 20:35 ET,
verbatim: "go with your expertise and careful assement". The execution owner, 20:37 ET: "So the reading stands, on
trial for the first three delivered videos. Record it in docs/m1/OWNER_RULES_2026-12-02.md with his words and the
time. One addition to every delivery while the trial runs, in the episode record and the Telegram note: list each
supporting clip that passed step A only with the preceding words as context (it failed or was not asked alone), with
that clip's words and the preceding clip's words side by side, so the owner can listen to each pairing. Nothing else
changes". (The execution owner's 20:40 ET message: "Item 1 stays as recorded for the owner to confirm": the reading
as recorded above is the one on trial; nothing in it changed.)
- In force: the reading exactly as recorded above (pp-m1 114581e7e), for the first three deliveries recorded from 9 Dec
  20:37 ET (m1/episode.py TRIAL, TRIAL_SINCE, TRIAL_DELIVERIES).
- The listing (pp-m1 5f82cdf03, m1/episode.py trial_pairings / trial_messages, written by the launcher at the
  delivery): each supporting clip whose seal asked step A after the clip before it and passed, and that no m1 seal or
  screen record shows passing step A asked alone (refused alone, the refusal named; or never asked alone); its words
  and the preceding clip's words side by side (the pin's approved words, what the video plays), with the host's
  bridge line when it sits between them. In EPISODE.json ("trial") and in a Telegram message of its own after the
  first comment; the END card names it. A delivery where no supporting clip relied on the reading says so.
- After the third such delivery the listing stops; the reading itself then stands or falls by the owner's word on
  those three videos (not decided here).

## Earlier the same day (recorded in docs/m1/STATUS.md)
- Length: no hard length rule; every second must be earned; 1 to 1.5 minutes is fine; a package that ends up with no
  closing line at 44.3-60 s ships with the release's sealed runtime flag (ruling 148 (1)), recorded as owner-authorized.
- Spend: at most $5.00 of reservations per spend day for acceptance (the launcher's --ceiling-usd); the m1 campaign
  counts a spend day's ceiling once.
