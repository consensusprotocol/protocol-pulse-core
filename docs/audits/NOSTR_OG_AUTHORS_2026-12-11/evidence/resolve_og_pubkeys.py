#!/usr/bin/env python3
"""One-time: resolve OG_ROSTER nip05 -> hex pubkey, then gather evidence for each key.

usage: python3 -B resolve_og_pubkeys.py <worktree> <out.json>

Evidence per roster entry:
  - NIP-05 forward lookup (services.nostr_nip05_resolver; records every outcome in <worktree>/data/nostr_nip05_cache.json)
  - the key's newest signature-valid kind-0 profile: does it claim the same nip05?  (NIP-05's verification direction)
  - followed_by: how many OTHER resolved roster keys list this key in their newest valid kind-3 contact list
  - kind-1 notes in the last 24 h / 2 h, split into replies (NIP-10 e tags) and top-level notes
Every relay event is checked: id = sha256(NIP-01 serialisation) and a valid BIP-340 signature by its pubkey.
Prints a table and a Python snippet; writes everything to <out.json>.
"""
import hashlib
import json
import sys
import time

import websocket
from coincurve import PublicKeyXOnly

WT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from services.nostr_nip05_resolver import resolve_nip05, parse_nip05, _load_cache  # noqa: E402
from services.nostr_signal_service import OG_ROSTER  # noqa: E402

RELAYS = ["wss://relay.damus.io", "wss://nos.lol", "wss://relay.primal.net"]
NOW = int(time.time())

# ---- bech32 (BIP-173) for npub display only -------------------------------------------
_CH = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
def _polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if ((b >> i) & 1) else 0
    return chk
def npub(hexkey):
    data, acc, bits = [], 0, 0
    for byte in bytes.fromhex(hexkey):
        acc = (acc << 8) | byte; bits += 8
        while bits >= 5:
            bits -= 5; data.append((acc >> bits) & 31)
    if bits: data.append((acc << (5 - bits)) & 31)
    hrp = "npub"
    exp = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    pm = _polymod(exp + data + [0] * 6) ^ 1
    return hrp + "1" + "".join(_CH[d] for d in data + [(pm >> 5 * (5 - i)) & 31 for i in range(6)])

# ---- NIP-01 event authenticity ----------------------------------------------------------
def authentic(ev):
    try:
        ser = json.dumps([0, ev["pubkey"], ev["created_at"], ev["kind"], ev["tags"], ev["content"]],
                         separators=(",", ":"), ensure_ascii=False)
        if hashlib.sha256(ser.encode("utf-8")).hexdigest() != ev["id"]:
            return False
        return PublicKeyXOnly(bytes.fromhex(ev["pubkey"])).verify(bytes.fromhex(ev["sig"]), bytes.fromhex(ev["id"]))
    except Exception:
        return False

def is_reply(ev):
    for t in ev.get("tags") or []:
        if isinstance(t, list) and len(t) >= 2 and t[0] == "e":
            marker = t[3] if len(t) >= 4 else ""
            if marker in ("", "root", "reply"):
                return True
    return False

def query(relay, filters, wait_s=25):
    """Send each filter as its own REQ; collect EVENTs until every sub has EOSE or wait_s passes."""
    got, bad = {}, 0
    try:
        ws = websocket.create_connection(relay, timeout=15)
    except Exception as e:
        print(f"  {relay}: connect failed: {type(e).__name__}: {str(e)[:80]}")
        return got, bad, False
    subs = {}
    for i, flt in enumerate(filters):
        sid = f"v{i}"
        subs[sid] = False
        ws.send(json.dumps(["REQ", sid, flt]))
    deadline = time.time() + wait_s
    ws.settimeout(5)
    while time.time() < deadline and not all(subs.values()):
        try:
            msg = json.loads(ws.recv())
        except websocket.WebSocketTimeoutException:
            continue
        except Exception:
            break
        if not isinstance(msg, list) or not msg:
            continue
        if msg[0] == "EVENT" and len(msg) >= 3 and isinstance(msg[2], dict):
            ev = msg[2]
            if authentic(ev):
                got[ev["id"]] = ev
            else:
                bad += 1
        elif msg[0] == "EOSE" and len(msg) >= 2 and msg[1] in subs:
            subs[msg[1]] = True
        elif msg[0] in ("CLOSED", "NOTICE"):
            print(f"  {relay}: {msg[0]} {str(msg[1:])[:120]}")
            if msg[0] == "CLOSED" and len(msg) >= 2 and msg[1] in subs:
                subs[msg[1]] = True
    for sid in subs:
        try: ws.send(json.dumps(["CLOSE", sid]))
        except Exception: pass
    ws.close()
    return got, bad, all(subs.values())

