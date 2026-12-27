"""Anonymous GET of main public pages; prints status per path (staging only)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import pp_sandbox
app = pp_sandbox.load_app().app
PAGES = ["/", "/articles", "/books", "/premium", "/about", "/privacy-policy", "/login", "/join",
         "/briefing", "/media", "/terminal", "/panopticon", "/commander", "/value-stream",
         "/sentiment", "/health", "/ready", "/robots.txt", "/sitemap.xml", "/subscription/success"]
c = app.test_client()
out = {}
for p in PAGES:
    try:
        out[p] = c.get(p, base_url="https://localhost").status_code
    except Exception as e:
        out[p] = type(e).__name__
print(json.dumps(out))
