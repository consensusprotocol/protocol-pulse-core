#!/usr/bin/env python3
"""pipeline/transcript_store.py — canonical transcript cache (editorial layer).

LAW: titles/metadata are discovery hints; transcripts establish story identity.
Every transcript and every derived chunk carries immutable attribution to its source.

Layout (data/editorial/transcripts/<video_id>/):
  meta.json                         video metadata (RSS + yt-dlp), written once, refreshed only
                                    by appending to meta_history.jsonl (one whole snapshot a line);
                                    ensure_meta returns the newest snapshot
  transcript.<method>.json          IMMUTABLE transcript record, one per acquisition method
                                    (never overwritten; a better method adds a new file)
  attempts.jsonl                    acquisition attempt log (caption 429s, failures, skips)

Acquisition policy (acquire()):
  1. existing valid cached transcript  -> reuse (never re-transcribe)
  2. native captions (manual > auto 'en-orig' > auto 'en') with backoff
  3. captions unavailable / HTTP 429 / error -> local faster-whisper on GPU0
     (a caption 429 is a PATH SWITCH, never "no transcript"); a 429 opens a caption
     circuit breaker so later videos go straight to Whisper instead of hammering YouTube
  4. cache permanently

Chunks: deterministic windows over the canonical transcript, id '<video_id>:<start_ms>-<end_ms>',
each chunk inheriting the full source identity + transcript_sha256.
"""
import fcntl
import glob
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(PIPELINE_DIR)
STORE_DIR = os.environ.get("PP_EDITORIAL_STORE", os.path.join(REPO, "data", "editorial"))
TRANSCRIPTS_DIR = os.path.join(STORE_DIR, "transcripts")
MEDIA_DIR = os.path.join(STORE_DIR, "media_tmp")
STATE_DIR = os.path.join(STORE_DIR, "state")
COOKIES = os.path.join(REPO, "data", "yt_cookies.txt")
# THE STORE'S yt-dlp, ONE SETTING (the execution owner's order of 11 Dec 2026 12:55 ET, the owner's word 12:48 ET): the
# shared ~/.local/bin/yt-dlp 2026.08.19 (Python 3.10, no JavaScript runtime, cookies always) was refused by YouTube:
# "Sign in to confirm you're not a bot" without a runtime, HTTP 403 on the media URLs for the cookie session (from
# 01:59 ET 11 Dec: the word pass wrote off 224 moments by 12:50 ET). PP_YTDLP names the yt-dlp; the default is the
# fixed downloader pp-m1 built (2026.12.6 in its private Python 3.12 venv), run with deno, WITHOUT the cookies first,
# the cookies the last resort, paced by the lock pp-m1 and pp-ingest share. A PP_YTDLP that is not an executable file
# (PP_YTDLP=yt-dlp: the rollback), or a missing venv, is the old call exactly.
YTDLP = os.environ.get("PP_YTDLP") or "/home/ultron/pp_m1_out/run/venvs/ytdlp-2026.12.6/bin/yt-dlp"
DENO = "/home/ultron/.deno/bin/deno"                     # yt-dlp's documented JavaScript runtime (--js-runtimes)
PACE_LOCK = "/home/ultron/pp_m1_out/run/bin/.yt_pace.lock"   # pp-m1's shim and pp-ingest's r127: flock, then the
PACE_STAMP = "/home/ultron/pp_m1_out/run/bin/.yt_pace"       # last call's start; at least PACE_GAP_S between the
PACE_GAP_S = 4.0                                             # starts of any two YouTube calls of the three
TRIES = 3                  # calls WITHOUT cookies on a failure, RETRY_PAUSE_S apart; then the cookies, once. The word
RETRY_PAUSE_S = 15.0       # pass's shim (11 Dec, to 14:28 ET): 4 of 20 first calls failed in 3-6 s, all passed 15 s
                           # later; one re-run at 14:22 ET was the bot check. pp-m1's shim tries any failure again too
AGE_GATE = re.compile(r"confirm your age|age-restricted|inappropriate for some users", re.I)   # needs the cookies
UPCOMING = re.compile(r"This live event will begin|Premieres in", re.I)   # YouTube's word on a stream still to come:
                                                 # its own state, which no try and no cookie changes (56 of the 57
                                                 # metadata failures in transcript_ingest's 49 runs to 15:00 ET 11 Dec)
