"""The push gate's credential scan (the order: "scanning the full pushed tree and history delta for credentials (tokens,
keys, cookies, relay token)"). Prints file:line and the PATTERN NAME only, never the matched text.
  python3 -B pathc/tools/credscan.py <base ref> [<head ref>]   (the delta is base..head; the tree is head)
Exit 0 = nothing found; 1 = something found (the push is held); 2 = the scan could not be done."""
import re
import subprocess
import sys

PATTERNS = {
    "telegram bot token": r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b",
    "openai-style key": r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}",
    "xai key": r"\bxai-[A-Za-z0-9]{20,}",
    "google api key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "github token": r"\bgh[pousr]_[A-Za-z0-9]{36,}\b",
    "anthropic key": r"\bsk-ant-[A-Za-z0-9_-]{20,}",
    "elevenlabs key": r"\bsk_[a-f0-9]{40,}\b",
    "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "assigned secret": r"(?i)\b(?:api[_-]?key|secret|access[_-]?token|bot[_-]?token|password|passwd)\b\s*[:=]\s*"
                       r"[\"']?[A-Za-z0-9_\-/+]{20,}",
    "relay token line": r"(?i)\btoken\b[^\n]{0,20}[0-9a-f]{64}\b",
    "netscape cookie": r"(?:^|\n)[.\w-]*(?:youtube|google)\.com\t(?:TRUE|FALSE)\t/",
    "session cookie name": r"\b(?:__Secure-[13]PSID|SAPISID|__Secure-3PAPISID|LOGIN_INFO)\b\s*[=\t]",
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode not in (0, 1):
        raise RuntimeError(f"{' '.join(cmd[:3])}: exit {r.returncode}: {r.stderr[-200:]}")
    return r.stdout


def scan_tree(head):
    hits = []
    for name, rx in PATTERNS.items():
        out = run(["git", "grep", "-I", "-n", "-P", "-e", rx, head, "--"])
        for line in out.splitlines():
            parts = line.split(":", 3)                    # ref:path:line:text
            if len(parts) >= 3:
                hits.append((name, parts[1], parts[2]))
    return hits


def scan_delta(base, head):
    hits, path, n = [], None, 0
    diff = run(["git", "log", "-p", "--no-color", "-U0", f"{base}..{head}"])
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            n = int(m.group(1)) if m else 0
        elif line.startswith("+") and not line.startswith("+++"):
            for name, rx in PATTERNS.items():
                if re.search(rx, line[1:]):
                    hits.append((name, path, n))
            n += 1
    return hits


def main():
    base, head = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "HEAD")
    try:
        tree, delta = scan_tree(head), scan_delta(base, head)
    except Exception as e:                                 # noqa: BLE001
        print(f"SCAN COULD NOT BE DONE: {type(e).__name__}: {e}")
        return 2
    for kind, hits in (("TREE", tree), ("DELTA", delta)):
        print(f"{kind}: {len(hits)} finding(s)")
        for name, path, line in sorted(set(hits))[:200]:
            print(f"  {kind} {path}:{line}: {name}")
    return 1 if (tree or delta) else 0


if __name__ == "__main__":
    sys.exit(main())
