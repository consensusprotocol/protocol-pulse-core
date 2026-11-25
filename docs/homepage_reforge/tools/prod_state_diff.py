#!/usr/bin/env python3
"""
prod_state_diff.py — prove this workstream left production untouched (Amendment 1 §4).

Captures, read-only and UNFILTERED, for /home/ultron/protocol_pulse:
  git status --short, git stash list, git worktree list, git branch --show-current, git rev-parse HEAD
(using `git --no-optional-locks`, so even the index stat cache is not refreshed), plus tmux sessions and pip freeze.
Diffs them against the baseline in evidence/prod_git_baseline/ and classifies every changed status line:
  (a) expected runtime data written by live pipelines (data/**, video_pipeline_v3/{cache,data,output,logs}/**,
      docs/audits/**, logs/**, ...), with the likely writer when a code reference to the path is found;
  (b) anything else, which must be empty for this workstream to pass.

Usage:  python3 prod_state_diff.py            # writes evidence/prod_git_final/ and evidence/PROD_STATE_DIFF.md
        python3 prod_state_diff.py --out DIR  # writes DIR/prod_git_final/ and DIR/PROD_STATE_DIFF.md (keeps the committed proof intact)
"""
import datetime as dt
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

PROD = "/home/ultron/protocol_pulse"
HERE = Path(__file__).resolve().parent
EVD = HERE.parent / "evidence"
BASE = EVD / "prod_git_baseline"
FINAL = EVD / "prod_git_final"
ET = ZoneInfo("America/New_York")
RUNTIME_PREFIXES = ("data/", "video_pipeline_v3/cache/", "video_pipeline_v3/data/", "video_pipeline_v3/output/",
                    "video_pipeline_v3/logs/", "docs/audits/", "logs/", "core/data/", "agents/state/", "instance/",
                    "static/uploads/", "static/data/", "x_spaces_scraper/cache/", "video_pipeline_v3/tts_cache/")
CODE_DIRS = ["video_pipeline_v3", "services", "scripts", "agents", "core", "x_spaces_scraper", "tools", "pipeline"]


def sh(args, cwd=None):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True).stdout


def git(*args):
    return sh(["git", "--no-optional-locks", "-C", PROD, *args])


def born(path):
    """Creation (birth) time of a production path as epoch seconds, from `stat -c %W`; None when the filesystem
    does not record it. Added 2026-11-24 after two SQLite WAL sidecars created by this workstream's own read-only
    research (mode=ro open of a WAL-mode database) were bucketed as "runtime data, writer not found"."""
    out = sh(["stat", "-c", "%W", f"{PROD}/{path.rstrip('/')}"]).strip()
    return int(out) if out.isdigit() and out != "0" else None


def et(epoch):
    return dt.datetime.fromtimestamp(epoch, ET).strftime("%Y-%m-%d %H:%M:%S %Z") if epoch else "unknown"


def writer_hint(path):
    """Best effort: code files under the production tree that mention the path's tail."""
    tail = "/".join(path.rstrip("/").split("/")[-2:])
    name = path.rstrip("/").split("/")[-1]
    if re.fullmatch(r"\d{8}_\d{4}_seeds\.json", name):
        tail = "article_seeds"
    hits = sh(["grep", "-rlsF", "--include=*.py", "--include=*.sh", tail] + [f"{PROD}/{d}" for d in CODE_DIRS])
    hits = [h.replace(PROD + "/", "") for h in hits.split("\n") if h and "/tests/" not in h and "/test_" not in h]
    return ", ".join(hits[:3]) + (" …" if len(hits) > 3 else "") if hits else "writer not found by path search"


