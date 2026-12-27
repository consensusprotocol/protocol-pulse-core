# 07 — Pulse Check publication contract (READ-ONLY PROPOSAL)

**Status: proposal.** Nothing in `video_pipeline_v3/**`, `services/**` or any data writer was modified, and no producer was written. The homepage team proposes the artifact; the Pulse Check pipeline team owns and builds the producer; the owner approves the gates.

## 1. What the homepage reads today (from `01_AUDIT.md` C6)

| Reader | Source | State on 2026-11-24 |
|---|---|---|
| Live homepage embed (`templates/index.html:532-550`) | `GET /static/data/pulse_check.json` | Committed placeholder (`406037633`, 2026-11-04): `video_id: null`, generic title, `published_at: null`. **No code writes it.** Falls back to playlist `PLQ4MjCv9OedqD_wCzKxCakoRPNUrEu2wq`, which YouTube reports as nonexistent, so users see "This video is unavailable". |
| `index()` (`core/routes_pages.py:197-207`) | `data/intelligence/latest_pulse_check.json` | **File absent**, nothing writes it, and no template uses the `latest_episode` variable: dead code. |

## 2. Where Pulse Check output and approvals live today (read-only investigation)

**Provenance.**
- Investigated read-only on 2026-11-24, 15:48–15:59 ET, by a background research task of the interrupted session. Its report was recovered from that session's transcript.
- Rows marked **✓** were re-read by the resumed session at 16:34–16:53 ET. The other rows are as reported then and were not re-checked.
- Nothing was modified, with one side effect: the read-only open of `data/video_engine/pipeline_state.db` created two SQLite sidecar files (`REPORT.md`, Proof).

