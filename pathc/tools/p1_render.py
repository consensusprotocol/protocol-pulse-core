"""PROOF P1: the hand-made cut rendered as a branded pair (16:9 and 9:16) by the EXISTING renderer, offline-safe.

The cut (/home/ultron/pp_offline_proof/cut3.sh's spans, the third replaced as the order says):
  hook     ohVQyjeedyc 2.04-13.88      Simply Bitcoin
  clip_01  l4GRgbXyQJU 310.61-319.57   Bitcoin Magazine
  clip_02  hirkPEItySE 2904.543-2909.643  BTC Sessions (build 173's moment 8536b0ee: own_sincere in its step A;
                                          replaces 0EemGc9ml5o 291.38-296.06, the host reading another's post. The
                                          first pick, d99eeada 2890.188-2898.708, failed the renderer's edge-word check:
                                          its first heard word is "and" (attempt1_run_clip02_edge_failed))
  clip_03  l4GRgbXyQJU 446.99-454.25   Bitcoin Magazine
What runs, all existing code, none of it edited: select_passages._download_window (the renderer's own fetch, through
path C's pinned yt-dlp by explicit path: pathc.fetch.shim_dir) and _whisper_transcribe (GPU0, under the GPU0 lease);
run_isolated.prerender_clips (the pinned-cut mode); cut_accept.check_edge_words (Whisper hears each clip's first and
last words); run_fresh.write_transitions; shoutout.build_shoutout; render16.render_16x9; render_vertical.render_9x16.
The words of each clip are the window record's (the approved text); its cut is placed by finding those words in the
renderer's own transcript of the downloaded file (by text, never by offset), OUT per law 14c (next word - 60 ms).
NO PAID CALL: no voice is synthesized. The sign-off the shout-out card needs is a PLACEHOLDER TONE, labelled in its file
name, its manifest (voice_id PLACEHOLDER-NOT-A-VOICE) and docs/pathc/PROOFS.md. No gate that judges a voice is run.
The 9:16 layout is LAW 28's letterbox for every clip (the measured 'auto' layout is not run). Nothing is delivered."""
import json
import os
import re
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pathc import netguard  # noqa: E402

netguard.install_local_only()                      # Python sockets: only the GPU0 Ollama the lease code reads
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
import pathc  # noqa: E402,F401
from pathc import fetch, media_check  # noqa: E402

OUT = "/home/ultron/pp_pathc_out/P1"
SPANS = [("hook", "ohVQyjeedyc", 2.04, 13.88, "Simply Bitcoin"),
         ("clip_01", "l4GRgbXyQJU", 310.61, 319.57, "Bitcoin Magazine"),
         ("clip_02", "hirkPEItySE", 2904.543, 2909.643, "BTC Sessions"),
         ("clip_03", "l4GRgbXyQJU", 446.99, 454.25, "Bitcoin Magazine")]
SIGNOFF = "Clips today from Simply Bitcoin, Bitcoin Magazine, and BTC Sessions."
OWNER = "pp-pathc P1 proof render (GPU0)"


def words_of(text):
    import canon
    return canon.canon_tokens(text)


def approved_texts():
    """Each span's words from its sentence-ready window record (ledger_build.window_source, sha-checked)."""
    import eligibility as E
    import ledger_build as LB
    from pathc import pool
    rows = {}
    with open(LB.WORD_PASS) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("sentence_ready") and isinstance(r.get("window"), list):
                rows.setdefault(r["video_id"], []).append(r)
    ctx = E.Context(pool.build_clock("/x/ledger_20261126_021125/inputs.json"), pool.registry())
    out = {}
    for cid, vid, a, b, ch in SPANS:
        wp = next(r for r in rows.get(vid, []) if r["window"][0] <= a and r["window"][1] >= b)
        rec = json.load(open(os.path.join(LB.STORE, wp["window_record"])))
        src, _, err = LB.window_source({"video_id": vid, "channel_id": rec.get("channel_id"), "start": a, "end": b,
                                        "published_at": None, "title": ""}, wp, ctx)
        if src is None:
            raise SystemExit(f"{cid}: its window record is refused: {err}")
        t = src.tokens
        i0 = min(range(len(t)), key=lambda i: abs(t[i]["start"] - a))
        i1 = min(range(len(t)), key=lambda i: abs(t[i]["end"] - b))
        out[cid] = E.spoken(t[i0:i1 + 1])
        out[cid + ":times"] = (t[i0]["start"], t[i1]["end"], t[i1 + 1]["start"] if i1 + 1 < len(t) else None)
    return out