def main():
    import argparse
    global FINAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    outdir = Path(ap.parse_args().out).resolve() if ap.parse_args().out else EVD
    FINAL = outdir / "prod_git_final"
    FINAL.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S %Z")
    status = git("status", "--short")
    (FINAL / "status_short.txt").write_text(status)
    (FINAL / "stash_list.txt").write_text(git("stash", "list"))
    (FINAL / "worktree_list.txt").write_text(git("worktree", "list"))
    branch, head = git("branch", "--show-current").strip(), git("rev-parse", "HEAD").strip()
    (FINAL / "meta.txt").write_text(f"captured_at_et: {now}\nbranch: {branch}\nhead: {head}\n")
    tmux = sh(["tmux", "ls", "-F", "#{session_name}"])
    (FINAL / "tmux_sessions.txt").write_text("\n".join(sorted(tmux.split())) + "\n")
    pip = sh(["pip", "list", "--format=freeze"])
    (FINAL / "pip_freeze.txt").write_text(pip)

    base_meta = (BASE / "meta.txt").read_text()
    b_status = set((BASE / "status_short.txt").read_text().splitlines())
    f_status = set(status.splitlines())
    added, removed = sorted(f_status - b_status), sorted(b_status - f_status)
    a_rows, b_rows = [], []
    for line in added:
        path = line[3:]
        (a_rows if path.startswith(RUNTIME_PREFIXES) else b_rows).append((line, path))
    stash_same = (BASE / "stash_list.txt").read_text() == (FINAL / "stash_list.txt").read_text()
    wt_b = set((BASE / "worktree_list.txt").read_text().splitlines())
    wt_f = set((FINAL / "worktree_list.txt").read_text().splitlines())
    tmux_b = set((BASE / "tmux_sessions_1441ET.txt").read_text().split())
    tmux_f = set(tmux.split())
    pip_b = set((BASE / "pip_freeze_1441ET.txt").read_text().splitlines())
    pip_f = set(pip.splitlines())
    code = sh(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "-A", "Mozilla/5.0", "https://protocolpulse.io/"])
    base_epoch = dt.datetime.strptime(base_meta.splitlines()[0].replace("captured_at_et: ", "")[:19],
                                      "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET).timestamp()
    created = {p: born(p) for _, p in a_rows + b_rows}
    after_base = sorted(p for p, b in created.items() if b and b >= base_epoch)

    out = [f"# Production state diff (read-only proof)", "",
           f"Baseline: {base_meta.splitlines()[0].replace('captured_at_et: ', '')} · Final: {now}", "",
           f"- Branch: baseline `{base_meta.splitlines()[1].split(': ')[1]}` → final `{branch}`",
           f"- HEAD: baseline `{base_meta.splitlines()[2].split(': ')[1][:12]}` → final `{head[:12]}`",
           f"- `git status --short` lines: baseline {len(b_status)} → final {len(f_status)} (+{len(added)} / −{len(removed)})",
           f"- `git stash list`: {'unchanged' if stash_same else 'CHANGED'}",
           f"- `git worktree list`: {'unchanged' if wt_b == wt_f else 'changed (see below)'}",
           f"- tmux sessions added: {sorted(tmux_f - tmux_b) or 'none'} · removed: {sorted(tmux_b - tmux_f) or 'none'}",
           f"- pip packages: baseline {len(pip_b)} → final {len(pip_f)}; added {sorted(pip_f - pip_b) or 'none'}; removed {sorted(pip_b - pip_f) or 'none'}",
           f"- https://protocolpulse.io/ → HTTP {code}",
           f"- New paths created after the baseline capture: {len(after_base)} (each needs a named writer before "
           f"claiming production untouched; a path prefix alone does not attribute it)", "",
           f"## (a) Expected runtime data writes by live pipelines: {len(a_rows)}", "",
           "| status | path | created (ET) | likely writer (code that references the path) |", "|---|---|---|---|"]
    for line, path in a_rows:
        out.append(f"| `{line[:2]}` | `{path}` | {et(created[path])} | {writer_hint(path)} |")
    out += ["", f"## (b) Anything else: {len(b_rows)} (must be 0)", ""]
    out += [f"- `{l}` (created {et(created[p])})" for l, p in b_rows] or ["(none)"]
    out += ["", f"## Lines present at baseline and gone at the end: {len(removed)}", ""]
    out += [f"- `{l}`" for l in removed] or ["(none)"]
    if wt_b != wt_f:
        out += ["", "## Worktree list changes (other sessions)", ""]
        out += [f"- added: `{l}`" for l in sorted(wt_f - wt_b)] + [f"- removed: `{l}`" for l in sorted(wt_b - wt_f)]
    (outdir / "PROD_STATE_DIFF.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[:13]))
    print(f"(a) runtime={len(a_rows)}  (b) other={len(b_rows)}  removed={len(removed)}  -> {outdir / 'PROD_STATE_DIFF.md'}")


if __name__ == "__main__":
    main()