# ---- 1. NIP-05 forward lookups -----------------------------------------------------------
rows = []
for og in OG_ROSTER:
    pk = resolve_nip05(og["nip05"], use_cache=False)
    parsed = parse_nip05(og["nip05"])
    key = f"{parsed[0]}@{parsed[1]}" if parsed else og["nip05"]
    status = (_load_cache().get(key) or {}).get("status", "malformed")
    rows.append({"id": og["id"], "name": og["name"], "tier": og["tier"], "nip05": og["nip05"],
                 "nip05_status": status, "pubkey": pk})
    print(f"{og['id']:12s} {og['nip05']:34s} {status:22s} {pk or ''}")

cands = sorted({r["pubkey"] for r in rows if r["pubkey"]})
print(f"\nresolved: {len(cands)} distinct keys from {len(rows)} entries")

# ---- 2. relay evidence ---------------------------------------------------------------------
events, bad_total, relays_ok = {}, 0, []
if cands:
    filters = [{"kinds": [0], "authors": cands, "limit": 500},
               {"kinds": [3], "authors": cands, "limit": 500},
               {"kinds": [1], "authors": cands, "since": NOW - 86400, "limit": 1000}]
    for relay in RELAYS:
        got, bad, complete = query(relay, filters)
        print(f"  {relay}: {len(got)} valid events, {bad} invalid, all EOSE={complete}")
        events.update(got)
        bad_total += bad
        if got:
            relays_ok.append(relay)

def newest(kind, pk):
    evs = [e for e in events.values() if e["kind"] == kind and e["pubkey"] == pk]
    return max(evs, key=lambda e: e["created_at"]) if evs else None

follows = {}
for pk in cands:
    k3 = newest(3, pk)
    follows[pk] = {t[1] for t in (k3["tags"] if k3 else []) if isinstance(t, list) and len(t) >= 2 and t[0] == "p"}

for r in rows:
    pk = r["pubkey"]
    if not pk:
        continue
    k0 = newest(0, pk)
    meta = {}
    if k0:
        try:
            meta = json.loads(k0["content"]) or {}
        except Exception:
            meta = {}
    claimed = str(meta.get("nip05") or "").strip().lower()
    want = r["nip05"].strip().lower()
    r["npub"] = npub(pk)
    r["kind0_found"] = bool(k0)
    r["kind0_nip05"] = claimed
    r["kind0_nip05_match"] = claimed == want or (want.startswith("_@") and claimed == want[2:])
    r["kind0_name"] = str(meta.get("display_name") or meta.get("name") or "")[:60]
    r["kind0_website"] = str(meta.get("website") or "")[:60]
    r["followed_by_roster"] = sorted(o["id"] for o in rows if o["pubkey"] and o["pubkey"] != pk and pk in follows.get(o["pubkey"], set()))
    notes = [e for e in events.values() if e["kind"] == 1 and e["pubkey"] == pk]
    r["notes_24h"] = len(notes)
    r["top_level_24h"] = sum(1 for e in notes if not is_reply(e))
    r["top_level_2h"] = sum(1 for e in notes if not is_reply(e) and e["created_at"] >= NOW - 7200)

print("\nid           tier nip05_status  k0  k0nip05match followers(roster)  notes24h top24h top2h  name(kind0)")
for r in rows:
    if not r["pubkey"]:
        continue
    print(f"{r['id']:12s} {r['tier']}    {r['nip05_status']:12s} {'Y' if r['kind0_found'] else 'N'}   "
          f"{'Y' if r['kind0_nip05_match'] else 'N':12s} {len(r['followed_by_roster']):3d}               "
          f"{r['notes_24h']:4d}    {r['top_level_24h']:4d}   {r['top_level_2h']:3d}   {r['kind0_name']!r}")

all_notes = [e for e in events.values() if e["kind"] == 1]
print(f"\nkind-1 notes 24h: {len(all_notes)}, replies {sum(1 for e in all_notes if is_reply(e))}, "
      f"top-level {sum(1 for e in all_notes if not is_reply(e))}; invalid events dropped: {bad_total}")

json.dump({"checked_at_unix": NOW, "relays_answering": relays_ok, "invalid_events": bad_total, "rows": rows},
          open(OUT, "w"), indent=2)
print(f"wrote {OUT}")
