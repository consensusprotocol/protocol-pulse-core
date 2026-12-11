#!/usr/bin/env python3
"""The tables of WHY_NO_VIDEO_2026-12-10.md from why_obs.json (why_tables.py's rows): per period, per check and role,
the cuts asked, passed, failed and unanswered with the fail codes; the hook bar's triples; the blind verdicts; the
closing lines; the editor's calls; the funnel; the openers closest to a full pass; step A's alone refusals since 9 Dec;
the free filters on tonight's pool.   python3 -B why_report.py > why_tables.md"""
import json
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(f"{HERE}/why_obs.json"))
ROWS, TEXT, CHAN = D["rows"], D["texts"], D["channels"]
CHECKS = ["free filters", "lock pre-check", "second listen", "cuttable", "step A judged alone", "step A (support)",
          "step A second family (line-up)", "out edge", "visual 9:16", "exclusion", "hook bar"]
OPENER = ["lock pre-check", "second listen", "cuttable", "step A judged alone", "out edge", "visual 9:16", "exclusion",
          "hook bar"]
SUPPORT = ["lock pre-check", "second listen", "cuttable", "step A (support)", "out edge", "visual 9:16", "exclusion"]


def unit(r):
    return (r["cut"], r.get("after")) if r["check"] == "step A (support)" else r["cut"]


def status(vs):
    return "failed" if "FAIL" in vs else "passed" if "PASS" in vs else "unanswered"


def table(period):
    out = [f"| check | role | cuts asked | passed | failed | unanswered | answers recorded | fail codes (cuts) |",
           "|---|---|---|---|---|---|---|---|"]
    for chk in CHECKS:
        for role in ("opener", "support"):
            rs = [r for r in ROWS if r["period"] == period and r["check"] == chk and r["role"] == role]
            if not rs:
                continue
            by = defaultdict(list)
            for r in rs:
                by[unit(r)].append(r)
            st = Counter(status([x["verdict"] for x in v]) for v in by.values())
            codes = Counter()
            for u, v in by.items():
                for c in {c for x in v if x["verdict"] == "FAIL" for c in (x["codes"] or ["(no code)"])}:
                    codes[c] += 1
            unit_name = " (pairs)" if chk == "step A (support)" else ""
            out.append(f"| {chk} | {role} | {len(by)}{unit_name} | {st['passed']} | {st['failed']} | {st['unanswered']} "
                       f"| {len(rs)} | " + "; ".join(f"{c} {n}" for c, n in codes.most_common(6)) + " |")
    return "\n".join(out)


def rate(period, chk, role):
    rs = [r for r in ROWS if r["period"] == period and r["check"] == chk and r["role"] == role]
    by = defaultdict(list)
    for r in rs:
        by[unit(r)].append(r["verdict"])
    st = Counter(status(v) for v in by.values())
    ans = st["passed"] + st["failed"]
    return st["passed"], ans, (f"{100 * st['passed'] / ans:.0f}%" if ans else "-")


def per_cut(period, roles):
    """{cut: {check: status}} for the given role (opener / support)."""
    res = defaultdict(lambda: defaultdict(list))
    for r in ROWS:
        if r["period"] == period and r["role"] == roles:
            res[r["cut"]][r["check"]].append(r["verdict"])
    return {c: {k: status(v) for k, v in m.items()} for c, m in res.items()}


def funnel(period):
    op, sp = per_cut(period, "opener"), per_cut(period, "support")
    op = {c: m for c, m in op.items() if any(k in OPENER for k in m)}
    sp = {c: m for c, m in sp.items() if any(k in SUPPORT for k in m)}
    full_o = [c for c, m in op.items() if all(m.get(k) == "passed" for k in OPENER)]
    clean_o = [c for c, m in op.items() if not any(v == "failed" for v in m.values())]
    full_s = [c for c, m in sp.items() if all(m.get(k) == "passed" for k in SUPPORT)]
    clean_s = [c for c, m in sp.items() if not any(v == "failed" for v in m.values())]
    return op, sp, full_o, clean_o, full_s, clean_s


def closest(period, n=6):
    op = per_cut(period, "opener")
    sc = []
    for c, m in op.items():
        passed = [k for k in OPENER if m.get(k) == "passed"]
        failed = [k for k in OPENER if m.get(k) == "failed"]
        if not passed:
            continue
        sc.append((len(failed), -len(passed), c, passed, failed, [k for k in OPENER if k not in m]))
    sc.sort()
    return sc[:n]


