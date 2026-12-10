# The hand route of 10 Dec 2026 (build 203): the second gold example for the editorial record

The owner (PBX, 10 Dec 2026 07:43 ET): "Deliver me a video with this new route you're describing. Regarding the 186 lineup
crossed stories that automation can't: go ahead and allow it, whatever discernment and your best judgment." The execution
owner's Job 1 (07:50 ET): the build 186 route (m1/write_manifest.py -> m1/seal_manifest.py -> the release renderer ->
the fidelity guard -> Telegram review), the session as the editor, no editor model call; chooser 'hand: the
pipeline_pp_m1 session, 10 Dec'. Not counted toward the three autonomous episodes.

- MANIFEST_HAND_main.json / .md: the line-up sealed first (its "why" is the record: the point, the cross-story note, the
  window, the crop record, the blind verdicts paid first, what was compared and rejected, the out edges, the evidence
  per cut); choice_main.json is the choice it was written from.
- MANIFEST_HAND_reserve.json / .md: the second complete line-up, sealed only if the checks refuse the first.
- blind_main.json (the first ordering, REFUSED), blind_second.json (A2, passed), blind_A3.json (the main line-up, passed),
  blind_RESERVE.json (the reserve, passed with one join flagged): the blind clips-alone verdict paid first
  (m1/tools/clips_alone_first.py, the build stage's environment), $0.0270 for the four asks.
- MODE_CAN_LEARN.md: what the hand choice did that the episode mode could not.
- pool_now.py, stories_now.py, context.py: the free reads behind the choice (the whole pool at 07:51 ET with every
  cut's free rules and recorded verdicts; the stories mapped by ledger id; each cut's neighbouring sentences). Their
  outputs: /home/ultron/pp_m1_out/inputs/hand_20261210/ (pool_72.json, stories_72.json).
- The launch: `m1/launch.py hand --build-no 203 --manifest <main> --reserve <reserve> --window-h 48 --deadline-s 10800
  --ceiling-usd 5.00 --owner-order "<the owner's words of 07:43 ET>" --telegram` (pp-m1 bdd5e230e), 08:35 ET.
