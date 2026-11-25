#!/usr/bin/env python3
"""
qa_f_report.py — build 13_F_QA.md for prototype F from the recorded evidence (no typed numbers). Owner ruling 6, 2026-11-25.
E's 36 checks re-run on F (acceptance criteria AC1-AC8, D's D-Q1..D-Q13, E's E-Q1..E-Q7, the brand-kit checks B-1..B-8 against
the canonical kit), plus F's own F-Q1..F-Q8.
Inputs: screenshots/F_{dark,light}/metrics.json, screenshots/states/F_*/metrics.json, evidence/F/{cls_*_*.txt, a11y_*_*.json,
links.json, state_checks.json, MANIFEST.json}, brand/canonical/{kit.json, MANIFEST.sha256}, brand/tokens.json,
prototypes/F/index.html and assets, prototypes/_src/chrome_{top,bottom}{,_f}.html, brand/COMPARE_metrics.json.
Writes evidence/F/assets.txt and ../13_F_QA.md.
Usage: python3 qa_f_report.py
"""
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

import qa_tables
from qa_e_report import CONSEQ, TH, VP, j, pf, rgb

H = Path(__file__).resolve().parent.parent
EV = H / "evidence" / "F"
B = H / "brand"
C = B / "canonical"
FD = H / "prototypes" / "F"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def assets_check(html):
    page = html.decode()
    local = sorted(set(re.findall(r"""['"]\.\./(_data/[\w.-]+)['"]""", page)))
    own = sorted({"assets/" + n for n in re.findall(r"""(?:href|src)=["']assets/([\w.-]+)["']""", page)} | {"site.webmanifest"} |
                 {"assets/" + Path(i["src"]).name for i in json.loads((FD / "site.webmanifest").read_text())["icons"]} | {"assets/OFL-SpaceGrotesk.txt"})
    lines = [f"# asset check for prototypes/F/index.html — {dt.datetime.now(ZoneInfo('America/New_York')):%Y-%m-%d %H:%M:%S %Z}",
             "# local files the page loads, each checked with git ls-files --error-unmatch:"]
    bad = 0
    for f in [f"prototypes/{x}" for x in local] + [f"prototypes/F/{x}" for x in own]:
        ok = subprocess.run(["git", "-C", str(H), "ls-files", "--error-unmatch", f], capture_output=True).returncode == 0
        bad += 0 if ok else 1
        lines.append(f"{'tracked  ' if ok else 'UNTRACKED'} {f}")
    hosts = sorted(set(re.findall(r"https://([a-z0-9.-]+)", page)))
    lines.append("# external references by host (links, fonts, live network API; article and clip images come from the snapshot data at run time):")
    lines += [f"external {h}" for h in hosts]
    lines.append("# icons, heartbeat, Signal Marker and lockup: inline SVG sprite from brand/canonical; favicon, app icons and the display font: prototypes/F/assets/ (copies of brand/canonical)")
    n = len(local) + len(own)
    lines.append(f"# result: {n} local files, {n - bad} tracked in git; no untracked local asset" if not bad else f"# result: {bad} UNTRACKED")
    (EV / "assets.txt").write_text("\n".join(lines) + "\n")
    return lines, bad


