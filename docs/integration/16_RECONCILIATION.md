# 16. Reconciliation: web-rc8, web-rc9, web-rc9-r1 and Sprint 48 with the F500 integration

Website integration owner (Claude), 27 Dec 2026. Answers the owner directive of 12:39 ET. Everything outside this branch was read only.
Written at 12:57 ET. Section 4, points 5 and 7, and section 5 were brought up to date at the end of the same day.

This repository is public, so this page does not list open exposures. Those are in the rc9 manifest on Ultron.

## Bottom line

1. **web-rc9 becomes the base.** Its 65 target files have not drifted: production still holds exactly the bytes rc9 was built to replace. With rc9 applied to this branch, all 359 of rc9's own tests pass.
2. **rc9 is held by operational gates, not by website defects.** GPT 2 cleared the application on 22 Dec. The newest operations package (revision 3) was sent to GPT 2 on 26 Dec in record 0067. No reply is on file.
3. **This branch broke two founder decisions that rc9 enforces:** it shows Amazon sales ranks, and it hard-codes an old referral tag. Production does both today, on all 15 books it lists. rc9's versions replace both.
4. **The new design goes behind one new switch, off by default.** With it off, the site is rc9. Turning it off is the first recovery step, as rc9's runbook already requires.
5. **Two things need the owner:** the public repository and the Hub check. See section 5.

## 1. What exists

None of these releases is in git. They are file trees and bundles on Ultron, so they have no branch or commit. `web1` below means `/home/ultron/pp_phase0_20261217/web1`.

| | web-rc8 | web-rc9 | web-rc9-r1 | Sprint 48, then revision 3 |
|---|---|---|---|---|
| For | Security release plus a local copy of Chart.js | rc8 plus readable light-mode text in the Media book section | Recovery from rc9 when a fault shows with every flag off | Release procedure and controls. No website code. |
| Where | `web1/stage_rc8_base`, bundle `web1/rel_web-rc8` | `web1/stage`, bundle `web1/rel_web-rc9` | `web1/recovery9/tree`, bundle `rel_web-rc9-r1` | `pp_operations/WEB_SPRINT48_20261224`, then `WEB_OPS_R3_20261226` |
| Files released | 65 | 65 (27 new, 38 changed) | 7, on top of exact rc9 | 3 guard files, 2 control programs, runbook, Hub check |
| Lines against `087f0c5a6` | +4,159 −779 | +4,170 −779 | +3,791 −632 in total; +159 −391 against rc9 | Two existing guard files: 36 and 69 changed lines. The rest is new. |
| Lines against `aff5e601b` | the same | the same | the same | not applicable |
| Lines against what production serves today | +2,938 −802 | +2,949 −802 | +2,565 −650 | not applicable |
| Tests | 358 passed, drills 45/45 | 359 passed, drills 45/45, accessibility 8/8, per-flag rollback 4/4 | drills 32/32; 354 passed, 5 failures explained | 169/169 tests, 378/378 and 40/40 rehearsals |
| Freeze | `b718b733…` | `b10a36e2…` | `21b93e16…` | `bbf08c00…`, then `b554251f…` |
| Status | HOLD, replaced by rc9 | Application cleared, HOLD | Recovery only, HOLD | 0064: changes required. Revision 3: waiting for GPT 2. |

The two commits give the same numbers because none of rc9's target files differ between them. Production also serves 28 files of uncommitted work (5 changed, 23 new), now in this branch as `238c84ab3`.

**What rc9 contains**
- **Security.** Stricter forms, sign-in, tokens and admin checks, and no paid AI calls at startup. The list is in web-rc9's manifest on Ultron.
- **Published articles only,** on every public page, search and API.
- **Flags.** Articles, Media, Home Library and Commander redesigns each have a switch, all off by default.
- **Route aliases.** `/media-hub` and `/signal-terminal` run the same code as `/media` and `/terminal`. The integration adds permanent redirects for old addresses by the same means (`pages/old-addresses.md`).
- **Chart contract (0044).** Chart.js is served from the site itself, with pinned bytes.
- **Stripe.** The second Stripe webhook refuses requests until its secret is set. GPT 1 separately recorded a Cloudflare block for it on 17 Dec. The live endpoint list was checked then. I did not retest it.
- **Startup identity.** `/health` reports the release and whether every file matches.

