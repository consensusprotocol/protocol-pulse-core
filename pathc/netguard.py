"""pathc/netguard.py: the one socket guard for path C's tests (in process: tests/pathc/conftest.py; in a child
process: tests/pathc/netguard_site/sitecustomize.py on PYTHONPATH). Every name that can open a connection or resolve
a name, reverse lookups included, raises NetBlocked, whose message starts with PREFIX."""
import socket

PREFIX = "pathc netguard: network blocked"
SOCKET_METHODS = ("connect", "connect_ex", "sendto", "sendmsg")
MODULE_NAMES = ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr",
                "getnameinfo")


class NetBlocked(OSError):
    pass


def _blocked(name):
    def f(*a, **k):
        raise NetBlocked(f"{PREFIX}: {name}")
    return f


def install():
    for n in SOCKET_METHODS:
        setattr(socket.socket, n, _blocked("socket." + n))
    for n in MODULE_NAMES:
        setattr(socket, n, _blocked(n))
    socket._pathc_netguard = True


def child_env(base=None, **extra):
    """An environment for a child process: tests/pathc/netguard_site first on PYTHONPATH (a child Python installs
    this guard before anything else runs) and every proxy variable at a dead port (a child that is not Python)."""
    import os
    site = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "pathc",
                        "netguard_site")
    env = dict(os.environ if base is None else base)
    env["PYTHONPATH"] = site + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        env[k] = "http://127.0.0.1:9"
    env.update(extra)
    return env


LOCAL_OLLAMA = ("127.0.0.1", 11434)


def install_local_only(allow=LOCAL_OLLAMA):
    """For the proof runs: every connection is blocked except to `allow` (the GPU0 Ollama); name lookups only for
    127.0.0.1 / localhost. Everything else raises NetBlocked."""
    real_connect, real_gai, real_cc = socket.socket.connect, socket.getaddrinfo, socket.create_connection

    def connect(self, addr):
        if isinstance(addr, tuple) and len(addr) >= 2 and (addr[0], addr[1]) == allow:
            return real_connect(self, addr)
        raise NetBlocked(f"{PREFIX}: socket.connect {addr!r} (only {allow} is allowed)")

    def gai(host, *a, **k):
        if host in ("127.0.0.1", "localhost"):
            return real_gai("127.0.0.1", *a, **k)
        raise NetBlocked(f"{PREFIX}: getaddrinfo {host!r}")
    def cc(address, *a, **k):
        if tuple(address[:2]) == allow:
            return real_cc(address, *a, **k)
        raise NetBlocked(f"{PREFIX}: create_connection {address!r} (only {allow} is allowed)")
    install()
    socket.socket.connect = connect
    socket.getaddrinfo = gai
    socket.create_connection = cc
