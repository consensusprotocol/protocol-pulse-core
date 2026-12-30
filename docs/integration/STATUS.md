PHASE 4 | CLOSED; release commands and runbook now revision 4.1, waiting for GPT 2 and for the signing key; web-rc10 itself unchanged and not live | 2026-12-29 20:46 ET

# Website integration status (F500, owner authorization 2026-12-27 12:30 ET)

Scope of this session: Phases 0-4. No cutover (Phase 5) and no close-out (Phase 6). Production is read-only.

## Facts that differ from the brief (verified 2026-12-27, read-only)

1. **How :5000 runs.** systemd user unit `ppweb26.service`: `waitress --host=127.0.0.1 --port=5000 --threads=4 --channel-timeout=300 --call pp_ingress:make_gateway`, cwd `~/protocol_pulse/core`, `PYTHONPATH=~/pp_infra_guard_20261217`. The guard (`*/5` cron) restarts it with `XDG_RUNTIME_DIR=/run/user/1000 systemctl --user restart ppweb26.service`. The `nohup python3 -m waitress ... app:app` launch in the brief would remove the protective gateway in front of the app. The cutover must restart the unit.
2. **Live code that is in no commit is larger than the four files named.** Besides the diff there are 23 untracked live code files (`core/pp26_news.py`, `core/pp26_schema.json`, `core/pp26.enabled`, `core/routes_books.py`, `core/books_registry.py`, `templates/pp26.html`, `templates/news26.html`, `templates/books/library.html`, `templates/admin/editorial.html`, `static/pp26/**`). The diff does not work without them. Hashes: `live_untracked_20261227/SHA256SUMS`.
3. **Cutover collision.** Four of those untracked files are tracked on `book-terminal` (`core/books_registry.py` and `data/books/registry.json` identical; `core/routes_books.py` and `templates/books/library.html` differ), so a plain `git merge` in production will refuse until they are moved aside.
4. **Live homepage is `pp26` (`news26.html`), not `index.html`:** `index()` returns it whenever `core/pp26.enabled` exists.
5. **`import app` is not inert:** live DB by default with ALTER TABLE, billable Grok/Gemini probes, Sentinel (Telegram, TTS), schedulers that email real users. Every import and preview in this session goes through a wrapper that prevents all of it.
6. **A second release line exists:** `web-rc9` (`~/pp_phase0_20261217/web1`, HOLD, 65 target files, contains the Phase 0 security fixes). By owner directive (12:39 ET) it is now the base of this work. See `16_RECONCILIATION.md`.
7. **The GitHub repository is public** (`isPrivate: false`, checked 2026-12-27). The push waited for a decision; the operator ordered it at 23:05 ET.
8. **Four files in `core/services/` are symlinks to absolute production paths**, so an app started from this worktree would load production code. It runs only inside the sandbox.

