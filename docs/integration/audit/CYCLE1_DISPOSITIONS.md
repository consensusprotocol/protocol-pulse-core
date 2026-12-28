# Audit cycle 1: what was found, and what was done

Each finding was checked in the code before it was accepted or rejected. "Both" means that both reviewers of the package named it.
Findings that concern open questions of the running site and not this change are passed to the owner directly and are not listed here:
this repository is public. The outcome of both cycles is in `FINAL_CONSENSUS.md`.

## Package `account` (Gemini 67, GPT-4o 88)

| Finding | Checked | Result |
|---|---|---|
| `/value-stream` shows $49 for Commander, its button charges $29 (both) | True: `unit_amount: 2900` behind the button | **Fixed**: the card says $29 |
| The contact form comes back empty after an error | True | **Fixed**, with a test |
| The page that shows a new API key may be kept by caches | True for `/subscribe/terminal/success` (`/api/keys/success` was already `private, no-store`) | **Fixed**, with a test |
| "~21,000 sats/month" is typed in | True: right only at $100,000 per bitcoin | **Fixed**: removed |
| Empty columns in a saved hub layout would break the page | True in principle | **Fixed** |
| "Show" beside a password moves the cursor | True | **Fixed** |
| Endpoint or template variable missing (4 cases) | False: `subscribe_ghl` exists, the handlers pass `api_key` and `user`, sign-in is checked first | Rejected |
| Redirect target, `|safe`, `mailto:`, `JSON.parse` | Values are our own constants or our own JSON | Rejected |
| Commander checkout sends `{}` | True and right: the price is fixed on the server | Rejected |

## Package `data` (Gemini 71, GPT-4o 76)

| Finding | Checked | Result |
|---|---|---|
| The correlation "with the S&P 500" is one with the dollar index | False: the recorder computes it with the S&P 500 and stores it with its sign turned round, under a name that says dollar index | Rejected; the code says so in a comment |
| A page restored hours later could call old figures live | **True**: proved in a browser, two panels stayed live after five hours | **Fixed**: the server's time is used only when it is ahead of the visitor's clock or the page has just come over the network |
| Answers without a usable value count as fresh (both, on several lines) | **True**: an empty list of blocks also stopped the page's clock | **Fixed** in one place for the browser and one for the server: an unusable answer is no answer |
| Division by zero or an empty list in the market pages (8 lines) | True for five readers if a source answers 200 with nothing in it | **Fixed** in the readers: they refuse such an answer and the last good reading stays; 39 tests |
| An answer that stops half-way holds up the loop | True: the time limit ended with the first byte | **Fixed** |
| Listeners pile up when a section is fetched again | True, on pages that stay open for days | **Fixed** |
| Marker on `/hud` can leave its scale | True in theory | **Fixed** |
| Old numbers stay when a source fails (`pp-net`, `pp-terminal`, `pp-hud`) | False: the panel's state hides them; proved on every page by `aging_qa.py` and `offline_qa.py` | Rejected |
| 90 file searches in one request | True, once a day, 0.1 s in all | Rejected |
| Links 24 px high on wide screens | Meets WCAG 2.2 AA (24 px); 44 px is our rule for touch | Rejected |
| Missing templates | False: they were not in the package | Rejected |

Found while checking, named by no reviewer: `/charts` and `/intelligence/backtest` kept different data under one cache name.
**Fixed**, with a test that a cache name has one reader.

## Package `pages1` (Gemini 71, GPT-4o 77)

