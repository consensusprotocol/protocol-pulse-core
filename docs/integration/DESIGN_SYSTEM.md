# How to build a page in the new design

The design is switched on with `PP_FEATURE_DESIGN_F=1`. With it on, Flask looks for a template in `templates/f/` first and in
`templates/` second, so `templates/f/about.html` replaces `templates/about.html` and nothing else changes. Admin pages are not in
`templates/f/` and keep their old look.

## Files

| File | What it holds |
|---|---|
| `templates/f/_shell.html` | Header, menu, phone tab bar, footer, head tags. Every public page extends it. |
| `templates/f/_bare.html` | For pages that must work without the database or a session (429, 500, offline). |
| `templates/f/_macros.html` | `icon, head, ev, save, img, row, row_text, card, pages, newsletter, records` |
| `static/css/pp-system.css` | Tokens, header, buttons, fields, data states. Loaded everywhere. |
| `static/css/pp-pages.css` | Styles for pages built on `_shell.html`. |
| `static/js/pp-system.js` | Theme, menu, data states, saved items, newsletter form, click-to-load video. Global `PP`. |
| `static/js/pp-chart.js` | The one chart script (see Charts). Load it before the page's own script. |
| `core/design_f/` | Python side. `@features.design('module.function')` on a route sends it to `design_f/module.py` when the design is on. |

Page-only CSS goes in a `<style>` inside `{% block head %}`.

## Colour, type, layout

- Colours only through tokens: `--bg --surface --surface-2 --line --line-strong --text --text-2 --text-3 --accent` (orange text)
  `--mark` (orange lines and fills) `--button --on-accent --live --live-text --caution --negative --data-line`; translucent:
  `rgb(var(--c-mark) / .12)`. Never a raw hex value, never blue, cyan, purple or the old red. A canvas cannot read `var()`: read the
  value with `getComputedStyle`, and redraw on the `pp:theme` event, or keep the page dark with
  `{% block theme_scope %} data-theme="dark"{% endblock %}`.
- Text on an orange, green or red fill is `--on-accent` (dark), never white.
- `--display` (Space Grotesk 600) for titles, never under 17px. `--font` (Inter) for everything else. `--mono` only for figures,
  addresses and code. `--serif` (Fraunces) only in the Sovereign Library.
- Sentence case. Small capitals labels only where a panel needs one. No glow, no gradient text, no endless animation.
- Widths of text are in `em`, never in `ch`: a `ch` changes when the web font arrives, lines break anew and the page jumps.
- What arrives later keeps its place from the start: the spam check, a list that is still loading, a line that gets its number from the live price. Nothing
  that a reader looks at moves by itself. `shoot.py --scroll` reads the page to its end and finds such jumps. An empty place holds a text of
  the real length with the class `sk` ("000,000", not a blank); `set()` in `pp-net.js` and each page's own script remove the class with the first value.
- A row that is exactly as wide as its place breaks differently before and after the font arrives. Give it air, or a line of its own.
- The network strip is one row (45 px) on every window above 900 px. What does not fit is left out in a fixed order: the time of the last
  check first, below 1200 px the difficulty adjustment, below 980 px the hashrate.
- The cells of a grid draw their own lines (`box-shadow`). A grid whose painted background shows through as lines leaves a colored block where
  its last row is not full.
- A style sheet inside a template must not contain `{#`, as in `@media(...){#id`: for Jinja that opens a comment, and the page fails. Write a
  space or use another selector. A test looks for it.
- Two columns side by side end at about the same height. What is much shorter goes below, over the full width.
- A layout that fills the window (`/wall`) takes its sizes from the smaller of width and height, and is checked in low windows (1366 x 650).
- One `h1`. Do not skip heading levels. Tap targets are at least 44px on phones. Body text at least 16px on phones, nothing under 11px.
- Useful classes: `.phead .ph1 .lede`, `.sec` + `head()`, `.btn --primary --ghost --wide`, `.field .input`, `.fcard`, `.cols2 .aside .links`,
  `.agrid .acard`, `.note`, `.empty`, `.narrow`, `.prose`, `.flash`.