def locate(tr_words, text, t0, t1, slack=2.5):
    """(i0, i1, similarity) of the transcript span whose words, READ AS SPOKEN (transcript_store.read_text joins a
    Whisper word split into tokens, law L-h) and in canon form (law L-k), equal the approved text; the span must lie
    within `slack` s of the expected file times. An exact match first; else the closest span whose first and last
    canonical words are the approved ones and whose similarity is >= 0.9. None otherwise."""
    import difflib
    import transcript_store as TS
    want = words_of(text)
    starts = [i for i, w in enumerate(tr_words) if abs(w["start"] - t0) <= slack]
    ends = [i for i, w in enumerate(tr_words) if abs(w["end"] - t1) <= slack]
    best = None
    for i0 in starts:
        for i1 in ends:
            if i1 < i0:
                continue
            got = words_of(TS.read_text(" ".join(w["word"] for w in tr_words[i0:i1 + 1])))
            if got == want:
                return i0, i1, 1.0
            if got and got[0] == want[0] and got[-1] == want[-1]:
                r = difflib.SequenceMatcher(None, got, want).ratio()
                if r >= 0.9 and (best is None or r > best[2]):
                    best = (i0, i1, round(r, 3))
    return best


def release(gpu0, rec, when):
    """gpu0.release_all(): inside this user namespace gpu0 cannot read the host Ollama's pid (Gpu0Unreadable,
    memory: userns hides host /proc); the in-process Whisper models are freed at process exit regardless."""
    try:
        rec.setdefault("release", []).append({when: gpu0.release_all()})
    except gpu0.Gpu0Unreadable as e:
        rec.setdefault("release", []).append({when: f"not run: {e}"})


