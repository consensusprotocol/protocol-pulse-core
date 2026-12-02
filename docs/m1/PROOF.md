# STEP 5: the offline proof (free; 2 Dec 2026, 13:54-13:57 ET)

**What it shows, and only this:** the driver's real entry point (`python3 -B m1/seal_manifest.py`), with every socket
blocked (`PYTHONPATH=tests/pathc/netguard_site`, every proxy at a dead port; the pool adapter's own subprocess inherits the
guard), reads the real pool at a recorded clock, resolves a recorded line-up to its exact words, runs every free rule, and
reaches the first paid step, the render's lock pre-check request, with the line-up UNCHANGED. Nothing was paid, nothing was
verified, nothing was sealed: this is not a pass of any check that costs money. Both named line-ups are now older than
72 h, so the runs use `--proof-clock` (the recorded clock), with which the driver can never seal and writes no outcome line.

## Run 1: the 13 Nov delivered line-up (ledger_20261113_183302), at its own clock and 72 h window
- Manifest: docs/m1/proof/MANIFEST_1113.json (its three moments as that build's package.json had them).
- `PP_WINDOW_H=72 ... m1/seal_manifest.py --manifest docs/m1/proof/MANIFEST_1113.json --proof-clock 2026-11-13T18:33:02Z
  --lock-requests <scratch> --lock-timeout-s 20 --delivered <the 4 pins delivered before it>`
- Pool at that clock: 1413 rows, 817 moments. Line-up resolved: f29c27fb49bdc3fd050e (Simply Bitcoin), a45d26b88cd5b176ae13
  (CNBC Television), c3be6f1c71c4397b081a (Scott Melker). Every free rule passed.
- The first paid step: the lock request `pp-m1.proof_20261202T185521Z.1` (copied to docs/m1/proof/). Its three segments are
  EXACTLY the manifest's: DcUbBkyeh9M 236.688-253.308, GXWj2JO9bz8 124.157-138.097, mKNAcOFMYD4 755.454-764.214, each
  approved_text the manifest's words (checked by script).
- No service was running, so no answer: `STOP INDETERMINATE at lock` (no verdict is never a pass). Record:
  /home/ultron/pp_m1_out/proof/proof_20261202T185521Z/.

## Run 2 (control): the same line-up with ALL six delivered pins
- These clips were delivered on 13 Nov (ledger_20261113_183302's pin). Listed, every clip is refused for free: "the pool's
  rules: delivered (or overlaps a delivered moment)". No lock request was written. Never reused footage holds.
  Record: /home/ultron/pp_m1_out/proof/proof_20261202T185635Z/.

## Run 3: build 175's software line-up (C05 + C02 + C07), at its clock and 12 h window
- Manifest: docs/m1/proof/MANIFEST_B175.json, from its own record (PATHC_LIVE.json `edition.example`, the menu's words).
- Pool at that clock: 206 rows, 129 moments (build 175's own count). It stops for free, before any paid step, for two
  reasons the old path never reached:
  - C05's menu words run past the mined moment ("... And that's pretty much it. So the only way ..."): path C's menu had
    extended it; the driver takes only a pool moment's own words (or a whole-sentence part of them);
  - C07 ("Luke Groman is now calling it a position-sizing concern ...") fails the render's own STAND_ALONE topic rule
    with the pin's screen (ruling 34): it does not name Bitcoin and does not complete a previous claim.
  Record: /home/ultron/pp_m1_out/proof/proof_20261202T185441Z/.

## Fixed after the proof
- A lock that answers NO segment now stops the run at once (the service, not the clips): no replacement round is spent
  waiting on a silent service again (each wait is up to 20 min). Test: test_a_lock_that_answers_nothing_stops_at_once.
- A proof writes no outcome line (the three it wrote to pp-m1's data/builds/outcomes.jsonl were removed; each run's whole
  record stays in its folder above).
