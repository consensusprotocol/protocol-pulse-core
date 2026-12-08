#!/usr/bin/env python3
"""m1/write_manifest.py: STEP 6, the editor's choice written down, free. Reads the editor's choice (a small JSON: story,
the cut ids per slot from m1/lineups.py's --json, the closing lines, title, caption, why) and the enumeration's JSON;
writes docs/m1/MANIFEST_TODAY.json (the driver's input, every clip's words copied from the source as resolved) and
docs/m1/MANIFEST_TODAY.md (plain words: each clip's channel, age in hours at writing, seconds, full words; each host line
and where it plays; why this story). Ages and seconds come from the data at write time, never typed.
  python3 -B m1/write_manifest.py --choice CHOICE.json --lineups LINEUPS.json"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SCHEMA = "pp.m1.manifest/1"


def cuts_of(lineups, story):
    """The cuts of THIS story's line-ups (a cut can sit in two groupings of one argument: its headline is the chosen
    story's own), and the story's other playable cuts (m1/lineups.py's "stories": the episode's fallback fills a slot
    from them)."""
    out = {}
    st = (lineups.get("stories") or {}).get(story) or {}
    for c in st.get("playable") or []:
        out[c["id"]] = dict(c, story=story, headline=st.get("headline"))
    for lu in lineups["lineups"]:
        if lu["story"] != story:
            continue
        for c in lu["clips"]:
            out[c["id"]] = dict(c, story=lu["story"], headline=lu["headline"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--choice", required=True)
    ap.add_argument("--lineups", required=True)
    ap.add_argument("--out-json", default=os.path.join(REPO, "docs", "m1", "MANIFEST_TODAY.json"))
    ap.add_argument("--out-md", default=os.path.join(REPO, "docs", "m1", "MANIFEST_TODAY.md"))
    a = ap.parse_args(argv)
    with open(a.choice) as f:
        ch = json.load(f)
    with open(a.lineups) as f:
        lu = json.load(f)
    cuts = cuts_of(lu, ch["story"])
    clock = datetime.fromisoformat(lu["clock"])

    def pick(cid):
        c = cuts[cid]
        spec = dict(c.get("spec") or {"moment_id": c["id"], "text": c["text"]})
        spec["text"] = c["text"]                       # the source's words, byte for byte (as resolved)
        return spec, c
    slots, rows = [], []
    for i, s in enumerate(ch["slots"]):
        p, c = pick(s["pick"])
        alts = [pick(x) for x in s.get("alternates") or []]
        slots.append({"role": "hook" if i == 0 else "clip", "pick": dict(p, channel=c["channel"]),
                      "alternates": [dict(x, channel=y["channel"]) for x, y in alts]})
        rows.append((c, [y for _, y in alts]))
    man = {"schema": SCHEMA, "story": {"id": ch["story"], "headline": cuts[ch["slots"][0]["pick"]]["headline"],
                                       "why": ch["why"]},
           "editor": ch.get("editor") or {"by": "Claude Opus 5.5 (the pp-m1 execution session), the owner's editor "
                                                "for milestone 1", "vendor": "anthropic", "family": "claude"},
           #   (an episode's choice names its model editor, m1/editor.py: every verdict avoids that vendor and family)
           "slots": slots, "bridges": ch.get("bridges") or {}, "closing": ch["closing"], "title": ch["title"],
           "caption": ch["caption"],
           **({"supply_exception": ch["supply_exception"]} if ch.get("supply_exception") else {})}
    from m1 import seal_manifest as SM                  # the driver's own reader: the file is what it accepts
    with open(a.out_json, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1, ensure_ascii=False)
    SM.read_manifest(a.out_json)
    secs = sum(c["s"] for c, _ in rows)
    lines = [f"# Today's manifest (milestone 1), for the execution owner's review", "",
             f"Written {datetime.now(timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M %Z')} from the pool read at "
             f"{clock.strftime('%H:%M UTC')} (read at the {lu['window_h']:g} h maximum; the run's window is "
             f"{ch['window_h']:g} h, below). Ages are at that read; the render's clock adds the time to launch. Driver "
             f"input: docs/m1/MANIFEST_TODAY.json (manifest sha256 {SM.manifest_sha(man)[:16]}).", "",
             f"## The story: {man['story']['headline']}", f"Story id {ch['story']}. {ch['why']}",
             f"Editor: {man['editor']['by']}.", "",
             f"## The clips, in play order ({len(rows)} channels, {secs:.2f} s of clips)"]
    for i, (c, alts) in enumerate(rows):
        lab = "the opener" if i == 0 else f"clip {i}"
        part = (f" (whole sentences {c['spec']['k'][0]}-{c['spec']['k'][1]} of mined moment "
                f"{c['spec']['moment_id']})" if (c.get("spec") or {}).get("k") else "")
        lines += [f"{i + 1}. **{lab}: {c['channel']}**, video {c['video']}, {c['age_h']} h old, {c['s']} s, cut "
                  f"{c['id']}{part}:", f"   \"{c['text']}\""]
        for j, y in enumerate(alts, 1):
            lines.append(f"   - alternate {j}: {y['channel']}, {y['age_h']} h, {y['s']} s, {y['id']}: \"{y['text']}\"")
    lines += ["", "## The host lines (the approved cloned voice), and where each plays"]
    if man["bridges"]:
        for j, b in man["bridges"].items():
            lines.append(f"- at {j}: \"{b['text']}\" ({len(b['text'].split())} words). Why: {b['why']}")
    else:
        lines.append("- No line between clips: minimum VO. If the blind check finds a join no viewer can follow, the "
                     "clip after it is replaced by its listed alternate; no line is ever added.")
    lines.append(f"- After the last clip, the closing line ({len(man['closing'][0].split())} words): "
                 f"\"{man['closing'][0]}\"")
    for j, r in enumerate(man["closing"][1:], 1):
        lines.append(f"  - rewrite {j} (used only if the line before it fails its checks, {len(r.split())} words): "
                     f"\"{r}\"")
    lines.append("  - none passing (value, fidelity, context, coherence): no closing line, flagged no_closing_line; under 60 s "
                 "its length is flagged too (the owner, 2 Dec 2026: never stopped for length at 44.3-60 s).")
    lines += [f"- Voiced characters: the closing line {len(man['closing'][0])} (its rewrites "
              f"{', '.join(str(len(x)) for x in man['closing'][1:])}); the sign-off is the render's own (it names the "
              f"credited channels); the voice cap is 1,000 characters.", "",
              f"Title: \"{man['title']}\"  ", f"Caption: \"{man['caption']}\"", ""]
    lines += [ch.get("notes_md", "")]
    with open(a.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    print(f"wrote {a.out_json} and {a.out_md}: {len(rows)} clips, {secs:.2f} s")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, REPO)
    sys.exit(main())
