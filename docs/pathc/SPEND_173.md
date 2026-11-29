# SPEND 173: reported, estimated and launcher-closing, reconciled (29 Nov 2026, from the records only)

**Sources (all read only):**
- the one ledger `/home/ultron/pp_spend/SPEND_D20261125.json` (spend day from 21:10 ET Nov 25);
- the launch record `pp-lean tests/package/proof/ledger_20261126_021125/LEAN_LAUNCH.json`;
- that build's `package.log`;
- pp-lean's `data/builds/outcomes.jsonl` (build 173's line);
- `docs/audits/parallel/pp-selectid_HEIMDALL_DEADLINES.jsonl` in pp-lean.

The figures are computed by `pipeline/spend_ceiling.py`'s own functions on the ledger as it stands.

## The three figures

| figure | value | what it is |
|---|---|---|
| vendor-reported, every back-end (`usd_reported`) | **$1.064695** | xAI $1.012579 (Grok 4.20: $0.657019 in 62 calls; vision grok-4.7: $0.355560 in 4 calls) + Heimdall $0.052116 (in-house, 84 calls) |
| unreported, estimated or metered (`usd_unreported_estimate`) | **$0.262754** | Scribe $0.261374 (70 calls, 1306.78 s of audio, metered at $0.012/min; ElevenLabs reports no cost) + DeepSeek $0.001380 (2 writer probes, booked at list; no figure came back) |
| launcher-closing (`LEAN_LAUNCH.json` ledger.spent = `spend_ceiling.spent()`) | **$1.275333** | what counts against the ceiling: capped back-ends' reported dollars + every unreported estimate |

**Reported + estimated = $1.327449. The launcher closed on $1.275333. The difference is $0.052116.** It is exactly
Heimdall's reported total ($0.0326709 qwen3.8-27b, $0.0181847 qwen3.8-27b@low, $0.0007271 glm-5.3-flash, $0.0004356
gpt-oss-20b, $0.0000546 minimax, $0.0000433 gemma-4-31b).

`spend_ceiling.spent()` leaves Heimdall out on purpose. `UNCAPPED = ("heimdall",)` is ruling 118 (b): in-house,
recorded, never capped. So nothing is missing: the launcher's figure is the ceiling's own count, and the $0.052 is
in-house spend outside it.

## Other figures in the records, and why they differ
- **The list-price estimate (`usd_estimate`, $8.711395):** each call priced at list on its token counts, an upper
  bound. The 62 Grok calls alone list at $5.961, against $0.657 reported (11 %).
- **`package.log`'s "search: 0 line-up(s) of 8, $0.45 reported / $3.55 estimate":** the line-up search's own counter,
  one phase of the build only.
- **The outcome line:** `dollars: null`, INDETERMINATE at "start", "the build was stopped (SystemExit, exit 143)".
  The driver wrote it when SIGTERM ended the build, before any spend was summed for its line. The launch record shows
  the build stage at exit -9 after 3179.1 s. **Found, not changed:** the outcome line carries no dollars for a build
  that spent $1.275333 against its ceiling.
- **The stop:** at 03:00:28Z one xAI vision call (`visual_check`) billed **$0.196564** against its **$0.179014**
  reservation. That is an overshoot of $0.017550, 9.8 % of the reservation. The ledger stopped there ($1.275333 spent,
  $1.724667 room under the one-build $3.00 ceiling), and `reserve_tripped` put vision at list for the rest of the day.
  Under the STEP 6 policy (`pipeline/overshoot.py`) it passes all four tests:
  - share: 9.8 %, at most 15 %;
  - dollars: $0.0176, at most $0.03;
  - run total: $0.0176, the build's first overshoot, at most $0.10;
  - completion reserve: with one paid call in flight (B2), $0 was held at that settle. Spent after it was $1.275333,
    plus the $0.87 completion reserve in the build's log, = $2.145 ≤ $3.00.

  So it would have been booked, and the build would have continued past 03:00:28Z with vision reserved at list.
  The reserve's value at that minute is the build-start figure; the ledger keeps no later one.

## DeepSeek: the identifier situation, from recorded provider errors only
- **The identifier in use:** `heimdall:deepseek/deepseek-v4.1-flash` (vendor `heimdall/deepseek`).
- **What the deadline log records for it:**

  | kind | count | first | last |
  |---|---|---|---|
  | answered_slowly | 37 | 2026-11-13T02:03Z | 2026-11-17T17:06Z |
  | late_answer | 6 | 2026-11-14T02:18Z | 2026-11-14T17:45Z |
  | breaker_open | 5 | 2026-11-14T16:45Z | 2026-11-24T03:07Z |
  | breaker_close | 3 | 2026-11-14T17:11Z | 2026-11-14T18:40Z |
  | late_error "Unavailable: HTTP 503 503" | 20 | 2026-11-24T00:17:31Z | 2026-11-26T02:31:29Z |
  | missed_deadline | 42 | (its first lines carry no time) | 2026-11-26T02:30:16Z |

- **Builds 172 and 173:** the writer probe skipped it. Build 173's log reads "deepseek/deepseek-v4.1-flash SKIPPED
  (ProviderError: ... every back-end unavailable ...) 45.4 s", and its two probes are in the ledger with no reported
  cost.
- **What the records show:** the identifier answered until 17 Nov. From 24 Nov every recorded failure is an HTTP 503
  "Unavailable" or a missed deadline. **No recorded error names the identifier as unknown** (no 404, "model not found"
  or "invalid model"). So the records do not show that the identifier was renamed or retired, and no replacement is
  proposed.
