"""What the reviewers read, in packages of at most 20 files (the audit tool's limit), highest risk first."""

BASE_COMMIT = '32393fd6c'  # web-rc9 on this branch; everything after it is this release's own work

STACK = """## TECHNOLOGY STACK
- Python 3.10, Flask 3.1, Jinja2 3.1 (autoescape on for .html), Waitress with 4 threads in one process, SQLite through SQLAlchemy
- Plain scripts and style sheets, no build step, no framework. Static files carry their content hash as ?v=
- One machine behind Cloudflare. Logged-in pages are sent with Cache-Control: private"""

TASK = """## YOUR REVIEW TASK

Review the code above as if you had to approve it for production today. Find real defects: what input, state or timing leads to
what wrong result. Quote the line you mean and give file and line number. Do not list a thing as missing before you have looked
for it in the files above, and say so when a file you would need is not in this package. Do not praise, do not pad.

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
               *(D + n for n in ('__init__.py', 'pages.py', 'net.py', 'covers.py', 'filters.py', 'icons.py', 'home.py', 'editorial.py', 'reading.py')),
               *(F + n for n in ('_shell.html', '_macros.html', '_strip.html', '_bare.html', 'index.html', 'article_detail.html', 'articles.html', 'search.html'))],
}
QUESTIONS = {
    'switch': """1. With the switch off, can any request reach code or files of the design? Can an error in core/design_f stop the app from starting while it is off?
2. features.design is the innermost decorator. Name any route in the diff where a login, plan or rate check of the old function body (not a
   decorator) is now skipped because the design function answers instead, and what a visitor would see.
3. net.py: can the background threads pile up, block a request, serve one reader's data to another, or keep a value past its time?
4. covers.py: can the address be used to read a file outside the picture folders, to fill the disk or to keep the processor busy?
5. Where does text from the database or a feed reach a page unescaped, or a link with a scheme other than http or https?""",
}