**Integrity.** 24 full digests and 3 quoted prefixes match the records. Every file matches its freeze list in the rc8 (536), rc9 (537) and r1 (537) trees. rc9's evidence set, Sprint 48 and revision 3 also verify. The digests are in `STATUS.md`.

## 2. Why it is not in production

GPT 2's latest disposition is 0066 (decision `30ddd13c…`, 26 Dec): **changes required on the operations package, both releases on HOLD, freezes preserved.** Revision 3 answers its five points. Two separate Claude reviews accepted revision 3 for staging, with two low findings open. Neither review replaces GPT 2's.

| Open gate | Who acts |
|---|---|
| Accept or reject the revision 3 files, pins and runbook (0067) | GPT 2 |
| Independent review of the startup controls GPT 2 wrote itself | A reviewer other than GPT 2 |
| Decide who owns an outage, which channel alerts use and who reads it. Today nobody receives them. | GPT 2 and PBX |
| Decide what to do about the every-minute start job, which ignores the release lock | GPT 2 and PBX |
| Decide the operator environment for the Hub check. PBX's signature alone is not enough (0043, 0066). | GPT 2 and PBX |
| Create the signing key there and set `SIGNER_PIN` | PBX, then review |
| Test the Hub check program on the Windows PC | PBX |
| Install the three guard files | Operator |
| Pass the live Hub check with a green containment check. PBX's browser reached the Hub on 23 Dec (0054), which shows access but does not count as this check. | PBX and operator |
| Authorize the exact pins, startup method and recovery | PBX |

Checked today, read only: the live service has no release profile, `/health` reports no release identity, and both guard files are still the old versions.

## 3. Overlap and conflict

**rc9 does not touch** `templates/base.html`, the service worker, the web manifest or `static/css/pp-fixes.css`. It changes `core/app.py`, `routes_pages.py` and `routes_api.py`, adds `features.py`, and changes the home, Media, Terminal, Library, login, newsletter and premium templates. The design needs many of the same pages.

Nine files differed between this branch and rc9. All nine come from the Book Terminal merge.

| Conflict | This branch had | rc9 has | Result |
|---|---|---|---|
| `/api/books/metrics` | Amazon sales ranks | Book details only, ranks withheld until data rights are settled | rc9 |
| Referral links | The old tag, hard-coded | One central setting, off by default | rc9 |
| `/books/market` | Sample market page behind its own switch | Never public; a private archive in staging | rc9. The sample page is held. |
| Chart.js | Same version, different bytes | The bytes GPT 2 checked | rc9 |
| Library, Media (two pages), tabs | Book Terminal versions | Reviewed versions | rc9, then rebuilt in the new design |

One more Book Terminal change is held: a rewrite of `scripts/refresh_book_metrics.py`. Production's scheduler runs that file every morning, and scheduler changes are outside this authorization. The held pieces stay available on the `book-terminal` branch at `0704f9fe5`.

**Does the new design settle rc9's documented legacy debt?**
- **Signal Terminal and Media labels in light mode: not by itself.** They are fixed when those two pages are rebuilt, and only with the design switch on. The old pages keep the fault.
- **Duplicate `/terminal` route** (`core/routes_pages.py:3321`): unrelated to the design. The second one can never run. It stays, because the sign-in code builds links from its name.

**A constraint on the new base template.** On the rc9 base, 156 templates extend `base.html`, and 37 of them are admin pages. Replacing the file would restyle the admin area, which must stay untouched.

## 4. Consolidation plan

The combined release is **web-rc10: exact web-rc9 plus the design**.

