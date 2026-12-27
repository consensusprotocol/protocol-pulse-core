# 14 — Integration prerequisites (for the separately coordinated integration assignment)

**Status: a list, nothing applied** (owner ruling 7, 2026-11-25 16:10 ET).
- **Out of scope here.** Shared-file changes and Book Terminal integration are not part of this assignment. No production file, live account, cron, tmux session, security service or Pulse Check component was touched.
- **Line references.** The line-level map of the live tree is `12_INTEGRATION_PROPOSAL.md` §1, read only on 2026-11-25. The integration assignment must re-read every file before editing it, because line numbers drift.

**What this assignment hands over:**

| Item | Where |
|---|---|
| The QA'd candidate | `prototypes/F/` (`13_F_QA.md`) |
| The consolidated brand kit | `brand/canonical/` (`brand/CONSOLIDATION_REPORT.md`) |
| The locked identity and typography | `brand/BRAND_GUIDELINES.md`, `brand/TYPOGRAPHY_RECOMMENDATION.md` |
| The asset plan | `brand/FINAL_ASSET_MANIFEST.md` |

## 1. Every shared file the integration touches

| Shared file or area | What must change | New content comes from | Rollback |
|---|---|---|---|
| `templates/base.html`: head | `theme-color` for both schemes; manifest link; icon links (ICO, PNG 32, apple-touch 180). The tab icon must be the ICO, so the 16 px compact and 32/48 px reinforced forms apply: no SVG tab favicon. Preload of the display font. | `brand/canonical/web/`, F's `<head>` | revert the template commit |
| `templates/base.html`: social metadata | `og:image`, `twitter:image` and the JSON-LD `logo` | `brand/canonical/banners/open-graph-1200x630.png` (dark) and `avatars/avatar-flat-400.png` | the same |
| `templates/base.html`: fonts | Google Fonts → self-hosted. Space Grotesk 600 (approved), plus Inter, Fraunces and JetBrains Mono subsets in their approved roles only. | `brand/canonical/fonts/` (Space Grotesk, OFL); subsets of the others to be made the same way | the same |
| `templates/base.html`: nav (line 131) and footer (line 370) | replace the untracked `pp_pulse_line_500.png` and the JetBrains Mono text with the canonical lockup as an inline SVG symbol | F's `#f-lockup` (from `brand/canonical/master/lockup-horizontal-*.svg`) | the same |
| `templates/base.html`: theme script (lines 460–475) | keep the site's `pp-theme` key and `data-theme`; F's prototype key `pp.hp.v2.theme` is not carried over | F's `core_f.js` theme functions | the same |
| `templates/base.html`: `{% block robots %}` | default to today's values; Book Terminal needs `noindex` on its prototype routes | `12_INTEGRATION_PROPOSAL.md` §1.1 | the same |
| `templates/base.html`: `#ppMobileBanner` (line 696) | conflicts with the fixed mobile tab bar. **Owner decision:** drop it where the bar renders, or stack it above the bar. | — | the same |
| Global CSS: `static/css/pp-main.css`, `pp-core.css` | add the brand tokens for both themes (`brand/tokens.json`, plus `--display` and `--live-text`); map the old names; then remove the misleading ones (`--pp-teal: #CC2222`). Run `tools/check_brand.py` over every stylesheet; the light-theme navy `#1a1a2e` is a banned colour. | F's `core_f.css` `:root` | revert the CSS commit |
| Navigation | the desktop link set is unchanged; mobile gets F's tab bar and menu sheet; `padding-bottom` only where the bar renders | F's chrome | the same |
| Favicon and manifest: `static/favicon.ico`, `static/manifest.json`, `static/img/brand/favicon_*`, `static/icons/*` | canonical ICO and PNGs **under new file names**; manifest `theme_color` and `background_color` `#141C18`, with separate `any` and `maskable` icons. Replacing the root `favicon.ico` is a live-asset change: **owner action**, with cache-busting. | `brand/canonical/web/` | keep the old files until caches expire; revert links |
| Font serving | serve `.woff2` as `font/woff2` with long-lived cache headers, same origin (no CORS needed); ship `OFL-SpaceGrotesk.txt` beside the font. Check the Waitress static handler's MIME type. | `brand/canonical/fonts/` | revert the links |
| Static tree | every new brand file under new names (for example `static/img/brand/canonical/…`), so no existing file is overwritten | `brand/canonical/` (rasters regenerate byte for byte with `brand/tools/consolidate.py`; hashes in `canonical/MANIFEST.sha256`) | delete the new files |

## 2. Homepage route and data (what F simulates in the browser)

- **Template.** `index()` serves F's markup through `templates/index.html`. Render the first screen on the server, so the layout reservations follow the real data (`13_F_QA.md` §9).
- **Read APIs, not the snapshot.**
  - Articles, clips, podcast and the Pulse Check record come from live read APIs, each with its source time.
  - Freshness is judged against the request time, not a snapshot clock.
