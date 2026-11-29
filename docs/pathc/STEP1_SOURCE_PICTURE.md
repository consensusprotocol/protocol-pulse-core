# STEP 1: where the missing picture came from (measured 2026-11-29 14:47 ET)

**Cause: the FORMAT REQUEST, not the downloader version.** On l4GRgbXyQJU and 0EemGc9ml5o the first cut's request
(`bv*[height<=1080]+ba/b[height<=1080]/b`, /home/ultron/pp_offline_proof/cut.sh) and cut2's request
(`137+140/136+140/bv*[ext=mp4][height<=1080]+ba[ext=m4a]/18`) both select **itag 616**, a "Premium" VP9 stream that
YouTube offers only over HLS (`m3u8_native`, source_preference 99, which is why an unconstrained `bv*` ranks it first).
A section download (`--download-sections`) hands it to ffmpeg 4.4.2 with `-ss` on the HLS input: ffmpeg read about
190 MB of segments and delivered **0 video packets** ("Input stream #0:0 (video): 0 packets read"), and yt-dlp still
**exited 0** with an audio-only mp4. Both downloaders select 616 and fail identically. cut2's `137+140` never matched
because these two videos carry auto-dubbed audio: the original track's id is `140-20`, not `140`. ohVQyjeedyc has no 616,
so it was always whole. `--js-runtimes node` (cut2, cut3) changed nothing: both versions report "node-20.20.1
(unsupported)" and extract through the visionos client only.

**The renderer's own fetch path is whole** on all three videos with both downloaders:
- select_passages._download_window (the call pinned.prepare:278 makes, PIPELINE_LAWS section 4 request) selects 137+140(-20), avc1 + mp4a over https.
- visual_pin.fetch (FORMAT `bv*[height<=480][ext=mp4]/bv*[height<=480]/b[height<=480]`) and its caller's next step, visual_pin.sheet, select 397 (AV1 480p over https, video only by design). The contact sheet was built; no model was asked.

**Fix (pp-pathc only):** pathc/fetch.py runs path C's own downloader by explicit path:
`/home/ultron/worktrees/pp-pathc/.venv/bin/yt-dlp`, pinned 2026.10.21 by pathc/tools/make_venv.sh. It never runs the
shared /usr/bin/yt-dlp. Existing modules that run `yt-dlp` by name get the same binary through shim_dir() on PATH.
Path C's request is section 4's order with every HLS stream excluded:
`bv*[height<=1080][vcodec^=avc1][protocol!*=m3u8]+ba[acodec^=mp4a][protocol!*=m3u8]/bv*[height<=1080][protocol!*=m3u8]+ba[protocol!*=m3u8]`.
Every fetched file must pass pathc/media_check.validate(): decoded picture (no decoder error, >= 95 % of the expected
frames, not flat), sound (mean above -60 dB), duration (within 0.5 s), and timestamps (streams start within 0.15 s,
A/V ends within 0.2 s, video DTS rising). Otherwise the fetch raises FetchRefused, never a pass. Tests:
tests/pathc/test_fetch.py, with sockets blocked. The selection runs offline on the frozen real tables.

**Found, not changed (K2):** the renderer's `_download_window` accepts any file over 10 KB. An audio-only result (the
616 trap, if YouTube ever withdraws 137) would pass it and fail only later in the render. Also, its timeout branch
returns `None` where the other branches return a 2-tuple.

## Every trial (the evidence: /home/ultron/pp_pathc_out/step1/trials/<trial>/RESULT.json and ytdlp.log)
Downloads were section downloads without cookies, each into its own new folder.

