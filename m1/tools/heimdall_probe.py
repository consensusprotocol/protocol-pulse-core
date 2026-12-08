#!/usr/bin/env python3
"""The episode's start, free (the execution owner, 8 Dec 2026, after build 194): RULING 87's own probe when the builder's
Heimdall health state reads plan_b. Build 194 found it switched at 16:35:56 ET on "no answer of any kind for 7286
minutes": a deepseek failure of 3 Dec 20:09Z started the clock and nothing ran for five days; under plan_b no Heimdall
verdict is asked, so nothing failed to start the probe thread, and plan_b stays. Here: up to BACK_AFTER probe rounds
(router.probe_once: each Heimdall family a one-word question, in-house, uncapped), each fed to HH.probe_result exactly as
the probe thread does; three answers in a row return heimdall_first (ruling 87), a round with no answer leaves plan_b.
Run in the build stage's environment (the day's one ledger).  python3 -B m1/tools/heimdall_probe.py"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]


def main():
    import heimdall_health as HH
    import proof_ledger as PLD
    import providers as P
    router = PLD.build_router("heimdall_first", None, None)
    before = HH.mode(router.health)
    print(f"HEIMDALL HEALTH: {before} ({router.health})")
    if before != "plan_b":
        return 0
    fams = [n for n, b in router.backends.items() if isinstance(b, P.HeimdallBackend) and n.startswith("heimdall:")
            and b.family in ("deepseek", "glm", "qwen")]
    for k in range(HH.BACK_AFTER):
        ok = router.probe_once(fams)
        now = HH.probe_result(ok, router.health, evidence=router.deadline_log, state_md=router.state_md,
                              who="pp-m1 episode start probe")
        print(f"  probe round {k + 1}: {'answered' if ok else 'NO ANSWER'} -> {now}")
        if not ok or now != "plan_b":
            break
        time.sleep(5)
    after = HH.mode(router.health)
    print(f"HEIMDALL HEALTH AFTER: {after}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
