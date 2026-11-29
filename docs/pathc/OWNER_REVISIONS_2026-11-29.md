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
