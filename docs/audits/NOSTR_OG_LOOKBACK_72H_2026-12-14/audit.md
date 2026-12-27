# Heimdall audit

**Question:** CONTEXT. Protocol Pulse's article automation uses the best Nostr note by a Bitcoin "OG" as an article source, published as "Nostr OG: <name>" with the link https://primal.net/e/<event id>. Since commit 9493dcf72 the feed worker subscribes by the 5 roster OGs' hex keys. Two windows decided which notes count, and both were 24 h: the worker's REQ "since" (SINCE_S) and the article source's age filter (get_nostr_topic(hours=24) in _nostr_og_source). At 24 h the relays returned 0 notes from the 5 authors most hours. At 09:17 ET on 2026-12-14 both answering relays sent EOSE with 0 events at 24 h, and 10 events at 72 h. The owner chose 72 h.

THIS CHANGE (the diff is shown; nostr_feed_worker.py and the UNCHANGED nostr_radar_bridge.py are shown in full):
- services/nostr_feed_worker.py: new module constant NOSTR_OG_LOOKBACK_HOURS = 72 (line 50, with a comment above it). SINCE_S = NOSTR_OG_LOOKBACK_HOURS * 3600 (line 81). _build_req (unchanged) uses since = now - SINCE_S.
- services/article_automation.py: line 25 imports NOSTR_OG_LOOKBACK_HOURS from services.nostr_feed_worker inside the existing try block (lines 23-30). _nostr_og_source (line 393) now calls get_nostr_topic(min_score=40.0, hours=NOSTR_OG_LOOKBACK_HOURS) at line 401, which was hours=24.
- tests/test_nostr_og_feed.py: one new behavioural test.
  - A signed note 1 h inside the lookback is at or after the REQ's since, and becomes the article source.
  - A note 1 h past it is before since, and is not used even when a relay sends it anyway.

UNCHANGED CODE THE CHANGE RELIES ON (not all shown; cited so you need not guess):
- article_automation.py:23-30: `try:` imports the bridge (line 24) and the constant (line 25), then sets NOSTR_BRIDGE_AVAILABLE = True. `except ImportError:` sets NOSTR_BRIDGE_AVAILABLE = False, get_nostr_topic = lambda: None, and get_nostr_status = lambda: {}.
- article_automation.py:428-440, select_best_source: `if NOSTR_BRIDGE_AVAILABLE:` then try: `source = self._nostr_og_source()`, except Exception: logs "[NOSTR] Bridge error" (439) and falls back to the RSS sources. So _nostr_og_source never runs when the import block failed.
- article_automation.py:411-413: a source URL already in self.used_urls is skipped.
- Import chain: nostr_radar_bridge.py:14-17 imports services.nostr_signal_service in try/except ImportError. nostr_signal_service.py:19 imports services.nostr_feed_worker at module top. So when line 24 succeeds with the signal service available, line 25 is a lookup of an already-loaded module.
  - At import, nostr_feed_worker needs only the standard library: coincurve is imported in try/except ImportError, and websocket only inside the relay loop (line 238).
- Timestamps: live signals carry created_at = datetime.utcfromtimestamp(created_at).isoformat() + "Z" (nostr_signal_service.py:602). The bridge compares it with datetime.utcnow() - timedelta(hours=hours) (bridge line 32). Both sides are UTC.
- The other bridge callers keep their own windows on the same feed: line 153 (hours=6), get_daily_spotlight (177, hours=24 default) and line 205 (hours=24). The worker's cache only bounds what they can see.
- Volume: the cache holds CACHE_SIZE = 50 notes, newest by created_at; REQ limit is 100. The 5 authors' 72 h query returned 10 events, replies included; the worker drops replies. On reconnect the REQ is re-sent and events are deduplicated by id (_record_event).
- master_automation.py imports article_automation inside its cycle (line 93), after start_nostr_worker() at startup.

KNOWN AND ACCEPTED (do not report):
- The value 72 is the owner's product decision.
- While article saves fail (a separate error that predates this change), the same note can be chosen again on the next cycle: used_urls is loaded from the database that the failing save never writes.
- is_top_og is never true for live signals (og_id carries the hex key). This predates the change.

CHECKS:
1. After this change, is there any path on which the worker and the article source use different windows? For example: another caller of _nostr_og_source or get_nostr_topic with its own hours, a second definition of the constant, or the constant read before it is set.
2. Can line 25 fail in a way the existing `except ImportError` does not catch, and so stop services.article_automation from importing at all? Compare with what the same try block already imported before this change (line 24, and its chain).
3. Does a 72 h window break anything downstream? Consider:
   - REQ limit 100 and CACHE_SIZE 50 against five authors' volume.
   - Re-sent events on reconnect.
   - The other bridge consumers, which use their own hours.
   - Any age term in get_live_signals_from_feed_worker scoring that would push a 2-3 day old note under min_score 40.
4. Boundaries: since = int(now) - SINCE_S, and the bridge cutoff is utcnow() - timedelta(hours=72). Is there an inconsistency at the edge that matters?
5. Is the new test behavioural, and does it fail when only one of the two windows changes? (Measured: widening only the worker, or only the article source, makes this test fail; the 16 other tests still pass.)

Report only real defects in this change, each with file:line and the quoted code. Severity: critical, high, medium, low.

**Panel:** qwen27b, gemma, gptoss  |  **Cost:** $0.0065
## Consensus findings (majority of panel agrees)
- none

## Raised but not agreed
- none

## Added in cross-examination (not voted on)
- none