- Icons: `{{ m.icon('search') }}`; the drawings are in `_icons.html`.

## Numbers must be honest

1. Every number on a page has a source: a public API, our database, or a dated reference. No `Math.random()`, no invented default
   (`|| 21000`), no figure typed into the page as if it were measured.
2. A live panel says which of three states it is in: **LIVE** (read recently), **STALE** (an old reading, dimmed and dated) or
   **UNAVAILABLE** (no reading: the space stays empty). Use
   `PP.panel(element, readAt, maxAgeMs)` after every read. `readAt` is when the value was read at the source (ms, seconds or ISO), `0` when
   there is nothing real. In the panel, `[data-chip]` shows the word, `[data-read]` the time. Price, blocks, fees, difficulty, hashrate and
   mempool come from the shared engine: `PP.start([...])`, `[data-state="price"]`, `[data-age="price"]`.
3. If an API answers with fallback or sample values, the panel is not live. Read the service behind the API to find out.
4. Something computed says so ("estimate", "our model"), with the formula in one line.
5. Claims about us (audience, uptime, counts, quotes from customers) stay only if our own records show them. Otherwise take them off the
   page and list them in the page report.
6. Times are Eastern Time and say `ET`. So are days: from 19:00 ET on it is already tomorrow in UTC. `|dayname` gives the day in New York of
   a moment and leaves a plain day alone; `pp_today()` is today. Where a source counts its days in UTC, the page says so.
7. A figure worked out from a live reading (a share, a countdown, a price in sats) clears itself when the state of that reading is
   `unavailable`. `PP.on` only calls back after a reading; ask `PP.state(...)` on `PP.tick` as well. `aging_qa.py` finds what you missed.
8. `data-state` and `data-panel` belong to the engine. Use another name for a page's own states.
9. Data that is slow or rarely changes: `net.cached(key, read, every, keep)` in Python. It never waits, reads in the background, keeps the
   last value on disk and returns its time. Give `keep` a value after which showing nothing is better.
10. Messages that older server code puts on a page (`flash`) go through `{{ message|said }}`; reword them in `_SAY` in `filters.py`.
11. A source that answers 200 without a usable value has not answered. A reader in Python says what it needs with `net.need(condition)`,
    so the last good reading stays; the readings of the first paint are checked in `net._USABLE`, those of the browser by `ok` in `DEFS`
    (`pp-system.js`).
12. One name in `net.cached` belongs to one reader. Two readers under one name give each other's data to the pages.
13. A figure made of several readings names them all, `data-state="hash price"`: the worst one decides its state.
14. A tile never says LIVE or STALE while its value is empty or "n/a". If the page cannot work a figure out, it is a plain tile without a
    dot that says "Not available right now." `shoot.py` reports the others as `hollow`. This shows on the first visit after a start.
15. A callback given to `PP.on` or `PP.tick` returns `PP.GONE` when its element has left the page, and is then forgotten.
16. A control offers only what the data can fill: no button for a year while one month is there.
17. The server writes the state and time of a reading in the same words as the script: `m.read(at, max)` for the text, `m.panel(at, max)` for the
    panel (`i.phead`, `i.panel`, `i.chip` on the intelligence pages). The script then finds what it would write, and nothing moves. A panel
    without a reading gets `data-none` and says "not available" before any script has run.

## Charts

`<figure data-chart="ID">` with a `.ch__plot`, and `<script type="application/json" id="ID">` with its points and options; the comment
at the top of `pp-chart.js` lists both. `PP.charts()` draws all of them again after new data. `[data-ranges="ID"]` holds the range
buttons, `[data-stats="ID"]` the figures for the chosen range. Each chart has a name, a table or
text with the same facts, a tooltip by mouse, finger and arrow keys, and at most three series, each labelled at its end. Labels on the time axis
keep their distance: at 320 px some are left out. A chart shows no day that has not begun in New York.

## The keyboard's place

A control that is pressed must never leave the keyboard on nothing: a screen reader then starts again at the top of the page.

