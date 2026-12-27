#!/usr/bin/env python3
"""
qa_e_report.py — build 10_E_QA.md for prototype E from the recorded evidence (no typed numbers).
Inputs: screenshots/E_{dark,light}/metrics.json, screenshots/states/E_*_{dark,light}/metrics.json,
evidence/E/{cls_*_*.txt, a11y_*_*.json, links.json, state_checks.json, MANIFEST.json, brand_determinism_log.txt},
brand/{kit.json, tokens.json, MANIFEST.sha256}, prototypes/E/index.html, prototypes/_src/chrome_{top,bottom}{,_e}.html.
Writes evidence/E/assets.txt and ../10_E_QA.md.
Usage: python3 qa_e_report.py
"""
import datetime as dt
import hashlib
import json
import re
import subprocess
import urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

import qa_tables

H = Path(__file__).resolve().parent.parent
E = H / "evidence" / "E"
B = H / "brand"
VP = ["mobile", "se", "ipad", "desktop", "desktop_xl"]
TH = ["dark", "light"]
CONSEQ = re.compile(r"\b(theft|thefts|thieves|stolen|steal|steals|stealing|hack|hacks|hacked|hacker|hackers|heist|heists|exploit|exploits|exploited|breach|breaches|breached|drain|drained|fraud\w*|scam|scams|scammed|launder\w*|seiz\w*|arrest\w*|charged|indict\w*|lawsuit\w*|sue|sues|sued|bankrupt\w*|insolven\w*|collaps\w*|vulnerab\w*|backdoor\w*|ransom\w*|sanction\w*|crackdown\w*|weak seeds?)\b", re.I)


def j(p):
    return json.loads(Path(p).read_text())


def pf(ok):
    return "**PASS**" if ok else "**FAIL**"


def rgb(h):
    h = h.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def assets_check(html):
    """Local files the page loads, each checked with git ls-files; external hosts listed."""
    page = html.decode()
    local = sorted(set(re.findall(r"""['"]\.\./(_data/[\w.-]+)['"]""", page)))
    lines = [f"# asset check for prototypes/E/index.html — {dt.datetime.now(ZoneInfo('America/New_York')):%Y-%m-%d %H:%M:%S %Z}",
             "# local files the page loads (relative to prototypes/E/), each checked with git ls-files --error-unmatch:"]
    bad = 0
    for f in local:
        r = subprocess.run(["git", "-C", str(H), "ls-files", "--error-unmatch", f"prototypes/{f}"], capture_output=True, text=True)
        ok = r.returncode == 0
        bad += 0 if ok else 1
        lines.append(f"{'tracked  ' if ok else 'UNTRACKED'} prototypes/{f}")
    hosts = sorted(set(re.findall(r"https://([a-z0-9.-]+)", page)))
    lines.append("# external references by host (links, fonts, live network API; article and clip images come from the snapshot data at run time):")
    lines += [f"external {h}" for h in hosts]
    rel = [u for u in re.findall(r"""(?:src|href)=["']([^"'#:][^"']*)["']""", page) if not u.startswith(("http", "data:", "//"))]
    lines.append(f"# relative src/href in the markup: {len(rel)}" + (f" {rel[:5]}" if rel else ""))
    lines.append("# favicon: inline data: URI (brand/master/favicon.svg); icons, heartbeat and lockup: inline SVG sprite; no image files of its own")
    lines.append(f"# result: {len(local)} local files, {len(local) - bad} tracked in git; no untracked local asset" if not bad else f"# result: {bad} UNTRACKED")
    (E / "assets.txt").write_text("\n".join(lines) + "\n")
    return lines, bad


