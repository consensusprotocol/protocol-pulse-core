"""Writes the per-run sections of docs/pathc/PROOFS_V2.md from the runs' own RECORD.json (nothing typed by hand).
  python3 -B pathc/tools/proofs_v2.py <run dir> [<run dir> ...]   -> markdown on stdout"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def section(d):
    r = json.load(open(os.path.join(d, "RECORD.json")))
    o = r["outcome"]
    out = [f"### {os.path.basename(d)}: {r['run']} (build {o.get('build')}; build clock {r['now']})", ""]
    rows = r.get("stories") or []
    out.append(f"- **Stories:** {len(rows)}; failing ONLY the 3-channel rule: "
               f"**{r.get('stories_failing_only_the_3_channel_rule')}**.")
    for s in rows:
        out.append(f"  - {s['story_id']} \"{s.get('headline')}\": {s['usable']} usable, {s['channels']} channel(s), "
                   f"{s['seconds']} s" + (" (CHOSEN)" if s.get("chosen") else f" ({s.get('why') or 'not reached'})"))
    m = r.get("menu")
    if m:
        out.append(f"- **Menu:** **{m['size']}** candidates on {m['channels']} channels, from {m['in_pool_moments']} "
                   f"in-pool moments of the story. Opener-eligible: **{len(m['opener_ids'])}** "
                   f"({', '.join(m['opener_ids'])}).")
        removed = m.get("removed") or {}
        age = removed.get("the 12 h rule (C_AGE)", 0)
        out.append(f"- **Removed:** {json.dumps(removed) if removed else 'none'}. **The 12 h rule removed {age} menu "
                   f"candidate(s).**")
    dct = r.get("director") or {}
    rounds = dct.get("rounds") or {"plans": [dct.get("plan")] if dct.get("plan") else [],
                                    "faults": dct.get("faults_rounds") or []}
    cands = {c["id"]: c for c in (m or {}).get("candidates", [])}
    for i, pl in enumerate(rounds.get("plans") or [], 1):
        if not pl:
            continue
        title = "the form as first answered" if i == 1 else "the corrected form"
        out += ["", f"**Round {i}: {title}.**", ""]
        order = list(pl["ids"].keys())
        for n, s in enumerate(order):
            c = cands.get(pl["ids"][s], {})
            if n:
                t = pl["transitions"][n - 1]
                out.append(f"- join {n}: **{t['state']}**" + (f": \"{t['vo']}\"" if t.get("vo") else ""))
            alts = ", ".join(pl.get("alternate_ids", {}).get(s) or []) or "none"
            out.append(f"- {s}: **{c.get('id')}**, {c.get('channel')}, {c.get('duration'):.1f} s: \"{c.get('text')}\" "
                       f"(alternates: {alts})")
        out.append(f"- closing line: \"{pl.get('closing_line')}\"")
        if pl.get("dropped_alternates"):
            out.append(f"- alternates dropped: {'; '.join(pl['dropped_alternates'])}")
        f = (rounds.get("faults") or [])[i - 1] if len(rounds.get("faults") or []) >= i else []
        out.append("- **The deterministic checks:** " + ("PASS" if not f else "; ".join(
            f"{x['check']}" + (f" ({x['slot']})" if x.get("slot") else "") + f": {x['why']}" for x in f)))
    out += ["", f"- **The gate:** {dct.get('status', 'not reached')}.",
            f"- **Outcome:** **{o['outcome']}** at {o['stage']}: {o['note']}"]
    if o["outcome"] in ("HARD_REJECTED", "INDETERMINATE") and o["stage"] in ("plan gate", "director"):
        out.append("- **UNMEASURED:** every model check. The plan never reached verification, so second listen, "
                   "context (2 families), out-edge, lock, the hook rating, the package check, the line checks and the "
                   "voice were not asked.")
    out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    print("\n".join(section(d) for d in sys.argv[1:]))