- A button that waits for an answer is switched off with `PP.off(button, true)`, not with `disabled`, which takes the focus away.
- When a pressed control disappears or its list is drawn anew, the script says where the focus goes: the next one of its kind, what was
  opened, or the start of the content.
- What opens over the page closes with Escape and gives the focus back to the button that opened it. That includes the sources of the
  network strip: up to 900 px the whole strip is their button.
- A page that reads itself again leaves the part alone in which the keyboard is.
- Long lists show 40 entries and a "Show all" button. A map marker that the list beside it also names is no tab stop of its own.
- The spoken name of a control begins with the words it shows: "All, whole history", not "Show the whole history". People who speak to their
  device say what they see. A test reads the names on every page.
- Tab leaves a map after its last button. A map must not hold the key.
- `keys_qa.py` presses every button on a page by key and finds what breaks these rules, and buttons that do nothing.

## Large text

Phones let people double the size of all text. `shoot.py --text 2` does that and reports a page that gets wider than the screen and text
printed over other text. Whole items wrap to the next line (`flex-wrap`, `min-width:min-content`); numbers do not break.

## High contrast and paper

In forced colours backgrounds vanish: a coloured dot, bar or track that carries meaning needs `forced-color-adjust:none` (list in
`pp-system.css`). On paper, bars and buttons that belong to the screen are left out by the `@media print` rule there.

## Speed and privacy

- Under 600 KB for the first load of any page (homepage 400 KB). Pictures: right size, `loading="lazy"`, `width` and `height`.
- Libraries come from `static/vendor/`, not from a CDN. No Three.js. Video is click-to-load: `[data-video="ID"]` with a `[data-play]` button.
- The only third parties a page may contact by itself: mempool.space data, map tiles on the map, Cloudflare Turnstile beside a form, cover
  pictures from images.pexels.com, three book covers from m.media-amazon.com (their addresses are in web-rc9's book list), video stills from i.ytimg.com (`loading="lazy"`,
  `referrerpolicy="no-referrer"`). A town search on the maps goes to OpenStreetMap when the visitor sends it.
- No page view may call a paid or AI service.

## Do not touch

Form actions, field names, the Turnstile widget (`cf-turnstile`, its `data-action` and `data-sitekey`), prices, the payment flow, sign-in,
request limits, anything under `templates/admin/`.

A form with a named email or password field has `method="post"`: without its script it would otherwise put what was typed into the
address, where browsers and logs keep it. A page that shows a key is sent as `private, no-store` (`design_cache_headers`).

## Checking a page

```bash
S=<scratch folder>
tests/release/preview.sh PORT PP_FEATURE_DESIGN_F=1        # isolated copy; templates and static files are read live
python3 tests/release/qa/shoot.py $S/out --base http://127.0.0.1:PORT --paths /about --views 390 1366x650 1440 --themes dark light --full
```

`shoot_selftest.py` plants one fault after another and checks that the tool notices each.
Jumps are counted from the first moment: Chrome marks those of the first half second as caused by the visitor, and a check that
believes this misses the early ones.
It fails a page for errors, contrast, small targets, sideways scrolling, text over text, text that leaves its frame or is cut in half, an
empty tile that says LIVE, colours of the old look, and a page that jumps while it fills (`moved` in `results.json` says what moved).
`--storage` takes a signed-in state made by `tests/release/qa/session.py`; `--expect 404` is for pages that should answer with an error.
The other checkers beside it: `aging_qa.py` (a page left open), `offline_qa.py` (every source down), `state_qa.py` (the state engine),
`keys_qa.py` (every button by key), `routes_qa.py` (every address the application knows, for three kinds of visitor), `charts_qa.py`,
`seo_qa.py`, `links_qa.py`, `home_qa.py` (the 47 homepage criteria). `--plant` on `aging_qa.py`, `state_qa.py` and `keys_qa.py` puts faults
in, and each must be noticed. Preview servers accept 100 connections, as production does: keep to about 14 browser pages at a time on one.
A page is done when there are no hard findings in both themes at 390, 768 and 1440 px **and** you have looked at the pictures.
