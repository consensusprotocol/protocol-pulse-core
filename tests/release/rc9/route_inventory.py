"""Static+runtime inventory of every registered route and its visible guard.
Run inside the staging sandbox:  ./run.sh python3 ../tests/route_inventory.py out.json"""
import sys, json, inspect, re, os
sys.path.insert(0, os.path.dirname(__file__))
import pp_sandbox
app = pp_sandbox.load_app().app

GUARD_RE = re.compile(r"login_required|admin_required|premium_required|_commander_required|commander_required|"
                      r"is_admin|abort\(40[13]|ADMIN_SECRET|_service_auth|require_service|api_key_required|"
                      r"X-Admin|Authorization|is_authenticated", re.I)
out = []
for r in app.url_map.iter_rules():
    view = app.view_functions.get(r.endpoint)
    if view is None:
        continue
    try:
        src, line = inspect.getsourcelines(view)
        fn = inspect.getsourcefile(view)
    except Exception:
        src, line, fn = [], 0, "?"
    # decorators + first 25 body lines
    head = "".join(src[:40])
    guards = sorted(set(m.group(0) for m in GUARD_RE.finditer(head)))
    out.append({
        "rule": r.rule, "endpoint": r.endpoint,
        "methods": sorted(r.methods - {"HEAD", "OPTIONS"}),
        "file": os.path.relpath(fn, os.getcwd()) if fn != "?" else "?", "line": line,
        "guards": guards,
    })
out.sort(key=lambda x: x["rule"])
json.dump(out, open(sys.argv[1], "w"), indent=1)
print("routes", len(out), "unguarded", sum(1 for o in out if not o["guards"]))
