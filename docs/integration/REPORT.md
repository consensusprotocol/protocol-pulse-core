# F500 website: report (draft)

*27 Dec 2026, end of Phase 4; release commands and gates updated on 29 Dec. Nothing is live. Production was only read. Phase 6 of the brief completes this page after the cutover.*

## In short

**web-rc10 is built, tested and packed.** It is one release with two parts: web-rc9, the reviewed security release that never went live, and the new design for every public page. The design has one switch, `PP_FEATURE_DESIGN_F`, and is installed switched off.

**It cannot go live yet.** Eight gates are open (section 6). On 29 Dec PBX chose the full procedure with all eight. The next steps are GPT 2's acceptance of the exact files and PBX's signing key.

| Item | Value |
|---|---|
| Commit of the released code | `689054e2b` on `website-integration` |
| Release folder on Ultron | `/home/ultron/pp_f500_rc10_r4_20261229`; tests and pictures of 27 Dec in `/home/ultron/pp_f500_rc10_20261227` |
| Freeze list | `1cc218df8942930451595549098cff5edc15b1132e054ec34dab7684e4983a9b` |
| Release commands, revision 4.1, sealed list | `24855e1bbf5765ca838d50b5c8b72f7a8cebd235cc2c5d513d8b98c54cb7c492` |
| Both lists in one | `43ba847af3dfd4d8e5b63b5ed2424f4e8f7807e09520d605853d4abcf2790e12` |
| How to go live and back | `CUTOVER_RUNBOOK.md` |
| All measurements | `15_SITE_QA.md` |

## 1. What was built

- **One design for the whole public site.** Dark and light, the new logo, one navigation, a tab bar on phones. Rules for new pages: `DESIGN_SYSTEM.md`.
- **Every public page rebuilt:** homepage, news, articles, search, Terminal, charts and other data pages, media, books, plans and member pages, culture, maps and tools, contact, sign-in, error pages. No page only got a new frame. Admin pages are unchanged.
- **Honest numbers.** Every live figure names its source and time, and is LIVE, STALE or UNAVAILABLE. Typed-in, random and sample values are gone from the new pages.
- **No paid model on a page view.** A test opens the pages and fails if one is called. Models run only when somebody asks for it, as in web-rc9: the question box on the dashboard, Faye, and one button on Panopticon.
- **25 old addresses lead on again,** among them `/news` (`pages/old-addresses.md`).
- **Tools to keep it that way:** 631 tests, ten page checkers, build, drill and rehearsal scripts.

Since web-rc9 the site itself changed in 199 files, with 11,671 lines added and 29 removed. The old pages are still there, untouched, for the switch.

## 2. What web-rc9 is

web-rc9 is the security release of 22 December: 65 files, 359 tests of its own. GPT 2 cleared the program. It has not gone live because of open steps around the release, not because of faults in the site.

This branch starts from its exact files. One is left out because it must never be public: the private Library Pulse sample. The release takes that file from web-rc9's own package. Details: `16_RECONCILIATION.md`.

## 3. What changes, and when

| Step | What visitors see | Way back |
|---|---|---|
| Install, design off | The site as in web-rc9. Its homepage has a shelf of books. 25 old addresses work | Recovery release web-rc10-r1 |
| Design on | The new design on every public page | Switch off: one command, one restart, security fixes stay |

Each step restarts the site once. In the rehearsals it answered again after 22 to 28 seconds.

**What gets better for a visitor on a phone** (live site today against the new design):

| Page | Today | New |
|---|---|---|
| News | 8.1 MB | 0.45 MB |
| Media | 22.9 MB | 0.41 MB |
| An article | 944 KB | 178 KB |
| Terminal | 750 KB, and it jumps while loading | 167 KB, steady |
| Homepage | 347 KB | 340 KB |

The homepage is not lighter than today's. The 3.5 MB of the brief were measured on 24 November, and that page has been replaced since.

## 4. Tests

| Check | Result |
|---|---|
| web-rc9's tests and the design's tests, design off | 990 of 990 |
| The same, design on | 974. The other 16 look for the old pages (list in `15_SITE_QA.md`, section 7) |
| Drills with the release tool | 103 of 103 |
| Rehearsal on copies of production's files | 28 of 28 |
| Release commands of 27 Dec: tests, interruption drill, drill with the real app | 182 of 182, 380 of 380, 32 of 32 |
| Release commands, revision 4.1, without a signing key: tests, drill with the real app | 188 of 189, and the last one refuses as it must; 32 of 32 |
| The same with a throwaway key, on copies | 189 tests and 32 of 32; trial of the signer script 44 of 44 |
| Homepage criteria | 47 of 47 |
| 91 pages, five sizes, two themes | 910 loads, 0 findings |

## 5. Independent review

Gemini, GPT-4o and Grok read the real code in nine packages, in two cycles. Gemini and GPT-4o then read everything that changed later, up to the released commit.

