# How to build a page in the new design

The design is switched on with `PP_FEATURE_DESIGN_F=1`. With it on, Flask looks for a template in `templates/f/` first and in
`templates/` second, so `templates/f/about.html` replaces `templates/about.html` and nothing else changes. Admin pages are not in
`templates/f/` and keep their old look.

## Files

| File | What it holds |
|---|---|
| `templates/f/_shell.html` | Header, menu, phone tab bar, footer, head tags. Hand-built pages extend it. |
| `templates/f/_legacy.html` | The same shell for pages converted by `scripts/design/migrate.py`: their own markup and scripts, new colours and fonts. |
| `templates/f/_bare.html` | For pages that must work without the database or a session (429, 500, offline). |
| `templates/f/_macros.html` | `icon, head, ev, save, img, row, row_text, card, pages, newsletter, records` |
| `static/css/pp-system.css` | Tokens, header, buttons, fields, data states. Loaded everywhere. |
| `static/css/pp-pages.css` | Styles for pages built on `_shell.html`. |
| `static/css/pp-legacy.css` | The few old shared rules converted pages still use. Generated: do not edit. |
| `static/js/pp-system.js` | Theme, menu, data states, saved items, newsletter form, click-to-load video. Global `PP`. |
| `static/js/pp-chart.js` | The one chart script (see Charts). Load it before the page's own script. |
| `core/design_f/` | Python side. `@features.design('module.function')` on a route sends it to `design_f/module.py` when the design is on. |

Page-only CSS goes in a `<style>` inside `{% block head %}`. On a converted page keep the prefix `:where(.legacy)`.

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
- One `h1`. Do not skip heading levels. Tap targets are at least 44px on phones. Body text at least 16px on phones, nothing under 11px.
- Useful classes: `.phead .ph1 .lede`, `.sec` + `head()`, `.btn --primary --ghost --wide`, `.field .input`, `.fcard`, `.cols2 .aside .links`,
  `.agrid .acard`, `.note`, `.empty`, `.narrow`, `.prose`, `.flash`.
- Icons: `{{ m.icon('search') }}` from `_icons.html`, or `{{ icon_css('bolt check') }}` in `{% block icons %}` plus
  `<i class="ic ic-bolt" aria-hidden="true"></i>`. Names are in `core/design_f/icons.json`; an unknown name raises an error.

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
6. Times are Eastern Time and say `ET`.

7. A figure worked out from a live reading (a share, a countdown, a price in sats) clears itself when the state of that reading is
   `unavailable`. `PP.on` only calls back after a reading; ask `PP.state(...)` on `PP.tick` as well. `aging_qa.py` finds what you missed.
8. `data-state` and `data-panel` belong to the engine. Use another name for a page's own states.
9. Data that is slow or rarely changes: `net.cached(key, read, every, keep)` in Python. It never waits, reads in the background, keeps the
   last value on disk and returns its time. Give `keep` a value after which showing nothing is better.
10. Messages that older server code puts on a page (`flash`) go through `{{ message|said }}`; reword them in `_SAY` in `filters.py`.

## Charts

`<figure data-chart="ID">` with a `.ch__plot`, and `<script type="application/json" id="ID">` with its points and options; the comment
at the top of `pp-chart.js` lists both. `PP.charts()` draws all of them again after new data. `[data-ranges="ID"]` holds the range
buttons, `[data-stats="ID"]` the figures for the chosen range. Each chart has a name, a table or
text with the same facts, a tooltip by mouse, finger and arrow keys, and at most three series, each labelled at its end.

## Speed and privacy

- Under 600 KB for the first load of any page (homepage 400 KB). Pictures: right size, `loading="lazy"`, `width` and `height`.
- Libraries come from `static/vendor/`, not from a CDN. No Three.js. Video is click-to-load: `[data-video="ID"]` with a `[data-play]` button.
- The only third parties a page may contact by itself: mempool.space data, map tiles on the map, Cloudflare Turnstile beside a form, cover
  pictures from images.pexels.com, video stills from i.ytimg.com (`loading="lazy"`, `referrerpolicy="no-referrer"`).
- No page view may call a paid or AI service.

## Do not touch

Form actions, field names, the Turnstile widget (`cf-turnstile`, its `data-action` and `data-sitekey`), prices, the payment flow, sign-in,
request limits, anything under `templates/admin/`.

## Checking a page

```bash
S=<scratch folder>
tests/release/preview.sh PORT PP_FEATURE_DESIGN_F=1        # isolated copy; templates and static files are read live
python3 tests/release/qa/shoot.py $S/out --base http://127.0.0.1:PORT --paths /about --views 390 1440 --themes dark light --full
```

`--storage` takes a signed-in state made by `tests/release/qa/session.py`; `--expect 404` is for pages that should answer with an error.
A page is done when there are no hard findings in both themes at 390, 768 and 1440 px **and** you have looked at the pictures.
