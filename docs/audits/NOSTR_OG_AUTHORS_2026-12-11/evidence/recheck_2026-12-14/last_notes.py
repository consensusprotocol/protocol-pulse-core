"""Newest kind-1 note (any age) per accepted OG key, from 3 relays; signature-checked. Prints ages only, never content."""
import json, sys, time
src = open(sys.argv[1]).read()
helpers = src.split("# ---- 1. NIP-05 forward lookups")[0].split("WT, OUT = sys.argv[1], sys.argv[2]")[1]
helpers = helpers.split("from services.nostr_signal_service import OG_ROSTER")[1]
import websocket, hashlib
from coincurve import PublicKeyXOnly
ns = {"json": json, "time": time, "websocket": websocket, "hashlib": hashlib, "PublicKeyXOnly": PublicKeyXOnly, "sys": sys}
exec(helpers, ns)
KEYS = {"lopp": "f728d9e6e7048358e70930f5ca64b097770d989ccd86854fe618eda9c8a38106",
        "lyalden": "eab0e756d32b80bcd464f3d844b8040303075a13eabc3599a762c9ac7ab91f4f",
        "jeffbooth": "83e818dfbeccea56b0f551576b3fd39a7a50e1d8159343500368fa085ccd964b",
        "jack": "82341f882b6eabcd2ba7f1ef90aad961cf074af15b9ef44a09f9d2a8fbfbe6a2",
        "odell": "04c915daefee38317fa734444acee390a8269fe5810b2241e5e6dd343dfbecc9"}
now = time.time()
events = {}
filters = [{"kinds": [1], "authors": [pk], "limit": 5} for pk in KEYS.values()]
for relay in ["wss://nos.lol", "wss://relay.primal.net", "wss://relay.damus.io", "wss://relay.snort.social"]:
    got, bad, complete = ns["query"](relay, filters, wait_s=30)
    print(f"{relay}: {len(got)} valid, {bad} invalid, complete={complete}")
    events.update(got)
for name, pk in KEYS.items():
    notes = sorted((e for e in events.values() if e["pubkey"] == pk), key=lambda e: -e["created_at"])
    ages = [round((now - e["created_at"]) / 3600, 1) for e in notes]
    tops = [round((now - e["created_at"]) / 3600, 1) for e in notes if not ns["is_reply"](e)]
    print(f"{name:10s} newest kind-1 ages (h): {ages[:5]}  top-level among them: {tops[:5]}")
