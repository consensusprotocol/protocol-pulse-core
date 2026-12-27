# /join and /yield (design F)

## /join: `templates/f/join.html`, handler `design_f/pages.show`
- Two plans with one button each, directly under the price. Prices unchanged: Commander $29 a month, Free Agent $0,
  Sovereign by invitation. A logged-in member sees "Open your hub" instead of a second offer to pay.
- The list names what a Commander account opens in the code today: the hub, the Commander dashboard, two tools on
  Panopticon and an API key.
- The old handler asked a price service on every visit for a figure in the header strip. The new page shows no price.

### Removed, with the old text
| Old text | Why |
|---|---|
| "WHAT COMMANDERS SAY" with three quotes: "The signal engine caught the ETF flow reversal 14 hours before CT. That alone paid for a year." (Commander since Jan 2026), "I replaced 4 subscriptions with Commander. The Oracle alone is worth it." (Mining fund analyst), "The daily Pulse Check is my morning ritual. Better than any newsletter." (Commander since Feb 2026) | We have no record of who said them |
| "Most Popular" on Commander | No figures behind it |
| Pulse Terminal, on-chain analytics and Lightning intelligence as Commander features | They are free for everyone |
| "Signal engine with real-time alerts", "Priority Oracle (faster, deeper)", "Sovereign team briefings" | Nothing in the code gives a member any of these |
| Sovereign: "Daily sovereign video briefings", "Private intelligence reports", "Direct analyst channel", "Custom alert configurations", "Institutional-grade data exports", "Priority feature requests", "Founding member recognition" | Same; the one Sovereign feature in the code is a monthly research question |
| The "Sovereign Access Terminal" form for an access code | It checked nothing: any code opened the normal register page, which ignores the code |

## /yield: `design_f/pages.never_built`
The page was never made; the address answered 200 with an empty shell. It now answers with the "not found" page. Nothing
links to it.

## Also here
`generate_todays_signal()` (only used by the oldest homepage template) had "146.47 T" and "~977 EH/s" typed into every
sentence. The data service never returned a difficulty, so even the "dynamic" sentence showed the typed-in figure. It now
builds one sentence from the last reading, or nothing.