def main():
    runs = {t: j(H / f"screenshots/F_{t}/metrics.json")["runs"] for t in TH}
    states = {d.parent.name: j(d)["runs"] for d in sorted((H / "screenshots/states").glob("F_*/metrics.json"))}
    cls, a11y = {}, {}
    for t in TH:
        for v in VP:
            txt = (EV / f"cls_{v}_{t}.txt").read_text()
            cls[(v, t)] = (float(re.search(r"worst CLS over \d+ loads: ([0-9.]+)", txt).group(1)), [float(x) for x in re.findall(r"^run \d+: CLS ([0-9.]+)", txt, re.M)])
            a11y[(v, t)] = j(EV / f"a11y_{v}_{t}.json")
    links = j(EV / "links.json")
    scj = j(EV / "state_checks.json")
    sc = {f"{c['case']}|{c['viewport']}|{c['scheme']}": c for c in scj["cases"]}
    html = (FD / "index.html").read_bytes()
    alines, abad = assets_check(html)
    man = j(EV / "MANIFEST.json")
    ck, tokens = j(C / "kit.json"), j(B / "tokens.json")
    now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M %Z")
    head = subprocess.run(["git", "-C", str(H), "log", "-1", "--format=%h", "--", "prototypes/F/index.html"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(H), "status", "--porcelain", "--", "prototypes/F/index.html", "prototypes/_src/F.html", "prototypes/_src/core_f.css"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        head += "`, plus the QA fixes of §9 (Evidence Strip spacing, no per-second rewrites), committed with this report: `" + ", ".join(l.split()[-1].split("/")[-1] for l in dirty.splitlines())
    case = lambda n, v="desktop", t="dark": sc[f"{n}|{v}|{t}"]
    snap_et = j(H / "prototypes/_data/snapshot.json")["captured_at_et"]

    # ---------------------------------------------------------------- acceptance criteria, both themes
    ac = []
    fails = {k: a["contrast"]["fail"] for k, a in a11y.items()}
    ac.append(("AC1", "WCAG AA contrast on all text, dark and light surfaces", all(x == 0 for x in fails.values()) and len(a11y) == 10,
               "; ".join(f"{v} {t}: {a['contrast']['measured']} of {a['contrast']['elements_with_text']} measured, {a['contrast']['fail']} below AA, lowest p05 {a['contrast']['min_p05']}:1"
                         for (v, t), a in a11y.items()), "evidence/F/a11y_<viewport>_<theme>.json"))
    ac.append(("AC2", "Visible focus on 100 % of tab stops, both themes", all(a["focus"]["not_visible"] == 0 and a["focus"]["tab_stops"] > 0 for a in a11y.values()),
               "; ".join(f"{v} {t}: {a['focus']['visible']}/{a['focus']['tab_stops']}" for (v, t), a in a11y.items()), "evidence/F/a11y_<viewport>_<theme>.json"))
    ac.append(("AC3", "Zero dead links (200, existing in-page anchor, or marked placeholder)", links["fail"] == 0,
               f"{links['unique_links']} unique links checked {links['checked_at_et']}, {links['fail']} failing", "evidence/F/links.json"))
    ac.append(("AC4", "Every asset inline or tracked in git", abad == 0, alines[-1].lstrip("# "), "evidence/F/assets.txt"))
    err = {(t, k): (len(x["console_errors"]), len(x["page_errors"]), len(x["http_errors"])) for t in TH for k, x in runs[t].items()}
    ac.append(("AC5", "Zero console, page and HTTP errors at all 5 viewports and mobile_4g, both themes",
               all(e == (0, 0, 0) for e in err.values()) and all(v in runs[t] for t in TH for v in VP + ["mobile_4g"]),
               "; ".join(f"{t} {k}: {e[0]}/{e[1]}/{e[2]}" for (t, k), e in err.items()) + " (console / page / HTTP)", "screenshots/F_<theme>/metrics.json"))
    filt = re.findall(rb'(data-filter|role="tablist"|class="[^"]*filter)', html)
    ac.append(("AC6", "Category filters populated from real data or absent", not filt, "no filter UI in prototypes/F/index.html (absent)" if not filt else f"filter markup: {filt[:3]}", "prototypes/F/index.html"))
    hosts = sorted({h for t in TH for x in runs[t].values() for h in x["hosts"]})
    llm = [h for h in hosts if re.search(r"anthropic|openai|x\.ai|generativelanguage|groq|mistral|cohere|heimdall|consensusprotocol", h)]
    ac.append(("AC7", "Zero paid inference per request (prototype)", not llm, "hosts contacted: " + ", ".join(hosts) + ". Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration; 14_INTEGRATION_PREREQUISITES.md).",
               "screenshots/F_<theme>/metrics.json (hosts)"))
    mob = {t: runs[t]["mobile"] for t in TH}
    fontreq = {t: [r for r in m["all_requests"] if "space-grotesk" in r["url"]] for t, m in mob.items()}
    ac.append(("AC8", "Initial mobile transfer under 400 KB (cold, video excluded), both themes, display font included", all(m["transfer_bytes"] < 400_000 for m in mob.values()) and all(fontreq.values()),
               "; ".join(f"{t}: {m['transfer_bytes']/1e3:,.1f} KB in {m['requests']} requests, of which Space Grotesk {sum(r['bytes'] for r in fontreq[t])/1e3:.1f} KB" for t, m in mob.items())
               + " (390×844, cold; counted through the full-page scroll, so lazy images are included)", "screenshots/F_<theme>/metrics.json (mobile)"))

    # ---------------------------------------------------------------- D's checks re-run on F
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
    q2 = all(x["unverified"] and not x["verified"] for x in shown0) and vf["leadKind"] == "verified" and vf["verifiedBand"] == 3 and vf["verifiedBandFixture"] == 3 and vf["verifiedBandBadges"] == 3
    dq.append(("D-Q2", "Verified badge only with a verification record; every other item shown says “Not yet source-checked” (F: a record of checked claims; see F-Q4)", q2,
               f"default: {len(shown0)} items shown, all marked not yet source-checked: {all(x['unverified'] for x in shown0)}, any badge: {any(x['verified'] for x in shown0)}; "
               f"?verify=fixture: lead={vf['leadKind']}, {vf['verifiedBand']} band items, {vf['verifiedBandBadges']} with a badge, {vf['verifiedBandFixture']} FIXTURE-labelled"))
    exp = {"dark": (rgb(tokens["dark"]["live"]), rgb(tokens["dark"]["caution"])), "light": (rgb(tokens["light"]["live"]), rgb(tokens["light"]["caution"]))}
    reds = {rgb(tokens["master"]["signal-red"]), rgb(tokens["dark"]["negative"]), rgb(tokens["light"]["negative"]), rgb(tokens["master"]["protocol-orange"])}
    # E's evidence was the two ?demo=mixed cases. Their stale metric came from the 2026-11-24 15:33 ET snapshot, which is now older
    # than the difficulty metric's 24 h expiry, so it renders unavailable instead. The forced-stale case renders real stale dots.
    q3, q3d, seen = True, [], set()
    for key in ("demo=mixed|desktop|dark", "demo=mixed|mobile|light", "ni stale (2nd blocks poll fails)|desktop|dark"):
        c = sc[key]
        live, stale = exp[c["scheme"]]
        ok = all((d["st"] == "live" and d["bg"] == live) or (d["st"] == "stale" and d["bg"] == stale) or (d["st"] == "unavailable" and d["bg"] in ("rgba(0, 0, 0, 0)", "transparent")) for d in c["dots"])
        red = [d for d in c["dots"] if d["bg"] in reds]
        sts = sorted({d["st"] for d in c["dots"]})
        seen |= set(sts)
        q3 = q3 and ok and not red
        q3d.append(f"{key}: {len(c['dots'])} dots in states {sts}, colour rule held: {ok}, red or orange dots: {len(red)}")
    q3 = q3 and seen == {"live", "stale", "unavailable"}
    q3d.append(f"states covered: {sorted(seen)}. Method note: E checked the two ?demo=mixed cases only. Their stale metric comes from the "
               f"{snap_et} snapshot, now past the 24 h expiry (it reads unavailable), so stale gold is checked on the forced-stale case")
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
                   f"band head {rc['bandHead']['top'] if rc['bandHead'] else '—'}–{rc['bandHead']['bottom'] if rc['bandHead'] else '—'}, tab bar at {limit}, Pulse Check card in first screen: {pcc_first}")
    dq.append(("D-Q6", "Mobile first screen: strip, one-line thesis and brand line, a lead headline (and on 390×844 the next band's head) above the tab bar; no Pulse Check panel when none is authorised", q6, "; ".join(q6d)))
    m0 = case("default", "mobile")
    dq.append(("D-Q7", "Network below editorial on mobile", m0["order"]["devBeforeRiver"] and m0["order"]["riverBeforeRail"], f"DOM order: {m0['order']}"))
    sy = {k: sc[f"{k}|mobile|{t}"]["sywh"] for k, t in (("sywh first visit", "dark"), ("sywh returning <30 min", "dark"), ("sywh returning 2 h (live)", "light"),
                                                       ("sywh seeded (?demo=returning)", "dark"), ("sywh 2 h, metrics forced STALE", "dark"))}
    q8 = (sy["sywh first visit"] == "" and sy["sywh returning <30 min"] == "" and "blocks found" in sy["sywh returning 2 h (live)"]
          and "QA seed" in sy["sywh seeded (?demo=returning)"] and "blocks found" not in sy["sywh 2 h, metrics forced STALE"] and sy["sywh 2 h, metrics forced STALE"] != "")
    dq.append(("D-Q8", "Since You Were Here only with enough to say", q8, "; ".join(f"{k}: “{v[:90]}”" for k, v in sy.items())))
    dq.append(("D-Q9", "CLS worst of 3 loads < 0.05 at every viewport, both themes", all(w < 0.05 for w, _ in cls.values()), "; ".join(f"{v} {t}: {w}" for (v, t), (w, _) in cls.items())))
    redcases = {k: c["redEls"] for k, c in sc.items() if c["redEls"]}
    dq.append(("D-Q10", "Red only for errors and negative states: no red element in any public or forced state", not redcases,
               f"{len(sc)} cases, elements drawn in Signal Red or its derived variants: {sum(len(v) for v in redcases.values())}" + (f" {redcases}" if redcases else "")))
    hrefs = lambda f: re.findall(r'href="(https://[^"]+)"', (H / "prototypes/_src" / f).read_text())
    nav_ok = hrefs("chrome_top.html") == hrefs("chrome_top_f.html") and hrefs("chrome_bottom.html") == hrefs("chrome_bottom_f.html")
    shelf = sorted(set(d0["books"]))
    dq.append(("D-Q11", "Nav link set unchanged; books link only to Book Terminal routes", nav_ok and bool(shelf) and all(h.startswith("https://protocolpulse.io/media#books") for h in shelf),
               f"chrome_top_f.html / chrome_bottom_f.html link lists identical to the shared chrome: {nav_ok}; shelf links: {shelf}"))
    ne = sorted({h for c in sc.values() for h in c["shown_not_eligible"]})
    el = case("qa=eligibility", "desktop", "light")
    dq.append(("D-Q12", "Eligibility (E1–E4, unchanged from D): only items with all four recorded checks passing are shown", not ne and el["qaPanel"] and el["qaEligTable"],
               f"shown but not eligible: {len(ne)}; ?qa=eligibility table shown: {el['qaEligTable']}; screen: prototypes/_data/eligibility.json"))
    voc = {k: c["vocab"] + c["f"]["internalWords"] for k, c in sc.items() if not k.startswith("qa=") and (c["vocab"] or c["f"]["internalWords"])}
    dq.append(("D-Q13", "No workflow vocabulary in public states (F adds: eligibility screen, P1, pipeline)", not voc,
               f"cases with editorial/Telegram/authorisation/gate/eligibility-screen/P1/pipeline words outside ?qa= and the fixture records: {len(voc)}" + (f" {voc}" if voc else "")))

    # ---------------------------------------------------------------- E's own checks, re-run on F
    eq = []
    snap = j(H / "prototypes/_data/snapshot.json")
    conseq = {a["url"]: a["title"] for a in snap["site"]["articles"] if CONSEQ.search(a["title"] + " " + (a.get("excerpt") or ""))}
    prom_bad, first_bad, where = [], [], set()
    for k, c in sc.items():
        prom_bad += [(k, x["title"][:50]) for x in c["lead"] + c["band"] if x["href"] in conseq]
        first_bad += [(k, x["title"][:50]) for x in c["firstScreen"] if x["title"] in conseq.values()]
        for slot in ("lead", "band", "river"):
            for x in c[slot]:
                if "Coldcard" in x["title"]:
                    where.add({"lead": "lead", "band": "latest band"}.get(slot) or ("more reporting, collapsed" if x.get("collapsed") else "more reporting, expanded"))
    cold = [t for t in conseq.values() if "Coldcard" in t]
    eq.append(("E-Q1", "Prominence (P1): no unverified consequential claim in the lead, the latest band or any first screen; the Coldcard theft headline never prominent",
               not prom_bad and not first_bad and bool(cold) and where <= {"more reporting, collapsed"},
               f"consequential-claim items in the snapshot: {len(conseq)}; found in lead or band: {len(prom_bad)}; in a first screen: {len(first_bad)} (all {len(sc)} cases); the Coldcard item appears only in: {', '.join(sorted(where)) or 'nowhere'}"))
    copy_ok = all(c["h1"] == "The future is happening." and c["tagline"] == "Money. Technology. Freedom." and c["taglineVisible"] for c in sc.values())
    eq.append(("E-Q2", "Locked copy in every state: “The future is happening.” and “Money. Technology. Freedom.”", copy_ok, f"{len(sc)} cases; h1 values: {sorted({c['h1'] for c in sc.values()})}"))
    ln, ap_, df = case("lead=none", "mobile"), case("pulse=approved"), case("default")
    eq.append(("E-Q3", "Lead never manufactured: default = newest eligible item passing P1 (labelled not yet source-checked); no eligible item = the live network; authorised Pulse Check = hero",
               df["leadKind"] == "article" and all(x["unverified"] for x in df["lead"]) and ln["leadKind"] == "alt" and not ln["lead"] and case("lead=none", "desktop", "light")["leadKind"] == "alt" and ap_["leadKind"] == "pulse" and ap_["playInHero"],
               f"default: {df['leadKind']} “{df['lead'][0]['title'] if df['lead'] else ''}”; ?lead=none: {ln['leadKind']}, article headlines in the lead: {len(ln['lead'])}; ?pulse=approved: {ap_['leadKind']}, play in hero: {ap_['playInHero']}"))
    pc = df["pccRect"]
    eq.append(("E-Q4", "No oversized unavailable panel: with no authorised episode, Pulse Check is a single compact card outside the hero", df["unavailableLine"] and pc and pc["height"] <= 120 and df["leadKind"] != "pulse",
               f"default desktop: card height {pc['height'] if pc else '—'} px, in hero: {df['leadKind'] == 'pulse'}"))
    tok_bad = []
    for t in TH:
        for k, v in case("default", "desktop", t)["tokens"].items():
            want = tokens[t].get(k)
            if want and v.upper() != want.upper():
                tok_bad.append(f"{t}.{k}: page {v} vs tokens.json {want}")
    eq.append(("E-Q5", "F's CSS colour tokens equal brand/tokens.json in both themes", not tok_bad, f"{len(case('default')['tokens'])} tokens × 2 themes compared; mismatches: {len(tok_bad)}" + (f" {tok_bad[:4]}" if tok_bad else "")))
    ico = Image.open(FD / "assets/favicon.ico")
    ico_sizes = sorted(ico.info.get("sizes", set()))
    same = {n: sha(FD / "assets" / n) == sha(C / "web" / n) for n in ("favicon.ico", "icon-180.png", "icon-192.png", "icon-512.png", "icon-maskable-192.png", "icon-maskable-512.png")}
    lk = d0["f"]["links"]
    fav_ok = all(same.values()) and ico_sizes == [(16, 16), (32, 32), (48, 48)] and any("icon assets/favicon.ico" in x for x in lk) and any("apple-touch-icon assets/icon-180.png" in x for x in lk) and any("manifest site.webmanifest" in x for x in lk)
    eq.append(("E-Q6", "Favicon and app icons are the canonical kit's (F: transparent orange ICO 16 compact / 32-48 reinforced, apple-touch and manifest icons)", fav_ok,
               f"byte-identical to brand/canonical/web: {same}; ICO frames {ico_sizes}; head links: {lk}"))
    secs = sorted({re.sub(r"<[^>]+>", "", s) for s in re.findall(r'<h2 id="[a-z-]+"[^>]*>(.*?)</h2>', html.decode())})
    vert = [s for s in secs if re.search(r"\bAI\b|artificial|energy|desk|vertical", s, re.I)]
    eq.append(("E-Q7", "No implied verticals: Bitcoin is the only coverage area named; no section claims AI, energy or other desks; the non-Bitcoin snapshot stories stay hidden (E2)",
               not vert and not ne and "Our reporting starts with Bitcoin." in html.decode(),
               f"section headings: {secs}; headings naming another vertical: {len(vert)}; standfirst names Bitcoin as the starting coverage: {'Our reporting starts with Bitcoin.' in html.decode()}"))

    # ---------------------------------------------------------------- brand-kit checks, against the canonical kit
    bk = []
    gpt_d = re.search(r' d="([^"]+)"', (B / "candidates/gpt_v2/master/heartbeat-orange.svg").read_text()).group(1)
    page_d = d0["f"]["logoPath"]
    bk.append(("B-1", "Heartbeat geometry: F's #i-logo, the canonical master and GPT V2's master are the same path, verbatim", page_d == ck["geometry"]["path_d"] == gpt_d,
               f"page = canonical: {page_d == ck['geometry']['path_d']}; canonical = GPT V2: {ck['geometry']['path_d'] == gpt_d}; GPT V2 master sha256 {ck['sources']['gpt_v2_master']['sha256'][:16]}…"))
    fid = ck["checks"]["fidelity"]
    specs = {s["id"]: s for s in j(B / "tools/platform_specs.json")["specs"]}
    plat = {"x-profile-1024": "x_profile", "youtube-profile-1024": "youtube_profile", "facebook-profile-320": "facebook_profile", "telegram-profile-1280": "telegram_profile", "youtube-watermark-512": "youtube_watermark"}
    plat_ok = {n: list(Image.open(C / "platform" / f"{n}.png").size) == specs[k]["export_size"] for n, k in plat.items()}
    bk.append(("B-2", "Every canonical asset has its platform size: GPT V2's sizes where V2 ships the asset, PLATFORM_SPECS.md sizes otherwise",
               not any(x.get("missing") or x.get("size_mismatch") for x in fid) and all(plat_ok.values()),
               f"{len(fid)} assets at GPT V2's pixel sizes, mismatches {sum(1 for x in fid if x.get('size_mismatch'))}; PLATFORM_SPECS sizes: {plat_ok}; Nostr 4:3 banner not generated (CONSOLIDATION_REPORT.md, open item)"))
    used = [p for p in ck["checks"]["site_pairs"] if p["token"] != "(not permitted)"]
    bm = ck["checks"]["banner_mark_contrast"]
    bk.append(("B-3", "Contrast: every functional pairing in use meets its threshold, including the canonical banners' marks on their actual pixels", all(p["pass"] for p in used) and all(m["pass"] for m in bm),
               f"site pairs {sum(p['pass'] for p in used)} of {len(used)}; banner marks {sum(m['pass'] for m in bm)} of {len(bm)} (ivory #C17003 minimum {min(m['min'] for m in bm if m['colour'] == '#C17003'):.2f}:1, no tint)"))
    det = subprocess.run(["python3", "consolidate.py", "--check"], cwd=H / "brand/tools", capture_output=True, text=True).stdout
    dm = re.search(r"(\d+) files rendered, (\d+) in the manifest, (\d+) differ", det)
    bk.append(("B-4", "Deterministic canonical kit: a fresh render matches canonical/MANIFEST.sha256 byte for byte", bool(dm) and dm.group(3) == "0", dm.group(0) if dm else "no result"))
    mres = subprocess.run(["sha256sum", "-c", "--quiet", "MANIFEST.sha256"], cwd=C, capture_output=True, text=True)
    nman = len((C / "MANIFEST.sha256").read_text().splitlines())
    bk.append(("B-5", "Manifest integrity: every listed canonical file on disk matches its sha256", mres.returncode == 0, f"sha256sum -c over {nman} entries: {'all OK' if mres.returncode == 0 else mres.stdout[:200]}"))
    f16, f32 = Image.open(C / "web/favicon-16.png").convert("RGBA"), Image.open(C / "web/favicon-32.png").convert("RGBA")
    transparent = {n: int(sum(1 for px in im.getdata() if px[3] == 0)) for n, im in (("16", f16), ("32", f32))}
    g = ck["geometry"]
    bk.append(("B-6", "Favicon: transparent orange; ICO holds 16, 32 and 48 px; 16 px compact, 32/48 px stroke 29, larger canonical 20", ico_sizes == [(16, 16), (32, 32), (48, 48)] and all(transparent.values()) and g["small_stroke"] == 29 and g["stroke"] == 20,
               f"ICO frames {ico_sizes}; transparent px 16: {transparent['16']}, 32: {transparent['32']}; strokes: 16 px compact {g['compact_stroke_of_size']} × size, ≤{g['small_stroke_up_to_px']} px {g['small_stroke']}, larger {g['stroke']}"))
    unv = [f"{s['platform']} {s['asset']}" for s in specs.values() if s["status"] == "UNVERIFIED"]
    bk.append(("B-7", "Platform specs: every number traceable to an official page fetched 2026-11-25, or marked UNVERIFIED", all(s["status"] in ("VERIFIED", "UNVERIFIED", "PARTIAL", "OWNER SPEC") for s in specs.values()),
               f"{len(specs)} specs; UNVERIFIED: {', '.join(unv)} (brand/PLATFORM_SPECS.md)"))
    cm = j(B / "COMPARE_metrics.json")
    gm, om = cm["candidates"]["gpt"], cm["candidates"]["orig"]
    bk.append(("B-8", "Provenance measured against the production mark (read-only): the canonical path is GPT V2's optical reconstruction of the production ribbon",
               bool(gm) and bool(om), f"peak {gm['peak']} vs ribbon {om['peak']}; trough {gm['trough']} vs {om['trough']}; peak position {gm['peak_x']} vs {om['peak_x']}; trough position {gm['trough_x']} vs {om['trough_x']} (brand/COMPARE_metrics.json)"))

    # ---------------------------------------------------------------- F's own checks
    fq = []
    want = {"h1": "Space Grotesk", "tagline": "Space Grotesk", "section": "Space Grotesk", "lead": "Space Grotesk", "river": "Space Grotesk", "clip": "Inter", "library": "Fraunces", "body": "Inter", "meta": "Inter", "strip": "JetBrains Mono"}
    fam_bad, sg_bad = [], []
    for k, c in sc.items():
        f = c["f"]
        if "Space Grotesk|600" not in f["fontsLoaded"]:
            sg_bad.append(k)
        for role, w in want.items():
            got = f["families"].get(role)
            if got is not None and got != w:
                fam_bad.append(f"{k} {role}: {got}")
    dd, dm_ = case("default"), case("default", "mobile")
    fq.append(("F-Q1", "Typography as approved: Space Grotesk 600 (ss02 + ss03) for the hero, section heads and news headlines; Inter for interface and video titles; Fraunces for the Library; JetBrains Mono for figures; the approved tracking",
               not fam_bad and not sg_bad and "ss02" in dd["f"]["h1"]["ffs"] and "ss03" in dd["f"]["h1"]["ffs"] and dd["f"]["sectionSize"] == "20px" and dm_["f"]["sectionSize"] == "18px",
               f"Space Grotesk 600 loaded in {len(sc) - len(sg_bad)} of {len(sc)} cases; role mismatches {len(fam_bad)}{(' ' + str(fam_bad[:3])) if fam_bad else ''}; desktop h1 {dd['f']['h1']['size']} at {dd['f']['h1']['ls']} "
               f"(−0.024 em), features {dd['f']['h1']['ffs']}; mobile h1 {dm_['f']['h1']['size']} at {dm_['f']['h1']['ls']} (−0.011 em); section heads {dd['f']['sectionSize']} / {dm_['f']['sectionSize']}"))
    mk_bad = {k: c["f"]["markers"] for k, c in sc.items() if c["f"]["markers"]["count"] > 3 or not c["f"]["markers"]["hidden"] or c["f"]["markers"]["animated"] or c["f"]["markers"]["inChart"]}
    fq.append(("F-Q2", "Signal Marker: at most three per page, only on Protocol Pulse's own output, aria-hidden, never a chart line, never animated", not mk_bad and dd["f"]["markers"]["count"] == 3,
               f"default: {dd['f']['markers']['count']} on {dd['f']['markers']['where']}; ?pulse=approved: {case('pulse=approved')['f']['markers']['where']}; cases breaking the rule: {len(mk_bad)}"))
    st_bad = []
    for k, c in sc.items():
        for s in c["f"]["strips"]:
            if not s["has"] or not re.fullmatch(r"STVP?X*", s["order"]):
                st_bad.append(f"{k} {s['kind']} {s['order'] or 'none'}")
    nstrips = sum(len(c["f"]["strips"]) for c in sc.values())
    fq.append(("F-Q3", "Evidence Strip under every headline: source · filed or published time ET · verification state · topic, in that order everywhere", not st_bad and nstrips > 0,
               f"{nstrips} headlines checked across {len(sc)} cases (lead, bands, river, clips, Pulse Check, saved); missing or out of order: {len(st_bad)}{(' ' + str(st_bad[:3])) if st_bad else ''}"))
    bad_badges = {k: c["f"]["badges"] for k, c in sc.items() if any(not (b["target"] and b["complete"] and b["claims"] > 0 and b["fixture"]) for b in c["f"]["badges"])}
    badge_states = {k: len(c["f"]["badges"]) for k, c in sc.items() if c["f"]["badges"]}
    allowed = all(k.split("|")[0] in ("verify=fixture", "verify=updated", "pulse=old&verify=fixture") for k in badge_states)
    uo = case("verify=url-only", "desktop", "light")
    amb = {k: c["f"]["amber"] for k, c in sc.items() if c["f"]["amber"]}
    amber_ok = all(all(a["onRecord"] for a in v) for v in amb.values()) and set(k.split("|")[0] for k in amb) <= {"verify=updated"} and bool(amb)
    fq.append(("F-Q4", "Verification badge only with a record of checked claims, linked to it; a source URL alone gives no badge; absence stated neutrally; amber only for a record-supported update",
               not bad_badges and allowed and not uo["f"]["badges"] and amber_ok,
               f"badges by state: {badge_states}; every badge links to a record with complete claim rows: {not bad_badges}; ?verify=url-only badges: {len(uo['f']['badges'])}; amber marks: {sum(len(v) for v in amb.values())}, all on records: {amber_ok}"))
    ind = scj["independent_mempool_blocks"]
    ni_cases, ni_bad = [], []
    for key in ("default|desktop|dark", "default|mobile|light", "default|desktop|light"):
        n = sc[key]["f"]["ni"]
        data = n["data"] or []
        iv = [max(0.0, (data[i][1] - data[i + 1][1]) / 60000) for i in range(min(12, len(data) - 1))][::-1]
        bars_ok = len(n["bars"]) == 12 and all(abs(a - b) <= 0.05 for a, b in zip(n["bars"], iv))
        api = {h: t for h, t in ind.get("blocks", [])}
        overlap = [(h, t) for h, t in data if h in api]
        auth_ok = bool(overlap) and all(api[h] == t for h, t in overlap)
        sep = "(block time" in (n["fresh"] or "") and (n["age"] or "").startswith("checked")
        ok = bars_ok and auth_ok and sep and n["state"] == "LIVE" and n["target"]
        ni_cases.append(f"{key}: {len(n['bars'])} bars = the page's own intervals: {bars_ok}; block heights and times equal an independent mempool.space read for {len(overlap)} overlapping blocks: {auth_ok}; {n['state']}; “{n['fresh']}” / “{n['age']}”")
        if not ok:
            ni_bad.append(key)
    stl, una = case("ni stale (2nd blocks poll fails)")["f"]["ni"], case("demo=unavailable", "desktop", "light")["f"]["ni"]
    st_ok = stl["state"] == "STALE" and (stl["age"] or "").startswith("stale · last update")
    un_ok = una["state"] == "UNAVAILABLE" and not una["bars"]
    fq.append(("F-Q5", "Network Instrument: minutes between the last 12 blocks against the 10-minute target, from live mempool.space data; block time and polling time shown apart; honest LIVE, STALE and UNAVAILABLE",
               not ni_bad and st_ok and un_ok,
               "; ".join(ni_cases) + f"; second poll failing: {stl['state']}, “{stl['age']}”; ?demo=unavailable: {una['state']}, {len(una['bars'])} bars"))
    ap2 = case("pulse=approved")["f"]["glow"]
    lockup_src = (C / "master/lockup-horizontal-dark-surface.svg").read_text()
    first_glyph = re.findall(r' d="(M[^"]{40,80})', lockup_src)[1]
    fq.append(("F-Q6", "Canonical identity in the page: GPT V2 heartbeat and locked lockup inline, canonical favicon set, flat marks (no glow)",
               page_d == gpt_d and first_glyph in html.decode() and all(same.values()) and ap2["posterMarkFilter"] in ("none", None) and ap2["posterBefore"] in ("none", None),
               f"#i-logo = GPT V2 path: {page_d == gpt_d}; lockup glyph outlines from canonical/master/lockup-horizontal: {first_glyph in html.decode()}; icons byte-identical: {all(same.values())}; "
               f"?pulse=approved poster mark filter: {ap2['posterMarkFilter']}, poster glow layer: {ap2['posterBefore']}"))
    css = (H / "prototypes/_src/core_f.css").read_text()
    woff = FD / "assets/space-grotesk-600-latin.woff2"
    goo = sorted({r["url"].split("?")[0][:60] for r in mob["dark"]["all_requests"] if "fonts.g" in r["url"]})
    fq.append(("F-Q7", "Display font delivery: one self-hosted Latin WOFF2 (600), OFL beside it, preloaded, font-display swap, metric-compatible fallback; Google Fonts only for Inter, Fraunces and JetBrains Mono",
               sha(woff) == sha(C / "fonts/space-grotesk-600-latin.woff2") and (FD / "assets/OFL-SpaceGrotesk.txt").exists() and any("preload assets/space-grotesk" in x for x in lk)
               and "font-display:swap;src:url(assets/space-grotesk-600-latin.woff2)" in css and "size-adjust:101%" in css and not any("space" in u.lower() for u in goo),
               f"file {woff.stat().st_size:,} bytes, equal to the canonical subset: {sha(woff) == sha(C / 'fonts/space-grotesk-600-latin.woff2')}; OFL beside it: {(FD / 'assets/OFL-SpaceGrotesk.txt').exists()}; "
               f"preload: {any('preload assets/space-grotesk' in x for x in lk)}; fallback size-adjust 101 %: {'size-adjust:101%' in css}; Google font requests: {len(goo)} (Inter, Fraunces, JetBrains Mono)"))
    ms_d, ms_m = dd["f"]["motion"], dm_["f"]["motion"]
    fq.append(("F-Q8", "Animated-hero region reserved, not implemented: a fixed desktop slot holding the static canonical mark; hidden on phones; nothing animated",
               ms_d["visible"] and not ms_d["animated"] and ms_d["rect"] == [118, 86] and not ms_m["visible"],
               f"desktop: visible {ms_d['visible']}, {ms_d['rect'][0]} × {ms_d['rect'][1]} px, animations {ms_d['animated']}; phone: visible {ms_m['visible']}; CLS covered by D-Q9"))

    # ---------------------------------------------------------------- tables and document
    qrows = ["| Theme | Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in TH:
        for k, x in runs[t].items():
            ok = all(o for _, o, _ in qa_tables.crit(x))
            qrows.append(f"| {t} | {k} | {x['requests']} | {x['transfer_bytes']/1e3:,.1f} KB | {x['fcp_ms']} ms | {x['lcp_ms']} ms | {x['cls']} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                         f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} | {pf(ok)} |")
    srows = ["| Forced state | Query | Theme | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 |", "|---|---|---|---|---|---|---|"]
    st_clean = True
    for name, rr in states.items():
        for v, x in rr.items():
            ok = not x["console_errors"] and not x["page_errors"] and not x["http_errors"] and not x["horizontal_overflow_px"] and (not x["touch"] or x["small_tap_targets"] == 0)
            st_clean = st_clean and ok
            srows.append(f"| `{name.rsplit('_', 1)[0]}` | `{x['url'].split('/F/')[1] or 'default'}` | {name.rsplit('_', 1)[1]} | {v} | {len(x['console_errors'])} / {len(x['page_errors'])} / {len(x['http_errors'])} | "
                         f"{x['horizontal_overflow_px']} / {x['horizontal_overflow_after_scroll_px']} px | {x['small_tap_targets'] if x['touch'] else 'n/a'} |")
    mk = lambda rows: ["| ID | Check | Result | Measured |", "|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} |" for i, t, o, m in rows]
    acrows = ["| ID | Criterion | Result | Measured | Evidence |", "|---|---|---|---|---|"] + [f"| {i} | {t} | {pf(o)} | {m} | `{e}` |" for i, t, o, m, e in ac]
    allr = [r[2] for r in ac + dq + eq + bk + fq]
    sheets = sorted(p.name for p in (H / "screenshots/contact_jpg").glob("*F*.jpg"))
    r1 = {f.stem: j(f)["contrast"] for f in sorted((EV / "run1_before_strip_fix").glob("a11y_*.json"))}
    r1f = {k: [(x["text"][:40], x["p05"]) for x in v["failures"]] for k, v in r1.items() if v["fail"]}
    doc = f"""# 13 — Prototype F: QA (E's 36 checks re-run on F, and F's own)

**Status: QA of the bounded implementation** (owner ruling 6, 2026-11-25).
- Generated {now} by `tools/qa_f_report.py` from the recorded evidence. Every number below is read from a file named in its row.
- The state assertions are in `evidence/F/state_checks.json`: {len(sc)} cases, one fresh browser context each, with the colour scheme emulated per case, checked {scj['checked_at_et']}.

**Build.** `prototypes/F/index.html`: {len(html):,} bytes, last commit `{head}`.
- **Sources:** built from `prototypes/_src/F.html` with `core_f.css`, `core_f.js`, `icons_f.svg` and `chrome_{{top,bottom}}_f.html`, all derived from E's.
- **Assets:** `prototypes/F/assets/` holds byte copies of `brand/canonical`.
- **Unchanged:** A, B, C, D and E rebuild byte-identical, and E's sources and evidence are untouched.
- **Preview:** `http://127.0.0.1:5078/F/` (localhost only).

**Result: {sum(allr)} of {len(allr)} checks pass.**

| Group | Passed |
|---|---|
| Acceptance criteria | {sum(r[2] for r in ac)}/{len(ac)} |
| D's checks | {sum(r[2] for r in dq)}/{len(dq)} |
| E's checks | {sum(r[2] for r in eq)}/{len(eq)} |
| Brand-kit checks, canonical kit | {sum(r[2] for r in bk)}/{len(bk)} |
| F's checks | {sum(r[2] for r in fq)}/{len(fq)} |

Forced-state captures: {'all clean' if st_clean else 'see §7'}.

## 1. Acceptance criteria, both themes

{chr(10).join(acrows)}

## 2. D's checks, re-run on F

{chr(10).join(mk(dq))}

## 3. E's checks, re-run on F

{chr(10).join(mk(eq))}

## 4. Brand-kit checks, against the canonical kit (`brand/canonical/`)

{chr(10).join(mk(bk))}

## 5. F's own checks

{chr(10).join(mk(fq))}

## 6. Measurements at the five viewports (and throttled mobile), both themes

**Source:** `screenshots/F_<theme>/metrics.json`. Q1–Q8 are as defined in `06_VISUAL_QA.md` §5. Transfer counts every request through the full-page scroll, so the display font and lazy images are included.

{chr(10).join(qrows)}

## 7. Forced QA states, both themes

Each state is labelled on the page with a "QA STATE … (forced)" tag. F adds two states to E's:
- `?verify=updated`: a verified fixture whose record notes a change after filing, shown in amber;
- `?verify=url-only`: every item carries a source URL but no checked claims, so no badge appears and the records section explains why.

{chr(10).join(srows)}

## 8. Contact sheets (compact JPEG, committed) and evidence manifest

{chr(10).join('- `screenshots/contact_jpg/' + s + '`' for s in sheets)}

**Full-resolution captures** stay local under:
- `screenshots/F_dark/`
- `screenshots/F_light/`
- `screenshots/states/F_*`

They are git-ignored (`EVIDENCE_RETENTION.md`). `evidence/F/MANIFEST.json` records {len(man['entries'])} PNG files ({sum(e['bytes'] for e in man['entries'])/1e6:.1f} MB) with SHA-256, pixel size and capture metadata (tool `{man['tool']}`).

## 9. Remaining limitations

- **Verification.** No item in the snapshot has a verification record, so nothing on the default page carries a badge. The badge, the record link and the amber update mark exist only as labelled fixtures. A real verification-record store is an integration prerequisite (`14_INTEGRATION_PREREQUISITES.md`).
- **Data.** Site content is E's development snapshot of 2026-11-24 15:33 ET; network data is live. The lead and band reservations (CLS) were tuned with E's snapshot, and D-Q9 re-measures them for F.
- **Stale snapshot.** The stale-snapshot demo (`?demo=stale`) shows the block instrument as UNAVAILABLE, not STALE. Under E's unchanged freshness rule, block data older than 6 hours is unavailable, and the snapshot is a day old. STALE is shown with a forced failed refresh (F-Q5).
- **Fonts.** Inter, Fraunces and JetBrains Mono still come from Google Fonts, as in E. Self-hosting them is an integration task. Space Grotesk is self-hosted, as approved.
- **Inline marks.** Marks under 48 px use the canonical path at stroke 29, mirroring the approved favicon rule. Above that they use the canonical stroke 20.
- **D-Q3's evidence set.** `?demo=mixed` draws two metrics from E's snapshot of {snap_et}. After 24 hours the difficulty metric reads unavailable rather than stale, so that fixture alone no longer shows all three states; E's own check would now fail the same way. F's D-Q3 therefore adds the forced-stale case, which renders real stale dots, to E's two cases. The criterion is unchanged.
- **Link timeout in run 2.** Run 2's link check, at {j(EV / 'links_run2_timeout.json')['checked_at_et']}, reported {j(EV / 'links_run2_timeout.json')['fail']} failure: a read timeout (25 s) on `https://protocolpulse.io/media#books`, the live site, and not an error status. That result is kept in `evidence/F/links_run2_timeout.json`. The full check was re-run at {links['checked_at_et']}: {links['fail']} failures (AC3). Production response times are outside this assignment.
- **QA run 1 (kept in `evidence/F/run1_before_strip_fix/`).**
  - **What it found.** The first batch recorded {sum(len(v) for v in r1f.values())} contrast readings below AA, all in {', '.join(sorted(r1f)) or 'none'}: {r1f}.
  - **Retest.** An immediate re-run of the same check on the same build measured 0 failures. The readings were intermittent.
  - **Diagnosis and fix.** Diagnosing them found a real defect. The Evidence Strip drew a separator dot at the start of a wrapped line, outside the text column. F now separates fields by space, as E's meta line did. The instrument's text is also no longer rewritten every second when unchanged.
  - **Rerun.** The whole batch was re-run on the final build, and every figure in this document comes from that run.
  - **Tool change.** `tools/a11y_check.py` now records each measured element's box and scroll position, so a future reading can be located.
- **Not judged:** Chromium emulation only (no real Safari, Android or screen reader); live network values differ between shots; the zero-inference trace of the production read APIs is an integration task.
"""
    (H / "13_F_QA.md").write_text(doc)
    print(f"13_F_QA.md written: {sum(allr)} of {len(allr)} pass")
    for r in ac + dq + eq + bk + fq:
        print(f"  {r[0]:6s} {'PASS' if r[2] else 'FAIL'}  {r[1][:90]}")


if __name__ == "__main__":
    main()
