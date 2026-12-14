#!/usr/bin/env python3
"""Insert verified pubkeys into OG_ROSTER lines and a reason comment on every other entry.

usage: python3 -B apply_roster.py <worktree> <evidence.json> <pass2.json>
Pubkeys are copied from the evidence file, never typed.
"""
import json
import re
import sys

WT, EVID, PASS2 = sys.argv[1:4]
path = f"{WT}/services/nostr_signal_service.py"
ev = json.load(open(EVID))
p2 = json.load(open(PASS2))
cache = json.load(open(f"{WT}/data/nostr_nip05_cache.json"))

ACCEPT = {"lopp", "lyalden", "jeffbooth", "jack", "odell"}
REFUSED = {
    "lawrencele": "resolves, but the key has no kind-0 profile and no roster OG follows it",
    "nwoodfine": "resolves to a profile named 'nat brunell' (Natalie Brunell), not this entry's person",
}
rows = {r["id"]: r for r in ev["rows"]}

src = open(path, encoding="utf-8").read()
start = src.index("OG_ROSTER: List[Dict] = [")
end = src.index("\n]\n", start)
block = src[start:end]
out_lines = []
done = set()
for line in block.split("\n"):
    m = re.match(r'(\s*\{"id": "([^"]+)",.*?"nip05": "([^"]+)",)(\s*"specialty".*\},)\s*$', line)
    if not m:
        out_lines.append(line)
        continue
    head, oid, nip05, tail = m.group(1), m.group(2), m.group(3), m.group(4)
    r = rows[oid]
    if oid in ACCEPT:
        pk = r["pubkey"]
        assert re.fullmatch(r"[0-9a-f]{64}", pk), oid
        out_lines.append(f'{head} "pubkey": "{pk}",{tail}')
    elif oid in REFUSED:
        out_lines.append(f"{line}  # no pubkey: {REFUSED[oid]}")
    else:
        status = cache[nip05.lower()]["status"]
        if status == "absent":
            why = f"{nip05.split('@')[1]} does not list this name"
        else:
            why = f"lookup failed ({status.split(':', 1)[-1]})"
        out_lines.append(f"{line}  # no pubkey: {why}")
    done.add(oid)
assert done == set(rows), sorted(set(rows) - done)

note = (
    "# pubkey: hex, the only form live matching compares (nostr_signal_service.get_live_signals_from_feed_worker),\n"
    "# and the authors nostr_feed_worker subscribes to. Set 2026-12-11 ET only where ALL hold: the entry's NIP-05\n"
    "# resolves to the key (services/nostr_nip05_resolver.py, outcomes in data/nostr_nip05_cache.json); the key's\n"
    "# newest signed kind-0 profile names this person and claims a NIP-05 that resolves to the same key (jack and\n"
    "# odell claim jack@primal.net / odell@primal.net); at least 2 other roster keys follow it (kind 3). An entry\n"
    "# without a pubkey can never be matched; set one only after the same checks. Never take it from a NIP-05 alone:\n"
    "# a name on a shared domain can belong to someone else (natalie@primal.net does).\n"
)
new_block = "\n".join(out_lines)
src = src[:start] + note + new_block + src[end:]
open(path, "w", encoding="utf-8").write(src)
print("accepted:", sorted(ACCEPT), "refused:", sorted(REFUSED))
