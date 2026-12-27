#!/usr/bin/env python3
"""Protocol Pulse administrator recovery (rc3). Host-shell only, no network.

Recovery never weakens login security: Turnstile, CSRF and rate limits stay on
and no known password is ever set. Shell access to the host is the trust root.

reset-password (one transaction):
  * the admin's current password stops working (replaced by an unusable hash)
  * a ONE-TIME recovery code is issued (stored only as a SHA-256 hash, valid
    30 minutes, consumed atomically on first successful login, after which the
    web app forces a new password before anything else)
  * an audit entry is appended to a hash-chained JSONL log and fsynced BEFORE
    the database commit; if the audit write fails the database is rolled back
  * the database stores an audit anchor (entry count + head hash) in the same
    transaction, so a truncated, deleted or rewritten log fails verification

  python3 -I admin_recovery.py status
  python3 -I admin_recovery.py reset-password --username NAME [--dry-run]
  python3 -I admin_recovery.py verify-audit

verify-audit exit codes: 0 intact, 1 broken/tampered/truncated, 2 incomplete
(an entry whose transaction never committed, e.g. a crash mid-reset).

Environment:
  DATABASE_URL   sqlite:////abs/path.db (default: production instance DB)
  PP_AUDIT_LOG   audit file (default: <project>/logs/admin_recovery_audit.jsonl)
  PP_RECOVERY_FAIL  test-only fault injection: "audit" or "commit"

It does not import the web app, so it starts no schedulers, daemons or clients.
"""
import argparse
import getpass
import hashlib
import json
import os
import secrets
import socket
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.security import generate_password_hash

PROJECT = Path(__file__).resolve().parents[2]
DEFAULT_DB = "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db"
CODE_TTL_SECONDS = 30 * 60

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS pp_admin_recovery ("
    " id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, code_hash TEXT NOT NULL,"
    " created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL, used_at INTEGER,"
    " used_note TEXT, audit_hash TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS pp_admin_recovery_anchor ("
    " id INTEGER PRIMARY KEY CHECK (id = 1), entries INTEGER NOT NULL, head TEXT NOT NULL,"
    " updated_at INTEGER NOT NULL)",
)


def db_path():
    url = os.environ.get("DATABASE_URL", DEFAULT_DB)
    if not url.startswith("sqlite:///"):
        sys.exit("only sqlite DATABASE_URL is supported by this tool")
    return url[len("sqlite:///"):]


def audit_path():
    return Path(os.environ.get("PP_AUDIT_LOG", PROJECT / "logs" / "admin_recovery_audit.jsonl"))


def _operator():
    try:
        return getpass.getuser()
    except Exception:  # no passwd entry (containers, sandboxes)
        return f"uid:{os.getuid()}"