def free_filters(pool_path):
    """The free filters on one pool read (pool_now.py's output), per role, grouped by rule."""
    import re
    pool = json.load(open(pool_path))
    cuts = pool["cuts"]

    def group(w):
        s = str(w)
        if "time-sensitive words" in s:
            return "time-sensitive words from a source over 24 h old (L-v 3)"
        if "over the 20.0 s" in s:
            return "longer than 20 s (L-u)"
        if "not eligible on screen" in s:
            return "the miner's eligibility screen (start case / opener / no Bitcoin / not a statement)"
        if s.startswith("hook eligibility"):
            return "does not name Bitcoin, or a lead-in before the hook (hook eligibility)"
        if s.startswith("stand-alone hook rule"):
            return "opens on a conjunction or a pronoun (the stand-alone hook rule)"
        if "STAND_ALONE topic rule" in s:
            return "names no Bitcoin and completes no earlier claim (the render's STAND_ALONE topic rule, ruling 34)"
        if "no clip-scorer verdict" in s or "STAND_ALONE with no clip scorer" in s:
            return "opens on and / so / but / because with no clip-scorer verdict (fail closed)"
        return "other: " + re.sub(r"[\d.]+", "N", s)[:60]
    out = [f"Pool read {pool['clock'][:16]}Z, window {pool['window_h']:g} h (the render's clock {pool['margin_h']:g} h later): "
           f"{pool['moments']} moments, {len(cuts)} cuts (whole moments and sentence parts).\n",
           "| role | cuts | left by the free filters | refused | refusals by rule (cuts) |", "|---|---|---|---|---|"]
    for role, key in (("opener", "hook_why"), ("support", "clip_why")):
        ref = Counter(group(c[key]) for c in cuts if c[key])
        free = sum(1 for c in cuts if not c[key])
        out.append(f"| {role} | {len(cuts)} | {free} | {len(cuts) - free} | " +
                   "; ".join(f"{k} {n}" for k, n in ref.most_common()) + " |")
    mom = len({(c.get("spec") or {}).get("moment_id") or c["id"] for c in cuts if not c["hook_why"]})
    out.append(f"\nDistinct moments with at least one cut free to open: {mom} of {pool['moments']}.")
    return "\n".join(out)


def ranked_openers(period, n=8):
    """Openers by how many of the eight opener checks they passed (most first), then fewest refusals."""
    op = per_cut(period, "opener")
    sc = []
    for c, m in op.items():
        passed = [k for k in OPENER if m.get(k) == "passed"]
        failed = [k for k in OPENER if m.get(k) == "failed"]
        sc.append((-len(passed), len(failed), c, passed, failed, [k for k in OPENER if k not in m]))
    sc.sort()
    return sc[:n]


def alone_refusals_since(day_et="09 Dec"):
    """Every opener refused by step A judged alone in a folder dated on or after 9 Dec 00:00 ET."""
    from datetime import datetime
    def when(src):
        import re
        m = re.search(r"\((\d\d) Dec (\d\d):(\d\d) ET\)", src)
        return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else (0, 0, 0)
    by = {}
    for r in ROWS:
        if r["check"] == "step A judged alone" and r["role"] == "opener" and r["verdict"] == "FAIL" and \
                when(r["src"])[0] >= 9:
            x = by.setdefault(r["cut"], {"codes": set(), "builds": set(), "first": r["src"]})
            x["codes"] |= set(r["codes"])
            x["builds"].add(r["build"])
    return by


