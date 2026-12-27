# /media, /podcasts, /series/…

Rebuilt: `core/design_f/media.py`, `core/design_f/shows.py`, `templates/f/media_hub.html`, `templates/f/podcasts.html`, `static/js/pp-player.js`.

| Page | Before | Now (desktop / phone) |
|---|---|---|
| `/media` | 22.3 MB | 411 KB / 328 KB |
| `/podcasts` | 1.8 MB | 333 KB / 250 KB |

- Episodes come from the feeds the site already stores. No page view waits for another site.
- Nothing is asked of a podcast host or YouTube's player until the visitor presses play. Stills come from i.ytimg.com, without cookies or a referrer.
- The audio player stays while the list is filtered, keeps the place in this browser, and says so when a file does not load.
- An episode published as audio and as video is one entry with both. Shorts are left out.
- Coin Bureau and "Preston Pysh / TIP" cover more than Bitcoin (the second now publishes stock analysis): only their episodes about Bitcoin are listed.

## Corrected or removed

| Old text or element | Why |
|---|---|
| "Guy Swann & Mark Moss" as hosts of Bitcoin Boomers (`/media`) | The show's own site names Gary Leland, Lawrence Lepard and Bob Burnett. |
| youtube.com/@TheBitcoinBoomers | 404. The channel is @BTCBoomers. |
| open.spotify.com/show/5GKKDM7mhWuiKpvYCkmqkA | "Page not found". No replacement on the show's site, so there is no Spotify link. **Owner: please send the right one.** |
| x.com/btc_boomers | The show's site links x.com/boomer_btc. |
| Spotify and Fountain links of Cypherpunk'd | They led to the front pages of those services, not to the show. |
| youtube.com/@ProtocolPulse for Cypherpunk'd | The videos are on @Cypherpunkd_Podcast. |
| "58+ episodes" | The list has 46 series episodes; the six Boomers episodes were counted twice. The page now gives the number for each series. |
| "KOL Intel" / "KOL Signals" | Not people: the column showed our own price, fear and greed and hashrate values, plus our articles. |
| Signal scores on episodes | A count of keywords in the title. |
| "17 feeds aggregated" | Typed in. Ten shows have delivered an episode in the last 60 days. |
| `/series/everything-divided-by-21-million`, `/series/bitcoin-for-beginners` | Placeholder videos ("example_vid_1") with invented titles and lengths; the page answers 500. Now leads to the real series on `/podcasts`. |

## For the owner

These feeds have stopped delivering and need a new address in `services/media_feed_service.py`: TFTC (last episode 30 June), What Bitcoin Did audio (25 March),
Citadel Dispatch (25 March), Bitcoin Audible audio (19 March), The Bitcoin Layer.