THROTTLED = re.compile(r"HTTP Error 429|Too Many Requests", re.I)   # a caption call: fetch_captions backs off
CAPTION_ARGS = ("--write-subs", "--write-auto-subs")

SCHEMA = 1
WHISPER_MODEL = "distil-large-v3"           # editorial understanding (49x realtime batched)
WHISPER_BATCH = 16
REFERENCE_MODEL = "large-v3"                # punctuation reference (punctuate): distil + prompt left Altcoin
                                            # Daily's 373-word stretch unpunctuated; large-v3 batched restored it
MAX_DURATION_S = 3 * 3600                   # same VOD ceiling as scan.py
LIVE_STATES = ("is_live", "is_upcoming", "post_live")   # stored while not yet a finished video: read again
SKIP_LIVE = ("is_live", "is_upcoming")                   # still not a finished video on the newest read: skipped
META_RECHECK_S = 20 * 60                    # at most one re-read per video in this long (the cron runs every 30 min)
CAPTION_BACKOFF_S = (0, 8, 20)
CIRCUIT_MINUTES = 30
CHUNK_MIN_S, CHUNK_MAX_S = 30.0, 60.0

METHOD_RANK = {"whisper_words_punct": 5, "whisper_words": 4, "whisper": 3, "yt_manual": 2, "yt_auto": 1}
PROVENANCE_FIELDS = ("video_id", "canonical_url", "channel_id", "channel_name", "exact_title",
                     "published_at", "duration", "transcript_method", "transcript_model",
                     "transcript_sha256")


