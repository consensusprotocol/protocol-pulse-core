# /terminal (also /signal-terminal)

Rebuilt: `core/design_f/terminal.py`, `core/design_f/readings.py`, `templates/f/signal_terminal.html`, `static/js/pp-terminal.js`, `static/js/pp-chart.js`.
First load 157 KB, 11 requests, one outside host (mempool.space). Old page: 251 KB, 10 contrast failures, one failing call, layout shift 0.069.

## What the page shows and where it comes from

| Part | Source | State shown |
|---|---|---|
| Price, 24 h change, blocks, fees, mempool, hashrate, difficulty | mempool.space, read by the browser | LIVE / STALE / UNAVAILABLE per tile, with the time of the check |
| 7 days, 30 days, 1 year | live price against our price history | not shown when the history is missing |
| Price history | Blockchain.com daily averages to 31 Jan 2023 (shipped as `price_history.json`), mempool.space after that | table beside the chart |
| Bitcoin issued, next halving | calculated from the block height | follows the block tile |
| Fear and greed | Alternative.me | panel state (15 minutes) |
| Expected volatility, put/call, funding, open futures | Deribit, from our recorder | panel state, with 90 days of history |
| Active addresses | Coin Metrics, from our recorder | same |
| Coin days destroyed | Blockchair, from our recorder | same |
| Gold, S&P 500, 10-year yield, dollar index | Yahoo Finance, from our recorder | same, "last trade when closed" |
| Lightning | mempool.space, only records at most three days old | its date |
| Network monitor | our own event log | the time of each event |

"Unusual today" is a plain rule: a reading is listed when it is higher or lower than on nine out of ten of its last 90 days.

## Removed because the old page could not support it

| Old text or element | Why |
|---|---|
| Prediction markets, "N markets tracked • Sources: Polymarket + Curated Intel • Live" | `services/polymarket_service.py` lines 74 to 86 fill the list with eight typed-in questions and odds, for example "Will BTC reach $100K by end of 2026?" at 58.2 %. They never change. |
| Radar with MCX, EPX, IHX, OPX, FDX, OCX | The points moved with `Math.random()` (line 2793); several inputs are typed constants or a neutral 50. |
| "Convergence score" and its breakdown | The sum of those same inputs. |
| "DAY 706", "1.03x", "$63,800" | Typed into the page. On 27 December 2026 it is day 981 and 0.79 times; the price on halving day was $63,854. |
| "19.85M BTC" circulating | Typed in as the fallback. Issued at block 981,877: 20.13 million. |
| 7 and 30 day changes | Always 0.00 %. |
| "Miner reserves stable" | There is no miner data behind it. |
| Stablecoin supply ratio, NVT | Rest on typed values ($205 B, $1.36 T, a $68,000 price). |
| "Max pain" | The strike with the most open contracts, which is something else. |
| Paid panel "On-chain metrics" | Prints the word COMMANDER, also for members who pay. |
| Paid panel "On-chain charts" | Daily screenshots of other companies' pages; two of the seven show the wrong page. |

The services behind these still write the values (`polymarket_service.py`, `pro_metrics`, `signal_data_fetcher`, `sovereign_context_engine`). Other pages and the
newsletter may use them, so they are listed for the owner and not changed here.

`pulse_terminal()` in `core/routes_pages.py` is a second view on `/terminal` that is never served. `core/routes_auth.py` builds links from its name, so it stays.
