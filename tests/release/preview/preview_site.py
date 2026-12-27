"""WSGI entry for the isolated preview of this worktree (start it with ../preview.sh).

Guards, set up before the app is imported:
  * schedulers stubbed: no newsletter, onboarding mail or feed sync can run
  * outbound connections: only the free public data hosts in ALLOW, plus this server itself.
    Everything else (LLM providers, mail, social, production on :5000, Ollama) is refused and
    logged with the page that asked for it, which also serves as the zero-inference trace.
There is no environment file in the sandbox, so no provider key exists here.
"""
import json
import os
import socket
import sys
import threading
import time

sys.path.insert(0, '/opt/pv')
import pp_sandbox  # noqa: E402  web-rc9's scheduler stubs

PORT = int(os.environ.get('PP_PREVIEW_PORT', '5079'))
ALLOW = {'mempool.space', 'api.coingecko.com', 'api.alternative.me', 'api.kraken.com', 'api.coinbase.com',
         'blockchain.info', 'api.blockchain.info', 'blockstream.info', 'btcnodes.io', 'www.youtube.com', 'i.ytimg.com', 'api.btcmap.org'}
LOG = open(os.environ.get('PP_PREVIEW_NETLOG', '/tmp/net.jsonl'), 'a', buffering=1)
_where = threading.local()
_ips = set()
_real_gai, _real_connect, _real_connect_ex = socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex


def _note(host, port, ok):
    LOG.write(json.dumps({'t': round(time.time(), 2), 'page': getattr(_where, 'page', 'background'),
                          'host': str(host), 'port': port, 'allowed': ok}) + '\n')


def _host_ok(host):
    return OFFLINE is False and host in ALLOW


OFFLINE = os.environ.get('PP_PREVIEW_OFFLINE') == '1'


def getaddrinfo(host, port, *a, **k):
    if host in ('127.0.0.1', 'localhost', '::1', None, '0.0.0.0', ''):
        return _real_gai(host, port, *a, **k)
    h = host.decode() if isinstance(host, bytes) else host
    if not _host_ok(h):
        _note(h, port, False)
        raise socket.gaierror(socket.EAI_NONAME, f'preview: {h} is not on the allowlist')
    out = _real_gai(host, port, *a, **k)
    _ips.update(x[4][0] for x in out)
    _note(h, port, True)
    return out


def _check(sock, addr):
    if sock.family == socket.AF_UNIX or not isinstance(addr, tuple):
        return
    ip, port = addr[0], addr[1]
    if ip in _ips or (ip in ('127.0.0.1', 'localhost', '::1') and port == PORT):
        return
    if sock.type & socket.SOCK_DGRAM and port == 53:
        return
    _note(ip, port, False)
    raise ConnectionRefusedError(111, f'preview: {ip}:{port} is not on the allowlist')


def connect(self, addr):
    _check(self, addr)
    return _real_connect(self, addr)


def connect_ex(self, addr):
    try:
        _check(self, addr)
    except OSError as e:
        return e.errno
    return _real_connect_ex(self, addr)


socket.getaddrinfo = getaddrinfo
socket.socket.connect = connect
socket.socket.connect_ex = connect_ex

_module = pp_sandbox.load_app()
app, cache = _module.app, _module.cache
app.config.update(TEMPLATES_AUTO_RELOAD=True, SESSION_COOKIE_SECURE=False)
app.jinja_env.auto_reload = True


# Which template each page renders, for the route inventory and the coverage check.
def _rendered(sender, template, context, **extra):
    names = getattr(_where, 'templates', None)
    if names is not None and template.name:
        names.append(template.name)


from flask import template_rendered  # noqa: E402
template_rendered.connect(_rendered, app)


def application(environ, start_response):
    if environ.get('PATH_INFO') == '/__preview/routes':  # preview only: the route list for the inventory and the crawl
        body = json.dumps([{'rule': r.rule, 'endpoint': r.endpoint, 'methods': sorted(r.methods - {'HEAD', 'OPTIONS'}),
                            'args': sorted(r.arguments)} for r in app.url_map.iter_rules()]).encode()
        start_response('200 OK', [('Content-Type', 'application/json'), ('Content-Length', str(len(body)))])
        return [body]
    if environ.get('PATH_INFO') == '/__preview/clear-cache':  # preview only: home_qa.py changes data between two page reads
        cache.clear()
        start_response('204 No Content', [])
        return [b'']
    _where.page = environ.get('REQUEST_METHOD', 'GET') + ' ' + environ.get('PATH_INFO', '/')
    _where.templates = []
    t0 = time.perf_counter()

    def sr(status, headers, exc_info=None):
        names = ','.join(dict.fromkeys(_where.templates))
        extra = [('X-Robots-Tag', 'noindex, nofollow')] if not any(k.lower() == 'x-robots-tag' for k, _ in headers) else []
        ms = (time.perf_counter() - t0) * 1000
        return start_response(status, list(headers) + extra + [('X-Preview-Templates', names[:900]),
                                                               ('Server-Timing', f'app;dur={ms:.0f}')], exc_info)
    return app.wsgi_app(environ, sr)


if __name__ == '__main__':
    import waitress
    waitress.serve(application, host='127.0.0.1', port=PORT, threads=16, channel_timeout=120)
