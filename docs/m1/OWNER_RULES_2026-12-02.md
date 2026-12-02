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

## Earlier the same day (recorded in docs/m1/STATUS.md)
- Length: no hard length rule; every second must be earned; 1 to 1.5 minutes is fine; a package that ends up with no
  closing line at 44.3-60 s ships with the release's sealed runtime flag (ruling 148 (1)), recorded as owner-authorized.
- Spend: at most $5.00 of reservations per spend day for acceptance (the launcher's --ceiling-usd); the m1 campaign
  counts a spend day's ceiling once.
