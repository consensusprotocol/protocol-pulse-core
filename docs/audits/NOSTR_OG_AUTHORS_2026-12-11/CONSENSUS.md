# CONSENSUS: Nostr OG authors (subscribe to verified OG pubkeys)

Change: services/nostr_feed_worker.py, services/nostr_signal_service.py, services/nostr_nip05_resolver.py (new),
data/nostr_nip05_cache.json (new), tests/test_nostr_og_feed.py (new). services/nostr_radar_bridge.py is unchanged and
was shown to the panel for the data flow.

Tool: `heimdall-audit` (Heimdall gateway), effort medium, 32,768-token reply budget, whole files.
Panel: qwen27b (qwen/qwen3.8-27b), gemma (google/gemma-4-31b-it), gptoss (openai/gpt-oss-20b).

## Run 1: 2026-12-11, first build (run1_2026-12-11/)

Cycle 1 ran 20:43-20:51 ET on the files hashed in run1_2026-12-11/SHA256_AS_AUDITED.txt. Cost $0.0111.
- qwen27b: PASS with 3 low findings:
  - F1: get_stats read _relay_status outside _lock.
  - F2: resolve_nip05 could raise OSError from the cache write.
  - F3: the og.get("npub") comparison was dead.
- gemma: PASS, no findings.
- gptoss: PASS, no findings.

Cycle 2 never finished: the session ended at 20:52 ET while it ran. It left no reply on disk.

## Second pass (in the files of run 2)

- F1: get_stats counts connected relays inside `with _lock` (nostr_feed_worker.py:378-384). Mutation M11 (read moved
  out of the lock) is killed by test_get_stats_reads_relay_status_under_the_lock.
- F2: resolve_nip05 catches OSError from _save_cache, logs it and returns the answer (resolver 161-164). Mutation M10
  is killed by test_unwritable_cache_does_not_lose_the_answer.
- F3: matching is `og.get("pubkey") == pubkey` only (nostr_signal_service.py:573).

## Run 2: 2026-12-14, final files (run2_2026-12-14/)

Run 2 ran 09:02-09:07 ET on the files hashed in run2_2026-12-14/SHA256_AS_AUDITED.txt, which are the committed bytes.
The question names the unchanged guards with file:line. Cost $0.0130.

Cycle 1:
- qwen27b: PASS, no findings. Its reasoning (52k characters) quotes the code for each of the 8 checks and for the
  three fixes.
- gemma: PASS, no findings. Its reasoning (11.5k characters) walks checks 1-8 with line numbers and marks F1, F2 and
  F3 fixed.
- gptoss: NO ANSWER. finish_reason was length at 32,768 completion tokens, all reasoning and empty content. It is
  counted as no answer, not as a pass.

heimdall-audit ran no cycle 2, because it cross-examines only cycle-1 findings and there were none.

Points the reviewers weighed and did not count as defects:
- The REQ limit of 100 also counts replies. A cold start could miss an older top-level note behind more than 100
  newer events. With 5 keyed authors posting a few notes a week, neither reviewer saw this happen in practice.
- A future-dated note signed by an OG stays in the cache as its newest note.
- A non-OSError raised from _save_cache escapes resolve_nip05. Only the one-time key tooling calls the resolver.

## Run 1, cycle 2: cross-examination on the final files (run1_cycle2_2026-12-14/)

This cycle ran 09:08-09:12 ET with the same settings and files as run 2. Cost $0.0097.
- How it was run: heimdall-audit's own ask() and its cycle-2 prompt (SYS2), loaded from the tool's source by a driver
  (run1_cycle2_2026-12-14/audit_c2_driver.py). The driver puts run 1's three cycle-1 findings to the panel against the
  final files.
- Seats: qwen27b and gemma. gptoss was left out because it gave no answer on this package in run 2.

Votes on run 1's findings:
- F1: both DISAGREE. Each cites nostr_feed_worker.py:378-384, now under the lock.
- F2: both DISAGREE. Each cites resolver 161-164 and the test.
- F3: both DISAGREE. Each cites nostr_signal_service.py:573.

So all three findings are fixed.

Missed: qwen raised 1 low finding and gemma none. The finding:
- get_live_signals_from_feed_worker sets `"og_id": pubkey` (nostr_signal_service.py:608), the hex key.
- So nostr_radar_bridge's `is_top_og` (`og_id in TOP_OGS`, roster ids; bridge line 55) is always False for live
  signals.

Ruling: real but pre-existing, and not fixed in this change.
- The line predates the change: HEAD has `"og_id": pubkey` at line 600.
- It changes no selection. With the author-only subscription every cached note is by a keyed OG. A keyed OG's note
  scores at least 30 + 35 = 65 (SIGNAL, tier 2) or 30 + 50 = 80 (ALPHA, tier 1). The ALPHA and SIGNAL branches of
  get_article_priority_topic therefore pick the same note the top-OG branch would.
- The proposed fix (og_id = roster id) is wrong as written. og_id also becomes the article source's 'pubkey' field
  (bridge line 51 author_id -> article_automation.py:421), where the hex key is the right value.
- A correct fix adds a separate roster-id field for is_top_og. That is a follow-up.

## Verdict

MERGE. Both cycles ran on the final files:
- Run 2, cycle 1: two answering reviewers passed with traced reasoning.
- Run 1, cycle 2: both answering reviewers voted that run 1's three findings are fixed.

No critical, high or medium finding remains. The one new low finding predates the change and changes no selection.

Total audit cost: $0.0338 vendor-reported (run 1 $0.0111, run 2 $0.0130, cycle 2 $0.0097).

Tests: 16 pass offline, and 11 of 11 scratch mutations of the protections are killed (rerun 2026-12-14).

## What this audit does not judge

- Which people belong in the roster.
- The scoring weights in get_live_signals_from_feed_worker.
- The relay reconnect cadence: a socket quiet for 30 s is closed and reopened. This predates the change.
- ingest_from_relay. It has no live caller.
- The core/app.py import error. It stops master_automation saving any article, and it predates the change.

## Key selection (outside the code)

- evidence/ holds the 2026-12-11 lookups and relay evidence and the scripts that made them.
- evidence/recheck_2026-12-14/ holds today's re-run, which gave the same outcome for all 34 NIP-05 lookups. The
  same 5 keys pass: each key's own signed kind-0 profile names the person, and 2-4 roster keys follow it.
- Each of the 5 hex keys also equals the BIP-173 decode, checksum valid, of the npub publicly known for that person.
