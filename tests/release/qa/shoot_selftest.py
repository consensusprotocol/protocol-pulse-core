#!/usr/bin/env python3
"""Does shoot.py notice a fault?   shoot_selftest.py OUT --base http://127.0.0.1:5079
Serves /about of the preview once as it is and once with each planted fault. The clean page must pass; every broken one must fail, under the right name."""
import argparse
import json
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LONG = 'This whole sentence is set in the typeface that is meant for figures only.'
UNDER = {'late': 'cls'}  # the finding has the name of the fault, except here
PLANTS = {
    'errors': '<script>setTimeout(function(){throw new Error("planted")},50)</script>',
    'console': '<script>console.error("planted")</script>',
    'http': '<img src="/no-such-picture.png" alt="" width="20" height="20">',
    'overflow': '<div style="width:3000px;height:4px"></div>',
    'contrast': '<p style="color:#3f4a44">Words that are hard to read on this ground.</p>',
    'legacy': '<p style="color:#ff2d2d">The old red.</p>',
    'small': '<button type="button" style="all:unset;display:block;width:20px;height:20px">x</button>',
    'tinyDisplay': '<p style="font:600 12px/1.4 \'Space Grotesk\'">Headline type, far too small.</p>',
    'monoText': f'<p style="font:500 16px/1.5 \'JetBrains Mono\'">{LONG}</p>',
    'headings': '<h2>Two</h2><h5>Five</h5>',
    'hollow': '<div class="np is-live"><i class="st-dot"></i><span class="np__v">n/a</span></div>',
    'overlap': '<div style="position:relative;height:60px"><span style="position:absolute;left:0;top:0">One line of text</span><span style="position:absolute;left:9px;top:5px">Another line of text</span></div>',
    'spill': '<div style="border:1px solid #8a968f;height:30px;margin-bottom:90px"><p>One.<br>Two.<br>Three.</p></div>',
    'cut': '<p style="height:13px;overflow:hidden;line-height:24px">Only the upper half can be read.</p>',
    'noName': '<button type="button" style="width:48px;height:48px"></button>',
    'label': '<button type="button" style="width:98px;height:48px" aria-label="Since 2012">All</button>',
    'hole': '<div style="display:grid;grid-template-columns:1fr 1fr;gap:1px;background:#46524c">' + '<p style="margin:0;padding:12px;background:#141a17">Cell</p>' * 3 + '</div>',
    'noAlt': '<img src="/static/brand/open-graph-1200x630.png" width="120" height="63">',
    'cls': '<script>var t=setInterval(function(){if(performance.getEntriesByName("first-contentful-paint")[0]){clearInterval(t);document.querySelector("main").style.marginTop="420px"}},100)</script>',
    'late': '<div style="height:1500px"></div><div id="late"></div><p style="height:900px">Words below.</p><script>new IntersectionObserver(function(e){if(e[0].isIntersecting)setTimeout(function(){document.getElementById("late").style.height="420px"},150)},{rootMargin:"0px 0px -40% 0px"}).observe(document.getElementById("late"))</script>',
    'focus': '<style>:focus-visible{outline:none!important;box-shadow:none!important}</style>',
    'status': '',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    a = ap.parse_args()

    class Copy(BaseHTTPRequestHandler):
        def do_GET(self):
            plant = self.path[7:] if self.path.startswith('/plant/') else None
            try:
                r = urllib.request.urlopen(a.base + ('/about' if plant else self.path), timeout=30)
            except urllib.error.HTTPError as e:
                r = e
            body, status = r.read(), r.status
            if plant:
                assert body.count(b'</main>') == 1
                body, status = body.replace(b'</main>', PLANTS.get(plant, '').encode() + b'</main>'), 500 if plant == 'status' else status
            self.send_response(status)
            self.send_header('Content-Type', r.headers.get('Content-Type', 'text/plain'))
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # the page's visit counter
            self.rfile.read(int(self.headers.get('Content-Length') or 0))
            self.send_response(204)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Copy)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    names = ['clean', *PLANTS]
    subprocess.run([sys.executable, str(Path(__file__).with_name('shoot.py')), str(a.out), '--base', f'http://127.0.0.1:{server.server_port}', '--paths', *(f'/plant/{n}' for n in names),
                    '--views', '390', '--themes', 'dark', '--no-shots', '--focus', '--scroll', '--jobs', '8'], stdout=(a.out.with_suffix('.log')).open('w'), check=False)
    lines = dict(zip(names, (a.out.with_suffix('.log')).read_text().splitlines()))
    bad = 0
    for r in json.loads((a.out / 'results.json').read_text()):
        n = r['path'][7:]
        where = {**(r.get('audit') or {}), **{k: r[k] for k in ('errors', 'console', 'http')}, 'status': r['status'] != 200, 'focus': r['focus']['bad'], 'cls': r['audit']['cls'] > .1}
        found = [k for k in PLANTS if k not in UNDER and where[k]]
        failed = lines[n].startswith('FAIL')
        ok = not failed and not found if n == 'clean' else failed and UNDER.get(n, n) in found
        bad += not ok
        print('ok  ' if ok else 'BAD ', f'{n:<12} page {"fails" if failed else "passes"}; found under: {", ".join(found) or "nothing"}')
    print(f'{len(names)} pages, {bad} wrong')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
