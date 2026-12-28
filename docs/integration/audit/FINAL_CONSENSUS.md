# Final consensus of the code review (two cycles, and a last look at the final commit)

Reviewed: the real code of the new design on top of web-rc9, in nine packages. Reviewers: Gemini 2.5 Pro, GPT-4o and Grok.
Result: **every finding that proved true is fixed or listed here with the reason why it stays.** One group of findings concerns
handlers of web-rc9 that this work may not touch; those went to the owner directly, because this repository is public.

## How findings were judged

Three models that agree can still be wrong, and one alone can be right. So the number of votes decided what was checked first, not what
was changed. Each claim was tried in the code, in a test or in a browser. A true claim was fixed even if only one model made it. A false
one was not "fixed" even if all three made it. `CYCLE1_DISPOSITIONS.md` has the full list for each package.

## Scores

| Package | Cycle 1: Gemini / GPT-4o | Cycle 2: Gemini / GPT-4o / Grok | Release? Gemini / GPT-4o / Grok |
|---|---|---|---|
| `switch` (flag, handlers, reading pages) | 76 / 91 | 92 / 72 / 83 | conditions / no / conditions |
| `data` (readings, charts, market pages) | 71 / 76 | 90 / no total / 78 | conditions / no / conditions |
| `account` (sign-in, plans, keys, contact) | 67 / 88 | 82 / 84 / 71 | no / no / no |
| `members` (hub, shop, sponsors) | 64 / 82 | 88 / 68 / 78 | conditions / no / conditions |
| `groups` (intelligence, tools, maps) | 78 / 81 | 89 / no total / 82 | conditions / conditions / conditions |
| `style` (style sheets, shared script, tests) | 82 / 91 | 85 / 80 / 88 | conditions / no / conditions |
| `pages1` (page templates, first half) | 71 / 77 | 91 / 72 / 86 | conditions / no / yes |
| `pages2` (page templates, second half) | 82 / 82 | 89 / 81 / 87 | conditions / no / conditions |
| `release` (build, drill, rehearsal, error pages) | 76 / 79 | 84 / 78 / 80 | conditions / no / conditions |

In the two cycles the models read commits `29f821c78` and `0ab6a2d1d`. What changed after that was read once more by two of them, up to
the final commit. See "The last look" below.

## Conditions the reviewers set, and what became of them

| Condition | Named by | Checked | State |
|---|---|---|---|
| Homepage must survive an article without a date | all three | True in principle, no such row today | **Fixed** |
| Mood page: division by zero with unknown words | Gemini | True | **Fixed**, test added |
| Three ways to pay for Commander, only one of which names plan and account | Gemini | True, and more than a detail: see the page note `plans.md` | **Fixed**: one way |
| Empty amounts in a campaign filing (FEC) | Gemini | True | **Fixed** |
| Error pages while the database is down | all three | True for signed-in members | **Fixed**, test added |
| Unsubscribe page and sponsor's page: address must not travel | Gemini, GPT-4o | True | **Fixed**, tests added |
| Sources of the figures on phones | Gemini, Grok | True on ten pages | **Fixed** |
| High contrast: placeholders and dots | Gemini | True, seen in pictures | **Fixed** |
| Recovery drill counts "Step 1 of 3" twice | all three | True | **Fixed** |
| Links in the cold-storage guide on wide touch screens | Gemini, Grok | True | **Fixed** |
| Mobile menu: a safer test of what is visible | Grok | Works today; the new test is more direct | **Changed** |
| `generate_todays_signal()` changes the site with the switch off | all three | True, ordered by the owner | Kept; the one exception to law 1, named in the report |
| 25 old addresses lead on, with the switch off too | Gemini | True, ordered by the operator (`pages/old-addresses.md`) | Kept |
| Sponsor's page and drafts page: missing data | Gemini, Grok | False: both pages open with empty and broken data | Two tests added, because our first note claimed one that did not exist |
| Correlation "with the S&P 500" is made up | all three | False: `signal_data_fetcher.py` computes it with the S&P 500's daily changes and stores it with its sign turned round under a name that says dollar index | Kept, comment in the code |
| `/briefing/archive?page=abc` fails | Gemini, Grok | False: 200, also for an empty and a huge number | None |
| A block of an unknown pool stops the briefing | Gemini, Grok | False: the reader always fills in a name; test | None |
| Welcome page uses an undefined `user` | Grok | False: the handler passes it; opened in a browser | None |
| Hub and shop send no form token | all three | False: web-rc9's own script adds it; seen in a browser | None |
| Hub must stop asking after the sign-in ends | Grok | Watched in a browser: one more question, then "You are signed out", then none in 40 minutes | None |
| Market strip is never filled | Gemini | False: `pp-net.js` fills it on eleven pages; checked on each | None |
| Book categories without JavaScript | Gemini, and the tool's summary | False: all seven pressed in a browser without scripts; each shows its own number of books | None |
| Marker on `/hud` leaves its scale; correlation of constant data; empty price list | Grok, Gemini | False: clamped, caught, and refused in the reader | None |
| Division by zero in the mining and money pages | Gemini | False: the readers refuse a zero | None |
| Unescaped text and addresses | GPT-4o | False: templates escape by default; outside links are checked where they are read | None |
| `/intelligence-v2` is a "staging address" | Gemini | False: it is that page's public address (law 11) | None |
| Label on the wall page points to nothing | GPT-4o, Grok | False; every label on 92 pages checked | A test now looks at all of them |
| 44 px for mouse users too | Gemini, Grok | WCAG 2.2 AA asks for 24 px; ours are 24 with a mouse and 44 by touch | Kept |
| Old figures live again after "back" or a restored tab | Gemini, Grok | False now: tried with a page restored five hours later (`state_qa.py`) | None |
| `mailto:` address for the Sovereign plan | Gemini, Grok | Law 5 is about addresses from data. This one is typed in, and that plan is sold by email | Kept |
| Filter for the HTML of stored articles | all three | All 4,305 public articles hold eleven plain tags | Offered to the owner as extra protection |
| Size of the blockchain, date of the privacy text, thanks after a donation | one or two each | Source and date are on the page; legal text belongs to the owner; the thanks claim no payment | Kept |