| # | What | Where (production tree unless stated) | State on 2026-11-24 | ✓ |
|---|---|---|---|---|
| 1 | Current episode runs | `runs/<pinned\|fresh>_<ts>/`, set by `pipeline/run_fresh.py:59` (`RUNS_DIR`) | Newest run `pinned_20261124_033952`, VERDICT `HOLD`. 93 run folders (as reported). | ✓ path, newest run, verdict |
| 2 | Release state | `pipeline/run_fresh.py:89`: `RELEASE_STATE = "HOLD_FOR_HUMAN_APPROVAL"`. Docstring `:35`: "Publishing is not reachable from here." | Every run ends on hold. The pipeline has no upload code. | ✓ |
| 3 | Review drops | `pipeline/telegram.py`: "the ONE path for review drops to the approval chat (never publishing)" (`:2`). Labels "HOLD FOR APPROVAL …" (`:28-29`) and "REVIEW ONLY - NOT A PASS - not for publishing" (`:648`). Records: `runs/<run>/TELEGRAM_DELIVERY.json`, `REVIEW_DROP.json`. | Sends only. No code in the tree reads replies: `getUpdates` occurs only as a setup-instruction string (`services/telegram_alerts.py:350`). | ✓ |
| 4 | Editorial verdict | `runs/<run>/EDITORIAL_GATE.json` | Newest run: `reviewed_by: "gemma3:27b@ultron-local"`, `review_type: "model"`, `verdict: "READY_FOR_RENDER"`. A model verdict, not a person. | ✓ |
| 5 | Story pin | `runs/<run>/PINNED_DECISION.json` | Newest run: `approved_by: "machine:pp-selectid moments-first (REVIEW ONLY, not approved by a human)"`. 13 of 16 pins in `data/moments_pins/` read the same (as reported). | ✓ newest run |
| 6 | Release attestation | `runs/<run>/ATTESTATION.json`: `pulse.attestation.v1`, verdict ALL_PASS / PASS_WITH_FLAGS / HOLD, written by `release_auth.py:382-440` (as reported). Also `VERDICT.txt` and `status.json`. | `pinned_20261113_211048` reached "CANDIDATE FOR HUMAN REVIEW WITH FLAGS". It is the only one of the last 12 runs to do so (as reported). | ✓ that VERDICT |
| 7 | Public uploads, made by hand | `runs/pinned_20261113_211048/YT_POST.json`: `9Sj7PpFNeCA`, public, "No CEO. No Compromise. No Committee." `runs/pinned_20261113_031328/YT_POST.json`: `Xz7KzHvuiuI`, public, "Bitcoin Doesn't Care Who's in the White House". A replay folder holds a copy of the second. | No code writes `YT_POST.json`; the orchestrator session wrote these files (as reported). **`pinned_20261113_031328` has VERDICT `HOLD` and was uploaded publicly anyway.** | ✓ files, ids, privacy, both VERDICTs |
| 8 | Gated publisher, outside the repo | `/home/ultron/pp_publisher` (`publish.py`, `telegram_gate.py`, `youtube.py`). Its only target is `segment_v1`. | Last record `segment_v1/publish/posted.json`: v12 "Binance $6.4B Hack: Self-Custody Is the Only Way", `RLTgcj6dxN4`, slot 2026-11-05 04:23 UTC. There is no `approval_receipt.json`, `yt_state.json`, `tg_offset.json` or `queue.json`. | ✓ |
| 9 | pp_publisher Telegram gate | `telegram_gate.py` sends the review with a nonce: "Reply to THIS message: ship / ship now / hold / redo caption" (`:154-161`). It writes `publish/approval_receipt.json` only for `ship` and `ship now` (`:246-256`). | **(a)** Without a configured `TELEGRAM_OWNER_ID`, `owner_id = None` ("accept from chat_id match only", `:195-198`), so anyone in the chat can approve. Whether it is configured is UNVERIFIED: the env file was not opened. **(b)** The docstring (`:188-189`) says the nonce must be in the reply, but no code checks it. **(c)** `hold`, `redo caption` and the 12 h timeout (treated as hold) are never recorded. | ✓ (a) code path, (b), (c) |
| 10 | pp_publisher privacy | `publish.py:230`: `"public" if is_now else "private"`. `youtube.py:142-148`: a scheduled upload is `private` with `publishAt`, so it turns public on its own at the slot time. | One `ship` reply acts as review approval and public authorisation at once. | ✓ |
| 11 | Writer of the homepage file | `/home/ultron/pp_publisher/publish.py:32,55,65` writes `~/protocol_pulse/static/data/pulse_check.json`. Nothing inside `protocol_pulse` writes it. | Content today is the committed placeholder (`406037633`, 2026-11-04): every field null except the generic title. | ✓ |
| 12 | `data/intelligence/latest_pulse_check.json` | Only reader: `core/routes_pages.py:201`. No writer. | Absent. | ✓ |
| 13 | v3 pipeline (dormant) | `video_pipeline_v3/config/feature_flags.json`: `youtube_auto_upload: false`, `telegram_alerts: false`, `test_mode: false`, `clip_engine: true` | As reported:<br>• `daily_producer.py:2093` uploads only when the flag is on and quality is ≥ 85, always `unlisted` (`:2113`), recorded in `manifest["upload_result"]`. Nothing schedules it.<br>• `clip_engine.py:234-246` imports a nonexistent `upload_video`; cron runs it with `--dry-run`. | ✓ flags only |
| 14 | Older publishing paths (unused) | `services/video_engine/pulse_distributor.py` (env-flag gated; its `distributions` table has 0 rows). `services/youtube_service.py` (`DEFAULT_PRIVACY="public"`, no caller). `core/routes_admin.py:647-665` (`/admin/api/upload-short`). | As reported. | — |
| 15 | Databases | `instance/protocol_pulse.db`: no table named for publish, youtube, upload, approval or review. | As reported. | — |

**Summary:**
- No record anywhere satisfies the three gates of §4 for any episode.
- The two public uploads of 2026-11-13 were made by hand. The owner's approval of them exists only in prose: `references/pulse_fresh_2026-11-13/PBX_VERDICT.md` and `docs/audits/DEFINITION_OF_DONE_PULSE_CHECK.md` (as reported).

## 3. Gate mapping (Amendment 1): which existing stage corresponds to which gate

