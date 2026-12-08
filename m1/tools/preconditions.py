"""The free preconditions before build 178's first paid call (the execution owner's item 3). Reads only. A 2 Dec
one-off (its ledger, manifest and request are build 178's); the decoder is the builder's own DECODER since 3 Dec."""
import glob, json, os, subprocess, sys
M1, REL = "/home/ultron/worktrees/pp-m1", "/home/ultron/worktrees/pp-m1-release/pipeline"
RUN = "/home/ultron/pp_m1_out/run"
import re
DEC = re.search(r'^DECODER = "([0-9a-f]{12})"', open(os.path.join(M1, "pipeline", "lock_precheck.py")).read(), re.M).group(1)
#   the builder's lock pre-check DECODER, read from its file (3 Dec, after build 190: never a literal here again)
sys.path[:0] = [os.path.join(M1, "pipeline")]
import spend_ceiling as SC
P = "/home/ultron/pp_spend/SPEND_D20261201.json"
d = SC.read(P)
dead = [k for k in d.get("reserved") or {} if SC._pid_dead(k)]
print(f"(a) the ledger {P}: stop {d.get('stop')}; reserved {d.get('reserved')}; dead reservations {dead}; "
      f"spent ${SC.spent(d):.6f}, held ${SC.held(d):.6f}  ->  {'OK' if not d.get('stop') and not dead else 'NOT OK'}")
sys.path.insert(0, REL)
import gpu0
h = gpu0.holder()
smi = subprocess.run(["nvidia-smi", "-i", "0", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader"],
                     capture_output=True, text=True).stdout.strip()
print(f"(b) the GPU0 lease {gpu0.lease_path()}: holder {h}; GPU0 compute apps: {smi or 'none'}  ->  {'OK' if h is None else 'NOT OK'}")
ws = json.load(open(sys.argv[1])) + json.load(open(sys.argv[2]))
miss = []
for w in ws:
    key = f"{w['video_id']}.{w['start']:.3f}-{w['end']:.3f}"
    f = os.path.join(RUN, "lock_precheck", "work", f"{key}.{DEC}", "sources", f"{w['video_id']}.mp4")
    k = f"/home/ultron/pp_m1_out/sources/{key}/sources/{w['video_id']}.mp4"
    ok = all(os.path.exists(x) and os.path.getsize(x) > 100_000 for x in (f, k))
    miss += [] if ok else [key]
    print(f"    {w['label']:12s} {key}: lock work folder {os.path.getsize(f) if os.path.exists(f) else 'MISSING'} bytes, kept copy {os.path.getsize(k) if os.path.exists(k) else 'MISSING'} bytes")
print(f"(c) all {len(ws)} source windows on disk  ->  {'OK' if not miss else 'MISSING ' + str(miss)}")
old = sorted(os.listdir(os.path.join(M1, "tests", "package", "proof", "lock_requests")))
print(f"(d) the service's extra requests: this run's own new folder {RUN}/lock_requests/<UTC stamp> (m1/launch.py configure; "
      f"lean_ops.env_instance PP_LOCK_PRECHECK_EXTRA; the driver's --lock-requests); never the tracked folder holding {old}; "
      f"the service's own requests/ holds only done/: {sorted(os.listdir(os.path.join(RUN, 'lock_precheck', 'requests')))}")
import lock_precheck as LP
LP.ROOT = os.path.join(RUN, "lock_precheck")
sha = LP.decoder_sha()
man = json.load(open(os.path.join(M1, "docs", "m1", "MANIFEST_TODAY.json")))
req = json.load(open(glob.glob(os.path.join(RUN, "lock_requests", "*", "pp-m1.seal_20261202T211608Z.1.json"))[0]))
ok_e = True
for slot in (1, 2):
    words = man["slots"][slot]["pick"]["text"]
    s = next(x for x in req["segments"] if x["approved_text"] == words)
    e = LP.latest(s["video_id"], s["start"], s["end"], sha, (s["start"], s["end"]), **{k: s.get(k) for k in LP.KEY})
    good = e is not None and e["outcome"] == "no_difference" and e["approved_text"] == words
    ok_e &= good
    print(f"    clip_0{slot} {s['video_id']} {s['start']}-{s['end']}: the manifest's words == the request's == the entry's: "
          f"{good}; entry outcome {e and e['outcome']}, decoder {e and e['decoder_sha'][:12]}, at {e and e['at']}")
print(f"(e) the decoder now {sha[:12]} (the builder's {DEC}); the two reused answers match the manifest's words  ->  {'OK' if ok_e and sha.startswith(DEC) else 'NOT OK'}")