class AcquisitionError(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def canonical_url(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


def _vdir(video_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id or ""):
        raise ValueError(f"invalid video_id {video_id!r}")
    return os.path.join(TRANSCRIPTS_DIR, video_id)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def segments_sha256(segments):
    canon = json.dumps([[round(s["start"], 3), round(s["end"], 3), s["text"]] for s in segments],
                       ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _write_once(path, obj):
    if os.path.exists(path):
        raise FileExistsError(f"immutable record exists: {path}")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
    os.link(tmp, path)          # fails if path appeared meanwhile
    os.unlink(tmp)


def _log_attempt(video_id, **kw):
    os.makedirs(_vdir(video_id), exist_ok=True)
    with open(os.path.join(_vdir(video_id), "attempts.jsonl"), "a") as f:
        f.write(json.dumps({"at": now_iso(), **kw}) + "\n")


# ── metadata ──

def _pace(wait_s=60.0):
    """Wait for this call's turn on the shared pace (PACE_LOCK / PACE_STAMP, as pp-m1's shim keeps them). A lock not had
    within wait_s (a holder that hangs), or a lock or stamp that fails, paces nothing: the call goes on."""
    try:
        fd = os.open(PACE_LOCK, os.O_RDWR | os.O_CREAT, 0o664)
    except OSError:
        return
    try:
        deadline = time.monotonic() + wait_s
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    return
                time.sleep(0.05)
        try:
            with open(PACE_STAMP) as f:
                last = float(f.read().split()[0])
        except (OSError, ValueError, IndexError):
            last = 0.0
        wait = min(max(0.0, last + PACE_GAP_S - time.time()), PACE_GAP_S)   # a stamp in the future: one gap at most
        if wait > 0:
            time.sleep(wait)
        with open(PACE_STAMP, "w") as f:
            f.write(f"{time.time():.9f}\n")
    except OSError:
        return
    finally:
        os.close(fd)                                     # closing the descriptor releases the lock


def _legacy(args, timeout):
    """The old call: the shared yt-dlp by name, the cookies always."""
    cmd = ["yt-dlp", "--no-warnings"]
    if os.path.exists(COOKIES):
        cmd += ["--cookies", COOKIES]
    return subprocess.run(cmd + args, capture_output=True, text=True, timeout=timeout)


def _ytdlp(args, timeout=120):
    """yt-dlp with these arguments -> the last call's CompletedProcess; `timeout` bounds the whole (a call still running
    at the end raises TimeoutExpired, as before). YTDLP with deno, WITHOUT the cookies; a failure is tried again
    without them, up to TRIES calls RETRY_PAUSE_S apart (as pp-m1's shim does), then ONE call with the cookies, the
    last resort. An age gate (AGE_GATE) goes to the cookies at once; a stream still to come (UPCOMING) and a caption
    call's 429 (fetch_captions backs off) are answered at once. Each call is paced (_pace). A PP_YTDLP that is not an
    executable file, or one that cannot run: the old call."""
    if not os.access(YTDLP, os.X_OK):                    # PP_YTDLP=yt-dlp, or no venv: the old call, exactly
        return _legacy(args, timeout)
    cmd = [YTDLP, "--no-warnings"] + (["--js-runtimes", f"deno:{DENO}"] if os.access(DENO, os.X_OK) else [])
    captions = any(a in CAPTION_ARGS for a in args)
    end = time.monotonic() + timeout

    def call(extra):
        _pace(min(60.0, timeout / 4))                    # a hung pace never eats the caller's whole budget
        return subprocess.run(cmd + extra + args, capture_output=True, text=True,
                              timeout=max(1.0, end - time.monotonic()))

    def at_once(err):                                    # answers no try and no cookie can change
        return UPCOMING.search(err) or (captions and THROTTLED.search(err))
    try:
        r = call([])
        for _ in range(TRIES - 1):
            err = r.stderr or ""
            if r.returncode == 0 or AGE_GATE.search(err) or at_once(err):
                break
            if time.monotonic() + 2 * RETRY_PAUSE_S > end:   # too little time left for a pause and a call
                return r
            time.sleep(RETRY_PAUSE_S)
            r = call([])
        if r.returncode == 0 or at_once(r.stderr or "") or not os.path.exists(COOKIES):
            return r
        if time.monotonic() + RETRY_PAUSE_S > end:
            return r
        return call(["--cookies", COOKIES])               # the last resort
    except OSError as e:                                  # the private yt-dlp cannot run (its interpreter is gone)
        print(f"transcript_store: the private yt-dlp cannot run ({type(e).__name__}): the old call", file=sys.stderr)
        return _legacy(args, timeout)


def _release_iso(x):
    """yt-dlp's release_timestamp (epoch seconds: when a stream or premiere starts) as ISO UTC, else None."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    try:
        return datetime.fromtimestamp(x, timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _fetch_meta(video_id, rss=None, channel=None, step="meta"):
    """A metadata snapshot read from YouTube now (yt-dlp -J). AcquisitionError (logged) when it cannot be read: a
    hung or missing yt-dlp too (Heimdall batch 98 C1, qwen: a TimeoutExpired is not an AcquisitionError, and the
    Whisper pass does not catch it)."""
    try:
        r = _ytdlp(["-J", "--skip-download", canonical_url(video_id)])
    except (subprocess.TimeoutExpired, OSError) as e:
        _log_attempt(video_id, step=step, status="unavailable", error=f"{type(e).__name__}: {e}"[-300:])
        raise AcquisitionError(f"metadata unavailable for {video_id}: {type(e).__name__}: {e}") from None
    try:
        j = json.loads(r.stdout)
    except Exception:
        j = None
    if not isinstance(j, dict):
        _log_attempt(video_id, step=step, status="unavailable", error=(r.stderr or "")[-300:])
        raise AcquisitionError(f"metadata unavailable for {video_id}: {(r.stderr or '')[-300:]}")
    return {
        "schema": SCHEMA, "video_id": video_id, "canonical_url": canonical_url(video_id),
        "channel_id": j.get("channel_id") or (channel or {}).get("channel_id"),
        "channel_name": (channel or {}).get("display_name") or j.get("channel"),
        "channel_name_youtube": j.get("channel"),
        "exact_title": (rss or {}).get("title") or j.get("title"),
        "title_youtube": j.get("title"),
        "published_at": (rss or {}).get("published") or (
            datetime.fromtimestamp(j["timestamp"], timezone.utc).isoformat() if j.get("timestamp") else None),
        "published_at_source": "youtube_rss" if (rss or {}).get("published") else "yt-dlp timestamp",
        "duration": j.get("duration"), "live_status": j.get("live_status"),
        "release_timestamp": _release_iso(j.get("release_timestamp")),       # a stream's start (pp-ingest R14)
        "description": (j.get("description") or "")[:4000],
        "captions_manual": sorted((j.get("subtitles") or {}).keys()),
        "captions_auto_en": sorted(k for k in (j.get("automatic_captions") or {}) if k in ("en", "en-orig")),
        "metadata_fetched_at": now_iso(), "metadata_tool": "yt-dlp -J",
    }


def _fetched_at(meta):
    """When a snapshot was read (seconds), or None when it does not say."""
    try:
        return datetime.fromisoformat(meta.get("metadata_fetched_at")).timestamp()
    except (TypeError, ValueError, AttributeError):
        return None


def _newest_meta(video_id):
    """The snapshot READ most recently: meta.json or a whole snapshot of this video in meta_history.jsonl. A torn or
    foreign line is skipped; among snapshots that say when they were read, the latest wins, a later line on a tie
    (Heimdall batch 98 C2, gpt-oss: two re-reads at once can append the older one last)."""
    with open(os.path.join(_vdir(video_id), "meta.json")) as f:
        meta = json.load(f)
    best = _fetched_at(meta)
    hist = os.path.join(_vdir(video_id), "meta_history.jsonl")
    if os.path.exists(hist):
        with open(hist) as f:
            for line in f:
                try:
                    snap = json.loads(line)
                except ValueError:
                    continue
                if not (isinstance(snap, dict) and snap.get("video_id") == video_id):
                    continue
                at = _fetched_at(snap)
                if at is not None and (best is None or at >= best):
                    meta, best = snap, at
    return meta


def stream_start(video_id):
    """When a stored stream AIRED, or None (no record, not a stream, or no time known). pp-ingest R14
    (INGEST-FAIL-03): a scheduled stream's RSS time is when it was SCHEDULED, days before it airs, so a window on
    the RSS time drops it as it airs.
    - The newest snapshot's release_timestamp (the stream's start) when it names one and its live_status says stream.
    - A snapshot read while the stream was not yet finished (is_live / is_upcoming / post_live) that names no start
      (one read before the field was kept): the time of that read.
    - Anything unreadable gives None, never an error: the caller's own date stands."""
    try:
        m = _newest_meta(video_id)
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(m, dict) or m.get("live_status") not in LIVE_STATES + ("was_live",):
        return None
    for field in ("release_timestamp",) + (("metadata_fetched_at",) if m.get("live_status") in LIVE_STATES else ()):
        try:
            return datetime.fromisoformat(m.get(field))
        except (TypeError, ValueError):
            continue
    return None


def ensure_meta(video_id, rss=None, channel=None):
    """Video identity. rss = {'title','published'} from the channel feed (exact title and
    publish timestamp); channel = registry entry. Returns the NEWEST meta snapshot: meta.json (written once)
    or the last one refresh_meta appended to meta_history.jsonl."""
    path = os.path.join(_vdir(video_id), "meta.json")
    if os.path.exists(path):
        return _newest_meta(video_id)
    meta = _fetch_meta(video_id, rss=rss, channel=channel)
    os.makedirs(_vdir(video_id), exist_ok=True)
    _write_once(path, meta)
    return meta


def refresh_meta(video_id, rss=None, channel=None, now=None):
    """Read a video's metadata again and append the snapshot to meta_history.jsonl (meta.json stays write-once)
    -> the newest snapshot. pp-ingest 2026-11-16 (INGEST-FAIL-01's pattern): Scott Melker f0NnJM63Ffc's meta.json
    was written while its stream was live, and every run skipped it on that record long after the stream ended.
    At most one read per META_RECHECK_S per video: a snapshot read more recently is returned as it is. A failed
    read raises AcquisitionError (logged as step "meta_refresh") and appends nothing."""
    cur = _newest_meta(video_id)
    last = _fetched_at(cur)
    if last is not None and (time.time() if now is None else now) - last < META_RECHECK_S:
        return cur
    fresh = _fetch_meta(video_id, rss=rss, channel=channel, step="meta_refresh")
    with open(os.path.join(_vdir(video_id), "meta_history.jsonl"), "a") as f:
        f.write(json.dumps(fresh, ensure_ascii=False) + "\n")
    _log_attempt(video_id, step="meta_refresh", live_status=fresh.get("live_status"),
                 was=cur.get("live_status"))
    return fresh


# ── transcript records ──

def transcript_records(video_id):
    out = []
    for p in sorted(glob.glob(os.path.join(_vdir(video_id), "transcript.*.json"))):
        with open(p) as f:
            rec = json.load(f)
        if segments_sha256(rec["segments"]) != rec["transcript_sha256"]:
            raise AcquisitionError(f"transcript hash mismatch: {p}")
        rec["_file_sha256"] = sha256_file(p)
        rec["_path"] = p
        out.append(rec)
    return out


def canonical_transcript(video_id):
    """Best available record (whisper > manual captions > auto captions) or None."""
    if not os.path.isdir(_vdir(video_id)):
        return None
    recs = transcript_records(video_id)
    if not recs:
        return None
    return max(recs, key=lambda r: METHOD_RANK.get(r["transcript_method"].split(":")[0], 0))


def _make_record(meta, method, model, segments, language="en", media_sha256=None, extra=None):
    segs = [{"start": round(float(s["start"]), 3), "end": round(float(s["end"]), 3),
             "text": s["text"].strip()} for s in segments if s["text"].strip()]
    if not segs:
        raise AcquisitionError("empty transcript")
    if not (meta.get("channel_id") and meta.get("channel_name")):  # every record carries its source identity
        raise AcquisitionError(f"no channel identity for {meta.get('video_id')}: pass the video's meta.json")
    rec = {"schema": SCHEMA}
    for k in ("video_id", "canonical_url", "channel_id", "channel_name", "exact_title",
              "published_at", "duration"):
        rec[k] = meta.get(k)
    rec.update(transcript_method=method, transcript_model=model, language=language,
               acquired_at=now_iso(), media_sha256=media_sha256, segments=segs,
               transcript_sha256=segments_sha256(segs), **(extra or {}))
    return rec


def _store(rec):
    slug = rec["transcript_method"].split(":")[0]
    path = os.path.join(_vdir(rec["video_id"]), f"transcript.{slug}.json")
    _write_once(path, rec)
    return path


# ── captions ──

def _circuit_path():
    return os.path.join(STATE_DIR, "caption_circuit.json")


def caption_circuit_open():
    try:
        with open(_circuit_path()) as f:
            return time.time() < json.load(f).get("open_until", 0)
    except Exception:
        return False


def _open_circuit(reason):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(_circuit_path(), "w") as f:
        json.dump({"open_until": time.time() + CIRCUIT_MINUTES * 60, "reason": reason,
                   "opened_at": now_iso()}, f)


def parse_vtt(path):
    """VTT -> segments. Removes inline timing tags and YouTube's rolling duplicate lines."""
    segs, last = [], None
    with open(path, encoding="utf-8", errors="ignore") as f:
        blocks = re.split(r"\n\s*\n", f.read())
    for b in blocks:
        lines = b.strip().split("\n")
        for i, ln in enumerate(lines):
            m = re.match(r"(\d+:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d+:\d{2}:\d{2}\.\d{3})", ln)
            if not m:
                continue
            def sec(t):
                h, mm, s = t.split(":")
                return int(h) * 3600 + int(mm) * 60 + float(s)
            new = []
            for t in lines[i + 1:]:
                t = re.sub(r"<[^>]+>", "", t).strip()
                if t and t != last and t not in new:
                    new.append(t)
            for t in new:
                segs.append({"start": sec(m.group(1)), "end": sec(m.group(2)), "text": t})
                last = t
            break
    return segs


def fetch_captions(meta, work_dir):
    """Returns (status, record_or_None). status: ok | unavailable | throttled | error."""
    vid = meta["video_id"]
    if meta.get("captions_manual") and any(k.startswith("en") for k in meta["captions_manual"]):
        lang = next(k for k in meta["captions_manual"] if k.startswith("en"))
        flag, method = "--write-subs", "yt_manual"
    elif meta.get("captions_auto_en"):
        lang = "en-orig" if "en-orig" in meta["captions_auto_en"] else "en"
        flag, method = "--write-auto-subs", "yt_auto"
    else:
        return "unavailable", None
    if caption_circuit_open():
        return "throttled", None
    os.makedirs(work_dir, exist_ok=True)
    out = os.path.join(work_dir, vid)
    err = ""
    for wait in CAPTION_BACKOFF_S:
        time.sleep(wait)
        for f in glob.glob(out + ".*.vtt"):
            os.unlink(f)
        r = _ytdlp(["--skip-download", flag, "--sub-langs", lang, "--sub-format", "vtt",
                    "-o", out, canonical_url(vid)])
        files = glob.glob(out + ".*.vtt")
        if files:
            segs = parse_vtt(files[0])
            rec = _make_record(meta, f"{method}:{lang}", f"youtube captions ({flag[8:]}, {lang})",
                               segs, extra={"caption_file_sha256": sha256_file(files[0])})
            return "ok", rec
        err = (r.stderr or "")[-400:]
        if "429" not in err:
            return "error", None
    _open_circuit(f"HTTP 429 on {vid}: {err[-120:]}")
    return "throttled", None


# ── whisper ──

_WHISPER = None
_REFERENCE = None
LAST_ERROR = {}          # video_id -> last acquisition error string (infra vs editorial triage)


def release_whisper():
    """Drop the Whisper models and free their GPU memory (E5). Returns GPU0 used MiB after."""
    global _WHISPER, _REFERENCE
    _WHISPER = _REFERENCE = None
    import gpu0
    for name in (WHISPER_MODEL, REFERENCE_MODEL):
        gpu0.whisper(name, batched=True).unload()
    import gc
    gc.collect()
    try:
        out = subprocess.run(["nvidia-smi", "-i", "0", "--query-gpu=memory.used",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
        return int(out.strip())
    except Exception:
        return None


def _load(name):
    """One Whisper model on GPU0 at a time (the word pass's arbitration proves 7 GB free, not two models' worth;
    Heimdall batch13): L-r makes it so by construction: gpu0.whisper loads through swap_to, which deletes every
    other GPU0 model first, and the model reloads through swap_to after any later swap."""
    global _WHISPER, _REFERENCE
    if os.environ.get("CUDA_VISIBLE_DEVICES") not in ("0", "1"):
        raise AcquisitionError("Whisper requires CUDA_VISIBLE_DEVICES=0 or 1: one GPU per process, under that GPU's "
                               "lease (law L-r; the word-pass worker runs on GPU1)")
    import gpu0
    m = gpu0.whisper(name, batched=True)
    if name == WHISPER_MODEL:
        _WHISPER, _REFERENCE = m, None
    else:
        _WHISPER, _REFERENCE = None, m
    return m


def _whisper():
    return _load(WHISPER_MODEL)


def _reference():
    return _load(REFERENCE_MODEL)


def whisper_model_id():
    import faster_whisper
    return (f"faster-whisper {faster_whisper.__version__} {WHISPER_MODEL} float16 "
            f"batched{WHISPER_BATCH} lang=en")


def download_audio(video_id):
    os.makedirs(MEDIA_DIR, exist_ok=True)
    out = os.path.join(MEDIA_DIR, f"{video_id}.%(ext)s")
    r = _ytdlp(["-f", "bestaudio[ext=m4a]/bestaudio", "-o", out, canonical_url(video_id)],
               timeout=900)
    files = [f for f in glob.glob(os.path.join(MEDIA_DIR, f"{video_id}.*")) if not f.endswith(".part")]
    if not files:
        raise AcquisitionError(f"audio download failed: {(r.stderr or '')[-300:]}")
    return files[0]


_SPLIT_TOKEN = re.compile(r"\s+(?=[.,][0-9A-Za-z])")     # '$81 ,000', 'U .S.', '1 .3': one written word


def read_text(text):
    """Transcript text as the words it stands for (E-FAIL-036 / 037): caption HTML entities decoded ('S&amp;P'
    = 'S&P'); a Whisper word split into tokens and joined with a space read whole ('$81 ,000' = '$81,000',
    'U .S.' = 'U.S.', '1 .3' = '1.3'). Stored records are never rewritten; chunks are built through this."""
    return _SPLIT_TOKEN.sub("", html.unescape(text))


def sentences_from_words(words):
    """Sentence segments from word timestamps (split after . ! ?)."""
    segs, cur = [], []
    for w in words:
        cur.append(w)
        if w["word"].rstrip().endswith((".", "!", "?")):
            segs.append({"start": cur[0]["start"], "end": cur[-1]["end"],
                         "text": " ".join(x["word"].strip() for x in cur)})
            cur = []
    if cur:
        segs.append({"start": cur[0]["start"], "end": cur[-1]["end"],
                     "text": " ".join(x["word"].strip() for x in cur)})
    return segs


def whisper_transcribe(meta, transcribe_fn=None, words=False):
    """words=False: VAD-batched segments (editorial understanding).
    words=True : word timestamps -> sentence segments (clip-quality passages), method whisper_words."""
    audio = download_audio(meta["video_id"])
    try:
        media_sha = sha256_file(audio)
        extra = {"media_file": os.path.basename(audio), "media_bytes": os.path.getsize(audio)}
        if transcribe_fn is not None:
            segs, model = transcribe_fn(audio)
        elif words:
            it, _ = _whisper().transcribe(audio, language="en", batch_size=WHISPER_BATCH,
                                          word_timestamps=True)
            ws = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
                  for s in it for w in (s.words or [])]
            segs = sentences_from_words(ws)
            model = whisper_model_id() + " word_timestamps"
            extra["words"] = ws
        else:
            it, _ = _whisper().transcribe(audio, language="en", batch_size=WHISPER_BATCH)
            segs = [{"start": s.start, "end": s.end, "text": s.text} for s in it]
            model = whisper_model_id()
        return _make_record(meta, "whisper_words" if words else "whisper", model, segs,
                            media_sha256=media_sha, extra=extra)
    finally:
        try:
            os.unlink(audio)
        except OSError:
            pass


def sentence_ready(rec):
    """A word record the sentence law can read: punctuation restored (whisper_words_punct), or a verbatim
    decode whose words need none (pipeline/punctuation.py; stretches still unpunctuated fail closed)."""
    import punctuation
    method = (rec or {}).get("transcript_method")
    return method == "whisper_words_punct" or (
        method == "whisper_words" and not punctuation.needs_restoration(rec.get("words") or []))


def punctuate(rec, meta):
    """Gospel SENTENCE LAW (punctuation at transcription time): the whisper_words_punct record for a verbatim
    whisper_words record that needs it: marks from a second decode of the same audio (REFERENCE_MODEL, the
    same batched settings, plus punctuation.PROMPT), onto aligned words only. Words and timings never change;
    the verbatim record stays."""
    import punctuation
    audio = download_audio(rec["video_id"])
    try:
        out = punctuation.ensure({"words": rec["words"]}, audio, _reference(),
                                 model_name=whisper_model_id().replace(WHISPER_MODEL, REFERENCE_MODEL)
                                 + " word_timestamps", settings={"batch_size": WHISPER_BATCH}, case=True)
        pun = dict(out.get("punctuation") or {}, verbatim_transcript_sha256=rec["transcript_sha256"],
                   reference_media_sha256=sha256_file(audio))
    finally:
        try:
            os.unlink(audio)
        except OSError:
            pass
    return _make_record(meta, "whisper_words_punct", rec["transcript_model"] + " + punctuation reference",
                        sentences_from_words(out["words"]), media_sha256=rec.get("media_sha256"),
                        extra={"words": out["words"], "punctuation": pun})


# ── policy ──

def acquire(video_id, rss=None, channel=None, allow_whisper=True, prefer_words=False,
            transcribe_fn=None, caption_fn=None, try_captions=True):
    """Acquisition policy. Returns (record_or_None, status). Never re-transcribes.
    try_captions=False skips the caption step (used for the Whisper pass after a caption pass
    already failed, so YouTube is not asked twice). prefer_words=True guarantees a sentence-ready
    word-timestamped Whisper record (clip-quality stage): the verbatim decode at most once per video,
    plus one punctuation record where its words need it (punctuate)."""
    LAST_ERROR.pop(video_id, None)
    rec = canonical_transcript(video_id)
    if rec and (not prefer_words or sentence_ready(rec)):
        return rec, "cached"
    prefer_whisper = prefer_words
    meta = ensure_meta(video_id, rss=rss, channel=channel)
    if meta.get("live_status") in LIVE_STATES:         # taken while not yet a finished video: read it again
        try:
            meta = refresh_meta(video_id, rss=rss, channel=channel)
        except AcquisitionError:
            pass                                       # logged; the stored state stands for this run
    if meta.get("duration") and meta["duration"] > MAX_DURATION_S:
        _log_attempt(video_id, step="skip", reason=f"duration {meta['duration']}s > {MAX_DURATION_S}s")
        return rec, "skipped_too_long"
    if meta.get("live_status") in SKIP_LIVE:
        _log_attempt(video_id, step="skip", reason=f"live_status {meta['live_status']}")
        return rec, "skipped_live"
    if not rec and not prefer_whisper and try_captions:
        status, crec = (caption_fn or fetch_captions)(meta, os.path.join(STATE_DIR, "captions_tmp"))
        _log_attempt(video_id, step="captions", status=status)
        if status == "ok":
            _store(crec)
            return canonical_transcript(video_id), "captions"
        # unavailable / throttled / error -> path switch to Whisper
    if not allow_whisper:
        return rec, "pending_whisper"
    step, status = "whisper", "cached"
    try:
        if not (prefer_words and (rec or {}).get("transcript_method") == "whisper_words"):
            rec = whisper_transcribe(meta, transcribe_fn=transcribe_fn, words=prefer_words)
            _store(rec)
            _log_attempt(video_id, step="whisper", status="ok", model=rec["transcript_model"])
            status = "whisper"
        if prefer_words and not sentence_ready(rec):
            step = "punctuation"
            prec = punctuate(rec, meta)
            _store(prec)
            _log_attempt(video_id, step="punctuation", status="ok",
                         marks=prec["punctuation"].get("marks_transferred"))
            status += "+punctuation"
    except Exception as e:
        import gpu0
        if gpu0.is_oom(e):             # L-r: an out-of-memory is never this video's error; it leaves as GpuOOM for
            _log_attempt(video_id, step=step, status="gpu0_out_of_memory", error=str(e)[-300:])   # the one retry
            raise gpu0.GpuOOM(f"{video_id}: {step}: CUDA out of memory ({type(e).__name__}: {str(e)[:200]})") from e
        LAST_ERROR[video_id] = f"{type(e).__name__}: {e}"[-400:]
        _log_attempt(video_id, step=step, status="error", error=str(e)[-300:])
        return canonical_transcript(video_id), f"{step}_failed"
    return canonical_transcript(video_id), status


# ── chunks ──

def chunk_id(video_id, start, end):
    return f"{video_id}:{int(round(start * 1000))}-{int(round(end * 1000))}"


def chunks(rec):
    """Deterministic ~30-60 s chunks; every chunk carries the full source identity. A record written without
    its channel identity (four hand-made whisper_words records of 2026-11-10 crashed 4b run 1's clustering
    on a None channel) takes the missing fields from the video's meta.json, its identity record (never overriding
    a field the record has); without BOTH channel fields after that, or with an unreadable meta.json, the record
    yields no chunks (fail closed: unidentified text is no channel's evidence)."""
    if not rec.get("video_id"):
        return []                                   # no video identity at all: fail closed
    prov = {k: rec.get(k) for k in PROVENANCE_FIELDS}
    if any(v is None for v in prov.values()):       # fill only what the record lacks, never override it
        try:
            with open(os.path.join(_vdir(rec["video_id"]), "meta.json")) as f:
                m = json.load(f)
        except (OSError, ValueError):               # absent / unreadable / corrupt: nothing to fill from
            m = {}
        if isinstance(m, dict):
            prov.update({k: m[k] for k in PROVENANCE_FIELDS if prov.get(k) is None and m.get(k) is not None})
    if not (prov.get("channel_id") and prov.get("channel_name")):
        return []                                   # fail closed: every chunk carries BOTH channel fields
    out, cur = [], []
    def flush():
        if cur:
            s, e = cur[0]["start"], cur[-1]["end"]
            out.append({**prov, "chunk_id": chunk_id(rec["video_id"], s, e), "start": s, "end": e,
                        "text": read_text(" ".join(x["text"] for x in cur))})
    for seg in rec["segments"]:
        if cur and seg["end"] - cur[0]["start"] > CHUNK_MAX_S:
            flush()
            cur = []
        cur.append(seg)
        if cur[-1]["end"] - cur[0]["start"] >= CHUNK_MIN_S:
            flush()
            cur = []
    flush()
    return out


def parse_chunk_id(cid):
    m = re.fullmatch(r"([A-Za-z0-9_-]+):(\d+)-(\d+)", cid)
    if not m:
        raise ValueError(cid)
    return m.group(1), int(m.group(2)) / 1000, int(m.group(3)) / 1000
