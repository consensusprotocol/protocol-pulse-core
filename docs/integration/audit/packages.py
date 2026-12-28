"""What the reviewers read, in packages of at most 20 files (the audit tool's limit), highest risk first."""

BASE_COMMIT = '32393fd6c'  # web-rc9 on this branch; everything after it is this release's own work
READ_IN_CYCLE_2 = '29f821c78'
READ_LATE = '385a01c32'

STACK = """## TECHNOLOGY STACK
- Python 3.10, Flask 3.1, Jinja2 3.1 (autoescape on for .html), Waitress with 4 threads in one process, SQLite through SQLAlchemy
- Plain scripts and style sheets, no build step, no framework. Static files carry their content hash as ?v=
- One machine behind Cloudflare. Logged-in pages are sent with Cache-Control: private"""

TASK = """## YOUR REVIEW TASK

Review the code above as if you had to approve it for production today. Find real defects: what input, state or timing leads to
what wrong result. Quote the line you mean and give file and line number. Do not list a thing as missing before you have looked
for it in the files above, and say so when a file you would need is not in this package. Do not praise, do not pad.

True about the whole site, checked by its own tests, so no finding: every page has the header, the strip of live figures and pp-system.js from
_shell.html; every internal link answers; every endpoint that a template names exists; every reader in Python refuses an answer without a usable value.

Answer these questions first:
{questions}

Then:
### LAW COMPLIANCE
For each law above that this package can touch: COMPLIANT / VIOLATION / PARTIAL, with the line for every violation.

### SCORES (0-100)
Backend logic, frontend, error handling, security, performance, law compliance.
- OVERALL:          X/100

### PRIORITY ACTION PLAN
P0 CRITICAL | what | file:line | input or state -> wrong result
P1 HIGH     | what | file:line | input or state -> wrong result
P2 MEDIUM   | what | file:line | input or state -> wrong result
Leave a level empty when you have nothing for it.
"""

F = 'templates/f/'
D = 'core/design_f/'
J = 'static/js/'

