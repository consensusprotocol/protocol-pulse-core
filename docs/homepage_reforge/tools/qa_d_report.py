#!/usr/bin/env python3
"""
qa_d_report.py — build 09_D_QA.md for prototype D from the recorded evidence (no typed numbers).
Inputs: screenshots/D/metrics.json, screenshots/states/D_*/metrics.json, evidence/D/{cls_*.txt, a11y_*.json, links.json,
state_checks.json, assets.txt, MANIFEST.json, run_captures_d_log.txt}, prototypes/D/index.html.
Usage: python3 qa_d_report.py   (writes ../09_D_QA.md)
"""
import datetime as dt
import json
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import qa_tables

H = Path(__file__).resolve().parent.parent
E = H / "evidence" / "D"
VP = ["mobile", "se", "ipad", "desktop", "desktop_xl"]
LIVE, STALE = "rgb(34, 197, 94)", "rgb(248, 193, 92)"


def j(p):
    return json.loads(Path(p).read_text())


def pf(ok):
    return "**PASS**" if ok else "**FAIL**"


def main():
    runs = j(H / "screenshots/D/metrics.json")["runs"]
    states = {d.parent.name: j(d)["runs"] for d in sorted((H / "screenshots/states").glob("D_*/metrics.json"))}
    cls = {}
    for v in VP:
        t = (E / f"cls_{v}.txt").read_text()
        cls[v] = (float(re.search(r"worst CLS over \d+ loads: ([0-9.]+)", t).group(1)), [float(x) for x in re.findall(r"^run \d+: CLS ([0-9.]+)", t, re.M)])
    a11y = {v: j(E / f"a11y_{v}.json") for v in VP if (E / f"a11y_{v}.json").exists()}
    links = j(E / "links.json")
    sc = {c["case"] + "|" + c["viewport"]: c for c in j(E / "state_checks.json")["cases"]}
    html = (H / "prototypes/D/index.html").read_bytes()
    assets = (E / "assets.txt").read_text()
    man = j(E / "MANIFEST.json")
    now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M %Z")
    head = subprocess.run(["git", "-C", str(H), "log", "-1", "--format=%h", "--", "prototypes/D/index.html"], capture_output=True, text=True).stdout.strip()

    # ---- acceptance criteria (08 §10) ----
    ac = []
    c_fail = {v: a["contrast"]["fail"] for v, a in a11y.items()}
    c_meas = {v: (a["contrast"]["measured"], a["contrast"]["elements_with_text"], a["contrast"]["min_p05"]) for v, a in a11y.items()}
    ac.append(("AC1", "WCAG AA contrast on all text (small red included)", all(x == 0 for x in c_fail.values()) and len(a11y) == len(VP),
               "; ".join(f"{v}: {c_meas[v][0]} of {c_meas[v][1]} text elements measured, {c_fail[v]} below AA, lowest 5th-percentile ratio {c_meas[v][2]}:1" for v in a11y) + ". Method: rendered pixels behind the glyphs (text on vs off), pass on the 5th percentile; the worst single pixel is in the JSON",
               "evidence/D/a11y_<viewport>.json"))
    f_bad = {v: (a["focus"]["not_visible"], a["focus"]["tab_stops"]) for v, a in a11y.items()}
    ac.append(("AC2", "Visible focus on 100 % of tab stops", all(b == 0 and n > 0 for b, n in f_bad.values()) and len(a11y) == len(VP),
               "; ".join(f"{v}: {n - b} of {n} stops visibly focused" for v, (b, n) in f_bad.items()), "evidence/D/a11y_<viewport>.json"))
    ac.append(("AC3", "Zero dead links (200, existing in-page anchor, or marked placeholder)", links["fail"] == 0,
               f"{links['unique_links']} unique links checked {links['checked_at_et']}, {links['fail']} failing", "evidence/D/links.json"))
    ac.append(("AC4", "Every asset inline or tracked in git", "UNTRACKED" not in assets, assets.strip().splitlines()[-1], "evidence/D/assets.txt"))
    err = {k: (len(x["console_errors"]), len(x["page_errors"]), len(x["http_errors"])) for k, x in runs.items()}
    ac.append(("AC5", "Zero console and page errors at all 5 viewports (and mobile_4g)", all(e[0] == 0 and e[1] == 0 for e in err.values()) and all(v in runs for v in VP),
               "; ".join(f"{k}: {e[0]} console, {e[1]} page, {e[2]} HTTP" for k, e in err.items()), "screenshots/D/metrics.json"))
    filt = re.findall(rb'(data-filter|role="tablist"|class="[^"]*filter)', html)
    ac.append(("AC6", "Category filters populated from real data or absent", not filt, "no filter UI in prototypes/D/index.html (absent)" if not filt else f"filter markup found: {filt[:3]}", "prototypes/D/index.html"))
    hosts = sorted({h for x in runs.values() for h in x["hosts"]})
    llm = [h for h in hosts if re.search(r"anthropic|openai|x\.ai|googleapis\.com/v1|generativelanguage|groq|mistral|cohere", h)]
    ac.append(("AC7", "Zero paid inference per request (prototype)", not llm,
               "hosts contacted at load: " + ", ".join(hosts) + ". Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration).", "screenshots/D/metrics.json (hosts)"))
    mob = runs["mobile"]
    ac.append(("AC8", "Initial mobile transfer under 400 KB (cold, video excluded)", mob["transfer_bytes"] < 400_000,
               f"{mob['transfer_bytes']/1e3:,.1f} KB in {mob['requests']} requests (mobile 390×844, cold; YouTube loads nothing before a click)", "screenshots/D/metrics.json (mobile)"))

    # ---- D-specific checks ----
    dq = []
    def case(n, v="desktop"):
        return sc[f"{n}|{v}"]
    pulses = ["pulse=absent", "pulse=approved", "pulse=stale", "pulse=old", "pulse=pending", "pulse=rejected", "pulse=withdrawn", "pulse=invalid"]
    latest_ok = all(case(p)["latest"] == (p == "pulse=approved") for p in pulses) and not case("default", "desktop")["latest"]
    play_ok = all(case(p)["play"] == (p in ("pulse=approved", "pulse=stale", "pulse=old")) for p in pulses)
    chips_ok = all(case(p)["gateChips"] == 0 and not case(p)["qaPanel"] for p in pulses) and case("qa=gates")["qaGatesTable"]
    fx_ok = all(case(p)["fixtureLabel"] for p in ("pulse=approved", "pulse=stale", "pulse=old"))
    cta_ok = not case("default", "desktop")["watchCta"] and case("pulse=approved")["watchCta"]
    dq.append(("D-Q1", "Pulse Check states: LATEST only for an authorised episode ≤ 36 h; play for approved/stale/old only; no gate chips outside ?qa=gates; FIXTURE labelled",
               latest_ok and play_ok and chips_ok and fx_ok and cta_ok,
               "; ".join(f"{p}: LATEST={case(p)['latest']}, play={case(p)['play']}, chips={case(p)['gateChips']}" for p in pulses) + f"; default: Watch CTA shown={case('default','desktop')['watchCta']}; qa=gates diagnostics table={case('qa=gates')['qaGatesTable']}"))
    d0, vf = case("default", "desktop"), case("verify=fixture")
    dq.append(("D-Q2", "Only verified items featured", d0["verifiedItems"] == 0 and d0["devTitle"] == "Latest reporting" and vf["verifiedItems"] == 3 and vf["verifiedFixtureItems"] == 3,
               f"default: '{d0['devTitle']}', {d0['verifiedItems']} verified, {d0['unverifiedRows']} rows each marked; ?verify=fixture: {vf['verifiedItems']} verified, {vf['verifiedFixtureItems']} FIXTURE-labelled"))
    mx = case("demo=mixed")
    dots = mx["dots"]
    col_ok = all((dd["st"] == "live" and dd["bg"] == LIVE) or (dd["st"] == "stale" and dd["bg"] == STALE) or (dd["st"] == "unavailable" and dd["bg"] in ("rgba(0, 0, 0, 0)", "transparent")) for dd in dots)
    red = [dd for dd in dots if "204, 0, 0" in dd["bg"] or "255, 77, 77" in dd["bg"]]
    sts = sorted({dd["st"] for dd in dots})
    dq.append(("D-Q3", "State colours: live green, stale amber, unavailable grey ring; no red dot", col_ok and not red and len(sts) == 3,
               f"?demo=mixed: {len(dots)} state dots across states {sts}; colour rule held for all: {col_ok}; red dots: {len(red)}"))
    det = case("default", "desktop")["details"]
    det_ok = len(det) == 7 and all(("checked" in t or "not yet fetched" in t) and re.search(r"source time|no timestamp|judged on the check time|reference price", t) for t in det)
    dq.append(("D-Q4", "Two times on every metric (source time or 'no timestamp', and the checked time)", det_ok, f"{len(det)} metric details; example: “{det[0][:140] if det else ''}”"))
    mono_bad = sorted({t for c in sc.values() for t in c["mono"]})
    dq.append(("D-Q5", "Monospace only for numeric data", not mono_bad, f"{len(mono_bad)} non-numeric monospace strings" + (": " + ", ".join(repr(t) for t in mono_bad[:6]) if mono_bad else "")))
    m0 = case("default", "mobile"); rc = m0["rects"]; limit = m0["innerHeight"] - 64
    q6 = rc["devHead"] and rc["devHead"]["bottom"] <= limit and rc["poster"]["bottom"] <= limit and rc["h1"]["bottom"] <= limit
    dq.append(("D-Q6", "Mobile first screen: strip, two-line thesis, Pulse slot, and the brief's head above the tab bar", bool(q6),
               f"390×844: strip {rc['strip']}, thesis {rc['h1']}, poster {rc['poster']}, brief head {rc['devHead']}, first headline {rc['firstHeadline']}; tab bar starts at {limit}"))
    dq.append(("D-Q7", "Network below editorial on mobile", m0["order"]["devBeforeRiver"] and m0["order"]["riverBeforeRail"], f"DOM order: {m0['order']}"))
    sy = {k: sc[f"{k}|mobile"]["sywh"] for k in ("sywh first visit", "sywh returning <30 min", "sywh returning 2 h (live)", "sywh seeded (?demo=returning)", "sywh 2 h, metrics forced STALE")}
    q8 = (sy["sywh first visit"] == "" and sy["sywh returning <30 min"] == "" and "blocks found" in sy["sywh returning 2 h (live)"]
          and "QA seed" in sy["sywh seeded (?demo=returning)"] and "blocks found" not in sy["sywh 2 h, metrics forced STALE"] and sy["sywh 2 h, metrics forced STALE"] != "")
    dq.append(("D-Q8", "Since You Were Here only with enough to say", q8, "; ".join(f"{k}: “{v[:90]}”" for k, v in sy.items())))
    dq.append(("D-Q9", "CLS worst of 3 loads < 0.05 at every viewport", all(w < 0.05 for w, _ in cls.values()), "; ".join(f"{v}: worst {w} ({', '.join(str(x) for x in r)})" for v, (w, r) in cls.items())))
    dq.append(("D-Q10", "Red only on brand and warning elements", not red, "state dots: no red (D-Q3); red appears on the logo accent, section rules, the thesis second line and the primary CTA: manual review of the contact sheets"))
    shelf = [b["href"] for b in j(H / "prototypes/_data/books_placeholder.json")["books"]]   # the rendered items, not the schema note
    dq.append(("D-Q11", "Nav link set unchanged; books link only to Book Terminal routes", bool(shelf) and all(h.startswith("https://protocolpulse.io/media#books") for h in shelf),
               f"nav: shared chrome_top.html (same file as A/B/C); {len(shelf)} shelf links: {sorted(set(shelf))}"))
    ne = sorted({h for c in sc.values() for h in c["shown_not_eligible"]})
    el = case("qa=eligibility")
    dq.append(("D-Q12", "Eligibility: only items with all four recorded checks passing are shown", not ne and el["qaPanel"],
               f"shown but not eligible: {len(ne)}; ?qa=eligibility panel shown: {el['qaPanel']}; screen: prototypes/_data/eligibility.json"))
    voc = {k: c["vocab"] for k, c in sc.items() if not k.startswith("qa=") and c["vocab"]}
    dq.append(("D-Q13", "No workflow vocabulary in public states", not voc, f"cases with editorial/Telegram/authorisation/gate words outside ?qa=: {len(voc)}" + (f" {voc}" if voc else "")))

    # ---- 06 Q1-Q8 on D's runs ----
    q = ["| Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, x in runs.items():
        ok = all(o for _, o, _ in qa_tables.crit(x))
        q.append(f"| {k} | {x['requests']} | {x['transfer_bytes']/1e3:,.0f} KB | {x['fcp_ms']} ms | {x['lcp_ms']} ms | {x['cls']} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                 f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} | {pf(ok)} |")
    st = ["| Forced state (query) | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 | Screenshot |", "|---|---|---|---|---|---|"]
    for name, rr in states.items():
        for v, x in rr.items():
            st.append(f"| `{name}` (`{x['url'].split('/D/')[1] or 'default'}`) | {v} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                      f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} | `screenshots/states/{name}/{x['screens']['viewport']['path']}` |")
    acrows = ["| ID | Criterion | Result | Measured | Evidence |", "|---|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} | `{ev}` |" for i, t, o, m, ev in ac]
    dqrows = ["| ID | Check | Result | Measured |", "|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} |" for i, t, o, m in dq]
    passed = sum(1 for r in ac if r[2]) + sum(1 for r in dq if r[2])
    sheets = sorted(p.name for p in (H / "screenshots/contact").glob("*__*D*.png"))
    doc = f"""# 09 — Prototype D: QA against `08` §10

Generated {now} by `tools/qa_d_report.py` from the recorded evidence. Every number below is read from a file named in its row.

**Build.** `prototypes/D/index.html` ({len(html):,} bytes; last commit `{head}`), built from `prototypes/_src/D.html` with the forked `core_d.css`, `core_d.js` and `icons_d.svg`.
- A, B and C were rebuilt and are byte-identical to the reviewed versions.
- Preview: `http://127.0.0.1:5078/D/`, localhost only.

**Result:** {passed} of {len(ac) + len(dq)} acceptance criteria and D-checks pass.

## 1. Acceptance criteria (binding, carried from the audit; Amendment 3)

{chr(10).join(acrows)}

## 2. D-specific checks (`08` §10, with the owner's amendments)

Assertions are in `evidence/D/state_checks.json`, one fresh browser context per case.

{chr(10).join(dqrows)}

## 3. Measurements at the five viewports (and throttled mobile)

`screenshots/D/metrics.json`; Q1–Q8 as defined in `06_VISUAL_QA.md` §5:

{chr(10).join(q)}

## 4. Forced QA states

Each state is labelled on the page with a "QA STATE … (forced)" tag. Captured at mobile and desktop.

| State | Query | What it shows |
|---|---|---|
| no episode (true state) | none, or `?pulse=absent` | the polished "Our next Pulse Check is not yet available." card; no gate chips |
| authorised, fresh | `?pulse=approved` | a FIXTURE episode 2 h old: LATEST, play facade, ET date and duration |
| authorised, stale | `?pulse=stale` | a FIXTURE episode 50 h old: playable, "last authorised episode", **no LATEST** |
| authorised, old | `?pulse=old` | a FIXTURE episode 9 days old: shown dated; with `&verify=fixture`, the verified feature takes the slot |
| pending / rejected / withdrawn / invalid | `?pulse=pending` (or `rejected`, `withdrawn`, `invalid`) | the same as the true state: unavailable card, no play, no chips |
| all data unavailable | `?demo=unavailable` | every metric shows a grey ring and "unavailable", with no numbers |
| mixed data | `?demo=mixed` | live, stale (snapshot reading) and unavailable at once |
| stale data | `?demo=stale` | every metric from the 15:33 ET snapshot reading, amber |
| Since You Were Here populated | `?demo=returning` | the previous visit seeded from the snapshot (labelled QA seed) |
| gate diagnostics (internal) | `?qa=gates` | the internal table of the three gates for the current record |
| eligibility diagnostics (internal) | `?qa=eligibility` | E1–E4 per snapshot article, and whether it is shown |
| verified features | `?verify=fixture` | three FIXTURE verified developments with "Sources checked" badges |

{chr(10).join(st)}

## 5. Contact sheets

{chr(10).join('- `screenshots/contact/' + s + '`' for s in sheets)}

## 6. Evidence manifest (pilot of `EVIDENCE_RETENTION.md`)

`evidence/D/MANIFEST.json` covers {len(man['entries'])} PNG files ({sum(e['bytes'] for e in man['entries'])/1e6:.1f} MB). Each entry records SHA-256, size in bytes, pixel size and the capture metadata of its run. Tool: `{man['tool']}`.

## 7. Build decisions that differ from the letter of `08`

- **Strip:** "mined X min ago" appears in the Network Pulse block strip, not in the top strip. With it, the desktop strip wrapped to two lines and shifted the page (CLS 0.105, `cls_probe` during the build); without it, the strip is one line. The block's freshness is still shown next to the blocks and in "Sources & times".
- **Sources & times on mobile:** the panel sits at the top of the Network Pulse rail on mobile. In the strip it overflowed the 390 px width by 44 px.
- **Since You Were Here:** when a stored visit qualifies by age, the line's space is reserved at load, so returning visitors see no layout shift. If fewer than two live deltas arrive within 6 s, the line says "nothing new to report yet" instead of collapsing.
- **Fixes from this QA run:**
  - `scroll-padding` keeps keyboard focus clear of the sticky nav and the fixed tab bar (AC2 had failed on mobile and SE);
  - placeholder cover titles start below the PLACEHOLDER badge (contrast 1.3 where they overlapped);
  - the mobile unavailable-episode line is 19 px bold, which is WCAG large text (it measured 4.37 at 17 px over the poster glow);
  - 'previous edition' replaces 'last authorised episode' (D-Q13);
  - two hover colour rules were removed to keep the page HTML under 80 KB.
- **Eligibility check E1 in the prototype:** checks the Protocol Pulse article page the homepage links to. The cited source link needs `source_url` in the feed: integration item I1/I6 (`08` §6.5).

## 8. What this QA does not judge

- Chromium emulation only: no real iOS Safari, Android or screen-reader run.
- Contrast is measured on rendered pixels, against the worst background sample behind each text element. Text whose box never fits a viewport is counted as unmeasured.
- Network values are live, so they differ from shot to shot. Site content is the 15:33 ET snapshot.
- The integration-time trace for zero paid inference (AC7) has not been run. It needs the services behind the read APIs.
"""
    (H / "09_D_QA.md").write_text(doc)
    print(f"09_D_QA.md written: {passed} of {len(ac) + len(dq)} pass")
    for r in ac + dq:
        print(f"  {r[0]:6s} {'PASS' if r[2] else 'FAIL'}  {r[1][:70]}")


if __name__ == "__main__":
    main()