- **Every finding was tried** in the code, a test or a browser. What proved true was fixed. What proved false is listed with the reason.
- **The reviewers did not simply say yes.** Gemini and Grok named conditions for most packages, and GPT-4o said no to most. All three said no to the package with sign-in and plans, whose open points are in web-rc9's own handlers. Each condition and its outcome is in `audit/FINAL_CONSENSUS.md`.
- **Findings about web-rc9's own handlers** go to the owner directly. This work may not change them.
- Grok read cycle 2 only, because of its daily limit.

**Changed after cycle 2,** and read in the last look: the homepage list grew to 15 reports; charts offer only the ranges their data fills; dates follow New York; parts that arrive late no longer move a page; the network strip stays on one line; large text and spoken names were repaired; reading times come from the server.

## 6. Open gates

The same eight as for web-rc9. A review by somebody other than the author (29 Dec) accepted the application files and asked for changes in the release commands and the runbook. Revision 4 made them. The same review accepted it and asked for three corrections of text, which are in revision 4.1. GPT 2 has not ruled yet.

| # | Gate | Who |
|---|---|---|
| 1 | Accept the exact files, pins and runbook | GPT 2 |
| 2 | Accept who handles an outage and who reads the alerts (runbook, section 6); decide about the every-minute start job | GPT 2 and PBX |
| 3 | Decide where the Hub check runs and who signs it. The PC is not confirmed | GPT 2 and PBX |
| 4 | Create the signing key, enter it with `set_signer_pin.py`, review the new digests | PBX, operator, reviewer |
| 5 | Test the Hub check on the Windows PC | PBX and operator |
| 6 | Install the guard files | operator |
| 7 | Pass the live Hub check on the site as it is today | PBX and operator |
| 8 | Authorize the release | PBX |

## 7. How to go live, and how to go back

The runbook has the exact commands. In words:

1. **Preflight.** Checks that only read: files, production, the right moment, disk space.
2. **Install** with everything off: `$T run install_off`. Then check the site from outside.
3. **Design on:** `$T run forward`. Open the pages with slow sources once, then check again.
4. **Something is wrong:** `$T run back` turns the design off and keeps the security fixes.
5. **Still wrong with the design off:** `$T run enter_recovery` brings six old pages back in their earlier form.

Every step needs PBX's signed approval and two Hub checks signed by PBX, one before and one after. Going back to the original code is forbidden, because it would remove the security fixes.

## 8. Exceptions and differences

**With the design off, the site is web-rc9, with two exceptions.** Both were ordered:
- The old addresses lead on in both states. That includes `/newsletter`, which leads to the sign-up form.
- `generate_todays_signal()` no longer has typed-in numbers.

**Differences from the brief**

| Brief | Done instead | Why |
|---|---|---|
| Replace `base.html` and `index.html` | New templates beside them, in `templates/f/` | The switch needs the old ones, and admin pages use `base.html` |
| `git merge` and a hand-started server at cutover | The reviewed release tool and the service | Production has live files that git does not know; a hand start would leave out the gateway |
| Four files in the snapshot | All 28 changed or new live files | The others were in no commit either |
| Raw replies of the audit in the repository | Only their checksums | Some discuss web-rc9's own handlers, and this repository is public |
| `regression_test.sh` | Not run | It tests the video pipeline |

## 9. Known gaps

- **Small cosmetic points:** twelve, listed in `15_SITE_QA.md`, section 9.
- **Two findings of the review** (coordination record 0070) are the same in production today and ship unchanged. PBX decided to fix them in the next small release.
- **The podcast refresh** slows the site for about 5 minutes every half hour, as it does today. The runbook works around it; the repair is proposed for the next small release.
- **Never tried:** Safari and real phones, a real payment, real email, a screen reader, load.
- **The homepage has no lead story at the moment.** The newest article is from 16 December. Until a new one passes the checks, the homepage shows "The network, right now".
- **Typed-in tables need care:** consumer prices and house prices once a year, event dates when they change.
- **Pulse Check** shows its fallback until an episode passes the three gates.

## 10. Questions for the owner

1. Should the library (`/books`) appear in search engines? Today it is closed to them.
2. Sovereign costs $199 on one page and $210 on another. Which is right?
3. The card on `/value-stream` now says $29, like its checkout. Is that right?
4. Is `ProtocolPulseHQ` the right X account? The footer linked another one.
5. Does the company have a LinkedIn page? The linked one does not exist, so the link is gone.
6. What is the right Spotify link for The Bitcoin Boomers? The old one leads nowhere.
7. Should articles have a feed? Old feed addresses now lead to the news page.
8. Please read `/philosophy` once. It speaks in your name.
9. The privacy policy (February 2026) does not mention the map pictures and town search from OpenStreetMap. Please have it updated.

More questions, with the wording of the old pages, are in the page notes on Ultron (`pages/README.md`).
