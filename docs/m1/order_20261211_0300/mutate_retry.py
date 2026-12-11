#!/usr/bin/env python3
"""Must-fail credit for item 3 of the execution owner's order of 11 Dec 2026 03:00 ET (a transient downloader failure
is retried, 3 tries with backoff, and still fails closed after the last). Each MUTATION breaks one guarded behaviour of
the committed code and must make tests/m1/test_m1_download_retry.py fail (KILLED). The unmutated control must pass
first; a mutation whose file does not compile earns no credit; each file is restored from its own saved text and the
tree is checked clean against HEAD at the end. Offline (the downloader is stubbed).
  python3 -B docs/m1/order_20261211_0300/mutate_retry.py OUT.json"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TT, VP = "pipeline/transcript_truth.py", "pipeline/visual_pin.py"
TEST = "tests/m1/test_m1_download_retry.py"
MUTATIONS = [  # (id, what breaks, file, old, new)
    ("R1", "one try only: no retry", TT, "for i in range(DOWNLOAD_TRIES):", "for i in range(1):"),
    ("R2", "no wait between the tries", TT,
     "_sleep(DOWNLOAD_BACKOFF_S[min(i, len(DOWNLOAD_BACKOFF_S) - 1)])", "pass"),
    ("R3", "fail open: the last failure swallowed", TT, "raise DownloadFailed(cmd, reasons, rc)", "return None"),
    ("R4", "a timeout is not tried again", TT,
     "except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:\n            reasons",
     "except subprocess.CalledProcessError as e:\n            reasons"),
    ("R5", "a missing program is tried again too", TT,
     "except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:\n            reasons",
     "except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as e:\n            reasons"),
    ("R6", "the frame sheet's section download not retried", VP,
     'TT.download(["yt-dlp", "-q", "--no-playlist", "-f", FORMAT',
     'TT.subprocess.run(["yt-dlp", "-q", "--no-playlist", "-f", FORMAT'),
    ("R7", "the word checks' audio window not retried", TT,
     'download(["yt-dlp", "-q", "--no-playlist", "-f", "bestaudio"',
     'subprocess.run(["yt-dlp", "-q", "--no-playlist", "-f", "bestaudio"'),
    ("R8", "a post_live whole stream not retried", TT,
     'download(["yt-dlp", "-q", "--no-playlist", "-f", fmt,', 'subprocess.run(["yt-dlp", "-q", "--no-playlist", "-f", fmt,'),
    ("R9", "the record loses the downloader's reason", TT,
     'return f"{head}: {line[:160]}" if line else head', "return head"),
]


def pytest():
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", TEST], cwd=REPO, capture_output=True,
                       text=True, timeout=600)
    return r.returncode, (r.stdout.strip().splitlines() or [""])[-1]


def main():
    out_path = sys.argv[1]
    rc0, last0 = pytest()
    res = {"control": {"rc": rc0, "last": last0}, "mutations": []}
    if rc0 != 0:
        print("CONTROL FAILED: no mutation is credited", last0)
        json.dump(res, open(out_path, "w"), indent=1)
        sys.exit(2)
    for mid, what, f, old, new in MUTATIONS:
        path = os.path.join(REPO, f)
        orig = open(path).read()
        assert orig.count(old) == 1, (mid, old[:60])
        text = orig.replace(old, new)
        open(path, "w").write(text)
        try:
            compile(text, path, "exec")                     # a mutation that breaks the syntax is no credit
            rc, last = pytest()
        except SyntaxError as e:
            rc, last = 0, f"NOT CREDITED: the mutated file does not compile ({e})"
        finally:
            open(path, "w").write(orig)
        verdict = "KILLED" if rc != 0 else "SURVIVED"
        print(f"{mid} {verdict}: {what} ({last})", flush=True)
        res["mutations"].append({"id": mid, "what": what, "file": f, "rc": rc, "last": last, "verdict": verdict})
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", TT, VP], cwd=REPO).returncode == 0
    res["tree_clean_after"] = clean
    json.dump(res, open(out_path, "w"), indent=1)
    k = sum(m["verdict"] == "KILLED" for m in res["mutations"])
    print(f"{k} of {len(res['mutations'])} KILLED; the files as committed after: {clean}")


if __name__ == "__main__":
    main()
