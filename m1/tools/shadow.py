#!/usr/bin/env python3
"""m1/tools/shadow.py — CLI for the shadow harness.

Usage:
    python3 m1/tools/shadow.py replay [--limit N] [--dry-run] [--seed S]
    python3 m1/tools/shadow.py report
    python3 m1/tools/shadow.py probe [--backend NAME]
    python3 m1/tools/shadow.py status
"""
import argparse
import json
import os
import sys

# Ensure the repo root is on sys.path
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")


def cmd_replay(args):
    """Replay recorded decisions through the shadow harness."""
    from m1.shadow.replay import build_replay_set, replay_decisions
    from m1.shadow.decisions import make_decision_row, write_decision

    replay_set = build_replay_set(seed=args.seed)
    total = sum(len(v) for v in replay_set.values())
    print(f"Replay set: {total} decisions across {len(replay_set)} roles")

    count = 0
    for role, row, reconstructed in replay_decisions(replay_set, dry_run=args.dry_run):
        if args.limit and count >= args.limit:
            break

        variant = row.get("variant", row.get("cut_id", "?"))[:20]
        heard = (row.get("heard_words") or "(reconstructed)")[:60]
        verdict = row.get("verdict", "?")

        if args.dry_run:
            print(f"  [{role}] {variant} verdict={verdict} "
                  f"reconstructed={reconstructed} heard={heard}")
        else:
            # In a real replay, we would call the shadow provider here
            # For now, record a dry-run decision
            d = make_decision_row(
                role=role,
                prompt_version="shadow-v1",
                heard_words=row.get("heard_words", ""),
                predecessor_text=row.get("predecessor_text"),
                policy_version="consensus-20261211",
                show_date=row.get("at", "")[:10],
                cut_id=variant,
                backend="dry-run",
                model_revision=None,
                raw_answer="",
                parsed_verdict=None,
                parse_status="empty",
                latency_ms=0,
                recorded_paid_verdict=verdict,
                recorded_check_name=row.get("check_name"),
                recorded_variant=variant,
                recorded_fail_codes=row.get("fail_codes"),
                recorded_at=row.get("at"),
                reconstructed=reconstructed,
            )
            write_decision(d)
            print(f"  [{role}] {variant} -> recorded (dry-run decision)")

        count += 1

    print(f"\nProcessed {count} decisions"
          f" ({'dry-run' if args.dry_run else 'recorded'})")


def cmd_report(args):
    """Generate the shadow report."""
    from m1.shadow.report import generate_report
    text, path = generate_report()
    print(f"Report written to: {path}")
    # Print first 50 lines
    for i, line in enumerate(text.split("\n")):
        if i >= 50:
            print(f"  ... ({len(text.split(chr(10)))} total lines)")
            break
        print(line)


def cmd_probe(args):
    """Key probe: one minimal Heimdall call."""
    from m1.shadow.provider import ShadowProvider

    provider = ShadowProvider()
    backend = args.backend or None
    ok, status, latency = provider.probe(backend)

    print(f"Probe result: ok={ok} status={status} latency={latency:.1f}s")
    if status.startswith("http_401"):
        flag_path = os.path.join(SHADOW_OUT, "KEY_401.flag")
        if os.path.exists(flag_path):
            with open(flag_path) as f:
                print(f"KEY_401.flag: {f.read().strip()}")
        sys.exit(1)


def cmd_status(args):
    """Show shadow harness status."""
    from m1.shadow.provider import _load_state, STATE_PATH
    from m1.shadow.decisions import load_decisions
    from pipeline.model_health import all_backend_stats

    st = _load_state()
    print(f"State: {STATE_PATH}")
    print(f"  date: {st.get('date', '?')}")
    print(f"  calls today: {st.get('calls_today', 0)} / {st.get('budget_calls', 400)}")

    decisions = load_decisions()
    print(f"\nDecisions: {len(decisions)}")
    if decisions:
        by_role = {}
        for d in decisions:
            by_role.setdefault(d.get("role", "?"), []).append(d)
        for role in sorted(by_role):
            print(f"  {role}: {len(by_role[role])}")

    stats = all_backend_stats()
    if stats:
        print("\nModel Health:")
        for backend, s in sorted(stats.items()):
            flag = " UNHEALTHY" if s["unhealthy"] else ""
            print(f"  {backend}: {s['rate']:.0%} ok "
                  f"(n={s['n']}, median {s['median_latency_ms']:.0f}ms){flag}")

    # KEY_401.flag
    flag_path = os.path.join(SHADOW_OUT, "KEY_401.flag")
    if os.path.exists(flag_path):
        with open(flag_path) as f:
            print(f"\nKEY_401.flag: {f.read().strip()}")


def main():
    parser = argparse.ArgumentParser(
        description="Shadow harness CLI for Pulse Check calibration"
    )
    sub = parser.add_subparsers(dest="command")

    p_replay = sub.add_parser("replay", help="Replay recorded decisions")
    p_replay.add_argument("--limit", type=int, default=0,
                          help="Max decisions to replay (0=all)")
    p_replay.add_argument("--dry-run", action="store_true",
                          help="Print what would be asked, no calls")
    p_replay.add_argument("--seed", type=int, default=42,
                          help="RNG seed for stratified sampling")

    p_report = sub.add_parser("report", help="Generate shadow report")

    p_probe = sub.add_parser("probe", help="Key probe (one Heimdall call)")
    p_probe.add_argument("--backend", type=str, default=None,
                          help="Backend name to probe")

    p_status = sub.add_parser("status", help="Show shadow harness status")

    args = parser.parse_args()

    if args.command == "replay":
        cmd_replay(args)
    elif args.command == "report":
        cmd_report(args)
    elif args.command == "probe":
        cmd_probe(args)
    elif args.command == "status":
        cmd_status(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
