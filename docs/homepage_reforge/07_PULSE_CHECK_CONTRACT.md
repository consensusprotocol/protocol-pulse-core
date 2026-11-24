# 07 — Pulse Check publication contract (READ-ONLY PROPOSAL)

**Status: proposal.** Nothing in `video_pipeline_v3/**`, `services/**` or any data writer was modified, and no producer was written. The homepage team proposes the artifact; the Pulse Check pipeline team owns and builds the producer; the owner approves the gates.

## 1. What the homepage reads today (from `01_AUDIT.md` C6)

| Reader | Source | State on 2026-11-24 |
|---|---|---|
| Live homepage embed (`templates/index.html:532-550`) | `GET /static/data/pulse_check.json` | Committed placeholder (`406037633`, 2026-11-04): `video_id: null`, generic title, `published_at: null`. **No code writes it.** Falls back to playlist `PLQ4MjCv9OedqD_wCzKxCakoRPNUrEu2wq`, which YouTube reports as nonexistent, so users see "This video is unavailable". |
| `index()` (`core/routes_pages.py:197-207`) | `data/intelligence/latest_pulse_check.json` | **File absent**, nothing writes it, and no template uses the `latest_episode` variable: dead code. |

## 2. Where Pulse Check output and approvals live today (read-only investigation)

{{TODAY}}

## 3. Gate mapping (Amendment 1): which existing stage corresponds to which gate

{{GATES}}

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

{{QUESTIONS}}

## 8. Explicitly not proposed

- No change to any pipeline file, scheduler or publisher; no producer code from this branch.
- No new endpoint: the homepage reads the file server-side. A JSON endpoint for other pages can come later.
- No retroactive approval of past episodes: the archive starts with the first record produced under this contract.