PACKAGES = {
    'switch': ['core/features.py', 'diff:core/app.py core/routes.py core/routes_pages.py core/routes_api.py core/routes_auth.py core/routes_faye.py core/routes_admin.py core/blueprints',
               *(D + n for n in ('__init__.py', 'pages.py', 'net.py', 'covers.py', 'filters.py', 'home.py', 'editorial.py', 'reading.py')),
               *(F + n for n in ('_shell.html', '_macros.html', '_strip.html', '_bare.html', 'index.html', 'article_detail.html', 'articles.html', 'search.html'))],
    'data': [*(D + n for n in ('net.py', 'terminal.py', 'readings.py', 'markets.py')),
             *(J + n for n in ('pp-system.js', 'pp-net.js', 'pp-chart.js', 'pp-home.js', 'pp-terminal.js', 'pp-markets.js', 'pp-hud.js', 'pp-mining.js', 'pp-money.js', 'pp-wall.js')),
             *(F + n for n in ('signal_terminal.html', 'charts.html', 'predictive_hud.html', 'whale_watcher.html', 'sentiment_dashboard.html', 'nodes.html'))],
    'account': [*(F + n for n in ('login.html', 'register.html', 'join.html', 'commander.html', 'commander_welcome.html', 'commander_onboarding.html', 'premium.html', 'value_stream.html',
                                  'subscribe_ghl.html', 'subscription_success.html', 'subscribe_terminal_success.html', 'api_access.html', 'api_key_success.html', 'api_dashboard.html', 'contact.html')),
                *(J + n for n in ('pp-forms.js', 'pp-apikey.js', 'pp-onboarding.js')), D + 'plans.py'],
    'members': [*(F + n for n in ('commander_dashboard.html', 'dashboard.html', 'premium_hub.html', 'terminal_account.html', 'api_playground.html', 'sponsor_dashboard.html', 'launch_console.html',
                                  'operative_profile.html', 'merch.html', 'merch_success.html', 'faye.html', 'donate_bitcoin.html')),
                *(J + n for n in ('pp-hub.js', 'pp-code.js', 'pp-playground.js', 'pp-ask.js', 'pp-merch.js', 'pp-faye.js')), *(D + n for n in ('plans.py', 'culture.py'))],
    'groups': [*(D + n for n in ('intel.py', 'tools.py', 'media.py', 'shows.py')),
               *(J + n for n in ('pp-live.js', 'pp-intel.js', 'pp-map.js', 'pp-player.js', 'pp-clips.js', 'pp-custody.js')),
               *(F + n for n in ('panopticon.html', 'live_terminal.html', 'intelligence_page.html', 'intelligence_terminal.html', 'macros/intel.html', 'merchant_map.html', 'meetup_map.html',
                                 'media_hub.html', 'podcasts.html', 'boomers/episode.html'))],
    'style': ['static/css/pp-system.css', 'static/css/pp-pages.css', J + 'pp-system.js', J + 'pp-article.js', J + 'pp-donate.js', *(F + n for n in ('_shell.html', '_strip.html', '_macros.html', 'books/library.html', 'schiff_bot.html')),
              *('tests/release/design/' + n for n in ('design_box.py', 'test_design_data.py', 'test_design_files.py', 'test_design_off.py', 'test_design_pages.py', 'test_design_requests.py')),
              'tests/release/run_isolated.sh', 'tests/release/make_box.py', 'tests/release/box_conftest.py', 'tests/release/preview/preview_site.py'],
    'pages1': [F + n for n in ('about.html', 'affiliates.html', 'bitcoin_artists.html', 'bitcoin_music.html', 'bitcoin_wall.html', 'boomers/index.html', 'clips_gallery.html', 'curated_mining.html',
                               'cypherpunks.html', 'dossier.html', 'events.html', 'intelligence_landing.html', 'market_briefing.html', 'mining_hub.html', 'mining_risk.html', 'nostr.html',
                               'philosophy.html', 'solo_slayers.html', 'sovereign_money.html', 'sponsors.html')],
    'pages2': [F + n for n in ('bitcoin_life_insurance.html', 'digital_residency.html', 'disruption_tracker.html', 'donate.html', 'donate_thanks.html', 'extension.html', 'freedom_tech.html',
                               'guides/cold_storage.html', 'logistics.html', 'operator_costs.html', 'privacy_policy.html', 'recovery_drill.html', 'sovereign_scorecard.html',
                               'sponsor_deck_public.html', 'charts_embed.html', 'sarah_briefing.html', 'subscribe_success.html')] + [J + n for n in ('pp-costs.js', 'pp-drill.js', 'pp-scorecard.js')],
    'release': ['scripts/release/build_rc10.py', 'scripts/release/drill_rc10.py', 'scripts/release/rehearse_rc10.py', 'scripts/design/build_assets.py', 'static/css/pp-books.css', J + 'pp-curated.js', J + 'pp-sponsors.js',
                *(F + n for n in ('_bare.html', '404.html', '429.html', '500.html', 'offline.html', 'newsletter.html', 'unsubscribe.html', 'set_password.html', 'terminal_dashboard.html',
                                  'terminal_playground.html', 'boomers/social_card.html', 'macros/intel_subnav.html'))],
    # What changed after the code of cycle 2 was read: its fixes, and what later checks in the browser found. One look, no second cycle.
    'late1': [f'since:{READ_IN_CYCLE_2} core static/js', *(D + n for n in ('home.py', 'filters.py', 'markets.py', 'reading.py', 'plans.py')), *(J + n for n in ('pp-chart.js', 'pp-map.js', 'pp-system.js'))],
    'late2': [f'since:{READ_IN_CYCLE_2} templates static/css', *(F + n for n in ('merchant_map.html', 'bitcoin_wall.html', 'charts.html', 'operator_costs.html'))],
    'late3': [f'since:{READ_LATE} core templates static', D + 'filters.py', F + '_macros.html', F + 'macros/intel.html', F + '_strip.html', F + 'predictive_hud.html', *(J + n for n in ('pp-system.js', 'pp-net.js', 'pp-hud.js'))],
}
QUESTIONS = {
    'late1': """0. CHANGES_0.diff is what changed since the last review; the whole files below it are the code as it is now. Review the changes, and what they touch.
1. Days: from 19:00 ET it is already tomorrow in UTC. filters.dayname, markets.py, pp-chart.js (night, dateTicks, when): which input still gives a wrong day, an hour that does
   not exist, or a wrong label at the two clock changes of the year?
2. markets._price_chart: ranges, 'on' and 'part'. When only one of the two histories is there, or they overlap, what does the page show or ask for again and again?
3. home.context: can a report appear twice, vanish, or can the list hold an unchecked claim as a normal report? What if fewer than 15 pass?
4. pp-map.js: keyboard, an open popup, a slow answer that arrives late, a failed answer: which state is left wrong?
5. pp-system.js and design_f/__init__.py: which of the changed lines can throw, loop, or leave a figure looking live that is not?""",
    'late2': """0. CHANGES_0.diff is what changed since the last review; the whole files below it are the pages as they are now. Review the changes, and what they touch.
1. bitcoin_wall.html: every size follows --u, the smaller of the window's width and height. At which window does text leave its tile, overlap or become unreadable? Full screen?
2. merchant_map.html (also extended by meetup_map.html) keeps the place of a list that is still loading. When does an empty gap stay for good, or the page still jump?
3. Widths in ch became em. Which rule now gives a line that is too long, too short, or wider than a phone, also with text at 200 %?
4. Prices, plans and the address of the checkout in the changed templates: any sentence that contradicts another, or promises something the code does not do?
5. Which changed text goes into a page or an attribute unescaped, and which changed control lost its name, its focus or its size?""",
    'late3': """0. CHANGES_0.diff is what changed since the last review; the whole files below it are the code as it is now. Review the changes, and what they touch.
1. filters.read() writes the state and time of a reading in the words of drawPanel() in pp-system.js. For which input do the two differ, or does one of them raise?
2. data-none marks a panel that has no usable reading. Can it stay on a panel that has one, hide a good value, or show "not available" beside a number?
3. Placeholders (class sk) stand where a script writes a value. Which one can stay for good, be read as a real value, or be copied into a page without scripts?
4. The live strip above 900 px shows fewer readings on narrow windows and lets the check time wrap out of sight. At which width or text size is a reading lost or cut?
5. Which changed text or attribute goes into a page unescaped, and which changed control lost its name, its focus or its size?""",
    'switch': """1. With the switch off, can any request reach code or files of the design? Can an error in core/design_f stop the app from starting while it is off?
2. features.design is the innermost decorator. Name any route in the diff where a login, plan or rate check of the old function body (not a
   decorator) is now skipped because the design function answers instead, and what a visitor would see.
3. net.py: can the background threads pile up, block a request, serve one reader's data to another, or keep a value past its time?
4. covers.py: can the address be used to read a file outside the picture folders, to fill the disk or to keep the processor busy?
5. Where does text from the database or a feed reach a page unescaped, or a link with a scheme other than http or https?""",
    'data': """1. Name every place where a figure can look live although its source is old, unavailable or empty: first load, a page left open for hours, a
   computer that wakes up, one failed request, a source that answers with null, 0, an empty list or an old time stamp.
2. Which value from another server is put into a page or a chart without escaping or without a check that it is a finite number?
3. Which calculation is wrong: units (sat, BTC, EH/s, TH/s, W, percent), time zones (UTC in the data, ET on the page), rounding, division by zero?
4. Can two answers that arrive in the wrong order leave an older value on the page? Do timers and listeners pile up?
5. markets.py and readings.py run on each request with 4 server threads: which function can take more than a second or raise on odd data?""",
    'account': """1. The addresses these forms send to (login, /api/auth/register, /api/join/register, /api/v1/checkout/create-session, /contact, /newsletter/subscribe, /api/dashboard/*) are
   web-rc9's, with their rate limits, Turnstile and cross-site checks in the handlers; none of them is changed here. Compare what each form sends with what
   its page promises: a missing field, a double submission, an error that the visitor never sees, a success shown without proof?
2. API keys are shown to their owner on four of these pages. Can a key end up in an address, a log, a cached page, the page of another person or in local storage?
3. Can an address of this site or a server answer make the browser go to another site (open redirect), or run a script?
4. Prices: does any page state a price, a trial or a term that another of these pages contradicts?
5. Which form or button cannot be used with the keyboard or a screen reader, or loses the text the visitor typed after an error?""",
    'members': """1. /hub, /dashboard and /commander/dashboard keep web-rc9's decorators (login_required, plan checks); the design functions run after them. Do plans.py or the templates
   show anything to a member whose plan does not include it, or data of another member?
2. Which text written by a visitor, a member or an AI model reaches a page as HTML? (pp-hub.js copies panels out of the site's own answer; pp-ask.js and pp-faye.js show AI text.)
3. The shop posts to web-rc9's /api/merch/checkout, the donation page shows fixed addresses from a file: what can go wrong for the person who pays?
4. A panel that is read again every five minutes: can it show an old value as live, lose what the member typed or arranged, or keep asking after the session ended?
5. Which error leaves a button disabled for good or a message that is not true?""",
    'groups': """1. Which text from a feed, the SEC, the election commission, OpenStreetMap, our database or an AI model is shown unescaped, or used as a link without a check of its scheme?
2. Which list, count or state is wrong when a file is missing, half written, empty or months old? (Several jobs that write these files have stopped.)
3. The maps: what happens with thousands of places, no permission for the visitor's position, no answer from the map server, a place without a name?
4. intel.py searches our reports with full-text queries on requests: which one can take seconds, and is its result kept?
5. Player: can two videos play at once, does a video load from YouTube before a click, does the player work with the keyboard?""",
    'style': """1. Name every rule that breaks at 320, 390, 768, 1024, 1440 or 1920 pixels, with text at 200 %, with reduced motion, in forced colours or in print.
2. pp-system.js draws the shared parts (menu, theme, search, live strip): which control loses the keyboard focus, traps it, or has no name?
3. Which test would still pass if the thing it is named after were broken? Name the test, the fault it would miss, and one line that would catch it.
4. The tests run in a sandbox without a network (run_isolated.sh, bwrap). Can a test write outside its own copy, or pass because it never ran?
5. What do the contrast and size rules in test_design_files.py not see?""",
    'pages1': """1. Which sentence states a fact that is wrong, that will go out of date without the page saying when it was true, or that names no source although it should?
2. Which sentence promises something this site does not show it can do (audience, results, safety, a service, a deadline)?
3. Money, tax, insurance, custody and law: which advice could cost a reader money or their coins when they follow it to the letter?
4. Markup: heading order, a control or a link without a name, a table without headers, a language or a date that a screen reader gets wrong, broken nesting.
5. Which value goes into the page unescaped, and which link could carry a scheme other than http or https?""",
    'pages2': """1. Which sentence states a fact that is wrong, that will go out of date without the page saying when it was true, or that names no source although it should?
2. Which sentence promises something this site does not show it can do (audience, results, safety, a service, a deadline)?
3. Money, tax, insurance, custody and law: which advice could cost a reader money or their coins when they follow it to the letter?
4. Markup: heading order, a control or a link without a name, a table without headers, a language or a date that a screen reader gets wrong, broken nesting.
5. The calculators and check-lists (costs, recovery drill, scorecard): wrong sums, lost entries, a result that says more than the answers allow?""",
    'release': """1. build_rc10.py puts together the files that will be copied over the live site; drill_rc10.py and rehearse_rc10.py try them out in copies. The tool that copies and rolls
   back (deploy_phase0.py) is web-rc9's, unchanged, and not in this package. Name a case in which a wrong, missing or extra file gets through, in which
   something outside the given folders is written, or in which a drill or the rehearsal reports success without having checked.
2. unsubscribe.html, set_password.html, newsletter.html: their handlers are web-rc9's. What does each page show for a missing, used or foreign token? Can a token reach
   another site (referrer), a script or a cache?
3. 404, 429, 500 and offline must work without the database, the session and the network: what in them could fail?
4. pp-books.css, the small scripts and the social card: what breaks at 320 or 390 pixels, with text at 200 %, in forced colours or with the keyboard only?
5. Which text goes into a page or an attribute unescaped?""",
}
