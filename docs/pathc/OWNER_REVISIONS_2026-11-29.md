# OWNER-AUTHORIZED FORMAT REVISIONS, 29 Nov 2026 (STEP 8)

**Authority:** the owner's STEP 8 directive, 29 Nov 2026 17:34 ET ("PRODUCT DELIVERY"). It supersedes "do not launch" for ONE live run on today's spend day.
**Recorded:** 2026-11-29 17:54 ET by the pp-pathc execution session.
**Form:** these are path C CONFIGURATION. No law was deleted, and the old values stay as the defaults.

| # | Revision (owner's words, condensed) | How path C implements it | What still binds in tonight's run |
|---|---|---|---|
| 1 | Source freshness is progressive: 12, 24, 48, up to 72 h. Use the narrowest window that yields an eligible story; the story must be current; older footage is never presented as new; log each shipped clip's age and the window used. | pathc/live.py OWNER_WINDOWS_H = (12, 24, 48, 72), tried in order. pool.pick_story / pool.fresh(window_h), checks.clip_rules(window_h) (C_AGE), menu.build_menu(window_h). The window used is in PATHC_LIVE.json and the Telegram START message. | The lean driver gets --hours = the window used. The pin's RULING 76 window (package_pin.WINDOW_H, 12 h) and the release render are unchanged. A clip over 12 h would be refused there, and nothing is overridden. |
| 2 | Three channels preferred; two- and single-channel editions permitted when host narration and independent evidence carry the story. | pathc/live.py CHANNEL_PREFERENCE = (3, 2, 1) inside each window. pool.pick_story(min_channels), form.plan_check(min_channels), and the director prompt states the count. | The lean builder's medley needs 3 channels (ruling 109). With fewer it runs its spotlight path (ruling 90, a single-channel edition), unchanged. |
| 3 | A complete, relevant clip may be shorter than 8 s when editorially justified. | Recorded, NOT exercised tonight: the menu stays 8-25 s. | The renderer's EDL rule R5 (edl_rules: 8-25 s a clip) and the lean builder's are unchanged. A shorter clip would be refused there. |
| 4 | The opener need not contain the literal word "Bitcoin" if the subject is clearly and accurately established. | Recorded, NOT exercised tonight: path C's pre-filter keeps O_KEYWORD. The lean builder still applies "the medley naming Bitcoin" (HARD), so a menu without it would only hand the builder openers it refuses. | Unchanged. |
| 5 | Host VO (the approved cloned voice) gives context, connection and insight; keep the three-state bridge behaviour (a required bridge never silently disappears). | The director's form keeps DIRECT / OPTIONAL_BRIDGE / REQUIRED_BRIDGE (pathc/form.py, transitions.py). | Tonight the lean builder writes and voices the lines of the plan's clips (its writers, its fidelity and value gates, the approved voice through the existing render). |
| 6 | Never reused stays. The finished length stays 30-45 s before the fixed outro. | Unchanged: C_REUSE, P_RUNTIME. | Unchanged. |

**Unchanged and non-negotiable** (as the directive lists them):
- words match audio;
- no meaning-changing swap;
- complete thoughts and sentence boundaries;
- accurate attribution;
- sponsor words or ad-read segments refuse;
- no fabricated quotes;
- factual support for every VO line;
- the closing line passes its different-family check, or it is omitted and flagged;
- unanswered hard checks fail closed;
- artifact gates on the rendered pair;
- an off-story replacement clip fails the package coherence check;
- the ticker-crawl ruling stays.

**Tonight's run, as built:** path C reads the FRESH pool exactly as the lean driver reads it. It picks the story at the narrowest window, builds the candidate menu, and asks the local director (gemma3:27b, GPU0 lease), then the paid director (role pathc_director = the existing writers' chain, no new provider), each with one corrective round. The plan's clips and alternates become the lean driver's --only set. The lean driver verifies them with real calls, writes and voices, and pins. The pp-pathc launcher (its claim, ceiling, campaign, overshoot rule, Telegram START/END) renders with the existing release render and delivers to the owner's Telegram only.

Why the lean driver builds: the existing renderer takes only a package_pin pin. That pin needs the lean builder's 20 gate rows, each measured live; path C's own verifier binds about a third of them (ENFORCEMENT_MAP B1-B5).

**The launcher's "pushed" precondition** became "committed on pp-pathc": the same order says "Commits local; no push".

## STEP 9: the slot form under revision 2 (the owner's order, 29 Nov 2026 evening; recorded 18:32 ET)

**The shapes** (pathc/form.py, tests/pathc/test_menu_form.py TheShapes):
- Supporting picks run 1 to 3. With a two-channel story, the opener plus 1 supporting clip from the other channel is valid.
- Every edition except the single-channel one has at least 2 clips.
- A single-channel edition is the opener plus host narration, with 0 or 1 supporting clip from the opener's channel.
  - It is valid ONLY when no two-channel line-up passes.
  - **Must-fail:** with a passing two-channel line-up on the menu, a single-channel shape is refused (F_SHAPE / F_OTHER_CHANNEL).
- More than 3 supporting picks is a failed plan.
- A missing join is a rule fault (F_JOIN) and gets the corrective round. An unknown state stays a failed plan.

**The edition is decided by software, free, before any model is asked** (form.edition):
- It is the most channels a passing line-up on the menu reaches: 3, then 2.
- Single-channel only when the two-channel search found none.
- With no passing line-up, no model is asked: NO_ELIGIBLE_STORY at the menu.

**The 30 s floor is on the finished length** (clips + host lines): P_RUNTIME's 30-45 s. Path C's live plan no longer applies the 30 s of clips alone (P_CLIPS_S, now clips_floor=False). The defaults keep the old rule.

**Told to both directors up front** (item 2; no model call added):
- the edition's shape;
- each opener's allowed supporting ids;
- R4's room: no bridge with 0-2 supporting clips, and in a 1-2 channel edition every join is DIRECT;
- the clips' budget in seconds (lo-hi, and per slot);
- the menu shortest first, with a running total.

The corrective round's P_RUNTIME line also gives the form's clips total and that budget.

**What still binds downstream in the live run:**
- The lean builder builds a medley only with 3 channels (ruling 109).
- With 2 channels it runs its spotlight (ruling 90): one moment from the plan's clips. One per channel per ET day.
- The release render's rules are unchanged.
