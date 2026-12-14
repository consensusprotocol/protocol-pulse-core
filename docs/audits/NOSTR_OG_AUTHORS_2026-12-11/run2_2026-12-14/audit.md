# Heimdall audit

**Question:** CONTEXT. Protocol Pulse's article automation uses the best Nostr note by a Bitcoin "OG" as an article source, published as "Nostr OG: <name>" with a link to the note. Before this change OG_ROSTER had no pubkeys, so no note could ever be attributed, and the worker subscribed to #bitcoin/#btc notes from anyone.

UNCHANGED CODE THE CHANGE RELIES ON (not shown, cited so you do not have to guess):
- article_automation.RealNewsArticleGenerator._nostr_og_source (services/article_automation.py:392-425): takes get_article_priority_topic(min_score=40, hours=24)['source_signal']; refuses any id that is not 64 lowercase hex (406-408); cites https://primal.net/e/<id> (409); skips a URL already used (410-412); reads author_name as the OG name (405, 420).
- select_best_source (services/article_automation.py:430-438) calls _nostr_og_source inside try/except Exception and falls back to RSS on any error.
- master_automation.py:33-34 imports start_worker and get_stats from services.nostr_feed_worker at module top; master_automation.py:403 calls start_nostr_worker() once at startup. Nothing else in master_automation imports nostr_signal_service before that call.

THIS CHANGE (the 5 files are shown in full):
- services/nostr_nip05_resolver.py (new): resolve "name@domain" through https://<domain>/.well-known/nostr.json?name=<local> (NIP-05). Redirects refused (_RefuseRedirect, 45-52), only 64-char lowercase hex accepted, every outcome recorded in data/nostr_nip05_cache.json (atomic replace), definitive answers reused for 7 days. Used only by one-time key-selection tooling; nothing in the automation calls it.
- services/nostr_signal_service.py: 5 of the 32 OG_ROSTER entries (47-86) carry a hex "pubkey". Only the roster lines, the comment above them and one matching line changed. get_live_signals_from_feed_worker (549-) matches og["pubkey"] == event pubkey.
- services/nostr_feed_worker.py: one subscription {"kinds":[1],"authors":<roster keys>,"since":now-24h,"limit":100} (_build_req 128-). _accept_event (209-) caches a relay EVENT only if kind 1, author in the roster set, not a NIP-10 reply (_is_reply 164-), and authentic (_event_is_authentic 139-: NIP-01 id recomputed, BIP-340 signature checked with coincurve 21). _record_event (175-) keeps the newest CACHE_SIZE notes by created_at. start_worker (306-) starts no thread when coincurve is missing or no roster key exists. _og_authors (115-) imports OG_ROSTER lazily because nostr_signal_service imports this module at its top (line 19).
- services/nostr_radar_bridge.py is UNCHANGED, shown for the data flow (get_hot_nostr_signals, get_article_priority_topic).
- tests/test_nostr_og_feed.py (new): 16 offline tests, network refused except loopback. 11 scratch mutations of the protections each make at least one test fail.

SECOND PASS. A first audit cycle on 2026-12-11 (same panel) passed the change; qwen raised 3 low findings, all fixed since: F1 get_stats now reads _relay_status under _lock (nostr_feed_worker.py:378-384); F2 resolve_nip05 catches OSError from _save_cache and still returns the answer (resolver 161-164); F3 the dead og.get("npub") comparison is removed (nostr_signal_service.py:573). Check that each fix is correct and complete.

How the 5 keys were chosen (outside the code; re-checked live 2026-12-14 with the same outcome): each entry's NIP-05 resolved to the key; the key's newest signed kind-0 profile names that person and claims a NIP-05 that resolves to the same key; at least 2 other roster keys follow it (kind 3). Two resolved keys were refused (one belongs to a different person than the roster entry names).

CHECK EACH, citing file:line:
1. Is there any path by which a note NOT signed by the key it is attributed to, or a reply, or a note by a non-roster key, reaches get_cached_events() and so the article source?
2. Is _event_is_authentic a correct NIP-01 check (field order, json.dumps separators/ensure_ascii, utf-8, sha256 vs id, BIP-340 verify of the 32-byte id)? Can any input raise out of it, or make it return True for an altered event?
3. Is _is_reply correct for NIP-10: "e" tags with marker "root"/"reply", unmarked positional "e" tags, "q" quote tags, and other markers?
4. _record_event: does a full cache always keep the newest CACHE_SIZE notes by created_at? Any mutation of _events_cache or _relay_status outside _lock? Thread-safety of the 4 relay threads against get_cached_events/get_stats.
5. Resolver: NIP-05 compliance, the redirect refusal (does build_opener(_RefuseRedirect) really stop urllib following 301/302/307/308?), TTL logic in _fresh, the cache write, and any exception that can escape resolve_nip05.
6. Import order: can the lazy import in _og_authors deadlock or fail when master_automation imports nostr_feed_worker first and calls start_worker() before anything imports nostr_signal_service?
7. Do the tests check behaviour (a stub at the seam, the effect denied) rather than restating constants? Name any test that could pass with the protection it names removed.
8. Can an authentic top-level note by a roster author, created inside the 24 h window, fail to reach the cache while the worker runs (the REQ limit of 100 also counts replies; relays re-send history on every reconnect; eviction)? Can an old or future-dated note displace a current one?

SEVERITY: critical = can publish a note under the wrong person's name, fabricated or altered content, crash or stall the automation loop, or lose data. high = wrong behaviour that degrades output. medium/low = robustness or clarity.
OUT OF SCOPE (not judged here, say nothing about them): style; the scoring weights in get_live_signals_from_feed_worker; the relay reconnect cadence (a 30 s quiet socket is closed and reopened, pre-existing); ingest_from_relay (no live caller; its route is not served); the unrelated core/app.py import error that currently stops master_automation saving any article; which people the roster should contain.

**Panel:** qwen27b, gemma, gptoss  |  **Cost:** $0.0130
## Consensus findings (majority of panel agrees)
- none

## Raised but not agreed
- none

## Added in cross-examination (not voted on)
- none
