"""MEASUREMENT ONLY (STEP 7 report): did a menu hold ANY line-up that passes form.plan_check? Every opener-eligible
opener with every 2- or 3-clip set of supporting candidates from other channels, all joins DIRECT, one 10-word closing
line, the sign-off; nothing is asked of any model and no rule is changed.
  python3 -B pathc/tools/feasible.py <inputs.json> <stories file> <build dir> <caches dir>"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pathc import netguard  # noqa: E402

netguard.install()
from pathc import build as B  # noqa: E402
from pathc import form as F  # noqa: E402
from pathc import menu as MN  # noqa: E402
from pathc import pool as POOL  # noqa: E402
import eligibility as E  # noqa: E402

CLOSING = "Watch whether buyers come back before the next big decision."     # 10 words, a neutral estimate


def main(inputs, stories_path, build_dir, caches):
    p = POOL.load_pool(inputs)
    srcs, _ = POOL.window_sources(p["moments"], E.Context(p["now"], POOL.registry()))
    stories, _ = POOL.read_stories(stories_path, p["moments"])
    story, _ = POOL.pick_story(stories, p["moments"], srcs, p["now"], p["delivered"])
    if story is None:
        print("no eligible story")
        return
    meta = B.source_meta(p["moments"], srcs)
    by = {m["moment_id"]: m for m in p["moments"]}
    views, pics = MN.load_recorded(build_dir, caches, p["moments"])
    menu = MN.build_menu([by[x] for x in story["moment_ids"] if x in by], srcs, meta, p["now"], p["delivered"],
                         views, pics)
    reg = POOL.registry()
    tried = ok = 0
    best = None
    for op in menu["opener_ids"]:
        ch = menu["by_id"][op]["channel_id"]
        others = [c["id"] for c in menu["candidates"] if c["channel_id"] != ch]
        for n in (2, 3):
            for sup in itertools.combinations(others, n):
                tried += 1
                order = ["opener"] + list(F.SLOTS[:n])
                plan = {"ids": dict(zip(order, (op,) + sup)), "order": order, "closing_line": CLOSING,
                        "transitions": [{"state": "DIRECT", "vo": None} for _ in range(n)], "rule_faults": []}
                if not F.plan_check(plan, menu, p["now"], p["delivered"], reg):
                    ok += 1
                    secs = sum(menu["by_id"][i]["duration"] for i in plan["ids"].values())
                    if best is None or secs < best[0]:
                        best = (secs, plan["ids"])
    print(f"menu {len(menu['candidates'])}, openers {len(menu['opener_ids'])}: {tried} line-ups tried, {ok} pass "
          f"every deterministic check" + (f"; the shortest: {best[1]} ({best[0]:.1f} s of clips)" if best else ""))


if __name__ == "__main__":
    main(*sys.argv[1:5])
