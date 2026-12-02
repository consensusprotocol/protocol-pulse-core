# Today's manifest (milestone 1), for the execution owner's review

Written 2026-12-02 15:18 EST from the pool read at 19:20 UTC (read at the 72 h maximum; the run's window is 48 h, below). Ages are at that read; the render's clock adds the time to launch. Driver input: docs/m1/MANIFEST_TODAY.json (manifest sha256 5590caf728d130d3).

## The story: Quantum computing fears miss the mark on Bitcoin security
Story id S-c2e32941905c541b2d60-3. The current argument across channels (stories files of 1-2 Dec): an AI / quantum threat to Bitcoin's encryption drove headlines, while the selling had already happened. Three channels carry three different moves: the timing (Simply Bitcoin), the mechanism under attack (Stephan Livera on how a Bitcoin key works), and how Bitcoin actually changes (Swan Bitcoin on the 2021 signature upgrade taking years). The newest file's own top story (worst month, capitulation) reaches only two channels after the render's rules, and its other groupings' clips are weaker (a garbled number, an opener on 'Lastly', an unattributed 'Opti said').

## The clips, in play order (3 channels, 38.31 s of clips)
1. **the opener: Simply Bitcoin**, video XqjS9fGZz2c, 20.6 h old, 7.86 s, cut 0bfe80ed561000fb23f2:
   "The low in Bitcoin came days before Elon's replies to an AI threat about cracking encryption. The selling came first, the story came second."
   - alternate 1 (added 2 Dec 16:50 ET, the owner's order): Simply Bitcoin, the same video, 22.3 h at 16:50 ET, 4.9 s, 3118591607b0b5f94036: "If someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin."
2. **clip 1: Stephan Livera**, video 5igJyvGw0Ws, 25.7 h old, 14.79 s, cut eb89edd78188a482a10b (whole sentences 13-14 of mined moment 4db17a7dba7bb34cfc19):
   "The way Bitcoin works is your private key, when you pick a number, that's somewhere between zero and two to the 256, you have this number. this number is then put through a bunch of modulo arithmetic to get to a public key."
   - alternate 1: Stephan Livera, 25.7 h, 14.72 s, 842e687c887fa8bdcfb4: "It actually, Bitcoin, all of Bitcoin's security is based on what's called a pseudo -Mersain Prime. Mersain was a mathematician. He realized that you could take two to the power of something minus one and you are able to actually find prime numbers. Those are called Mersane Primes."
   - alternate 2: Stephan Livera, 25.7 h, 19.79 s, c9d40eaeebddcc454d8f: "Now, Bitcoin is, I would say, related in that it does leverage. prime numbers. It actually, Bitcoin, all of Bitcoin's security is based on what's called a pseudo -Mersain Prime. Mersain was a mathematician. He realized that you could take two to the power of something minus one and you are able to actually find prime numbers."
3. **clip 2: Swan Bitcoin**, video HlJtscjvZqc, 27.8 h old, 15.66 s, cut e767562f67f501309265:
   "In 2021, Bitcoin did get a new way to sign transactions. That upgrade took nearly four years from the original proposal to the day it went live. and Bitcoiners spent more than a year debating how to turn it on."
   - alternate 1: Swan Bitcoin, 27.8 h, 17.49 s, d68a1061644f7ac844cd: "Now, some people want Bitcoin to set a deadline because someone with quantum machines could steal old coins. So suppose Bitcoiners agree to a hard cutoff. for the coins you mined in 2010. Your kids go to spend some of that Bitcoin a year later."
   - alternate 2: Swan Bitcoin, 27.8 h, 19.84 s, 2b9f503716277c7d6d81: "Now, some people want Bitcoin to set a deadline because someone with quantum machines could steal old coins. So suppose Bitcoiners agree to a hard cutoff. for the coins you mined in 2010. Your kids go to spend some of that Bitcoin a year later. They've got the key you left them."

## The host lines (the approved cloned voice), and where each plays
- No line between clips: minimum VO. If the blind check finds a join no viewer can follow, the clip after it is replaced by its listed alternate; no line is ever added.
- After the last clip, the closing line (17 words): "A scary headline travels in a day, while a change to Bitcoin takes years of patient argument."
  - rewrite 1 (used only if the line before it fails its checks, 18 words): "Fear runs on headlines, but Bitcoin's defenses run on math and on how slowly its rules can change."
  - rewrite 2 (used only if the line before it fails its checks, 18 words): "The real defense was never the math alone; it is that nobody can rush a change through Bitcoin."
  - none passing (value, fidelity, context, coherence): no closing line, flagged no_closing_line; under 60 s its length is flagged too (the owner, 2 Dec 2026: never stopped for length at 44.3-60 s).
- Voiced characters: the closing line 93 (its rewrites 98, 95); the sign-off is the render's own (it names the credited channels); the voice cap is 1,000 characters.

Title: "The encryption scare, and how Bitcoin changes"  
Caption: "the selling came before the encryption scare. bitcoin's keys rest on math, and changing how it signs takes years."

## The execution owner's review (2 Dec): accepted with two changes, then RUN
1. The closing lines in a new order. The former first line ("The real defense was never the math alone ...") asserts
   that slow change is a defense; no clip says that, and against a quantum threat slowness can be read the opposite
   way. The first line now states only what the opener and clip 2 establish; the former first line is the last rewrite.
   Each still has to pass its own checks; none passing = no closing line, flagged.
2. Length: no hard length rule (the owner, 2 Dec). A package that ends up with no closing line at 44.3-60 s ships with
   the release's sealed runtime flag (ruling 148 (1): its G5 accepts 44.3-72 s measured, segment_v1/qa_gates.py:42-70),
   recorded as owner-authorized 2 Dec on the pin's runtime row and in the record. No other gate changed: a closing line
   still has to land 60-70 s (every combination below does).

## Why this line-up, and what it leaves out
- The order makes one argument: the sell-off came before the encryption scare (the opener), what such a crack would
  have to break, a Bitcoin key (clip 1), and why the real protection is social: a change to how Bitcoin signs took years
  (clip 2). The closing line states only what the opener and clip 2 establish (a headline travels in a day, a change
  to Bitcoin takes years); it names no channel, states no number, and is one sentence.
- Left out on purpose: Scott Melker's guest cut "They tell you that it's the end of the world and they're the only ones
  who can fix it ..." (7cUoPQjg6gg). The party accused ("they") is named only in the sentences before the cut, so the cut
  would present an accusation without its target. The whole passage with the name is 22.8 s, over the 20 s rule.
- Left out: BTC Sessions' "Bitcoin is a protocol that runs on software where encryption is sort of core to the edifice."
  (its speaker's thought continues into the next sentence: the out-edge check would refuse it).
- No line between clips (minimum VO). If the blind check finds a join no viewer can follow, the clip after it is
  replaced by its listed alternate; the driver never adds or drops a host line.

## The window, the ages, the length
- Window: 48 h, the narrowest of 12 / 24 / 48 / 72 h that admits a three-channel line-up here (the 12 h stories reach
  two channels after the render's rules; these clips are 20.6-27.8 h old at the pool read, so 24 h would exclude two of
  them). Launch command: `--window-h 48`. Each clip's age at the seal is sealed on the pin (age_h_at_seal).
- When it can run: none of the seven clips (picks and alternates) is time-sensitive by the builder's rule
  (pipeline/package.py:362-367: the miner's flag, recency words, a current price), so the render's 24 h hold (release
  pipeline/pinned.py:216) does not apply. The window does: the oldest pick (Swan Bitcoin, published Tue 1 Dec 10:33 ET)
  must be sealed by Thu 3 Dec 09:03 ET (48 h less the driver's 1.5 h render margin, m1/seal_manifest.py:325-326). With
  the 7200 s deadline: launch today by about 19:00 ET (the spend day ends 21:10 ET), or from 21:10 ET today until
  Thu 3 Dec 07:03 ET at the latest (the next spend day).
- Length (the release's estimate: clips + the closing line at 2.5 words/s + 1 s + 14.3 s tail): 60.3-70.0 s in every
  combination of picks and alternates with any of the three closing lines (checked with the driver's own code).

## Known risks (stated, not judged: nothing here asks a model)
- The opener has ONE alternate (Simply Bitcoin 3118591607b0b5f94036, the same video). With the picks and a closing line it lands 57.45-57.85 s, under the 60 s a closing line needs, so it seals only beside clip 1's alternate 2 or clip 2's alternate 2 (61.6-66.6 s) or with no closing line (flagged). Every other opener of the story fails a free rule or the length: dbaee27b (no Bitcoin word to open on), 435bdac5 (time-sensitive, over 24 h at the render's clock), 6003c1f5 (hook lead), 917d8545 (opens on 'this'), 1c8e615f (5.22 s, the same length limit), b33a30f4 (price lows, off this story); Scott Melker's passage opens on an unresolved 'They' or runs 21.4 s with its name; BTC Sessions' is 4.06 s, or 20.08 s ending on a question.
- Clip 1's picks are explanations whose next sentence continues the point, and clip 2's alternates are a story cut
  before its point: the out-edge check may refuse them. At most 2 replacement rounds for the whole package.
- With no closing line the clips land 52.5-61.8 s: if all three closing lines fail their value / fidelity / context /
  coherence checks, the package ships with no closing line (flagged no_closing_line) and, under 60 s, its length
  flagged too ("This video runs NN seconds, shorter than usual."): the owner's 2 Dec rule, never stopped for length.
- Every paid verdict is measured in the run (run-local caches): step A, the second family, the out edge, exclusion,
  vision, the hook rating, clips-alone, value, fidelity, context, coherence, speakers, the lock's Scribe, then the
  render's own calls and the voice. Spend is bounded by the spend day's one ledger and its $1.50 ceiling (a call past it
  is refused); it is not estimated here.
