# /books, the Sovereign Library (design F)

Template `templates/f/books/library.html`, styles `static/css/pp-books.css`. The handler, the registry and the script
(`static/pp26/books.js`) are the release's own and unchanged: same ids and `bt-` classes, so search, categories, grid or
list, "More", "Why this order" and links such as `/books#book-softwar` behave as before.

## What changed
- New shell and tokens; both themes follow from the tokens. Book titles keep Fraunces, everything else is Inter.
- Covers come from our own server through `/media/cover/books/400/<slug>.jpg`. Eight covers were loaded from Open Library
  on every visit; copies are now in `static/images/books/`. Three are not in Open Library (Digital Gold, Softwar,
  The Money Revolution) and still load from the address in the registry, lazily and without a referrer.
- "Watch the series" opens our own page (`/podcasts#<series>`) instead of leaving the site.
- The first paint already has the state that the script sets, so nothing moves when it starts.
- Unchanged: plain Amazon links without a referral tag, the note that links open Amazon, `X-Robots-Tag: noindex`, no
  sales ranks, no sales wording, the private market tab only in staging.

## Checks
Real clicks at 390 and 1440 px and without JavaScript: 40 of 40. Page checker at 390, 768 and 1440 px in both themes:
0 findings, 221 to 553 KB.

## For the owner
`noindex` on every `/books` answer keeps the library out of search engines. That was right for a private preview; please
decide whether it should stay after launch.