| trial | video | downloader | request | selected | picture | sound | duration / asked (s) | frames decoded / expected | decode errors | mean dB | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| factorial | 0EemGc9ml5o | private 2026.10.21 | A_cut1 | 616+251-20 m3u8_native+https | NO VIDEO | audio aac | 4.78 / 4.78 | None/None | 0 | -31.7 | NOT WHOLE: no video stream |
| factorial | 0EemGc9ml5o | private 2026.10.21 | B_cut3 | 137+140-20 https+https | video h264 1920x1080 | audio aac | 4.805 / 4.78 | 144/144.0 | 0 | -31.8 | WHOLE |
| factorial | 0EemGc9ml5o | system 2026.08.19 | A_cut1 | 616+251-20 m3u8_native+https | NO VIDEO | audio aac | 4.78 / 4.78 | None/None | 0 | -31.7 | NOT WHOLE: no video stream |
| factorial | 0EemGc9ml5o | system 2026.08.19 | B_cut3 | 137+140-20 https+https | video h264 1920x1080 | audio aac | 4.805 / 4.78 | 144/144.0 | 0 | -31.8 | WHOLE |
| factorial | l4GRgbXyQJU | private 2026.10.21 | A_cut1 | 616+251-20 m3u8_native+https | NO VIDEO | audio aac | 9.06 / 9.06 | None/None | 0 | -19.6 | NOT WHOLE: no video stream |
| factorial | l4GRgbXyQJU | private 2026.10.21 | B_cut3 | 137+140-20 https+https | video h264 1920x1080 | audio aac | 9.076 / 9.06 | 272/272.0 | 0 | -19.6 | WHOLE |
| factorial | l4GRgbXyQJU | private 2026.10.21 | C_cut2 | 616+140-20 m3u8_native+https | NO VIDEO | audio aac | 9.06 / 9.06 | None/None | 0 | -19.6 | NOT WHOLE: no video stream |
| factorial | l4GRgbXyQJU | system 2026.08.19 | A_cut1 | 616+251-20 m3u8_native+https | NO VIDEO | audio aac | 9.06 / 9.06 | None/None | 0 | -19.6 | NOT WHOLE: no video stream |
| factorial | l4GRgbXyQJU | system 2026.08.19 | B_cut3 | 137+140-20 https+https | video h264 1920x1080 | audio aac | 9.076 / 9.06 | 272/272.0 | 0 | -19.6 | WHOLE |
| factorial | l4GRgbXyQJU | system 2026.08.19 | C_cut2 | 616+140-20 m3u8_native+https | NO VIDEO | audio aac | 9.06 / 9.06 | None/None | 0 | -19.6 | NOT WHOLE: no video stream |
| factorial | ohVQyjeedyc | private 2026.10.21 | A_cut1 | 399+251 https+https | video h264 1920x1080 | audio aac | 12.0 / 11.94 | 359/359.0 | 0 | -21.6 | WHOLE |
| factorial | ohVQyjeedyc | private 2026.10.21 | B_cut3 | 137+140 https+https | video h264 1920x1080 | audio aac | 12.0 / 11.94 | 359/359.0 | 0 | -21.6 | WHOLE |
| factorial | ohVQyjeedyc | system 2026.08.19 | A_cut1 | 399+251 https+https | video h264 1920x1080 | audio aac | 12.0 / 11.94 | 359/359.0 | 0 | -21.6 | WHOLE |
| factorial | ohVQyjeedyc | system 2026.08.19 | B_cut3 | 137+140 https+https | video h264 1920x1080 | audio aac | 12.0 / 11.94 | 359/359.0 | 0 | -21.6 | WHOLE |
| render | 0EemGc9ml5o | private 2026.10.21 | select_passages._download_window (PIPELI | 137+140-20 https+https | video h264 1920x1080 | audio aac | 35.045 / 35.0 | 1050/1050.3 | 0 | -32.5 | WHOLE |
| render | 0EemGc9ml5o | system 2026.08.19 | select_passages._download_window (PIPELI | 137+140-20 https+https | video h264 1920x1080 | audio aac | 35.045 / 35.0 | 1050/1050.3 | 0 | -32.5 | WHOLE |
| render | l4GRgbXyQJU | private 2026.10.21 | select_passages._download_window (PIPELI | 137+140-20 https+https | video h264 1920x1080 | audio aac | 39.035 / 39.0 | 1169/1169.9 | 0 | -20.1 | WHOLE |
| render | l4GRgbXyQJU | system 2026.08.19 | select_passages._download_window (PIPELI | 137+140-20 https+https | video h264 1920x1080 | audio aac | 39.035 / 39.0 | 1169/1169.9 | 0 | -20.1 | WHOLE |
| render | ohVQyjeedyc | private 2026.10.21 | select_passages._download_window (PIPELI | 137+140 https+https | video h264 1920x1080 | audio aac | 29.034 / 29.0 | 871/871.0 | 0 | -23.0 | WHOLE |
| render | ohVQyjeedyc | system 2026.08.19 | select_passages._download_window (PIPELI | 137+140 https+https | video h264 1920x1080 | audio aac | 29.034 / 29.0 | 871/871.0 | 0 | -23.0 | WHOLE |
| visual | 0EemGc9ml5o | private 2026.10.21 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 4.805 / 4.78 | 144/144.0 | 0 | None | WHOLE |
| visual | 0EemGc9ml5o | system 2026.08.19 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 4.805 / 4.78 | 144/144.0 | 0 | None | WHOLE |
| visual | l4GRgbXyQJU | private 2026.10.21 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 9.076 / 9.06 | 272/272.0 | 0 | None | WHOLE |
| visual | l4GRgbXyQJU | system 2026.08.19 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 9.076 / 9.06 | 272/272.0 | 0 | None | WHOLE |
| visual | ohVQyjeedyc | private 2026.10.21 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 12.0 / 11.94 | 359/359.0 | 0 | None | WHOLE |
| visual | ohVQyjeedyc | system 2026.08.19 | visual_pin.FORMAT | 397 https | video h264 854x480 | n/a (video only by design) | 12.0 / 11.94 | 359/359.0 | 0 | None | WHOLE |
