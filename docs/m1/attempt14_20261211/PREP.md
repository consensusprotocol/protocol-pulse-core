# Attempt 14: can it deliver? (the execution owner's order of 11 Dec 2026 11:15 ET; written 11:28 ET)

## THE BLOCKER FIRST: TODAY'S NEW VIDEOS NEVER REACH THE POOL (the word pass, 11:20 ET)
- pp-ingest is repaired: it lists and mines today's videos again. The word pass refuses them, and an m1 clip needs it:
  the pool takes only sentence-ready moments.
- THE WORKER: production's pipeline/word_pass_worker.py (PID 3119100, running since 23 Nov 20:20 ET; its log
  /home/ultron/protocol_pulse/logs/word_pass_worker.log). It downloads each video's audio through production's
  pipeline/transcript_store.download_audio -> _ytdlp: `yt-dlp --no-warnings --cookies data/yt_cookies.txt -f
  bestaudio[ext=m4a]/bestaudio ...`:
  - the shared ~/.local/bin/yt-dlp 2026.08.19 under /usr/bin/python3 (3.10);
  - no JavaScript runtime;
  - always with the cookies.
  That is the combination measured at 09:20 ET to fail. Without cookies and with deno, the same videos download.
- WHAT IT REFUSED TODAY (its own rows, production data/editorial/moments/word_pass.jsonl; "audio download failed ...
  HTTP Error 403: Forbidden"): 142 moments.

  | video | moments | refused at (ET) |
  |---|---|---|
  | Jack Mallers 4rRqSX8-TR4, "Why AI Won't Destroy Bitcoin" | 65 | 11:20 |
  | Bankless h2Aq8jsx0ak, "Bitcoin May Never Be the Same After This" | 50 | 06:49 |
  | 3FouI-Xj4tE, "AI Cryptography Breakthroughs Spark Fears of a Bitcoin Doomsday" | 18 | 11:20 |
  | -0C2qjngZ0A, "CRYPTO CRASH: Bitcoin TANKS as Google raises major security..." | 8 | 10:35 |
  | Kitco WsA16GKA-TI | 1 | 01:59 |

  185 of today's rows are sentence-ready, the last written at 02:47 ET. Since then, no row has been sentence-ready:
  every video it reached was refused or not ready.
- THEY ARE NEVER RETRIED. The worker's block guard recognises only YouTube's sign-in wording ("Sign in to confirm
  you're not a bot"): a 403 is written as the moment's own failure, and passed_ids never works a moment with a row
  again.
- WHAT IT NEEDS (its session's tree; production untouched by me):
  1. Its yt-dlp with a JavaScript runtime (--js-runtimes deno:/home/ultron/.deno/bin/deno), on a current yt-dlp
     (2026.12.6 needs Python >= 3.11: a private venv as pp-m1's, never the shared ~/.local/bin one).
  2. No cookies first. The cookie session gets 403 on media even with the runtime.
  3. A 403 counted as the platform's failure, as the sign-in wording is: its control-video check, so the moments are
     retried, not refused.
  4. The 142 rows above re-queued: their rows taken out of passed_ids' reach.

## 1. THE EPISODE'S OWN ENUMERATION AND SHORT LIST, NOW (dry, free; 11:10-11:19 ET)
- HOW:
  - enumerate_dry.py runs m1/lineups.py at each window exactly as launch_episode runs it: --story-hours W --top 0
    --json, --delivered with the 8 pins of episode.delivered_pins, in build_env's environment.
  - shortlist_dry.py builds the registry launch_episode builds: 181 recorded refusals, evidence on 157 cuts, 8
    delivered stories. It runs it through editor.ranked_candidates and episode.choice_of.
  - Nothing was asked of any vendor.
- THE RESULT:

  | window | line-ups (in every order) | stories | short-listed | entirely banked | need only pair checks |
  |---|---|---|---|---|---|
  | 12 h | 0 | 0 | 0 | 0 | 0 |
  | 24 h | 21 (112) | 3 | 0 | 0 | 0 |
  | 48 h | 40 (182) | 3 | 0 | 0 | 0 |
  | 72 h | 2031 (7902) | 15 | 0 | 0 | 0 |

- PLAINLY: no line-up is short-listed at any window. None is made entirely of banked clips; none needs only pair
  checks. On this pool, attempt 14 would end as an editorial abstention ("no suitable material passed") with nothing
  paid but the Heimdall probe.
- WHY (why_w24.txt, why_w48.txt, why_w72.txt; each line-up's own clips in its own roles, as the registry judges):
  - 24 h: all 56 opener-and-set keys hold a clip refused on record:
    - the render's lock: Altcoin Daily 6c251094, Bitcoin Mechanic a93b67a6, Natalie Brunell 401f4899;
    - the second listen: Natalie Brunell 066243f7 and 0995fea4, Altcoin Daily 1f90addd;
    - the hook bar as an opener: Natalie Brunell 4e938cdd, Bitcoin Mechanic 08f43452.
  - 48 h: all 91 keys, the same way.
  - 72 h: 3951 keys:
    - 3628 hold a refused clip;
    - 316 have a slot without an alternate (292 of them cross-story);
    - the last 7 (cross-story) lose their alternates to the related-only rule.
  - The cuts that block the most at 72 h: Fox Business bacd6922 (step A), Digital Asset News 6806e890 and Yahoo
    Finance 9d443ea7 (the visual check), Scott Melker 167c47af (the out edge), Simply Bitcoin ed976cdc (step A),
    Bitcoin Magazine 9ec71085 (the second listen), Simply Bitcoin a19d0f65 (the lock).
  - Every refusal on record is an answered verdict: lock holds (rulings 162, 72/84, 73, 143), step A, cuttability, the
    visual check (ruling 93), the hook bar, the out edge. None is a download failure from the outage (searched: 0).
  - The quantum story (about 3500 of the 72 h keys) is used up: refused on record, or delivered in build 211.
- THE BANK'S CLIPS IN IT:
  - 3 of the 14 were delivered in build 211 and are out with its pin.
  - Natalie Brunell 4e938cdd, Simply Bitcoin 6a88cc67 and Bitcoin Mechanic 08f43452 are in 24 h and 48 h line-ups,
    each next to a refused clip.
  - The rest are in no line-up of the episode's enumeration: their hand line-ups were assembled by hand.

## 2. BANKING (paid, at most $0.45, keeping $1.20): NOTHING SPENT
- Nothing to bank: no line-up is short-listed at any window, so no never-asked clip belongs to one. $0 spent. The day
  D20261210 stands at $3.2891 of $5.00 (room $1.7109).
- Channels skipped for their crop record (ruling 93 refusals on record):
  - a lower third the 9:16 crop cuts: Bitcoin Magazine, Digital Asset News, Altcoin Daily, CoinDesk, Bloomberg
    Television;
  - a ticker: Fox Business;
  - a logo the 9:16 crop cuts: Scott Melker, Yahoo Finance;
  - a logo not whole in the 16:9: What Bitcoin Did.
- THE PLAN:
  - The free pool check every 30 min (the order of 03:00 ET) runs these two tools, the episode's own enumeration and
    short list.
  - When a short list appears, its never-asked clips are banked (24 h first; the skip list above) within the $0.45,
    before 21:10 ET. The cost is stated in STATUS first.
  - New line-ups at 12 h and 24 h need today's videos in the pool, so the word pass first.

## 3. THE EPISODE USES THE BANK, NEVER PAYS FOR IT AGAIN; THE REVIEW CARD CARRIES THE LOGO
- (a) THE RANKING USES THE BANK:
  - On the real records: episode.recorded_evidence() reads all seven bank folders. Every banked clip's single-clip
    checks are evidence; the three openers (Swan 2ad87158, Simply Bitcoin 16c571e2 and 6a88cc67) score 7 of 7 as
    openers.
  - The test (tests/m1/test_m1_bank_reuse.py, pp-m1 538baa53c) runs launch_episode itself with a bank folder written
    as bank.main writes it. The episode screens the banked line-up first, its evidence 7 + 5 + 5; without the folder,
    the bigger story first.
- (b) NOT PAID AGAIN:
  - The bank, the screen and the seal build one router on one record (proof_ledger.build_router, proof_ly.REPLIES).
    It serves an ask identical to a recorded one live, with nothing sent and nothing booked (tested).
  - The screen also seeds the bank folders' visual and out-edge answers (tested).
  - THE REAL RECORD AGREES (replies_by_seal.txt):
    - builds 208, 209 and 210, sealed on banked clips only, wrote NO new visual, exclusion, out-edge,
      second-listen or hook answer;
    - they paid only the line-up's own checks (step A after its predecessor / the context gate, the blind verdict,
      value, fidelity, the speaker check): the ledger moved $0.0792, $0.0462 and $0.0839;
    - the seals of 203-206, on unscreened clips, paid the visual check and the rest each time.
- (c) THE REVIEW CARD (pp-m1 4e5fe5ca2):
  - episode.visual_flags lists every flag the visual check sealed on the pin, one plain sentence each; the check's own
    reading of any text is quoted as its reading.
  - The ruling-93 logo now reads: "Clip 2 (Simply Bitcoin): a logo (the visual check read its text as "Loot") shows
    whole in the 16:9 version; the 9:16 crop leaves it out in every frame the check looked at (ruling 93: eligible,
    flagged for your review)."
  - episode.review_flags joins the attestation's, the narrow rulings' and the visual check's flags, each once, in the
    END card of the episode and of the hand route alike.
  - No rule changed. The two sealed pins on record both carry such a flag: build 211's "Loot" logo and the 2 Dec
    pin's "SUPER BITCOIN" logo, whole in both formats. The old composition could carry neither to a card.
- TESTS: tests/m1 373 passed. 11 of 11 mutations killed (mutations.txt).