def main():
    print("# THE TABLES (from why_obs.json; every recorded answer, nothing asked)\n")
    print("A cut's status for a check in a period: FAILED if any answer refused it, else PASSED if any answer passed it, "
          "else UNANSWERED. Step A on a supporting clip is counted per (clip, predecessor) pair.\n")
    for p, name in (("A", "PERIOD A: builds 179-183 (2 Dec; 183's seal is the pin of 186/186b) and the 2 Dec "
                          "pre-checks"),
                    ("B", "PERIOD B: builds 196-204 and the hand route's three choices (8-10 Dec)")):
        print(f"## {name}\n")
        print(table(p))
        print()
        hooks = [r for r in ROWS if r["period"] == p and r["check"] == "hook bar" and r.get("triple")]
        seen = {}
        for r in hooks:
            seen.setdefault(r["cut"], []).append(r)
        print(f"Hook bar (scroll / alone / setup; the bar 3 / 4 / 3), {len(seen)} openers rated:\n")
        for c, rs in seen.items():
            tr = sorted({tuple(x["triple"]) for x in rs})
            ok = sorted({x["verdict"] for x in rs})
            print(f"- {c[:8]} {CHAN.get(c, '?')}: " + ", ".join("/".join(str(y) for y in t) for t in tr) +
                  f" {'/'.join(ok)} ({', '.join(sorted({x['build'] for x in rs}))})")
        print()
        bl = [r for r in ROWS if r["period"] == p and r["check"] == "blind clips-alone verdict"]
        print(f"Blind clips-alone verdict, {len(bl)} asked:\n")
        for r in bl:
            print(f"- {r['build']} {r['src'].split(' ')[0]} {r['cut']}: {r['verdict']} clips {r.get('clips')} "
                  f"{('; ' + '; '.join(r['codes'])) if r['codes'] else ''}")
        print()
        cl = [r for r in ROWS if r["period"] == p and r["check"] == "closing line"]
        print(f"Closing line tries, {len(cl)}:\n")
        for r in cl:
            print(f"- {r['build']} {r['cut']} ({r.get('runtime')} s): {r['verdict']} "
                  f"{('; '.join(r['codes'])) if r['codes'] else ''} \"{str(r.get('closing'))[:90]}\"")
        print()
        ed = [r for r in ROWS if r["period"] == p and r["check"] == "editor declined"]
        if ed:
            print(f"The editor's calls, {len(ed)}:\n")
            for r in ed:
                print(f"- {r['build']} {r['cut']} {r['src']}: {'DECLINED' if r['codes'] == ['abstained'] else r['verdict']}"
                      f" (candidates {r.get('candidates')}) {str(r.get('why'))[:160]}")
            print()
        so = [r for r in ROWS if r["period"] == p and r["check"] in ("seal outcome", "screen outcome")]
        print(f"Seal outcomes, {len(so)}:\n")
        for r in so:
            print(f"- {r['build']} {r['src']}: {r['verdict']} at {r['codes']}: {str(r.get('why'))[:140]}")
        print()
        op, sp, full_o, clean_o, full_s, clean_s = funnel(p)
        print(f"FUNNEL: distinct openers tried {len(op)}; passed EVERY opener check ({', '.join(OPENER)}): "
              f"{len(full_o)} {[c[:8] for c in full_o]}; never refused by any check asked: {len(clean_o)}.")
        print(f"Distinct supporting clips tried {len(sp)}; passed every support check: {len(full_s)}; never refused: "
              f"{len(clean_s)}.\n")
        print("Openers closest to a full pass (fewest refusals, most checks passed):\n")
        for nf, npass, c, passed, failed, unasked in closest(p):
            print(f"- {c[:8]} {CHAN.get(c, '?')}: passed {len(passed)} ({', '.join(passed)}); refused by "
                  f"{failed or 'none'}; never asked {unasked}: \"{TEXT.get(c, '?')[:160]}\"")
        print()
    print("## PASS RATES SIDE BY SIDE (answered cuts only: passed / (passed + failed))\n")
    print("| check | role | A passed/answered | A rate | B passed/answered | B rate |\n|---|---|---|---|---|---|")
    for chk in CHECKS:
        for role in ("opener", "support"):
            a, b = rate("A", chk, role), rate("B", chk, role)
            if a[1] or b[1]:
                print(f"| {chk} | {role} | {a[0]}/{a[1]} | {a[2]} | {b[0]}/{b[1]} | {b[2]} |")
    print()

    print("## THE FREE FILTERS ON TONIGHT'S POOL\n")
    print(free_filters("/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72_2324.json"))
    print()
    print("## OPENERS RANKED BY CHECKS PASSED (period B)\n")
    for np_, nf, c, passed, failed, unasked in ranked_openers("B", 10):
        print(f"- {c[:8]} {CHAN.get(c, '?')}: passed {-np_} of 8 ({', '.join(passed)}); refused by {failed or 'none'};"
              f" never asked {unasked}: \"{TEXT.get(c, '?')}\"")
    print()
    print("## STEP A JUDGED ALONE: OPENERS REFUSED SINCE 9 DEC 00:00 ET\n")
    by = alone_refusals_since()
    for i, (c, x) in enumerate(sorted(by.items(), key=lambda kv: kv[1]["first"]), 1):
        print(f"{i}. {c[:8]} {CHAN.get(c, '?')} (builds {', '.join(sorted(x['builds']))}; first {x['first']}): "
              f"{sorted(x['codes'])}: \"{TEXT.get(c, '?')}\"")
    print()


if __name__ == "__main__":
    main()
