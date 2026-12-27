# Audit cycle 1: what was found, and what was done

Each finding was checked in the code before it was accepted or rejected. "Both" means that both reviewers of the package named it.
Findings that concern open questions of the running site and not this change are passed to the owner directly and are not listed here:
this repository is public. Raw replies: the folder of each package.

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
