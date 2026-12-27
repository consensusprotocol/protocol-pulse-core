# Old addresses that lead on

Asked for by the operator on December 27, 2026 (17:08 ET): `/news` and other addresses that this site once served and that answer 404 today.
They use web-rc9's own way of doing it, small functions in `core/routes_pages.py` that send a permanent redirect (301), and work with the
design on and off. 25 addresses:

| Old address | Leads to |
|---|---|
| `/news`, `/feed`, `/feed/rss`, `/feed/atom`, `/feed/json`, `/feed/opml`, `/rss` | `/articles` |
| `/feed/podcast`, `/feed/itunes` | `/rss/podcasts.xml` |
| `/market` | `/charts` |
| `/pulse-forecast` | `/hud` |
| `/signal` | `/panopticon` |
| `/alerts` | `/intelligence/alerts` |
| `/mining-intel` | `/mining` |
| `/node-watch` | `/nodes` |
| `/developers` | `/intelligence/api` |
| `/media-unified` | `/media` |
| `/pulse-check` | `/podcasts` |
| `/library` | `/books` |
| `/bitcoin-insurance` | `/bitcoin-life-insurance` |
| `/nostr-signal/roster` | `/nostr` |
| `/onboarding/`, `/onboarding-legacy` | `/onboarding/commander` |
| `/intel/<slug>` | `/articles/<slug>` |
| `/newsletter/unsubscribe?token=…` | `/unsubscribe?token=…` |

`/newsletter` is a page of its own with the design on, and leads to `/subscribe/ghl` with it off. The site has no feed of its articles
today, so the old feed addresses lead to the news page. With the design on, three episodes of The Bitcoin Boomers that were never
recorded (see `culture.md`) lead to `/bitcoin-boomers`.

**Where the list comes from.** No file of the site crawl named in the request exists on this computer. The list was made from the routes
in this repository's history and in the application that this one replaced in March 2026, from the page-view log, and from web-rc9's own
sitemap: of its 520 addresses, `/newsletter` was the only page that answered 404.

**Left at 404 on purpose.** Files and internal answers, not pages: `/llms.txt`, `/ops/status`, `/oracle/*`, `/debug-routes`. Nothing to
manage or confirm: `/alerts/manage`, `/newsletter/confirm`. Never in use, or for minutes only: `/podcast/add`, `/podcast/feed.xml`,
`/podcast/<slug>`, `/montage*`, `/video/*`, `/v3/*`, `/a/*`, `/terminal/success`, `/sovereign/reports`.

**Asked for by visitors, but never served:** `/subscribe`, `/lightning`, `/freedom tech`, `/mining intel`. No redirect was made for
them, because the request named addresses that production once served. They would be easy to add.

Tests: `test_old_addresses_lead_on` in `tests/release/design/test_design_off.py` and `test_design_pages.py`; the table is `MOVED` in
`design_box.py`.