| Gate (§4.1) | Closest existing stage today (§2 rows) | What it records today | What must exist before the homepage can trust it |
|---|---|---|---|
| `editorial_approval` | New pipeline: `EDITORIAL_GATE.json` plus the `ATTESTATION.json` verdict (rows 4, 6). v3 equivalent: quality ≥ 85 / grade A (dormant, row 13). | A **model** verdict (`gemma3:27b@ultron-local`, `review_type: "model"`) and machine gate results. No human actor. | The owner rules whether a model verdict may grant this gate (open question 2). Either way, the producer copies `actor`, `at` and `ref` (the verdict file path) into the gate record. |
| `telegram_review_approval` | `pipeline/telegram.py` review drops (row 3); `pp_publisher/telegram_gate.py` replies (row 9). | The new pipeline records that a drop was **sent**, never a reply. pp_publisher records `ship` replies only, under the weaknesses in row 9. | A reply reader for the pipeline's drops, or adoption of pp_publisher's, that: requires the owner id (no chat-wide fallback), checks the nonce in the reply, and records every decision, including `hold`, `redo` and timeouts. |
| `public_publication_authorization` | **None.** | Nothing structured. pp_publisher's single `ship` / `ship now` reply doubles as gates 2 and 3 (row 10). The 2026-11-13 authorisations exist only as prose plus a hand-written `YT_POST.json` (row 7). | A separate, explicit owner action, recorded with `actor`, `at` and `ref`: for example an authorisation log line, or a command that writes the gate. It must never be implied by gate 2. |

**Consequence for the homepage:** until these records exist, the consumer rules in §5 render the ABSENT card (§6, "Nothing approved, ever"). That is the true state on 2026-11-24, and the D brief builds on it (`08_D_LIVING_NEWSROOM_BRIEF.md` §5).

## 4. Proposed canonical artifact

**Paths** (repo root, alongside the other `data/` products):

```
data/publications/pulse_check/latest.json                 # the one file the homepage reads
data/publications/pulse_check/archive/<episode_id>.json   # one immutable-by-convention record per episode
data/publications/pulse_check/archive/index.json          # ordered list for fallback lookups
```

**Atomic write (producer):**
1. Serialise.
2. Compute the checksum.
3. Write to `latest.json.tmp-<pid>` in the **same directory**.
4. `fsync`, then `os.replace()` onto `latest.json` (an atomic rename on the same filesystem).

The archive record and `index.json` are written the same way, **before** `latest.json`, so a reader never sees a `latest` without its archive entry. A gate state change (approval, withdrawal) rewrites the episode's archive record and `index.json`, then `latest.json`.

**Who writes what:**

| Field group | Written by | When |
|---|---|---|
| Episode facts (`episode_id`, `title`, `summary`, `duration_seconds`, `youtube_*`, `embed_url`, `thumbnail`) | Pulse Check pipeline, after upload | once per episode, updated only to correct facts |
| `editorial_approval` | pipeline: the editorial sign-off step | when the editorial verdict exists |
| `telegram_review_approval` | pipeline: the review-channel approval handler | when the reviewer approves in the review channel |
| `public_publication_authorization` | owner action, recorded by the pipeline | explicit owner authorisation to publish publicly |
| `approval_status`, `approved_by`, `approved_at` | derived by the producer from the three gates | every write |
| `checksum`, `schema_version`, `written_at`, `producer` | producer | every write |