def _entries(p):
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def _digest(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _anchor(con):
    try:
        row = con.execute("SELECT entries, head FROM pp_admin_recovery_anchor WHERE id = 1").fetchone()
    except sqlite3.OperationalError:
        return 0, "genesis"
    return (row[0], row[1]) if row else (0, "genesis")


def _check_chain(entries, anchor_entries, anchor_head):
    """Returns (status, message, dangling_hashes). status: ok | broken | incomplete."""
    prev = "genesis"
    for i, e in enumerate(entries):
        if e.get("prev") != prev or _digest(e) != e.get("hash"):
            return "broken", f"AUDIT BROKEN at entry {i}: chain or content mismatch", []
        prev = e["hash"]
    if len(entries) < anchor_entries:
        return "broken", (f"AUDIT BROKEN: log has {len(entries)} entries but the database anchor "
                          f"records {anchor_entries} (log truncated or deleted)"), []
    if anchor_entries and entries[anchor_entries - 1]["hash"] != anchor_head:
        return "broken", "AUDIT BROKEN: entry at the database anchor does not match the anchored head", []
    # Entries after the anchor must be closed: each reset entry followed by its abort marker.
    tail = entries[anchor_entries:]
    aborted = {e.get("aborts") for e in tail if e.get("action") == "aborted"}
    dangling = [e["hash"] for e in tail if e.get("action") != "aborted" and e["hash"] not in aborted]
    if dangling:
        return "incomplete", (f"AUDIT INCOMPLETE: {len(dangling)} entr{'y' if len(dangling) == 1 else 'ies'} "
                              "never committed (database unchanged for them)"), dangling
    return "ok", f"audit OK: {len(entries)} entries, anchored {anchor_entries}, head {prev[:16]}", []


def _append(p, entry):
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a") as fh:
        if os.environ.get("PP_RECOVERY_FAIL") == "audit":
            raise OSError("injected audit write failure")
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _new_entry(entries, action, **fields):
    entry = {"ts": datetime.now(timezone.utc).isoformat(), "action": action,
             "operator_uid": os.getuid(), "operator": _operator(), "host": socket.gethostname(),
             "prev": entries[-1]["hash"] if entries else "genesis", **fields}
    entry["hash"] = _digest(entry)
    return entry


def verify_audit():
    con = sqlite3.connect(f"file:{db_path()}?mode=ro", uri=True)
    n, head = _anchor(con)
    state, msg, _ = _check_chain(_entries(audit_path()), n, head)
    print(msg)
    return {"ok": 0, "broken": 1, "incomplete": 2}[state]


def status():
    con = sqlite3.connect(f"file:{db_path()}?mode=ro", uri=True)
    rows = con.execute("SELECT username, password_hash IS NOT NULL AND password_hash != '' "
                       "FROM user WHERE is_admin = 1 ORDER BY id").fetchall()
    mode = ("disabled" if os.environ.get("TURNSTILE_DISABLED", "").lower() in ("1", "true", "yes")
            else "configured" if os.environ.get("TURNSTILE_SECRET_KEY") and os.environ.get("TURNSTILE_SITE_KEY")
            else "keys-not-in-this-shell")
    print(f"admin accounts: {len(rows)}")
    for name, has_pw in rows:
        print(f"  {name}: password {'set' if has_pw else 'MISSING'}")
    try:
        pending = con.execute("SELECT COUNT(*) FROM pp_admin_recovery WHERE used_at IS NULL AND expires_at > ?",
                              (int(time.time()),)).fetchone()[0]
    except sqlite3.OperationalError:
        pending = 0
    n, head = _anchor(con)
    print(f"outstanding one-time recovery codes: {pending}")
    print(f"turnstile (this shell's env): {mode}")
    print(f"audit log: {audit_path()} ({len(_entries(audit_path()))} entries; database anchor {n}, head {head[:16]})")
    return 0


def reset_password(username, dry_run):
    path = db_path()
    p = audit_path()
    con = sqlite3.connect(path, timeout=10, isolation_level=None)
    con.execute("BEGIN IMMEDIATE")          # single writer for the whole reset
    try:
        row = con.execute("SELECT id, is_admin FROM user WHERE username = ?", (username,)).fetchone()
        if not row:
            raise SystemExit("no such user")
        if not row[1]:
            raise SystemExit("refusing: user is not an administrator")
        for stmt in SCHEMA:
            con.execute(stmt)
        n, head = _anchor(con)
        entries = _entries(p)
        state, msg, dangling = _check_chain(entries, n, head)
        if state == "broken":
            raise SystemExit("refusing: " + msg + " (investigate before any recovery)")
        if dry_run:
            con.execute("ROLLBACK")
            print(f"dry-run: would issue a one-time recovery code for admin id {row[0]}; audit state: {msg}")
            return 0
        for h in dangling:                   # close entries left by an earlier crashed reset
            e = _new_entry(entries, "aborted", aborts=h, reason="never committed (found by later reset)")
            _append(p, e)
            entries.append(e)
        code = secrets.token_urlsafe(18)
        now = int(time.time())
        entry = _new_entry(entries, "reset-password", user_id=row[0], username=username,
                           code_expires_at=now + CODE_TTL_SECONDS,
                           db_sha256_prefix=hashlib.sha256(path.encode()).hexdigest()[:12])
        unusable = generate_password_hash(secrets.token_urlsafe(48))
        con.execute("UPDATE user SET password_hash = ? WHERE id = ?", (unusable, row[0]))
        con.execute("UPDATE pp_admin_recovery SET used_at = ?, used_note = 'superseded' "
                    "WHERE user_id = ? AND used_at IS NULL", (now, row[0]))
        con.execute("INSERT INTO pp_admin_recovery (user_id, code_hash, created_at, expires_at, audit_hash) "
                    "VALUES (?,?,?,?,?)", (row[0], hashlib.sha256(code.encode()).hexdigest(), now,
                                          now + CODE_TTL_SECONDS, entry["hash"]))
        con.execute("INSERT INTO pp_admin_recovery_anchor (id, entries, head, updated_at) VALUES (1,?,?,?) "
                    "ON CONFLICT(id) DO UPDATE SET entries = excluded.entries, head = excluded.head, "
                    "updated_at = excluded.updated_at", (len(entries) + 1, entry["hash"], now))
        try:
            _append(p, entry)                  # audit is durable BEFORE the commit
        except Exception as e:
            con.execute("ROLLBACK")
            sys.exit(f"audit write failed ({e}); database rolled back, nothing changed")
        try:
            if os.environ.get("PP_RECOVERY_FAIL") == "commit":
                raise sqlite3.OperationalError("injected commit failure")
            con.execute("COMMIT")
        except Exception as e:
            try:
                con.execute("ROLLBACK")
            except Exception:
                pass
            entries.append(entry)
            _append(p, _new_entry(entries, "aborted", aborts=entry["hash"], reason=f"commit failed: {e}"))
            sys.exit(f"database commit failed ({e}); audit entry closed as aborted, nothing changed")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    print("One-time recovery code (shown once, never logged, valid 30 minutes, single use):", code)
    print("Sign in with the admin username and this code as the password; the site then")
    print("requires a new password before anything else. The old password no longer works.")
    print("Audit entry:", entry["hash"][:16], "- record this head hash with the independent reviewer.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("verify-audit")
    r = sub.add_parser("reset-password")
    r.add_argument("--username", required=True)
    r.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "status":
        return status()
    if a.cmd == "verify-audit":
        return verify_audit()
    return reset_password(a.username, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