- **`source_url` in the article feed.** E1 must check the cited source, not the Protocol Pulse page.
- **Verification-record store (owner rule, 2026-11-25).**
  - A record holds every claim checked, the source it was checked against, the checker, the time and the result.
  - The Evidence Strip shows a badge only when such a record exists, and it links to the record.
  - A source URL alone is attribution, never a badge.
  - An amber "updated" mark is allowed only when the record supports it.
- **Server-side twins of F's screens.** The eligibility screen (E1–E4) and the prominence screen (P1 terms, or a verification record) run on the server before an item can reach the lead or a first screen.
- **Network Instrument data.** Either keep the browser reading mempool.space (public and free, as in F), or add a cached server proxy. Decide before launch; the LIVE, STALE and UNAVAILABLE rules stay as in `core_f.js`.

## 3. Book Terminal coordination points

These come from `12_INTEGRATION_PROPOSAL.md` §2 and the Book Terminal branch's `docs/books/INTEGRATION_NOTES.md` (round 3). Their worktree was not touched.

| Point | Coordination |
|---|---|
| Logo in nav and footer | both branches use the canonical lockup symbol; the untracked PNG goes |
| Fraunces | self-host once and share: the same version 1.000 that Book Terminal ships. It stays the Sovereign Library's face. |
| Colour tokens | map `--bt-*` onto the brand tokens. The Library keeps its serif identity; only the accent moves to the orange variants. |
| Robots | the `{% block robots %}` change serves Book Terminal's `noindex` prototype routes |
| `#ppMobileBanner` | one decision for both branches |
| Homepage shelf | F links to `/media#books` (works today); switch to `/books` when that branch merges |
| Display face | Book Terminal may adopt Space Grotesk for its section heads. This is a coordination point, not a requirement. |

## 4. Pulse Check publication-contract dependency

- **What the homepage reads.** Only the publication record (`07_PULSE_CHECK_CONTRACT.md`):
  - `schema_version` 1.0;
  - the three gates, each with actor and time;
  - `approval_status` and `youtube_video_id`.
- **When an episode shows.** Hero for an authorised episode up to 7 days old; LATEST up to 36 hours. Otherwise the compact card, or "Our next Pulse Check is not yet available."
- **Pulse Check stays frozen.** The video brand migration is separately authorised after the pipeline acceptance milestone. It covers the two archived outro masters (`brand/motion/outro/`; normalisation spec in its `METADATA.md`, spec only) and the lower-third references (`brand/motion/lower_thirds/IMPLEMENTATION_NOTES.md`).

## 5. Server-side zero-inference verification

1. **Trace.** Follow every code path behind `index()` and the read APIs, and record that no inference or LLM client is imported or called. This is AC7's integration half, NOT RUN in a prototype.
2. **Test.** Exercise the homepage request path with LLM client constructors patched to raise, and outbound network limited to an allowlist (the database, plus the mempool proxy if one is added). Assert HTTP 200 and zero inference calls.
3. **Keep it running.** Add the test to the site's test suite, so it stays true.

## 6. Dedicated website serving tree (proposal)

**Today.** The site is served from `/home/ultron/protocol_pulse`, which is also the working tree that pipelines and other sessions commit to.

**The proposal.** Serve the website from a dedicated read-only tree built from a tagged commit, for example `/home/ultron/pp_site/releases/<tag>` with a `current` symlink.
- **Serving.** Waitress serves `current`, with fingerprinted static files.
- **Deploying.** A new release directory, then a symlink switch.
- **Rollback.** Switch the symlink back.

**What it buys.** Website releases stop depending on the pipeline's working-tree state, and pipeline commits cannot change the live site.

**Needs:**
- owner approval;
- coordination with operations, since `site_health.sh` (cron, every 5 minutes) is the Waitress respawner on port 5000;
- an agreed release path, so the website is landed by push and the live tree is never edited.

## 7. Security prerequisites (separate assignments, not part of this one)

- **Turnstile fix** (`SECURITY_FLAG_TURNSTILE.md`), before the newsletter form posts anything. F's form still sends nothing.
- **Relay credential remediation**, a separate security assignment.

## 8. Order and rollback

Each step is separately authorised and reversible:

| Step | What | Rollback |
|---|---|---|
| 1 | Assets under new names; links in `base.html` | revert the template commit |
| 2 | Tokens and global CSS | revert the CSS commit |
| 3 | Self-hosted fonts | revert the links |
| 4 | Homepage F behind a flag, after the read APIs, `source_url`, verification records and the Turnstile fix | turn off the flag |
| 5 | Book Terminal alignment | per their notes |
| 6 | Social accounts (owner actions) | re-upload the old images (kept) |

## 9. Integration QA

- **Re-run F's suite** (`tools/run_captures_f.sh`, `state_checks_f.py`, `qa_f_report.py`) against the integrated page on the serving tree: both themes, five viewports, and the mobile budget under 400 KB with all fonts self-hosted.
- **Production-only checks:**
  - the zero-inference trace;
  - cache and MIME headers;
  - robots;
  - Open Graph and Twitter card validators;
  - HTTP errors under load;
  - the real Safari, Android and screen-reader passes this prototype could not run.
