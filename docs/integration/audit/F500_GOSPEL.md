# F500: the laws this release is reviewed against

## WHAT THIS FEATURE IS
A new public design ("F") for protocolpulse.io, a Bitcoin news and data site: a Flask 3.1 app served by Waitress with four
threads, SQLite, Jinja templates and small plain scripts without a build step. It is added on top of web-rc9, a finished
security release that is not live yet. One switch turns it on: PP_FEATURE_DESIGN_F, off by default. With the switch on, pages
are found first in templates/f/, a decorator (features.design) sends a request to a function in core/design_f/ after every older
decorator (login, plan, rate limit) has run, and the shared scripts keep the figures on a page honest. Admin pages, sign-in
logic, payments, the webhook and the APIs are web-rc9's and unchanged.

## THE LAWS
LAW 1. One switch. With design_f off every page answers as in web-rc9, and nothing of the design is imported, registered or loaded.
LAW 2. The security controls of web-rc9 stay as they are: login, plan checks, Turnstile, rate limits, cross-site protection, webhook.
       A design function never runs before them and never shows a visitor data their plan does not include.
LAW 3. A page request never calls an AI model and never waits for another server. Outside data is read by a background thread.
LAW 4. Every number is honest. A live figure carries the time of its source and is LIVE, STALE or UNAVAILABLE, also on a page that
       stays open or loses its connection. Nothing random, invented or typed in by hand is shown as data. Typed-in facts name their source.
LAW 5. Text from the database, a feed, another server, an address or an API answer is escaped where it is put into a page; links go
       to http or https only.
LAW 6. No inline event handlers. No script from another host except Cloudflare Turnstile, and YouTube's player after a click.
LAW 7. WCAG 2.2 AA in the dark and the light theme: contrast, keyboard use, visible focus, names for controls, reduced motion, 44 px targets.
LAW 8. First load on a phone: home below 400 KB, every other page below 600 KB.
LAW 9. A source that is down, a missing file, an empty table or bad input gives an honest state, never a 500 and never a blank page.
LAW 10. No keys, passwords or private data in the code. Nothing is written into the database by showing a page.
LAW 11. Every address that worked still works.