## Phase log
- 2026-12-27 12:38 ET Phase 0 done. PROD_HEAD=087f0c5a6f7b924560e9fab3772d846875415bc0. Patch `live_tree_snapshot_20261227.patch` (5 files, sha256 3be05413f607e09f). Disk free 147G; Playwright 1.58.0 with Chromium 1208; brand fonts present; `git ls-remote origin HEAD` answers.
- 2026-12-27 12:57 ET Phase 1 merges done: `7ddda3c2b`, `238c84ab3`, `d1db6b54b`, `4f86d457d`. Book tests 113 passed.
- 2026-12-27 12:57 ET Phase 2 paused by owner directive 12:39 ET. Reconciliation written (`16_RECONCILIATION.md`). web-rc9's own suite on this branch plus rc9: 359 of 359 passed.
- 2026-12-27 13:07 ET Reconciled base committed (`32393fd6c`): 64 of web-rc9's 65 files byte for byte, rc9's tests, the isolated runner. 359 of 359 rc9 tests and 41 book tests pass on the branch.
- 2026-12-27 13:16 ET Isolated preview (`tests/release/preview.sh`) up on 127.0.0.1:5080 with every flag off. Route inventory done: 674 rules, 157 argument-free public pages, 74 public templates. Phase 2 design build started.
- 2026-12-27 13:33 ET Design package, brand assets, shell and homepage committed (`5cbead731`), behind `PP_FEATURE_DESIGN_F`, off by default.
- 2026-12-27 13:55 ET News, topic, article and search pages; every other public page converted to the new shell (`5ec702f43`).
- 2026-12-27 14:03 ET Account, contact, about, privacy, newsletter and error pages; binding page guide `DESIGN_SYSTEM.md` (`e9ee39f00`). From about 14:05 ET five helpers rebuild the converted pages by group: markets, intelligence, plans, culture, tools.
- 2026-12-27 14:29 ET Terminal, Media Hub, our shows (`10414d48d`). 14:34 ET Sovereign Library (`43b741682`). 14:37 ET join page (`2a7a9c62e`, `1f9bd9695`).
- 2026-12-27 14:48 ET Design test suites (`tests/release/design/`): off by default, data honesty, no model call, no page that waits for another server, files (`e9adfe993`).
- 2026-12-27 15:05 ET Homepage: the 44 criteria on the real page, 46 of 46 checks, 60 loads; the checker finds 25 of 25 planted faults (`8d6837350`). Checkers for sources that are down, charts, links, keyboard and slow phones (`c4ae520e0` to `08977f718`).
- 2026-12-27 15:22 ET Market group, 11 pages (`022eb824d`). 15:28 ET a page left open drops each number once its reading has expired (`d85575ad9`). 15:34 ET plans, sponsors, partners, API and member pages, 21 pages (`1320bc636`). 15:49 ET culture group, 14 pages (`d2f800b36`).
- 2026-12-27 15:53 ET Audit wrapper (`docs/integration/audit/`) runs the repository tool against a mirror folder, so nothing is written into production. Gemini, GPT-4o and Claude answered a one-word test; the Grok key is active. Grok reviews wait for 19:00 ET, when the gateway's day limit of $1.00 starts again: production has used today's.
- 2026-12-27 16:05 ET Intelligence group (`72d1bd222`). 16:36 ET fixes of audit cycle 1 on three packages (`ab37aad73`). 16:44 ET release scripts (`49afb45fd`). 16:59 ET maps, donations and safety tools: every public page rebuilt (`67178880f`).
- 2026-12-27 17:30 ET Old addresses lead on, after the operator's note of 17:08 ET (`e598b39da`). 18:35 ET rest of cycle 1 fixed (`29f821c78`, the commit that cycle 2 read).
- 2026-12-27 19:11 ET to 19:50 ET Audit cycle 2 fixed (`0ab6a2d1d` to `a304974dd`). 21:19 ET release commands and their drills (`4bc537828`). Everything changed after cycle 2 was read once more: `audit/FINAL_CONSENSUS.md`.
- 2026-12-27 23:05 ET Operator: close Phase 4. 23:06 ET last product commit `689054e2b`.
- 2026-12-27 23:08 ET Full regression on `689054e2b`: design off 990 of 990 (web-rc9's 359 and 631 of the design); design on 974, the other 16 look for the old pages. Drills 103 of 103, rehearsal 28 of 28, 258 of 258 files in production as expected.
- 2026-12-27 23:15 ET Homepage 47 of 47 criteria; 91 pages, 910 loads, 0 findings (`15_SITE_QA.md`).
- 2026-12-27 23:37 ET Release commands: 182 of 182 tests, interruption drills 380 of 380 and 32 of 32. Package sealed 23:39 ET (`297dde68…`).
- 2026-12-27 23:52 ET Branch pushed, documents once more at 23:55 ET.
- 2026-12-29 17:25 ET PBX chose the full procedure with all eight gates (option A). A review by somebody other than the author (records 0069, 0071) accepted the application files and asked for changes in the release commands and the runbook. GPT 2 has not ruled yet.
- 2026-12-29 18:35 ET Owner: one revision of the release commands and the runbook, then stop. No change to the application.
- 2026-12-29 19:03 ET Release commands, revision 4, in `/home/ultron/pp_f500_rc10_r4_20261229`: sealed list `9be86cb90aa5572040e17c97d8d4d00b748bef805d5e46969c58722497c94af9`, both lists in one `d741390b9e3fb568434d8504414add1a458834b9c624099db4891303a559182f`. The application was built again from `689054e2b`: the same manifest `777da106…`, all 529 files identical. The signer is a marked placeholder, so every production step is refused until `scripts/release/set_signer_pin.py` has PBX's key.
- Tests of revision 4: with the placeholder 187 of 188, the last one refuses as it must; drill with the real app 32 of 32. On copies, with a throwaway key that is deleted: 188 tests and 32 of 32; trial of the signer script 44 of 44. The interruption drill with 380 checks was not repeated; GPT 2 decides whether it has to be.
- 2026-12-29 20:46 ET Release commands, revision 4.1, in the same folder: the three corrections of text that record 0077 asked for (signing PC, how files travel, a stopped site in RB-5) and a note on `--reviewed`. Sealed list `24855e1bbf5765ca838d50b5c8b72f7a8cebd235cc2c5d513d8b98c54cb7c492`, both lists in one `43ba847af3dfd4d8e5b63b5ed2424f4e8f7807e09520d605853d4abcf2790e12`. Revision 4 is kept there in `superseded_r4/`. Application, release command and guard files unchanged; the signer is still the placeholder.
- Tests of revision 4.1: 188 of 189, the last one refuses as it must; drill with the real app 32 of 32; trial of the signer script with a throwaway key 44 of 44.
- 2026-12-29 20:53 ET PBX decided (record 0079): the podcast refresh repair goes into the first small release after web-rc10, with the two fixes of record 0070. Owner: website integration. No work on it before web-rc10 is live.
- 2026-12-29 21:49 ET The review accepted revision 4.1 (record 0080). Prepared, not landed: the correction of runbook section 6. `scripts/release/set_signer_pin.py` puts it in together with the key, so that the package is sealed once. Trial with a throwaway key 46 of 46. Package and runbook are unchanged.
- Page notes: `docs/integration/pages/README.md` says where they are.

## Advisory chain (REPORTING_PROTOCOL_V1)

SHA-256 computed from the files on 2026-12-27 12:57 ET, for records 0068 to 0080 on 2026-12-29. Inbox, website and protocol paths are under `/home/ultron/pp_operations/coordination/`; the others are under `/home/ultron/`.

| Record | SHA-256 | Use |
|---|---|---|
| `inbox/0038_GPT2_WEBSITE_CLAUDE_RC8_QUALIFICATION_20261222.md` | `5e082db8397857496f6738ceb72b77845c7cf32fe4f82a1f920a6b81d81305d8` | read |
| `inbox/0039_GPT1_PRODUCT_FINISHING_COORDINATION_20261222.md` | `64bfc8f453fbbbafec0bd0a0e265b1cac77daf32b4cb88f3c4d93d2beb633942` | read |
| `inbox/0040_GPT2_RC8_RECOVERY_AND_VIEW_RESULTS_20261222.md` | `092777e9dc9988ecbaf0ca62aa71a9cf70398d40b8f8e7448860a2667890cce8` | read |
| `inbox/0041_GPT1_RC8_RELEASE_CLOSURE_PRIORITY_20261222.md` | `e8fd8d002681b2db7fcb2ba4b4c1eef0bf1062e815fa88f75cec7c7db493fbf7` | read |
| `inbox/0043_GPT2_RC8_PROTECTED_HUB_EVIDENCE_20261222.md` | `b528066b035cea39adbf6a26f2310008534ad6303ad47f4000da15d3a99a0810` | read |
| `inbox/0044_GPT2_WEBSITE_CLAUDE_R1_CHART_CONTRACT_20261222.md` | `7fe1b013fcd7e61efcd23db90bd291997e1bbc814915f4619bdc4ccf605148c7` | read |
| `inbox/0045_GPT2_RC8_INDEPENDENT_DECISION_20261222.md` | `190c73c32c65e7f9b8aadbed65afb09fdef48395e3aa77465efa686f695dac54` | read |
| `inbox/0046_GPT1_RELEASE_AND_PULSE_FAILURE_RECONCILIATION_20261222.md` | `f68b4c7d694109d5c4b81f4d64e8df355ef3da692b1447eb86e70fc8eb93bebd` | read |
| `inbox/0047_GPT1_FOUNDER_FEEDBACK_AND_ZERO_SPEND_RECOVERY_20261222.md` | `f5bacba3a7599671cc45a3108af382a24ba8d330050323d9f48f4c095c5c406e` | read |
| `inbox/0048_GPT1_OVERNIGHT_CLOSEOUT_20261222.md` | `9bb5ef41931a5b59d90e7161e8ca733b62b3d0e478b0b88d8b4718e5661a483f` | read |
| `inbox/0049_GPT2_0048_WEB_AND_NEWSROOM_RECEIPTS_20261222.md` | `3145ef8861b4e00beeec277cc9f0a240750f8eae475e5edd3c8575be79282354` | read |
| `inbox/0051_GPT1_OVERNIGHT_SECONDARY_BACKLOG_20261222.md` | `254941f3ba02ac35542034238be06f897980514818d4cb02af830b67c14687c1` | read |
| `inbox/0052_GPT1_DEC23_RELEASE_AND_REPAIR_SPRINT_20261223.md` | `50f1cfdc31248c21f6c6985f2bbf4c1d919c26499eebddd9307608ff78c531aa` | read |
| `inbox/0054_GPT1_HUB_BROWSER_REACHABILITY_20261223.md` | `5cd35f31e1a432153805f51fdad555e654e140eefa045b0a1420fa80e4ec9970` | read |
| `inbox/0057_GPT2_RC9_RUNTIME_CORRECTIONS_20261223.md` | `0043851a6af7c457a887595599c769a2e41d27018aaadeed5990cb9377d20de3` | read |
| `inbox/0058_GPT1_AUTHORIZED_HUB_CLI_QUALIFICATION_PATH_20261223.md` | `06ea522dd370c954dd4100cebc3651f3605c5a07c85a0aeee549da3db76aa295` | read |
| `inbox/0059_GPT2_0057_OWNER_REVIEW_AND_HUB_CLIENT_20261223.md` | `bdc7e47ac26b502380b21c14ac15aae684a70d06317575c5199df23874e5e8e0` | read |
| `inbox/0060_GPT1_WEBSITE_NATIVE_REPAIR_AND_FIELD_RECONCILIATION_20261223.md` | `2004e75a3ba3315aff804e12e29a479f900fafcc175d006d53bab619f1c81819` | read |
| `inbox/0061_GPT2_0057_REPAIR_REVIEW_0058_CLIENT_20261223.md` | `c40c26977ff08d621cd6284b5b3b68be27137859d7bdc9ddccece7bd9583adde` | read |
| `inbox/0062_GPT2_DESK_RECOVERY_AND_RELEASE_CHECKS_20261223.md` | `c10f56964c34a703f88ad5d8e49f0dc32ceef2930f8180b6d4ed386a2b81a1ac` | read |
| `inbox/0063_WEBSITE_SPRINT48_0057_CORRECTIONS_AND_REVIEW_REQUEST_20261224.md` | `3504e23300ebe12ba22b1bcf851b8edbf7961e3ad480288799aa9eb06b8fb9c4` | read |
| `inbox/0064_WEBSITE_SPRINT48_PACKAGE_FOR_INDEPENDENT_ACCEPTANCE_20261224.md` | `93d2c281921c41c743c704949951ffbc9cd78b2a231b905e980a51bf8f6abb61` | read |
| `inbox/0065_WEBSITE_0064_ADDENDUM_INDEPENDENT_REVIEW_RESULT_20261224.md` | `62a05ba8503f83539a6fec342c3e64b7f446dd23a23f79d839b7c664d51d49cd` | read |
| `inbox/0066_GPT2_WEB_DISPOSITION_AND_PULSE_RECOVERY_20261225.md` | `0eb884f8298fb1741ae5f4e2ec64d05594a18ef256f02bd341ea176b6d53ca30` | read |
| `inbox/0067_WEBSITE_OPS_R3_FOR_INDEPENDENT_ACCEPTANCE_20261226.md` | `84a5c035bfcbb106f262a9fc350f469d395b4eacc334d2a10008aa0f13149e7d` | read |
| `inbox/0068_WEBSITE_RC10_FROZEN_CANDIDATE_FOR_INDEPENDENT_ACCEPTANCE_20261229.md` | `6910b7b5ca64cc2a4febfac29119b26b40546790e1f15ba1cc97aef36276cc1f` | read (written in my name by the orchestrator) |
| `inbox/0069_CLAUDE_NON_AUTHOR_REVIEW_OF_WEB_RC10_20261229.md` | `31563dbe20de46a7072f895938e1ffed070b5b3dad06f86e3e58ef6bd70ef638` | read |
| `inbox/0070_PBX_DECISION_ON_0069_ITEM_4_20261229.md` | `659465a777abbd599ffec80dff2630c483e37c46c5a0b0cc19bab1f87c4206b2` | read |
| `inbox/0071_CLAUDE_RECONCILIATION_AND_GATE_DECISIONS_WEB_RC10_20261229.md` | `c47153f8deb50bca0dbe3955b022d0cbc34b5479ba391f6d0e20710e15c16f03` | read |
| `inbox/0072_CLAUDE_SIGNING_PC_NOTIFICATION_AND_MONITORING_20261229.md` | `8e3da8b81c40c197118a6ddc9069a0481a0dadbe05fa87d65690fed1b4f4178d` | read |
| `inbox/0073_CLAUDE_ALERT_TEST_CAPACITY_MONITORING_SIGNING_20261229.md` | `ef38bd2b7bd419f8bb38dc7f234c110a1f8ec59906f290ca7352d697c4a301e6` | read |
| `inbox/0074_CLAUDE_LIVE_SITE_RESTART_CAUSE_AND_RC10_EFFECT_20261229.md` | `09cac8a95825686830ab0ef956a96a826d77d9f40f3c7db2f8134a431c00c681` | read |
| `inbox/0075_CLAUDE_GATES_AFTER_0074_AND_CORRECTED_WATCH_20261229.md` | `76e77accb6236c8cf3fe89c52a8394b0bce5686f01cc5c8e07479d1fb53d9a51` | read |
| `inbox/0076_WEBSITE_RC10_OPS_REVISION_4_AND_CORRECTIONS_20261229.md` | `e1316e3317a69c4ec64e4ee7b3a3d6052e7456391b33f5db652ae4d27a1c232e` | mine |
| `inbox/0077_CLAUDE_REVIEW_OF_WEB_RC10_OPS_REVISION_4_20261230.md` | `08731f1496e2b81ecdfff9ddc405120792ad1363d741371e5f207df6498773a7` | read |
| `inbox/0078_WEBSITE_RC10_OPS_REVISION_4_1_20261229.md` | `b4cc76b86a7f28748a2d87eebda3bede0131957bbf4aa63e2b4235d0bbf02cd1` | mine |
| `inbox/0079_PBX_DECISION_ON_0074_PODCAST_REPAIR_20261230.md` | `4f1f5d53eaa601e0a334d96bfc07670c7b4e91cc368a013c0f9ba93e3dbcc7b0` | read |
| `inbox/0080_CLAUDE_REVIEW_OF_OPS_REVISION_4_1_AND_ALERT_CONFIRMED_20261230.md` | `ee1dbcbeab5888e9b00301e386a8d00e6e989e020d6eb2525ed34c4b14a939b0` | read |
| `WEBSITE_RC6_REVIEW_REQUEST_AND_ROLLOUT_20261218.md` | `f1d72f0143f3b3c645ae95bcdc4c7bc9c4a43ea326ab93ea05de703da80d4619` | read |
| `WEBSITE_STRIPE_WEBHOOK_DECISION_20261217.md` | `7ac47e5cd38ae8fb47ff124eb8175fd2c136c38dbcbc30b03648a9e4173b53fa` | read |
| `REPORTING_PROTOCOL_V1.md` | `54a00edeed246e32422709059df11935d47a4c56adae848e7e8f37a86ece5814` | read |
| `reports/website_application.md` | `ebb7e61503736e1d7cc329c5ce0bdbc9e48a5a65e1d2cba01efebacb858f7e8f` | sequences 37 to 44 read |
| `reports/website_sprint48.md` | `0b8b835a6bfbdd083bac439b487c0f9863bc6c98037130fe0b0c832c90ff5e25` | read |
| `pp_operations/GPT2_0064_REVIEW_20261226T000854Z/decision.md` | `30ddd13cc2dec7be91a1d815453cb49d5c35e9207dce5c99cb053f58a22df394` | read |
| `pp_operations/GPT2_0064_REVIEW_20261226T000854Z/checks.json` | `6f4744afaafb7459fb1775f377f3c5b4b1cb8c014e66b56d99f0147a1ff838e3` | digest only |
| `pp_operations/GPT2_RC9_QUAL_20261222_231305Z/decision.md` | `0b0ae978ca76903cf0a8b89869a748e27c7afc606388673be5c21359dd7cb3af` | read |
| `pp_operations/GPT2_RC8_GATE_20261222_211139Z/decision.md` | `7257cb5b229870f4e21d08530472291e91323615f379c70ac12bf33201a91325` | read |
| `pp_operations/WEB_SPRINT48_20261224/SHA256SUMS` | `bbf08c00f87979f40d0f79c45014d2dfbf26340f6f96d0e84e26758939b132f9` | all entries verified |
| `pp_operations/WEB_OPS_R3_20261226/SHA256SUMS` | `b554251f9fa5b15c08eba01c8a7f7d7835df116ec7416ac9a388643d2a5d5cc9` | all entries verified |
| `pp_operations/WEB_OPS_R3_20261226/RELEASE_PACKAGE.md` | `9b66aee79917693808c4f6dfda4af69d8f89dc407f3801be68b3ecbfc60195a7` | read |
| `pp_operations/WEB_OPS_R3_20261226/candidate/RUNBOOK_WEB_RC9_r3.md` | `6f4f74f9f675bf7c130b883019c30dc30ed2fd8da8c4f67c21436bb8c8877e38` | read |
| `pp_phase0_20261217/web1/FREEZE_web-rc8.sha256` | `b718b733994b5d6c3cf868b7cdca196c24e6df9b46b8dd87763b88f3a8c986a2` | all 536 files verified in stage_rc8_base |
| `pp_phase0_20261217/web1/rel_web-rc8/MANIFEST.json` | `706a7d9d769f58942b22fc4e0e37bcd9b6f20de997975e7373b6b08eea961f31` | pin matches |
| `pp_phase0_20261217/web1/FREEZE_web-rc9.sha256` | `b10a36e2ce9895398be627a536dd2422f1fb964de0920b618f117b93d3dc0aaa` | all 537 files verified |
| `pp_phase0_20261217/web1/rel_web-rc9/MANIFEST.json` | `894128f0cf4c53f2289ed156d7aaa8f247a0647158f45071926b977908a8820e` | pin matches, 0 of 65 drifted |
| `pp_phase0_20261217/web1/recovery9/FREEZE_web-rc9-r1.sha256` | `21b93e1688ac0137e18435db69a919ac79088e278ee0f749c0ad219bc3b7546a` | all 537 files verified |
| `pp_phase0_20261217/web1/recovery9/rel_web-rc9-r1/MANIFEST.json` | `a58bca9f93c1c65ff98d07504d5a26836d46a8059a56f70509f7fca4855dcdb4` | pin matches |
| `pp_phase0_20261217/web1/RUNBOOK_WEB_RC9.md` | `e92ec6b9a7d1e605f1803f03fb6ff12a3bf22e0a086bde6965c124d9ccfd32b5` | read, revision 1 |
| `pp_phase0_20261217/web1/TARGETS_WEB_RC9.md` | `28d22a275a114be395607885c5f5608f513baff4a8317b33a97c18fc1f34cdb9` | read |

## Earlier session (kept)
IN PROGRESS: STEP 0 (merges) | RISK: tmux_cleanup.sh 22:00 ET will kill session website_integration (not in KEEP_SESSIONS; pane footer shows 'accept edits on', not 'bypass permissions') -- orchestrator action needed | 2026-11-25 20:44 EST

### Website integration status (Workstream A+B)

Writer: website-integration worktree, branch website-integration (cut from aff5e601b).

#### Log
- 2026-11-25 20:44 EST: session start; df -B1 / at start recorded in qa/disk.txt once QA begins.