### 4.1 JSON Schema (draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://protocolpulse.io/schemas/pulse-check-publication-1.0.json",
  "title": "Pulse Check publication record",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "episode_id", "title", "published_at", "youtube_video_id", "youtube_url",
               "embed_url", "thumbnail", "duration_seconds", "summary", "editorial_approval",
               "telegram_review_approval", "public_publication_authorization", "approval_status",
               "approved_by", "approved_at", "checksum", "written_at", "producer"],
  "properties": {
    "schema_version": {"const": "1.0"},
    "episode_id": {"type": "string", "pattern": "^pc-[0-9]{4}-[0-9]{2}-[0-9]{2}(-[a-z0-9]+)?$"},
    "title": {"type": "string", "minLength": 4, "maxLength": 140},
    "summary": {"type": "string", "maxLength": 600},
    "published_at": {"type": "string", "format": "date-time",
                     "description": "ISO 8601 with the America/New_York offset in force, e.g. 2026-11-24T18:42:00-05:00"},
    "duration_seconds": {"type": "integer", "minimum": 30, "maximum": 14400},
    "youtube_video_id": {"type": "string", "pattern": "^[A-Za-z0-9_-]{11}$"},
    "youtube_url": {"type": "string", "pattern": "^https://(www\\.)?youtube\\.com/watch\\?v=[A-Za-z0-9_-]{11}$"},
    "embed_url": {"type": "string", "pattern": "^https://www\\.youtube-nocookie\\.com/embed/[A-Za-z0-9_-]{11}$"},
    "thumbnail": {
      "type": "object", "additionalProperties": false, "required": ["url", "width", "height"],
      "properties": {"url": {"type": "string", "pattern": "^https://"}, "width": {"type": "integer", "minimum": 320},
                     "height": {"type": "integer", "minimum": 180}}
    },
    "editorial_approval":               {"$ref": "#/$defs/gate"},
    "telegram_review_approval":         {"$ref": "#/$defs/gate"},
    "public_publication_authorization": {"$ref": "#/$defs/gate"},
    "approval_status": {"enum": ["pending", "approved", "rejected", "withdrawn"]},
    "approved_by": {"type": ["string", "null"]},
    "approved_at": {"type": ["string", "null"], "format": "date-time"},
    "checksum": {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"},
    "written_at": {"type": "string", "format": "date-time"},
    "producer": {"type": "string", "description": "module that wrote the record, e.g. video_pipeline_v3/<module>.py@<git sha>"}
  },
  "$defs": {
    "gate": {
      "type": "object", "additionalProperties": false,
      "required": ["granted", "actor", "at", "ref"],
      "properties": {
        "granted": {"type": "boolean"},
        "actor":   {"type": ["string", "null"], "description": "who granted or refused: a role/handle, never an email"},
        "at":      {"type": ["string", "null"], "format": "date-time", "description": "ET ISO 8601 with offset"},
        "ref":     {"type": ["string", "null"], "description": "evidence pointer: QC report path, review-message id, authorisation log line"},
        "note":    {"type": ["string", "null"], "maxLength": 280}
      }
    }
  }
}
```

**Derivation rules (producer):**
- `approval_status = "approved"` iff all three gates have `granted: true` with non-null `actor` and `at`.
- `"rejected"` if any gate has `granted: false` with an actor. `"withdrawn"` if `public_publication_authorization` was granted and later revoked. `"pending"` otherwise.
- `approved_by` / `approved_at` are the actor and time of `public_publication_authorization` (the last gate) when approved, otherwise `null`.
- `checksum` = `sha256` of the UTF-8 canonical JSON of the record **without** the `checksum` key (`sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`).

### 4.2 Example (ILLUSTRATIVE values only, not a real episode)

```json
{
  "schema_version": "1.0",
  "episode_id": "pc-2026-11-24",
  "title": "ILLUSTRATIVE — episode title",
  "summary": "ILLUSTRATIVE — one-paragraph summary written for the homepage.",
  "published_at": "2026-11-24T18:42:00-05:00",
  "duration_seconds": 1122,
  "youtube_video_id": "XXXXXXXXXXX",
  "youtube_url": "https://www.youtube.com/watch?v=XXXXXXXXXXX",
  "embed_url": "https://www.youtube-nocookie.com/embed/XXXXXXXXXXX",
  "thumbnail": {"url": "https://i.ytimg.com/vi/XXXXXXXXXXX/maxresdefault.jpg", "width": 1280, "height": 720},
  "editorial_approval":               {"granted": true, "actor": "editorial-qc", "at": "2026-11-24T17:58:00-05:00", "ref": "video_pipeline_v3/output/2026-11-24/qc_report.json", "note": null},
  "telegram_review_approval":         {"granted": true, "actor": "reviewer:<handle>", "at": "2026-11-24T18:20:00-05:00", "ref": "telegram:review-chat:message:12345", "note": null},
  "public_publication_authorization": {"granted": true, "actor": "owner", "at": "2026-11-24T18:40:00-05:00", "ref": "authorisation log line", "note": null},
  "approval_status": "approved",
  "approved_by": "owner",
  "approved_at": "2026-11-24T18:40:00-05:00",
  "checksum": "sha256:<64 hex>",
  "written_at": "2026-11-24T18:41:07-05:00",
  "producer": "video_pipeline_v3/<module>.py@<sha>"
}
```

## 5. Homepage consumer rules

1. **Read server-side** in `index()`, cached by file mtime (no per-request JSON parse). Never fetched by the browser.
2. **Validate:** JSON parses; `schema_version == "1.0"`; required fields present and typed; `checksum` matches. On any failure, treat `latest.json` as unusable and fall back (rule 5). Log one warning per mtime, not per request.
3. **Render an episode only if** `approval_status == "approved"` **and** all three gates are `granted: true` with `actor` and `at`. If `approval_status` and the gates disagree, treat the record as **not approved** and log it.
4. **STALE:** if `now − published_at > 36 h`, still render the last approved episode, with a visible marker "Last approved episode · Mon DD, HH:MM ET" and no LATEST badge.
5. **Fallback:** if `latest.json` is missing, invalid or not approved, render the newest **approved, non-withdrawn** record from `archive/index.json` with its visible ET timestamp (marked STALE when > 36 h).
6. **ABSENT** (no approved record anywhere): render the designed ABSENT card ("No approved episode yet", the three gate chips showing "none"). **Never an empty card, never a placeholder title, never a playlist fallback that is not verified to exist.**
7. **Display:**
   - All times in ET with the zone label.
   - Duration as `MM:SS` (or `H:MM:SS`).
   - Play through a click-to-load facade: poster first, `youtube-nocookie` iframe only after the click, so no YouTube JS (~850 KB) loads on page load.
   - Thumbnail failures fall back to the designed poster.
8. **Withdrawal:** a record with `approval_status: "withdrawn"` disappears from the homepage on the next mtime change, and the fallback skips it.

## 6. Failure modes

| Situation | Homepage shows |
|---|---|
| Normal: approved episode < 36 h old | Episode card with LATEST badge, title, ET date/time, duration, play facade |
| Approved but > 36 h old (pipeline missed a day) | Same card, STALE marker with its ET timestamp, no LATEST badge |
| `latest.json` pending or rejected | Newest approved archive record (STALE if > 36 h) |
| `latest.json` corrupt or checksum mismatch | Newest valid approved archive record; warning logged |
| Nothing approved, ever | ABSENT card (the true state on 2026-11-24) |
| Thumbnail URL fails | Designed poster with the real title and metadata |

## 7. Open questions (for the pipeline team and owner)

1. **Producer ownership.** Which module writes `data/publications/pulse_check/latest.json` and its archive?
   - `pipeline/` has no upload code (§2 row 2).
   - `pp_publisher` lives outside the repo and writes the old `static/data/pulse_check.json` (row 11).
2. **Gate 1.** May a model verdict (`EDITORIAL_GATE.json`, row 4) grant `editorial_approval`, or must a named human editor sign?
3. **Gate 2.** Extend `pipeline/telegram.py` with a reply reader, or adopt pp_publisher's gate? Before either one's records count:
   - require `TELEGRAM_OWNER_ID`, removing the chat-wide fallback (`telegram_gate.py:195-198`);
   - check the nonce in the reply;
   - record every decision.
4. **Gate 3.** What is the owner's authorisation action, and where is it logged? Today one `ship` reply covers gates 2 and 3 (row 10).
5. **Scheduled publishing.** pp_publisher uploads as `private` with `publishAt` (row 10). The record's `published_at` must be the time the video actually turned public. Who rewrites the record at that moment, or should the homepage wait for it?
6. **Retroactive records.** Should `9Sj7PpFNeCA` and `Xz7KzHvuiuI`, public since 2026-11-13, get archive records?
   - §8 proposes no retroactive approval; the owner may override.
   - `pinned_20261113_031328` (`Xz7KzHvuiuI`) carries VERDICT `HOLD` (row 7).
7. **Withdrawal.** Who may withdraw an episode? The consumer re-reads on mtime change, so the homepage reflects a withdrawal within one 60 s page-cache window.
8. **Thumbnails.** The producer should record a thumbnail URL it has fetched successfully, with its size: `maxresdefault` does not exist for every video.

## 8. Explicitly not proposed

- No change to any pipeline file, scheduler or publisher; no producer code from this branch.
- No new endpoint: the homepage reads the file server-side. A JSON endpoint for other pages can come later.
- No retroactive approval of past episodes: the archive starts with the first record produced under this contract.
