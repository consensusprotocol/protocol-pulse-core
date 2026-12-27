# nostr-article-save: consensus (written by hand from the raw outputs)

The tool's Claude synthesis and winner steps cannot run: the Anthropic account's credit is too low. C1_CONSENSUS.md and
FINAL_CONSENSUS.md in this folder are mechanical extracts of each model's verdict lines. Gemini is NOT RUN: no
GEMINI_API_KEY exists (looked up by name through relay.get_key, 2026-12-14). The voices are GPT-4o and Grok-3 (two
cycles each, through utils/cross_llm_audit.py driven from the session scratchpad), and the Heimdall panel
(heimdall/), as the third voice.

Round 1's raw outputs, package and hashes are in round1/ (moved there before round 2, unchanged). Round 2's are in
this folder, with its panel in heimdall/.

## ROUND 1 (12:09-12:10 ET, package 180,692 characters)

### Law compliance (the gate)
| Law | GPT-4o C1 | GPT-4o C2 | Grok C1 | Grok C2 |
|-----|-----------|-----------|---------|---------|
| 1 no website app on the daemon path | COMPLIANT | 100/100 | COMPLIANT | 100/100 |
| 2 the row is the website's own | COMPLIANT | | COMPLIANT | |
| 3 website behaviour unchanged | COMPLIANT | | COMPLIANT | |
| 4 fresh Nostr OG only, no paid call without one | COMPLIANT | | COMPLIANT | |
| 5 gates read the table; cooldown before the image | COMPLIANT | | COMPLIANT | |
| 6 atomic, safe writes | COMPLIANT | | COMPLIANT | |
| 7 owner orders hold | COMPLIANT | | COMPLIANT | |

Cycle 2 restates law compliance as 100/100 for both models ("Confirmed by all reviewers", Grok C2). No VIOLATION
and no PARTIAL anywhere: **0 FAILs.** OVERALL: GPT-4o 93 then 91; Grok 93 then 92. Production ready: GPT-4o "Yes,
with conditions"; Grok "Yes, with two conditions".

### Findings, each checked against the code
1. **Grok C2 P0 (C1 P1): "hardcoded absolute path in DEFAULT_DATABASE_URL" (article_store.py:26).** REFUTED as a
   defect. The literal is byte-identical to the website's own default, core/app.py:54
   (`os.environ.get("DATABASE_URL", "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db")`), and
   DATABASE_URL overrides both. The store must open the database the website uses (LAW 2). A path derived from the
   module's location would point a worktree copy at a missing file, and would diverge from the website, which
   keeps the literal. services/image_service.py:36 holds the same path. NOT CHANGED.
2. **Grok P1: "duplicate get_next_affiliate_partner / run_scheduled_affiliate_article (master_automation.py:1276-1340)".**
   The duplicates are real but misplaced. master_automation.py has 458 lines and does not define them. They are in
   services/article_automation.py, at 1209/1255 and again at 1276/1322, and all four definitions are at HEAD
   (edccd7fc4), before this change. They are outside the changed lines, so they were NOT CHANGED and are reported.
3. **Grok C2 P1: "unreachable code after if __name__ (master_automation.py:437)".** This predates the change: a nested
   `def run_newsletter` that nothing calls, recorded in docs/audits/nostr-worker-commit. master_automation.py is
   unchanged here. NOT CHANGED.
4. **GPT-4o P1: "retry logic for external API calls (article_automation.py:837)".** The Grok review call is unchanged
   code, and the request is generic. A retry would add paid calls to every cycle. NOT CHANGED.
5. **GPT-4o C2 P2: "except BaseException too broad" (article_store.py:133).** This is deliberate. The handler only
   rolls back the open transaction and re-raises, so it hides nothing, and KeyboardInterrupt or SystemExit in the
   middle of a save rolls back too. NOT CHANGED.
6. **GPT-4o P2 "more logging around DB operations", Grok P3 "docstring: module vs instance" (article_automation.py:274).**
   The docstring says `store: services.article_store`, which is the module that is passed. Generic; NOT CHANGED.

GPT-4o and Grok asked for no code change: no finding of theirs concerns a changed line that misbehaves.

## HEIMDALL PANEL, ROUND 1 (12:09:48-12:22:36 ET, panel qwen3.8-27b, gemma-4-31b, gpt-oss-20b; $0.0287)
Given the three changed files in full plus their diff (round1/heimdall/).

- **Cycle 1.**
  - gpt-oss: PASS, no findings.
  - qwen: no verdict. Its reply content was empty (finish "stop", 19,460 completion tokens). Its prompt was reported
    as exactly 32,768 tokens, against 34,957 for gemma, so its input was probably cut. Its reasoning ends "My final
    verdict is PASS with a couple of low-severity notes". One of those notes is gemma's F1/F2 below, called a
    "latent issue".
  - gemma: FAIL, with two findings, both high.
    - F1, story_dedup.py:46: `_get_recent_headlines` reads only through `services.article_store`, which does not
      resolve in the website (cwd core/), so the except returns [] and dedup passes everything.
    - F2, story_dedup.py:128: the same for `enforce_category_rotation`, whose except returns False.
- **Cycle 2.** qwen voted DISAGREE on F1 and F2, and so did gemma on its own findings: "the website never calls"
  these functions. gpt-oss used all 32,768 completion tokens without a reply, so no vote.
- **Consensus:** none. F1 and F2 were "raised but not agreed".