1. **Base.** Commit rc9's files unchanged, with its tests and an isolated runner. Every file is checked against rc9's manifest. One of the 65 is not committed: `data/books/pulse_archive_private.json`, the private Library Pulse sample. Its data rights are unresolved and this repository is public, so the tests and the release build take it from rc9's bundle by digest.
2. **Design behind `PP_FEATURE_DESIGN_F`.** New templates live in `templates/f/`. The old templates stay as they are, so "off" gives rc9's pages. Admin keeps the old base in both states.
3. **One switch, not four.** With the design on, the Articles, Media and Home Library switches have no effect. The new pages reuse their reviewed rules: published articles only, the approved video, and books from the registry. Commander, referral tags and Library Pulse stay off.
4. **Security files are not edited for the design.** Where a shared file has to change (`app.py`, `features.py`, `routes_pages.py`), the change is small and listed in the release record.
5. **Recovery.** First, switch the design off. For a fault with everything off, `web-rc10-r1` restores the same six pages as r1. A third bundle turns exact web-rc9 into web-rc10 and back, in case rc9 goes live first.
   Going back to the original code stays forbidden.
6. **Tests.** rc9's 359 stay green with the design off. New tests cover the design, the switch in both states, and admin.
7. **Operations package.** Revision 3 names rc9's digests, its 65 files and its 11 flags in code. The combined release needs a re-pinned copy with the 12th flag, rehearsed and accepted again. Revision 3 itself is not edited. The copy exists: `scripts/release/repin_ops.py` makes it from revision 3 by named
   edits. It still has to be accepted.

**Two places where this differs from the 12:30 brief**
- **Files.** The brief replaced `base.html` and `index.html` directly. That would remove the flag-off recovery and restyle admin.
- **Cutover.** The brief used `git merge` and a direct server start in production. The reviewed release tool replaces the merge: it refuses if production has changed, keeps a journal and can resume. A direct server start would also remove the current containment.

**rc9 can still go first.** Because the base is exact rc9, nothing here blocks releasing rc9 alone if its gates open before the design is ready. That would put the security fixes live sooner. The default stays one combined release, as directed.

## 5. Release readiness

| Step | State on 27 Dec, evening |
|---|---|
| Reconcile with rc9 | Done |
| rc9 suite on the combined tree | 359 of 359, design off |
| Build the design on the rc9 base | Done, last product commit `689054e2b` |
| Visual, accessibility and performance checks | Done, `15_SITE_QA.md` |
| Cross-LLM audit, two cycles and a last look | Done, `audit/FINAL_CONSENSUS.md` |
| Freeze web-rc10 and its recovery, run the drills | Done, `CUTOVER_RUNBOOK.md` sections 1 and 9 |
| Re-pinned operations package and runbook | Made and drilled, `ops/PACKAGE.md` in the release folder |
| Independent acceptance, Hub check, authorization | Open: gates in section 2 |

**Genuine blockers**

| Blocker | Who | Stops |
|---|---|---|
| The GitHub repository is public. This branch publishes security fixes that are not live yet. | Decided: the operator ordered the push at 23:05 ET | Nothing any more |
| Hub check, operator environment and signing key | PBX and GPT 2 | Any production release |
| Acceptance of the operations package, including alert ownership | GPT 2 and PBX | Any production release |

None of them stopped the build, the checks or the audit.

**Corrected:** the first version of this page asked for a new relay token, because one stands in old public documents. That token was replaced on
2 Dec. The relay has not accepted it since 3 Dec (its settings and its own log, read on 27 Dec).

## How this was checked

- Digests were recomputed and compared with the records.
- Diffs were made by laying each bundle over the named commits in a private git object store. No branch was touched.
- rc9's suite ran in six isolated sandboxes with no network, on copies of one tree. That tree matched rc9's manifest for all 65 files.
- Live checks were limited to `/health`, the public book list, the service state and file digests.