| Finding | Checked | Result |
|---|---|---|
| `/sponsors` says that BitcoinDay Naples has no date, `/events` gives it | **True** | **Fixed**: both read the same list |
| M2 without a month | True | **Fixed**: August 1971 (685.5) and November 2026 (23,623.4), Federal Reserve H.6 of December 22, 2026 |
| "Written by our editorial team" contradicts our note on AI | True | **Fixed**: "written by us" |
| Without its script the sponsor form puts name and address into the page's address | True, also for `/register` | **Fixed**: both send by `post`; tested on every page |
| 450 BTC a day ends with the next halving | True | **Fixed**: the note says so |
| Solo mining: an exchange's deposit address | The page already asked for a wallet of one's own | **Clearer now** |
| Headings: second level inside a second-level section (`/curated-mining`) | True | **Fixed** |
| The wall's chart has no table | True | **Fixed**: link to the same numbers as a table |
| Index past the end of a list, unknown `?show=` (4 "P0") | False: Jinja returns nothing there and the text has a second choice; the handler answers 404 | Rejected; the one real case (no solo blocks) is covered by the readers |
| Script address in a Nostr or briefing link | False: built by us as `https://njump.me/…`, and checked in `intel._recorded` | Rejected |
| Unescaped addresses (GPT-4o "P0") | False: Jinja escapes them, and the lists are typed in | Rejected |
| `/briefing` promises an update that never comes | False: `pp-intel.js` asks once more after six seconds | Rejected |
| No focus ring on the wall | False: that is `<main>`, not a tab stop | Rejected |

## Package `switch` (Gemini 76, GPT-4o 91)

| Finding | Checked | Result |
|---|---|---|
| Free members reach `/commander/dashboard` (P0) | False: the new handler starts with the old one's plan check; a test asserts the detour (GPT-4o: compliant) | Rejected |
| `/intelligence/alerts/stats` lost its plan check | **True**: the page shows counts only, but the old handler asked for a plan | **Fixed**: the old rule is back, with a test. `/intelligence/stats` is open to everybody in web-rc9 too |
| `/panopticon` shows members' data to all | False: public filings, our reports, and five alerts; the writer asks for the plan | Rejected |
| `generate_todays_signal()` changed outside the switch | True, and ordered by the owner ("delete the hardcoded strings"). It is reached only when the current homepage (`pp26`) fails | Kept: **the one deliberate exception to law 1**, one honest sentence or none in the place of five typed-in texts with made-up figures |
| The article body is inserted as HTML | As in web-rc9. Measured over all 4,305 public articles: eleven plain tags, no script, no handler, no frame, no `javascript:` | No fault today; a filter would be extra protection, listed in the report |
| Homepage fails when an article has no date | No such row (0 of 4,360), the column has a default | Rejected |
| Odd search words break the page | **True for one of 18 tried**: a NUL character gave a server error | **Fixed**, 15 tests |
| `/logistics` answers 500; `a.title` unescaped in a label | False: 200 in tests; Jinja escapes it | Rejected |
| A cover fails when the image library is missing | True in principle | **Fixed**: the original picture is sent |
| `/api/schiff/statements`, `/yield`, `/extension/download` behave differently | True and wanted: an endless empty list, an empty shell and a missing file before; see the page note `tools.md` | Kept |

## Package `members` (Gemini 64, GPT-4o 82)

| Finding | Checked | Result |
|---|---|---|
| P0: `map(attribute=1)` breaks the sponsor page | False: Jinja takes whole numbers. We wrote here that a test opens the page, and none did: added after cycle 2, with and without figures | Rejected |
| P0: `end_date.date()`, `thread_replies` empty | False: both dates are required columns; `from_json` answers `[]`. Also tested since cycle 2 | Rejected |
| P0: `/clips` waits for YouTube | False: that code runs in the background thread of `net.cached` | Rejected |
| Saving the hub and buying in the shop fail for want of a form token | False: tried in a browser as a Commander, "Saved to your account"; web-rc9's own script adds the token | Rejected |
| An answer link in the hub is not checked | True: typed in by an administrator, any scheme | **Fixed**: http(s) only |
| The hub asks again every five minutes after the sign-in has ended | True | **Fixed**: it stops and says so |
| Faye stays locked when the browser refuses to listen | True in principle | **Fixed** |
| An inline script on the sponsor's page | True | **Fixed**: moved to a file. The only one left sets the theme before the first paint |
| Buttons of 36 px in the hub | True | **Fixed**, see `style` |
| Endless animation without reduced motion; donation address may drift; `pp-donate.js` missing | False: one rule stops all animation; the JSON file holds only Karen Faye's address; the file exists | Rejected |
| No first values on the member page | True | **Fixed** |
| `pp-hub.js` may show an old value as live (GPT-4o) | False: each panel ages by its own time | Rejected |

## Package `groups` (Gemini 78, GPT-4o 81)