**Checked against the code.**
- The premise "the website calls these" is false today. `git grep` over the live tree's tracked .py (docs/archive
  left out) finds story_dedup used only in services/article_automation.py:
  - the import at line 20;
  - the two calls inside run_article_generation_cycle (818 and 887-888 in the worktree), which the website never
    runs.
  - No untracked .py in the live tree uses it.
- The defect is still real as a change of behaviour. Round 1 deleted the module's ORM code, so any caller without a
  store would silently lose its dedup. LAW 3 rules that out. qwen's reasoning saw it too.
- **Accepted; second pass below.**

## SECOND PASS (from file times: gemma's reply 12:17:39, story_dedup.py 12:19:13, suites 12:20:04, mutations 12:24:59, gospel 12:27:30 ET)
- **The change:**
  - services/story_dedup.py was restored from HEAD, then given `store=None` on each title-reading function, handed
    down from is_topic_oversaturated_v2 and is_same_story_gpt.
  - With a store, the titles come from article_store. With None, the original ORM code runs. This is the pattern of
    the two article_automation helpers.
  - run_article_generation_cycle passes `store=article_store` at 818 and 888.
- **Tests (tests/test_article_store.py, now 23):**
  - A new cycle test: the keyword count reads the saved titles.
  - A new WebsitePathTest checks seven read helpers. For each, with no store and through the real core/models.py in a
    Flask app context, it gives the same answer as the store on the same rows.
  - Four suites offline, with the live instance read-only: pytest_exit=0, 69 passed, 9 subtests passed.
- **Mutation:** 36 of 36 killed, the control passed, and the files were restored byte-identical (sha256sum -c OK).
  - The new mutants: C13 and C14 (a call site drops the store), D1-D7 (the store is lost on each path), and W1 and W2
    (the website's ORM branch reads the wrong rows).
- **The gospel:** THE CHANGE, FACTS and FIRST ROUND were updated for round 2.

## ROUND 2 (12:27:47-12:28:33 ET, package 191,856 characters, files as in SHA256_AS_AUDITED.txt)

### Law compliance (the gate)
| Law | GPT-4o C1 | GPT-4o C2 | Grok C1 | Grok C2 |
|-----|-----------|-----------|---------|---------|
| 1 no website app on the daemon path | COMPLIANT | 100/100 | COMPLIANT | 100/100 |
| 2 the row is the website's own | COMPLIANT | | COMPLIANT | |
| 3 website behaviour unchanged | COMPLIANT | | COMPLIANT | |
| 4 fresh Nostr OG only, no paid call without one | COMPLIANT | | COMPLIANT | |
| 5 gates read the table; cooldown before the image | COMPLIANT | | COMPLIANT | |
| 6 atomic, safe writes | COMPLIANT | | COMPLIANT | |
| 7 owner orders hold | COMPLIANT | | COMPLIANT | |

No VIOLATION and no PARTIAL: **0 FAILs.**
- OVERALL: GPT-4o 92 then 93; Grok 94 then 95.
- P0 and P1: none from either model.
- Production ready: GPT-4o "Yes, with conditions" (monitoring, logging); Grok "Yes. No conditions required".
- On the second pass, Grok C1 says for LAW 3: "story_dedup.py:48-60, 134-142 ... retain the original ORM branches when
  store=None". Its Section 1 adds: "The story_dedup None paths are untouched and still execute the original ORM code."

### Findings, each checked against the code
1. **GPT-4o P3 "enhance logging detail" (article_automation.py:948).** Lines 948-953 are the cycle's outer except,
   which this change does not touch. It already logs the error, prints the full traceback and returns it.
   NOT CHANGED.
2. **GPT-4o P2 "advanced monitoring and alerting"; C2 "more comments".** Generic, and outside this change. NOT CHANGED.
3. **Grok P2 "keep the `if store is None` guard around _load_used_urls exactly as written" (281).** This asks for no
   change. The guard is the website's path (LAW 3).
4. **Grok P3 "duplicate affiliate functions" (1276-1340).** These predate the change, as in round 1. NOT CHANGED.
5. **Grok C2 "keep the article_store import inside run_article_generation_cycle".** It is at line 805, inside the
   function, with the comment that says why. No change.

## HEIMDALL PANEL, ROUND 2 (started 12:27:50 ET; stopped 12:51:10 ET at the owner's instruction)
Given story_dedup.py and article_store.py in full, plus the diff of story_dedup.py and article_automation.py, with
a question aimed at the second pass (heimdall/).

- qwen: **PASS, no findings**, confidence 0.92. It saw its whole input this time: 11,092 prompt tokens.
- gpt-oss: no verdict. It used all 32,768 completion tokens on reasoning (finish "length"). That reasoning ends "Thus
  no obvious defects". It weighs three possible problems, each answered by the code:
  - "the store branch doesn't filter None titles": articles.title is NOT NULL, and the ORM branches do not filter
    either;
  - "the article_store import may raise unhandled": it is inside the cycle's try (802), so the unchanged outer
    except catches it;
  - "self.store is never used": it is used at 526.
- gemma: no reply in 23 minutes 20 seconds. The owner said to skip the hung panel, and the run was stopped there.
  The tool writes audit.json and audit.md only at its end, so this round has neither.
- No seat raised a finding, so there was nothing for a cross-examination cycle to vote on.

## VERDICT
Both rounds: GPT-4o and Grok 0 FAILs. Heimdall's only finding (round 1, gemma F1/F2) was accepted and fixed in the
second pass. Round 2 has one PASS and no finding from the panel. **Land.**