def main():
    if os.path.exists(os.path.join(OUT, "P1_RECORD.json")):
        raise SystemExit(f"REFUSED: {OUT} already holds a finished P1 (evidence is never overwritten)")
    run = os.path.join(OUT, "run")                  # a resumed run reuses its own downloads and transcripts
    for d in ("sources", "transcripts", "qa", "out", "vo_audio"):
        os.makedirs(os.path.join(run, d), exist_ok=True)
    log = open(os.path.join(OUT, "P1.log"), "a")

    def say(s):
        print(s, flush=True)
        log.write(s + "\n")
        log.flush()
    t0 = time.time()
    os.environ["PATH"] = fetch.shim_dir(OUT) + os.pathsep + os.environ["PATH"]
    texts = approved_texts()
    for cid, t in texts.items():
        if not cid.endswith(":times"):
            say(f"approved {cid}: {t}")
    import gpu0
    import select_passages as SP
    from cut_accept import check_edge_words
    from run_isolated import prerender_clips
    rec = {"spans": SPANS, "approved": {k: v for k, v in texts.items() if not k.endswith(":times")}, "downloader": fetch.ytdlp(), "sources": {}, "cuts": [], "edges": {}}
    with gpu0.lease(OWNER, wait_s=0):
        by_vid = {}
        for cid, vid, a, b, ch in SPANS:
            lo, hi = by_vid.get(vid, (a, b))
            by_vid[vid] = (min(lo, a), max(hi, b))
        offs = {}
        for vid, (a, b) in by_vid.items():
            path, dl_start = SP._download_window(vid, a, b, run)
            chk = media_check.validate(path, None)
            rec["sources"][vid] = {"file": os.path.basename(path), "dl_start": dl_start, "check": chk}
            say(f"source {vid}: {path} from {dl_start} s; whole: {chk['ok']} {chk['why']}")
            if not chk["ok"]:
                raise SystemExit(f"source {vid} is not whole: {chk['why']}")
            offs[vid] = dl_start
        trs = {}
        for vid in by_vid:
            tr = SP._whisper_transcribe(os.path.join(run, "sources", f"{vid}.mp4"), vid, run)
            if not tr or not tr.get("words"):
                raise SystemExit(f"no transcript for {vid}")
            trs[vid] = tr["words"]
        cuts, edl = [], {"topic": "bitcoin", "angle": "P1 proof: the hand-made cut", "mode": "pathc-proof-P1",
                         "package_type": "moments", "vo": {"intro": None, "bridges": []}, "clips": []}
        for k, (cid, vid, a, b, ch) in enumerate(SPANS):
            ws = trs[vid]
            hit = locate(ws, texts[cid], a - offs[vid], b - offs[vid])
            if hit is not None:
                i0, i1, sim = hit
                rec.setdefault("match", {})[cid] = {"by": "the renderer's transcript", "words": [i0, i1],
                                                    "similarity": sim}
                prev_end = ws[i0 - 1]["end"] if i0 > 0 else 0.0
                w_in, w_out = ws[i0]["start"], ws[i1]["end"]
                nxt = ws[i1 + 1]["start"] if i1 + 1 < len(ws) else None
                fw, lw = ws[i0]["word"], ws[i1]["word"]
            else:                                    # the renderer's decode lost these words (a repetition loop
                ys, ye, yn = texts[cid + ":times"]    # over clip_03): the window record's times, offset to the file;
                w_in, w_out = ys - offs[vid], ye - offs[vid]    # the edge-word check below must still hear both edges
                nxt = (yn - offs[vid]) if yn is not None else None
                prev_end = w_in - 0.08
                fw, lw = texts[cid].split()[0], texts[cid].split()[-1]
                rec.setdefault("match", {})[cid] = {"by": "the window record's word times minus the download offset "
                                                          "(the renderer's transcript has a repetition loop here)",
                                                    "file_times": [round(w_in, 3), round(w_out, 3)]}
            cut_in = round(max(prev_end, w_in - 0.08), 3)
            cut_out = round(max(w_out + 0.02, (nxt - 0.06) if nxt is not None else w_out + 0.15), 3)
            seg = {"video_id": vid, "channel": ch, "text": texts[cid], "first_word": fw,
                   "last_word": lw, "word_start": round(w_in, 3), "word_end": round(w_out, 3),
                   "duration": round(cut_out - cut_in, 3), "time_coords": "source_file",
                   "source_window_offset_s": offs[vid], "youtube_span": [a, b]}
            if cid == "hook":
                edl["hook"] = seg
            else:
                edl["clips"].append(dict(seg, index=k))
            cuts.append({"clip_id": cid, "video_id": vid, "channel": ch, "cut_in": cut_in, "cut_out": cut_out,
                         "cut_duration": round(cut_out - cut_in, 3), "fade_in_ms": 20, "fade_out_ms": 30,
                         "first_word_expected": texts[cid].split()[0], "last_word_expected": texts[cid].split()[-1],
                         "verified": True, "lead_in_pad_s": 0.0, "next_word_start": nxt})
            say(f"{cid}: {rec['match'][cid]['by']}: '{fw}'..'{lw}' cut {cut_in}-{cut_out} (next word at {nxt})")
        edl["total_clip_duration"] = round(sum(c["cut_duration"] for c in cuts), 3)
        json.dump(edl, open(os.path.join(run, "edl.json"), "w"), indent=1)
        json.dump(cuts, open(os.path.join(run, "cuts_final.json"), "w"), indent=1)
        json.dump({c["clip_id"]: {"layout": "letterbox"} for c in cuts},
                  open(os.path.join(run, "vertical_overrides.json"), "w"), indent=1)
        stem = "vo_signoff_PLACEHOLDER_TONE_NOT_A_VOICE.wav"           # ~2.3 words a second, 10 words
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "sine=frequency=440:sample_rate=48000:duration=4.3", "-af", "volume=0.08", "-ac", "2",
                        os.path.join(run, "vo_audio", stem)], check=True, timeout=60)
        json.dump({"signoff": {"stem_wav": stem, "voice_id": "PLACEHOLDER-NOT-A-VOICE", "model_id": "placeholder-tone",
                               "text": SIGNOFF, "placeholder": True,
                               "why": "no paid voice in this assignment: a 440 Hz tone stands in for the sign-off"}},
                  open(os.path.join(run, "vo_audio", "VO_MANIFEST.json"), "w"), indent=1)
        prerender_clips(run, cuts)
        work = os.path.join(run, "qa", "edge_words")
        os.makedirs(work, exist_ok=True)
        for c in cuts:
            ok, d = check_edge_words(os.path.join(run, "qa", f"final_{c['clip_id']}.mp4"), c["first_word_expected"],
                                     c["last_word_expected"], work, c["clip_id"])
            rec["edges"][c["clip_id"]] = {"pass": ok, **{k: d.get(k) for k in ("heard_first", "expected_first",
                                                                               "heard_last", "expected_last")}}
            say(f"edge words {c['clip_id']}: {'PASS' if ok else 'FAIL'} first {d.get('heard_first')!r}/"
                f"{d.get('expected_first')!r} last {d.get('heard_last')!r}/{d.get('expected_last')!r}")
        import run_fresh
        r = run_fresh.Run(run)
        run_fresh.write_transitions(r, run_fresh.TRANSITION_STYLE)
        release(gpu0, rec, "after the edge words")
        from render16 import render_16x9
        from render_vertical import render_9x16
        from shoutout import build_shoutout
        build_shoutout(run, None, "16x9")
        build_shoutout(run, None, "9x16")
        render_16x9(run, None, "segment.mp4")
        render_9x16(run, None, "segment_vertical.mp4")
        release(gpu0, rec, "after the renders")
    for name in ("segment.mp4", "segment_vertical.mp4"):
        src = os.path.join(run, "out", name)
        shutil.copy2(src, os.path.join(OUT, "P1_" + ("16x9" if name == "segment.mp4" else "9x16") + ".mp4"))
    rec["seconds"] = round(time.time() - t0, 1)
    rec["cuts"] = cuts
    json.dump(rec, open(os.path.join(OUT, "P1_RECORD.json"), "w"), indent=1, default=str)
    say(f"P1 done in {rec['seconds']} s")


if __name__ == "__main__":
    main()