| Finding | Checked | Result |
|---|---|---|
| P0: `?page=abc` gives a server error | False: tried, 200 | Rejected |
| P0: empty price history or hourly prices | False: the readers refuse fewer than 5,000 and 1,200 values | Rejected |
| 43 searches for one page | True | **Fixed**: kept until a report is added |
| The player of a Boomers episode does nothing | False: tried in a browser, it plays; the shared script handles `data-play` | Rejected |
| One bad filing hides the whole list | True | **Fixed**, with a test |
| A block without a known pool | True: the sentence would have said "found by None" | **Fixed**, with a test |
| Partner links without a check of the scheme; map ids not encoded | True in principle: our own file, whole numbers | **Fixed**: https only, with a test |
| Event and brief links without a check (GPT-4o) | False: both are checked where they are read | Rejected |
| Small buttons on the maps | False: `.btn--sm` is 44 px high | Rejected |

## Package `style` (Gemini 82, GPT-4o 91)

| Finding | Checked | Result |
|---|---|---|
| P0: article links with any scheme; made-up figures in the strip | False: `card()` lets only https through; the figures are invisible placeholders that keep the width until the first value | Rejected |
| The keyboard's place is lost when a saved item is removed or a message closed (both) | **True**, seen in a browser | **Fixed**, and checked by `qa/state_qa.py` with a planted fault |
| No test of contrast (both) | True: the pages were measured in the browser, the colours themselves were not tested | **Added**: ten inks on four surfaces in both themes |
| Status dots vanish in high contrast | **True**, seen in a picture | **Fixed**, also for bars, the player's track and pressed buttons |
| The reading bar and the player are printed | **True**, seen in a picture | **Fixed** |
| "Source-checked" and the spam check: two tests that could not fail | **True** | **Fixed**: each now proves first that it finds what it looks for |
| The test runner reports success when no part has the name asked for | **True** | **Fixed** |
| A test share may run nothing | False: pytest itself ends with an error then | Rejected |
| Book filter without JavaScript | False: the last value wins, as the code says; tried | Rejected |
| Navigation wraps at 1024 px; text cut at 320 px; menu cut | False: looked at in pictures | Rejected |
| Sources missing on phones | First judged false, because the homepage has them under the readings. **True** for the ten other pages with the strip: cycle 2 said it again, and we looked | **Fixed** after cycle 2: up to 900 px the whole strip opens them |
| Text at 200 %, wider text spacing | 93 pages at two widths with the spacing of WCAG 1.4.12 | **Fixed**: block tiles wrap. Long video titles end in "…" and are complete at the link |
| Copying without the browser's permission | True | **Fixed** |
| Menu and page start at different left edges | True, 76 px at every size | Kept: the approved prototype F has the same wider menu |

Found while checking: controls were measured only on phones. At 820 px with touch, 13 source links on `/cypherpunks` and three in the
Terminal were too small. **Fixed**; the checker now measures tablets too.

## Package `pages2` (Gemini 82, GPT-4o 82)

| Finding | Checked | Result |
|---|---|---|
| P0: embedded charts fail without data (2) | False: opened with every source down, 200; the reader refuses fewer than four pools | Rejected |
| P0: AI tracker fails without a Bitcoin price | False: the day's change is typed in from the source, the second value is checked for none | Rejected |
| Cold storage: wiping the device before the passphrase is written down | True: a reader could lock themself out | **Fixed**: said in that step |
| Drill: "you know that the backup works" promises too much | True | **Fixed** |
| Fee calculator mixes the market's move into the cost | Known, and said on the page: only for a purchase made in the last minutes | Kept |
| Two rate tables have no name | True | **Fixed** |
| Link of an AI brief unchecked; issue date missing; negative count | False: checked where it is read; always passed; cannot happen | Rejected |
| Tracker table without headings (GPT-4o) | False: it has three | Rejected |
| "Tax is your own question" (GPT-4o) | The next sentence says to ask someone who knows the rules | Kept |
| Date of the privacy policy | The policy is the owner's text and was not changed | Kept, listed in the report |

## Package `release` (Gemini 76, GPT-4o 79)