## The last look: everything changed after cycle 2

Gemini and GPT-4o read every later change to the program, the pages, the scripts and the styles, together with the files most affected.
Grok did not take part, because its day limit was used up.

| Package | Changes read | Gemini | GPT-4o |
|---|---|---|---|
| `late1` (Python and scripts) | `29f821c78` to `385a01c32` | 77 | 82 |
| `late2` (pages and styles) | `29f821c78` to `385a01c32` | 76 | 90 |
| `late3` (all four) | `385a01c32` to `689054e2b`, the released code | 76 | 89 |

**`late1` and `late2`.** One claim was right: the button "All" on `/charts` had a spoken name that did not begin with the word it shows. We
found the same fault on `/terminal` and in five links on `/events`, fixed all of them, and a test now reads the spoken names on every page.
The other claims were checked and did not hold.

**`late3`.** No fault to repair. GPT-4o named none that it called serious. Gemini named these:

| Claim | Checked | Result |
|---|---|---|
| `/panopticon` answers 500 when a reading has no time | Code | False: a reading gets its time where it is stored, so none exists without one |
| A second network strip on `/live` keeps its placeholder numbers | Browser | False: the page has one, and it is filled |
| Three placeholders on `/terminal` are never replaced | Browser, code | False: `pp-terminal.js`, which was not in the package, fills them. Four seconds after loading, 18 pages hold no placeholder |
| `/sentiment` can hide a good value because the chart is missing | Code | False: value and chart come from the same reading |
| The price in the embedded chart can stay hidden for good | Code | False: the script judges that box like every other panel |
| The time of the last check leaves the strip on narrow desktop windows | Measured | True, and meant so: number and state of each reading come first. Known and deferred, see `15_SITE_QA.md` |
| Without scripts, the word LIVE is not shown | Code | True, and meant so: without scripts nothing can judge whether a reading is still fresh. The time of the reading is shown |
| A screen reader can meet placeholder text before the numbers arrive | Code | True, for about a second. Known and deferred |
| `read()` fails on a text or an empty limit | All call sites | No page passes one |

## What the reviewers missed and we found

A cache name shared by two pages, buttons that lose the keyboard's place, maps that the Tab key could not leave, text at double size printed over other text, year labels that
touch on charts at 320 px, an address published under two names, `/charts/embed` and tablets with small targets. See the last section
of `CYCLE1_DISPOSITIONS.md`.

## Limits of this review

- Grok took part in cycle 2 only. Production's gateway allows $1.00 a day for it, and we kept to that: `grok-3-latest` read six packages,
  the smaller `grok-3-mini` read `style`, `pages1` and `pages2`. This spend, $0.94, is not in production's own count.
- GPT-4o repeated many findings of cycle 1 without looking at the changes. Its "no" is therefore weaker than it looks.
- Not in any package: `core/app.py` as a whole (its changes are), `price_history.json`, the icons, our checking tools, vendored
  libraries, fonts and pictures.
- The audit tool also writes a summary with a fourth model that sees only the replies, not the code. It was used as a cross-check. It
  repeats false findings ("Gemini is correct" about the book categories). Its step that picks a winning design was left out: there is
  one design.
- Tokens, all three rounds: Gemini 1.15 million in and 0.69 million out, GPT-4o 1.01 million in and 0.02 million out.

## Raw replies

The replies, summaries and package lists stay out of this public repository, because some of them discuss web-rc9's own handlers.
They lie beside this file in `raw/` (kept out of git) on the machine that made them, and in the release folder that
`CUTOVER_RUNBOOK.md` names. `RAW_DIGESTS.txt` lists each file with its SHA-256.
