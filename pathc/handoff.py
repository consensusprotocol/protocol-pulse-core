"""pathc/handoff.py: a path C package -> what the EXISTING renderer reads, checked by the renderer's own rules. The
renderer is not rewritten.

- edl(): the EDL shape render16 / render_vertical read (hook, clips with 1-based index, vo {intro, bridges
  [{text, after_clip}], signoff}), in both formats (LAW 23: the 9:16 mirrors the 16:9 with its audio). A bridge
  plays after the supporting clip it follows; the closing line after the last clip (law L-q, type 'moments').
- check(): refuses (HandoffRefused) unless
  1. every transition the plan made REQUIRED_BRIDGE either plays its line, voiced, at its place in the EDL, or was
     replaced by a verified straight cut after its next clip was repaired (recorded: "was" REQUIRED_BRIDGE). A
     required line can NEVER be silently missing from the render;
  2. the renderer cannot play a host line between the opener and the first supporting clip
     (pinned.moments_vo: after_clip 1..last), so a bridge there is refused, not moved;
  3. the renderer's pin VO contract accepts the lines (pinned.moments_vo, with the gates' real results);
  4. the renderer's EDL rules pass (edl_rules.validate_edl R1-R6 and R8; R7 needs the layout tables and R9 / R10
     the transcripts, given when available)."""
import hashlib
import json

from pathc import transitions as TR
from pathc import verify as V


class HandoffRefused(Exception):
    pass


def _seg(p):
    c = p["clip"]
    return {"video_id": c["video_id"], "channel": c["channel"], "text": c["text"], "first_word": c["first_word"],
            "last_word": c["last_word"], "word_start": c["start"], "word_end": c["end"], "cut_out_estimate": c["out"],
            "duration": c["duration"], "time_coords": "youtube", "source_id": c["source_id"],
            "words": [c["w0"], c["w1"]]}


def edl(package, story):
    play = package["play"]
    clips = [dict(_seg(p), index=i + 1) for i, p in enumerate(play[1:])]
    bridges = []
    for d in package["transitions"]:
        if d["plays"] == "BRIDGE":
            bridges.append({"text": d["vo"], "after_clip": d["i"], "state": d["state"]})   # play[i] is clip index i
    closing = (package.get("closing") or {}).get("kept")
    if closing:
        bridges.append({"text": closing, "after_clip": len(clips), "state": "CLOSING"})
    so = next((x["text"] for x in package["lines"] if x["slot"] == "signoff"), None)
    return {"topic": story.get("headline"), "angle": package.get("development"), "mode": "pathc",
            "package_type": "moments", "formats": list(package.get("formats") or ["16x9", "9x16"]),
            "hook": _seg(play[0]), "clips": clips, "vo": {"intro": None, "bridges": bridges},
            "signoff_planned": so,
            "total_clip_duration": round(sum(p["clip"]["duration"] for p in play), 3),
            "transitions": [{k: d.get(k) for k in ("i", "planned", "state", "was", "plays", "action", "why")}
                            for d in package["transitions"]],
            "closing_flag": (package.get("closing") or {}).get("flag")}


def check(package, e, verified, registry=None, layout_tables_dir=None, transcripts=None):
    """verified: {"clips_context_ok": bool, "lines_ok": bool} from the build's own verification record."""
    import edl_rules
    import pinned
    voiced = {x["text"] for x in package["lines"] if x.get("basis") == "measured"}
    for d in package["transitions"]:
        if d["planned"] != TR.REQUIRED:
            continue
        if d["plays"] == "BRIDGE":
            if not any(b["text"] == d["vo"] and b["after_clip"] == d["i"] for b in e["vo"]["bridges"]):
                raise HandoffRefused(f"transition {d['i'] + 1}: its REQUIRED line is not in the render's EDL")
            if d["vo"] not in voiced:
                raise HandoffRefused(f"transition {d['i'] + 1}: its REQUIRED line has no measured voice")
        elif not (d.get("was") == TR.REQUIRED and d["state"] == TR.DIRECT and d["plays"] == TR.DIRECT
                  and d["action"] == "direct" and d["status"] == V.PASS):
            raise HandoffRefused(f"transition {d['i'] + 1}: a REQUIRED line is missing and no verified straight cut "
                                 f"replaced it (action {d['action']!r})")
    for b in e["vo"]["bridges"]:
        if b["after_clip"] == 0:
            raise HandoffRefused("the renderer plays no host line between the opener and the first supporting clip "
                                 "(pinned.moments_vo: after_clip 1..last)")
    mp = {"checks": {"vo_fidelity_ok": bool(verified.get("lines_ok")),
                     "context_integrity_ok": bool(verified.get("clips_context_ok"))},
          "title": e["topic"] or "", "caption": e["angle"] or "", "type": "moments",
          "package_sha256": hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest(),
          "edl_vo": {"intro": None, "bridges": [{"text": b["text"], "after_clip": b["after_clip"]}
                                                 for b in e["vo"]["bridges"]]}}
    try:
        pinned.moments_vo(mp, e["clips"])
    except pinned.PinError as x:
        raise HandoffRefused(f"the renderer's pin VO contract refuses it: {x}")
    ok, results = edl_rules.validate_edl(e, registry, layout_tables_dir, transcripts)
    need = {"rule_r1", "rule_r2", "rule_r3", "rule_r4", "rule_r5", "rule_r6", "rule_r8"}
    if transcripts:
        need |= {"rule_r9", "rule_r10"}
    if layout_tables_dir:
        need.add("rule_r7")
    bad = [r for r in results if r["rule"] in need and not r["pass"]]
    if bad:
        raise HandoffRefused("the renderer's EDL rules refuse it: " + "; ".join(r["reason"] for r in bad)[:500])
    return {"formats": e["formats"], "rules": results, "bridges": e["vo"]["bridges"]}