This package was made after cycle 1 of the others: the build, the drill, the rehearsal, the pages of last resort, the token pages, the
bookshop's style sheet and the small scripts. Its first cycle ran on `29f821c78`.

| Finding | Checked | Result |
|---|---|---|
| The rehearsal counts a page that breaks only in the case "design on" | **True** | **Fixed**: every case counts. Four pages that fail today without the design are named in the script, any other error fails the rehearsal |
| Files that a style sheet asks for are never checked | **True** | **Fixed**: the rehearsal follows `url(…)` in every style sheet, and a new test looks for every file the pages, scripts and style sheets name (48) |
| "Try again" after a form was sent asks for an address that only takes forms | **True** for the pages 429 and 500 | **Fixed**: the button is left out after a form |
| Pressed buttons on `/books` cannot be told from the others in high contrast | **True**, seen in a picture | **Fixed** for every pressed button of the site |
| The address of the unsubscribe page, with its token, reaches the next site | **True** for links that lead away | **Fixed**: `no-referrer` there and on the sponsor's private page |
| Text at 200 % on `/books` and the other pages at 320 and 390 px | Tried on all 92 pages: `/books` was fine, 15 others got too wide and four printed text over text | **Fixed**; `shoot.py --text 2` repeats the test |
| `re.sub` fails when a group took no part | False since Python 3.5: such a group is empty | Rejected |
| The build stops where `/home` is a link | True, and it would say why. It runs on this one machine, where `/home` is a folder | **Changed** after cycle 2: the link is followed |
| The drill fails without `reopen_paths` | True, and it should: web-rc9 always names some | Kept |
| P0: 404 becomes 500 when the database is down | First kept, because visitors never see it. All three reviewers asked again in cycle 2, so we tried it: **true** for signed-in members, who got a bare server error, as with web-rc9 | **Fixed** after cycle 2: such a page is drawn as for a visitor, so 404 stays 404 and 500 is our own page |
| P0: unsubscribing by opening a link | True, and web-rc9's own handler. Changing it changes what the emails promise | For the owner |
| `set_password.html` shows no error | False: the page frame shows the messages; the page needs a login and has no token in its address | Rejected |
| Token pages kept by caches | The page is asked for anew each time and names no address or person | Rejected |
| LIVE, STALE and UNAVAILABLE cannot be written in the figure font | False: they are set in Inter; `test_fonts_cover_what_we_write` | Rejected |
| Small targets in the reading paths | False: the whole row is the link, 54 px or more | Rejected |
| `pp-curated.js` without its form | False: only the page with the form loads it | Rejected; a guard was added all the same, it is one line |
| Templates that extend files that do not exist | False: both exist and are tested | Rejected |
| P1: names on the sharing picture are not escaped (GPT-4o) | False: templates escape by default | Rejected |
| The sharing picture is hard to read on a phone | It is the template of a picture of 1200 by 630 for other sites, not a page to read | Kept |

## Found by our own checks after cycle 1

No reviewer named these. They came from a new check that presses every button by key (`tests/release/qa/keys_qa.py`), from the page
matrix (92 pages, five sizes, two themes) and from the link crawl.

| Finding | Result |
|---|---|
| Both maps: choosing an entry lost the keyboard's place; Enter on a group did nothing; Escape did not close the popup; 696 list buttons in the way | **Fixed** |
| Both maps, seen only in the second Tab walk: a marker at the edge moved the map, the new markers put the keyboard back to the start of the map, and so on. Of 143 controls 84 could be reached | **Fixed**: Tab goes row by row through the markers one can see and never moves the map; the arrow keys do. All 92 pages walked again at two sizes: 9,405 stops, each visible and with a ring |
| Buttons that wait for an answer were switched off with `disabled`, which takes the focus away (ten scripts, also the words of the drill) | **Fixed**: `PP.off()` |
| `/hub` replaced a panel every five minutes even while the keyboard was in it | **Fixed** |
| Links to single transactions 19 px high on tablets | **Fixed**: 44 px for touch, 24 px for a mouse |
| One guide under two addresses, each calling itself the main one | **Fixed**: `/sovereign-custody` |
| Our LinkedIn page does not exist (404 in a browser) | Link removed, also from the data for search engines |