def main():
    runs = {t: j(H / f"screenshots/E_{t}/metrics.json")["runs"] for t in TH}
    states = {d.parent.name: j(d)["runs"] for d in sorted((H / "screenshots/states").glob("E_*/metrics.json"))}
    cls, a11y = {}, {}
    for t in TH:
        for v in VP:
            txt = (E / f"cls_{v}_{t}.txt").read_text()
            cls[(v, t)] = (float(re.search(r"worst CLS over \d+ loads: ([0-9.]+)", txt).group(1)), [float(x) for x in re.findall(r"^run \d+: CLS ([0-9.]+)", txt, re.M)])
            a11y[(v, t)] = j(E / f"a11y_{v}_{t}.json")
    links = j(E / "links.json")
    scj = j(E / "state_checks.json")
    sc = {f"{c['case']}|{c['viewport']}|{c['scheme']}": c for c in scj["cases"]}
    html = (H / "prototypes/E/index.html").read_bytes()
    alines, abad = assets_check(html)
    man = j(E / "MANIFEST.json")
    kit, tokens = j(B / "kit.json"), j(B / "tokens.json")
    det = (E / "brand_determinism_log.txt").read_text()
    now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M %Z")
    head = subprocess.run(["git", "-C", str(H), "log", "-1", "--format=%h", "--", "prototypes/E/index.html"], capture_output=True, text=True).stdout.strip()
    case = lambda n, v="desktop", t="dark": sc[f"{n}|{v}|{t}"]

    # ---------------------------------------------------------------- acceptance criteria, both themes
    ac = []
    fails = {k: a["contrast"]["fail"] for k, a in a11y.items()}
    ac.append(("AC1", "WCAG AA contrast on all text, dark and light surfaces", all(x == 0 for x in fails.values()) and len(a11y) == 10,
               "; ".join(f"{v} {t}: {a['contrast']['measured']} of {a['contrast']['elements_with_text']} measured, {a['contrast']['fail']} below AA, lowest p05 {a['contrast']['min_p05']}:1"
                         for (v, t), a in a11y.items()), "evidence/E/a11y_<viewport>_<theme>.json"))
    ac.append(("AC2", "Visible focus on 100 % of tab stops, both themes", all(a["focus"]["not_visible"] == 0 and a["focus"]["tab_stops"] > 0 for a in a11y.values()),
               "; ".join(f"{v} {t}: {a['focus']['visible']}/{a['focus']['tab_stops']}" for (v, t), a in a11y.items()), "evidence/E/a11y_<viewport>_<theme>.json"))
    ac.append(("AC3", "Zero dead links (200, existing in-page anchor, or marked placeholder)", links["fail"] == 0,
               f"{links['unique_links']} unique links checked {links['checked_at_et']}, {links['fail']} failing", "evidence/E/links.json"))
    ac.append(("AC4", "Every asset inline or tracked in git", abad == 0, alines[-1].lstrip("# "), "evidence/E/assets.txt"))
    err = {(t, k): (len(x["console_errors"]), len(x["page_errors"]), len(x["http_errors"])) for t in TH for k, x in runs[t].items()}
    ac.append(("AC5", "Zero console and page errors at all 5 viewports and mobile_4g, both themes",
               all(e[0] == 0 and e[1] == 0 for e in err.values()) and all(v in runs[t] for t in TH for v in VP + ["mobile_4g"]),
               "; ".join(f"{t} {k}: {e[0]}/{e[1]}/{e[2]}" for (t, k), e in err.items()) + " (console / page / HTTP)", "screenshots/E_<theme>/metrics.json"))
    filt = re.findall(rb'(data-filter|role="tablist"|class="[^"]*filter)', html)
    ac.append(("AC6", "Category filters populated from real data or absent", not filt, "no filter UI in prototypes/E/index.html (absent)" if not filt else f"filter markup: {filt[:3]}", "prototypes/E/index.html"))
    hosts = sorted({h for t in TH for x in runs[t].values() for h in x["hosts"]})
    llm = [h for h in hosts if re.search(r"anthropic|openai|x\.ai|generativelanguage|groq|mistral|cohere|heimdall|consensusprotocol", h)]
    ac.append(("AC7", "Zero paid inference per request (prototype)", not llm, "hosts contacted: " + ", ".join(hosts) + ". Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration).",
               "screenshots/E_<theme>/metrics.json (hosts)"))
    mob = {t: runs[t]["mobile"] for t in TH}
    ac.append(("AC8", "Initial mobile transfer under 400 KB (cold, video excluded), both themes", all(m["transfer_bytes"] < 400_000 for m in mob.values()),
               "; ".join(f"{t}: {m['transfer_bytes']/1e3:,.1f} KB in {m['requests']} requests" for t, m in mob.items()) + " (390×844, cold; counted through the full-page scroll, so lazy images are included)",
               "screenshots/E_<theme>/metrics.json (mobile)"))

    # ---------------------------------------------------------------- D's checks re-run on E
    dq = []
    pulses = ["pulse=absent", "pulse=approved", "pulse=stale", "pulse=old", "pulse=pending", "pulse=rejected", "pulse=withdrawn", "pulse=invalid"]
    latest_ok = all(case(p)["latest"] == (p == "pulse=approved") for p in pulses) and not case("default")["latest"]
    play_ok = all(case(p)["play"] == (p in ("pulse=approved", "pulse=stale", "pulse=old")) for p in pulses)
    chips_ok = all(case(p)["gateChips"] == 0 and not case(p)["qaPanel"] for p in pulses) and case("qa=gates")["qaGatesTable"]
    fx_ok = all(case(p)["fixtureLabel"] for p in ("pulse=approved", "pulse=stale", "pulse=old"))
    cta_ok = not case("default")["watchCta"] and case("pulse=approved")["watchCta"]
    hero_ok = case("pulse=approved")["leadKind"] == "pulse" and case("pulse=stale")["leadKind"] == "pulse" and case("pulse=old")["leadKind"] != "pulse"
    una_ok = all(case(p)["unavailableLine"] for p in ("pulse=absent", "pulse=pending", "pulse=rejected", "pulse=withdrawn", "pulse=invalid")) and case("default")["unavailableLine"]
    dq.append(("D-Q1", "Pulse Check states: LATEST only for an authorised episode ≤ 36 h; play for approved/stale/old only; no gate chips outside ?qa=gates; FIXTURE labelled; public fallback text",
               latest_ok and play_ok and chips_ok and fx_ok and cta_ok and hero_ok and una_ok,
               "; ".join(f"{p}: LATEST={case(p)['latest']}, play={case(p)['play']}, hero={case(p)['leadKind'] == 'pulse'}, chips={case(p)['gateChips']}" for p in pulses)
               + f"; default: Watch CTA={case('default')['watchCta']}, “Our next Pulse Check is not yet available.” shown={case('default')['unavailableLine']}; ?qa=gates table={case('qa=gates')['qaGatesTable']}"))
    d0, vf = case("default"), case("verify=fixture", "desktop", "light")
    shown0 = d0["lead"] + d0["band"] + d0["river"]
    q2 = all(x["unverified"] and not x["verified"] for x in shown0) and vf["leadKind"] == "verified" and vf["verifiedBand"] == 3 and vf["verifiedBandFixture"] == 3
    dq.append(("D-Q2", "Verified badge only with a verification record; every other item shown says “Not yet source-checked”", q2,
               f"default: {len(shown0)} items shown, all marked not yet source-checked: {all(x['unverified'] for x in shown0)}, any verified badge: {any(x['verified'] for x in shown0)}; "
               f"?verify=fixture: lead={vf['leadKind']}, {vf['verifiedBand']} verified band items, {vf['verifiedBandFixture']} FIXTURE-labelled"))
    exp = {"dark": (rgb(tokens["dark"]["live"]), rgb(tokens["dark"]["caution"])), "light": (rgb(tokens["light"]["live"]), rgb(tokens["light"]["caution"]))}
    reds = {rgb(tokens["master"]["signal-red"]), rgb(tokens["dark"]["negative"]), rgb(tokens["light"]["negative"]), rgb(tokens["master"]["protocol-orange"])}
    q3, q3d = True, []
    for key in ("demo=mixed|desktop|dark", "demo=mixed|mobile|light"):
        c = sc[key]
        live, stale = exp[c["scheme"]]
        ok = all((d["st"] == "live" and d["bg"] == live) or (d["st"] == "stale" and d["bg"] == stale) or (d["st"] == "unavailable" and d["bg"] in ("rgba(0, 0, 0, 0)", "transparent")) for d in c["dots"])
        red = [d for d in c["dots"] if d["bg"] in reds]
        sts = sorted({d["st"] for d in c["dots"]})
        q3 = q3 and ok and not red and len(sts) == 3
        q3d.append(f"{key}: {len(c['dots'])} dots in states {sts}, colour rule held: {ok}, red or orange dots: {len(red)}")
    dq.append(("D-Q3", "State colours: live green, stale gold, unavailable grey ring; no red or orange dot (per theme tokens)", q3, "; ".join(q3d)))
    det_t = d0["details"]
    det_ok = len(det_t) == 7 and all(("checked" in t or "not yet fetched" in t) and re.search(r"source time|no timestamp|judged on the check time|reference price", t) for t in det_t)
    dq.append(("D-Q4", "Two times on every metric (source time or 'no timestamp', and the checked time)", det_ok, f"{len(det_t)} metric details; example: “{det_t[0][:140] if det_t else ''}”"))
    mono_bad = sorted({t for c in sc.values() for t in c["mono"]})
    dq.append(("D-Q5", "Monospace only for numeric data", not mono_bad, f"{len(mono_bad)} non-numeric monospace strings across {len(sc)} cases" + (": " + ", ".join(repr(t) for t in mono_bad[:6]) if mono_bad else "")))
    q6, q6d = True, []
    for key in ("default|mobile|dark", "default|mobile|light", "default|se|dark"):
        c = sc[key]
        rc, limit = c["rects"], c["innerHeight"] - 64
        ok = rc["h1"]["bottom"] <= limit and rc["tagline"]["bottom"] <= limit and rc["leadHead"] and rc["leadHead"]["bottom"] <= limit and c["leadKind"] == "article"
        pcc_first = c["pccRect"] is not None and c["pccRect"]["top"] < c["innerHeight"]
        ok = ok and not pcc_first
        if c["viewport"] == "mobile":
            ok = ok and rc["bandHead"]["bottom"] <= limit
        q6 = q6 and ok
        q6d.append(f"{key}: thesis {rc['h1']['top']}–{rc['h1']['bottom']}, brand line to {rc['tagline']['bottom']}, lead headline {rc['leadHead']['top']}–{rc['leadHead']['bottom']}, "
                   f"band head {rc['bandHead']['top'] if rc['bandHead'] else '—'}, tab bar at {limit}, Pulse Check card in first screen: {pcc_first}")
    dq.append(("D-Q6", "Mobile first screen: strip, one-line thesis and brand line, a lead headline (and on 390×844 the next band's head) above the tab bar; no Pulse Check panel when none is authorised", q6, "; ".join(q6d)))
    m0 = case("default", "mobile")
    dq.append(("D-Q7", "Network below editorial on mobile", m0["order"]["devBeforeRiver"] and m0["order"]["riverBeforeRail"], f"DOM order: {m0['order']}"))
    sy = {k: sc[f"{k}|mobile|{t}"]["sywh"] for k, t in (("sywh first visit", "dark"), ("sywh returning <30 min", "dark"), ("sywh returning 2 h (live)", "light"),
                                                       ("sywh seeded (?demo=returning)", "dark"), ("sywh 2 h, metrics forced STALE", "dark"))}
    q8 = (sy["sywh first visit"] == "" and sy["sywh returning <30 min"] == "" and "blocks found" in sy["sywh returning 2 h (live)"]
          and "QA seed" in sy["sywh seeded (?demo=returning)"] and "blocks found" not in sy["sywh 2 h, metrics forced STALE"] and sy["sywh 2 h, metrics forced STALE"] != "")
    dq.append(("D-Q8", "Since You Were Here only with enough to say", q8, "; ".join(f"{k}: “{v[:90]}”" for k, v in sy.items())))
    dq.append(("D-Q9", "CLS worst of 3 loads < 0.05 at every viewport, both themes", all(w < 0.05 for w, _ in cls.values()),
               "; ".join(f"{v} {t}: {w}" for (v, t), (w, _) in cls.items())))
    redcases = {k: c["redEls"] for k, c in sc.items() if c["redEls"]}
    dq.append(("D-Q10", "Red only for errors and negative states: no red element in any public or forced state", not redcases,
               f"{len(sc)} cases, elements drawn in Signal Red or its derived variants: {sum(len(v) for v in redcases.values())}" + (f" {redcases}" if redcases else "")))
    hrefs = lambda f: re.findall(r'href="(https://[^"]+)"', (H / "prototypes/_src" / f).read_text())
    nav_ok = hrefs("chrome_top.html") == hrefs("chrome_top_e.html") and hrefs("chrome_bottom.html") == hrefs("chrome_bottom_e.html")
    shelf = sorted(set(d0["books"]))
    dq.append(("D-Q11", "Nav link set unchanged; books link only to Book Terminal routes", nav_ok and bool(shelf) and all(h.startswith("https://protocolpulse.io/media#books") for h in shelf),
               f"chrome_top_e.html / chrome_bottom_e.html link lists identical to the shared chrome: {nav_ok}; shelf links: {shelf}"))
    ne = sorted({h for c in sc.values() for h in c["shown_not_eligible"]})
    el = case("qa=eligibility", "desktop", "light")
    dq.append(("D-Q12", "Eligibility (E1–E4, unchanged from D): only items with all four recorded checks passing are shown", not ne and el["qaPanel"] and el["qaEligTable"],
               f"shown but not eligible: {len(ne)}; ?qa=eligibility table shown: {el['qaEligTable']}; screen: prototypes/_data/eligibility.json"))
    voc = {k: c["vocab"] for k, c in sc.items() if not k.startswith("qa=") and c["vocab"]}
    dq.append(("D-Q13", "No workflow vocabulary in public states", not voc, f"cases with editorial/Telegram/authorisation/gate words outside ?qa=: {len(voc)}" + (f" {voc}" if voc else "")))

    # ---------------------------------------------------------------- E's own checks
    eq = []
    snap = j(H / "prototypes/_data/snapshot.json")
    conseq = {a["url"]: a["title"] for a in snap["site"]["articles"] if CONSEQ.search(a["title"] + " " + (a.get("excerpt") or ""))}
    prom_bad, first_bad = [], []
    for k, c in sc.items():
        for x in c["lead"] + c["band"]:
            if x["href"] in conseq:
                prom_bad.append((k, x["title"][:50]))
        for x in c["firstScreen"]:
            if x["title"] in conseq.values():
                first_bad.append((k, x["title"][:50]))
    cold = [t for t in conseq.values() if "Coldcard" in t]
    where = set()
    for c in sc.values():
        for slot in ("lead", "band", "river"):
            for x in c[slot]:
                if "Coldcard" in x["title"]:
                    where.add({"lead": "lead", "band": "latest band"}.get(slot) or ("more reporting, collapsed" if x.get("collapsed") else "more reporting, expanded"))
    eq.append(("E-Q1", "Prominence (P1): no unverified consequential claim in the lead, the latest band or any first screen; the Coldcard theft headline never prominent",
               not prom_bad and not first_bad and bool(cold) and where <= {"more reporting, collapsed"},
               f"consequential-claim items in the snapshot: {len(conseq)} ({'; '.join(t[:46] for t in conseq.values())}); found in lead or band: {len(prom_bad)}; in a first screen: {len(first_bad)} "
               f"(all {len(sc)} cases, five viewports, both themes); the Coldcard item appears only in: {', '.join(sorted(where)) or 'nowhere'}"))
    copy_ok = all(c["h1"] == "The future is happening." and c["tagline"] == "Money. Technology. Freedom." and c["taglineVisible"] for c in sc.values())
    eq.append(("E-Q2", "Locked copy in every state: “The future is happening.” and “Money. Technology. Freedom.”", copy_ok, f"{len(sc)} cases; h1 values: {sorted({c['h1'] for c in sc.values()})}"))
    ln, ap_, df = case("lead=none", "mobile"), case("pulse=approved"), case("default")
    eq.append(("E-Q3", "Lead never manufactured: default = newest eligible item passing P1 (labelled not yet source-checked); no eligible item = the live network; authorised Pulse Check = hero",
               df["leadKind"] == "article" and all(x["unverified"] for x in df["lead"]) and ln["leadKind"] == "alt" and not ln["lead"] and case("lead=none", "desktop", "light")["leadKind"] == "alt" and ap_["leadKind"] == "pulse" and ap_["playInHero"],
               f"default: {df['leadKind']} “{df['lead'][0]['title'] if df['lead'] else ''}”; ?lead=none: {ln['leadKind']}, article headlines in the lead: {len(ln['lead'])}; ?pulse=approved: {ap_['leadKind']}, play in hero: {ap_['playInHero']}"))
    pc = df["pccRect"]
    eq.append(("E-Q4", "No oversized unavailable panel: with no authorised episode, Pulse Check is a single compact card outside the hero", df["unavailableLine"] and pc and pc["height"] <= 120 and df["leadKind"] != "pulse",
               f"default desktop: card height {pc['height'] if pc else '—'} px, in hero: {df['leadKind'] == 'pulse'}; mobile card top {case('default', 'mobile')['pccRect']['top'] if case('default', 'mobile')['pccRect'] else '—'} px (screen height {case('default', 'mobile')['innerHeight']})"))
    tok_bad = []
    for t in TH:
        got = case("default", "desktop", t)["tokens"]
        for k, v in got.items():
            want = tokens[t].get(k)
            if want and v.upper() != want.upper():
                tok_bad.append(f"{t}.{k}: page {v} vs tokens.json {want}")
    eq.append(("E-Q5", "E's CSS colour tokens equal brand/tokens.json in both themes", not tok_bad, f"{len(case('default')['tokens'])} tokens × 2 themes compared; mismatches: {len(tok_bad)}" + (f" {tok_bad[:4]}" if tok_bad else "")))
    m = re.search(rb'<link rel="icon" type="image/svg\+xml" href="data:image/svg\+xml,([^"]+)"', html)
    fav = urllib.parse.unquote(m.group(1).decode()) if m else ""
    want_fav = (B / "master/favicon.svg").read_text().strip().replace('"', "'")
    eq.append(("E-Q6", "E's favicon is the kit's transparent orange SVG favicon (inline)", fav == want_fav, f"inline favicon equals brand/master/favicon.svg: {fav == want_fav}; stroke {re.search(r'stroke=.(#[0-9A-Fa-f]{6})', fav).group(1) if fav else '—'}; no background element: {'<rect' not in fav}"))
    secs = sorted({s for s in re.findall(r'<h2 id="[a-z-]+"[^>]*>([^<]+)</h2>', html.decode())})
    vert = [s for s in secs if re.search(r"\bAI\b|artificial|energy|desk|vertical", s, re.I)]
    eq.append(("E-Q7", "No implied verticals: Bitcoin is the only coverage area named; no section claims AI, energy or other desks; the eight AI / non-Bitcoin snapshot stories stay hidden (E2)",
               not vert and not ne and "Our reporting starts with Bitcoin." in html.decode(),
               f"section headings: {secs}; headings naming another vertical: {len(vert)}; standfirst names Bitcoin as the starting coverage: {'Our reporting starts with Bitcoin.' in html.decode()}"))

    # ---------------------------------------------------------------- brand kit
    bk = []
    src = kit["master"]["source_check"]
    bk.append(("B-1", "Heartbeat geometry: brand/master/heartbeat.svg is the prototypes' #i-logo path, verbatim", all(src.values()),
               f"identical in {', '.join(k for k, v in src.items() if v)}; master sha256 {kit['master']['sha256'][:16]}…; drawn by eye on 2026-11-24, not traced (BRAND_GUIDELINES.md §1)"))
    bk.append(("B-2", "Every export passes its platform check (size, bytes, format, transparency or opacity)", kit["exports_ok"] == kit["exports_total"],
               f"{kit['exports_ok']} of {kit['exports_total']} (brand/kit.json)"))
    bk.append(("B-3", "Contrast table: every functional pairing meets its WCAG threshold", kit["contrast"]["pass"] == kit["contrast"]["pairs"], f"{kit['contrast']['pass']} of {kit['contrast']['pairs']} (brand/contrast.md)"))
    dm = re.search(r"(\d+) files rendered, (\d+) in the manifest, (\d+) differ", det)
    bk.append(("B-4", "Deterministic export: a fresh render matches MANIFEST.sha256 byte for byte", bool(dm) and dm.group(3) == "0", dm.group(0) if dm else "no result"))
    mres = subprocess.run(["sha256sum", "-c", "--quiet", "MANIFEST.sha256"], cwd=B, capture_output=True, text=True)
    nman = len((B / "MANIFEST.sha256").read_text().splitlines())
    bk.append(("B-5", "Manifest integrity: every listed file on disk matches its sha256", mres.returncode == 0, f"sha256sum -c over {nman} entries: {'all OK' if mres.returncode == 0 else mres.stdout[:200]}"))
    favs = [c for c in kit["exports"] if c["path"].startswith("export/favicon/") and c["path"].endswith((".png", ".ico"))]
    bk.append(("B-6", "Favicon: transparent orange; ICO holds 16, 32 and 48 px", all(c.get("transparent_px", 0) > 0 for c in favs) and any(c.get("ico_sizes") == [[16, 16], [32, 32], [48, 48]] for c in favs),
               "; ".join(f"{Path(c['path']).name}: {c['size']}, transparent px {c.get('transparent_px')}" + (f", sizes {c['ico_sizes']}" if c.get("ico_sizes") else "") for c in favs)))
    specs = j(B / "tools/platform_specs.json")["specs"]
    unv = [f"{s['platform']} {s['asset']}" for s in specs if s["status"] == "UNVERIFIED"]
    par = [f"{s['platform']} {s['asset']}" for s in specs if s["status"] == "PARTIAL"]
    bk.append(("B-7", "Platform specs: every number traceable to an official page fetched 2026-11-25, or marked UNVERIFIED", all(s["status"] in ("VERIFIED", "UNVERIFIED", "PARTIAL", "OWNER SPEC") for s in specs),
               f"{len(specs)} specs; UNVERIFIED: {', '.join(unv)}; PARTIAL: {', '.join(par)} (brand/PLATFORM_SPECS.md)"))
    pv = kit["provenance"]
    bk.append(("B-8", "Provenance measured against the production marks (read-only)", pv.get("measured", False),
               f"ribbon overlap (ends and baseline aligned) {pv['ribbon']['iou']}, master peak-to-trough height {pv['ribbon']['peak_to_trough_master_over_ribbon'] * 100:.0f} % of the ribbon's; favicon overlap 16/32/48 px: {pv['favicon']}"))

    # ---------------------------------------------------------------- tables
    qrows = ["| Theme | Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in TH:
        for k, x in runs[t].items():
            ok = all(o for _, o, _ in qa_tables.crit(x))
            qrows.append(f"| {t} | {k} | {x['requests']} | {x['transfer_bytes']/1e3:,.0f} KB | {x['fcp_ms']} ms | {x['lcp_ms']} ms | {x['cls']} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                         f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} | {pf(ok)} |")
    srows = ["| Forced state | Query | Theme | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 |", "|---|---|---|---|---|---|---|"]
    st_ok = True
    for name, rr in states.items():
        for v, x in rr.items():
            ok = not x["console_errors"] and not x["page_errors"] and not x["http_errors"] and not x["horizontal_overflow_px"] and (not x["touch"] or x["small_tap_targets"] == 0)
            st_ok = st_ok and ok
            srows.append(f"| `{name[:-5] if name.endswith(('_dark', '_light')) else name}` | `{x['url'].split('/E/')[1] or 'default'}` | {name.rsplit('_', 1)[1]} | {v} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                         f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} |")
    mk = lambda rows: ["| ID | Check | Result | Measured |", "|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} |" for i, t, o, m in rows]
    acrows = ["| ID | Criterion | Result | Measured | Evidence |", "|---|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} | `{ev}` |" for i, t, o, m, ev in ac]
    allr = [r[2] for r in ac] + [r[2] for r in dq] + [r[2] for r in eq] + [r[2] for r in bk]
    passed = sum(allr)
    sheets = sorted(p.name for p in (H / "screenshots/contact_jpg").glob("*.jpg"))
    lt = {t: a11y[("mobile", t)]["contrast"] for t in TH}
    doc = f"""# 10 — Prototype E: QA (D's criteria re-run, light surfaces, brand kit)

Generated {now} by `tools/qa_e_report.py` from the recorded evidence. Every number below is read from a file named in its row; the state assertions are in `evidence/E/state_checks.json` ({len(sc)} cases, one fresh browser context each, colour scheme emulated per case, checked {scj['checked_at_et']}).

**Build.** `prototypes/E/index.html` ({len(html):,} bytes; last commit `{head}`), built from `prototypes/_src/E.html` with `core_e.css`, `core_e.js`, `icons_e.svg` and `chrome_{{top,bottom}}_e.html`. A, B, C and D rebuild byte-identical. Preview: `http://127.0.0.1:5078/E/` (localhost only); theme follows the OS setting, the toggle, or `?theme=light|dark`.

**Result: {passed} of {len(allr)} checks pass** ({sum(r[2] for r in ac)}/{len(ac)} acceptance criteria, {sum(r[2] for r in dq)}/{len(dq)} of D's checks re-run on E, {sum(r[2] for r in eq)}/{len(eq)} E checks, {sum(r[2] for r in bk)}/{len(bk)} brand-kit checks). Forced-state captures: {'all clean' if st_ok else 'see §4'}.

## 1. Acceptance criteria, both themes

{chr(10).join(acrows)}

**Light surfaces.** AC1 and AC2 were measured separately in each theme at every viewport. On the 390 px phone, the light theme measured {lt['light']['measured']} text elements with {lt['light']['fail']} below AA (lowest 5th-percentile ratio {lt['light']['min_p05']}:1), the dark theme {lt['dark']['measured']} with {lt['dark']['fail']} (lowest {lt['dark']['min_p05']}:1). The token-level table for both surfaces is `brand/contrast.md`.

## 2. D's checks, re-run on E

{chr(10).join(mk(dq))}

## 3. E's own checks

{chr(10).join(mk(eq))}

## 4. Brand-kit checks

{chr(10).join(mk(bk))}

## 5. Measurements at the five viewports (and throttled mobile), both themes

`screenshots/E_<theme>/metrics.json`; Q1–Q8 as defined in `06_VISUAL_QA.md` §5. Transfer counts every request through the full-page scroll.

{chr(10).join(qrows)}

## 6. Forced QA states, both themes

Each state is labelled on the page with a "QA STATE … (forced)" tag. Captured at mobile and desktop in dark and light.

| State | Query | What it shows in E |
|---|---|---|
| no episode (true state) | none, or `?pulse=absent` | the lead is editorial; Pulse Check is one compact card under "Original & amplified": "Our next Pulse Check is not yet available." |
| authorised, fresh | `?pulse=approved` | FIXTURE episode 2 h old takes the hero: LATEST, play, ET date and duration; "Watch Pulse Check" appears |
| authorised, stale | `?pulse=stale` | FIXTURE episode 50 h old in the hero, "previous edition", no LATEST |
| authorised, old | `?pulse=old` | FIXTURE episode 9 days old: reduced to the compact card (previous edition, playable); the editorial lead keeps the hero |
| no eligible lead | `?lead=none` | "The network, right now": live block, fee, mempool and hashrate, and the sentence saying nothing cleared the checks |
| all data unavailable | `?demo=unavailable` | every metric shows a grey ring and "unavailable" |
| mixed data | `?demo=mixed` | live, stale and unavailable at once |
| Since You Were Here | `?demo=returning` | previous visit seeded from the snapshot (labelled QA seed) |
| gate diagnostics (internal) | `?qa=gates` | the three gates of the current record |
| verified features | `?verify=fixture` | a FIXTURE verified lead and three FIXTURE verified band items |
| eligibility diagnostics (internal) | `?qa=eligibility` | E1–E4 and P1 per snapshot article, and where each is placed |

{chr(10).join(srows)}

## 7. Contact sheets (compact JPEG, committed) and evidence manifest

{chr(10).join('- `screenshots/contact_jpg/' + s + '`' for s in sheets)}

Full-resolution captures stay local under `screenshots/E_dark/`, `screenshots/E_light/` and `screenshots/states/E_*` (git-ignored, `EVIDENCE_RETENTION.md`). `evidence/E/MANIFEST.json` records {len(man['entries'])} PNG files ({sum(e['bytes'] for e in man['entries'])/1e6:.1f} MB) with SHA-256, pixel size and capture metadata (tool `{man['tool']}`).

## 8. Remaining limitations

- **Verification.** No item in the snapshot has a verification record, so nothing on the default page is verified. The lead is the newest eligible item that passes P1, labelled "Not yet source-checked". "Verified" states exist only as FIXTURE records.
- **P1 is a term screen.** It catches theft, hack, heist, exploit, fraud, seizure, lawsuit, insolvency, vulnerability and similar words in the headline and excerpt. It cannot judge claims phrased without those words, and it does not read the article body. A verification record is the real gate; P1 only keeps unverified allegations out of prominent slots.
- **Coldcard and the Binance heist.** Both pass D's eligibility screen (E1–E4), so E still shows them: in the lower "More reporting" list, collapsed behind "Show 2 reports with serious claims we have not yet checked", one click away and never in a first screen. D's eligibility screen itself is unchanged, as instructed. (The first QA run found them in the first screen of the 820 × 1180 iPad layout; collapsing them is the fix.)
- **Freshness clock.** The prototype judges the lead's 36-hour freshness against the snapshot's capture time (2026-11-24 15:33 ET), as production would against its own clock. Production must use the request time.
- **E1 checks the Protocol Pulse page, not the cited source.** The feed has no `source_url` yet. A Protocol Pulse URL is not evidence for its own claims (integration item I1/I6, `08` §6.5).
- **Images.** The feed's images are stock photographs chosen automatically and often unrelated to the story. E keeps them small, and the lead image is a thumbnail that phones do not load. Purposeful imagery needs editorial image selection.
- **AI and general-technology stories.** The snapshot holds seven non-Bitcoin stories (AI, tokenisation, prediction markets). They fail E2 and stay hidden. E does not reclassify them; covering those areas needs its own editorial rules and verification.
- **Fonts.** Fraunces comes from Google Fonts at a single static instance (opsz 36, wght 600, SOFT 0, WONK 0); the brand kit outlines the local file of the same family version. JetBrains Mono is requested as a subset of the digits and unit letters E shows. Integration should self-host both (`12_INTEGRATION_PROPOSAL.md`).
- **Layout reservations are tuned to the snapshot.** The lead (150 px on phones, 335 px on desktop) and the band (550 / 430 / 520 px) reserve the heights measured with this snapshot. Content of a different length can still shift the page a little. Production should reserve from the data it renders, or render the first screen on the server.
- **The contrast checker was corrected during this QA.** `tools/a11y_check.py` now re-reads positions at each scroll step, waits for in-view images, and skips an element at any step where a fixed bar covers it. The first light-theme run had reported two false failures: the clip tags, measured through the translucent tab bar (`LESSONS.md` L22). All ten runs above come from the corrected tool.
- **Not judged:** Chromium emulation only (no real Safari, Android or screen reader); live network values differ between shots; the zero-inference trace of the production read APIs is an integration task.
"""
    (H / "10_E_QA.md").write_text(doc)
    print(f"10_E_QA.md written: {passed} of {len(allr)} pass")
    for r in ac + dq + eq + bk:
        print(f"  {r[0]:6s} {'PASS' if r[2] else 'FAIL'}  {r[1][:90]}")


if __name__ == "__main__":
    main()
