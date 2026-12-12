# Shadow Harness Runbook

## Commands

### Replay (dry-run only until the owner says otherwise)
```bash
cd /home/ultron/worktrees/pp-shadow
python3 m1/tools/shadow.py replay --limit 20 --dry-run
```

### Generate report
```bash
python3 m1/tools/shadow.py report
```

### Key probe (mocked in tests; run only when owner authorizes)
```bash
python3 m1/tools/shadow.py probe
```

### Status dashboard
```bash
python3 m1/tools/shadow.py status
```

## Crontab entry (for owner to enable — NOT installed by this build)
```
# Shadow key probe every 5 minutes (enable when owner authorizes)
# */5 * * * * cd /home/ultron/worktrees/pp-shadow && python3 m1/tools/shadow.py probe >> /home/ultron/pp_shadow_out/probe.log 2>&1
```

## State paths

| Path | Purpose | Written by |
|---|---|---|
| /home/ultron/pp_shadow_out/state.json | Daily budget, call count | shadow provider |
| /home/ultron/pp_shadow_out/decisions.jsonl | Immutable decision rows | replay |
| /home/ultron/pp_shadow_out/health.jsonl | Per-model health window | shadow provider |
| /home/ultron/pp_shadow_out/reports/ | Generated reports | report command |
| /home/ultron/pp_shadow_out/KEY_401.flag | Heimdall key failure | provider on 401 |

## What it NEVER does

- Writes to the bank, the ledger, the seal, the record database, BANK.json, or any production path
- Makes paid model calls (xAI, OpenAI, Anthropic, Google, ElevenLabs)
- Changes any verdict or gate
- Runs on production's health state (reads its own health.jsonl)
- Installs crontabs (the entry above is for the owner to add manually)
- Pushes to remote (git push is forbidden in this worktree)

## Ingest yield

The shadow harness checks pp-ingest's state file at:
`/home/ultron/worktrees/pp-ingest/docs/audits/parallel/pp-ingest_STATE.md`

If that file shows a failure within the last 10 minutes, shadow pauses for 10 minutes to yield Heimdall capacity to ingest.

## Daily budget

Default: 2000 Heimdall calls/day (raised from 400 on 12 Dec). Stored in state.json. Resets on date change (ET).

---

## Day 2: Operating the Shadow Harness

This section describes how to run tail/replay/report after the initial build is complete and cached decisions are ingested.

### Tail loop (continuous shadow of new screen folders)

The tail loop watches `/home/ultron/pp_m1_out/` for new `screen_*` directories and shadows their decisions as they land.

```bash
cd /home/ultron/worktrees/pp-shadow
nohup python3 -u shadow_tail_loop.py > /home/ultron/pp_shadow_out/tail_loop.log 2>&1 &
echo "PID: $!"
```

- Runs 60 cycles, 120s apart (~2 hours total). Restart when it expires.
- Uses gemma/gpt-oss/mimo while the run lock is held; adds qwen when free.
- One call at a time per row. Budget is shared with replays.
- Check health: `ps aux | grep shadow_tail_loop | grep -v grep`
- Check log: `tail -20 /home/ultron/pp_shadow_out/tail_loop.log`

### Step A replay

Replays step A decisions (view classification) from STEP_A_CACHE through the shadow fleet.

```bash
# Openers (alone, no preceding context)
python3 -u m1/tools/step_a_shadow.py --role step_a_alone

# Supports (with <preceding> context)
python3 -u m1/tools/step_a_shadow.py --role step_a_after

# Dry run (no calls, shows what would be replayed)
python3 -u m1/tools/step_a_shadow.py --role step_a_alone --dry-run

# Limit to N rows
python3 -u m1/tools/step_a_shadow.py --role step_a_alone --limit 20
```

- Skips already-done (cut_id, backend) pairs automatically.
- Regenerates report every 50 calls and at completion.
- Refusals are replayed before passes (sorted by view).

### Hook refusal replay

Replays production hook refusals (FAIL verdicts) through the shadow fleet.

```bash
# Dry run
python3 -u m1/tools/hook_shadow.py --replay-refusals --dry-run

# Real run
python3 -u m1/tools/hook_shadow.py --replay-refusals
```

- Finds unshadowed FAIL hooks in decisions.jsonl, recovers text from M1_RECORD.
- Skips hooks that already have replay entries.

### Report generation

```bash
python3 -c "from m1.shadow.report import generate_report; t, p = generate_report(); print(p)"
```

Output: `/home/ultron/pp_shadow_out/reports/SHADOW_<YYYYMMDD>.md`

The report includes:
- Header: what the shadow can and cannot say (pilot sizes, 299 bar, no flip)
- Per-role summary table with n, measured, agree, disagree, rate, 95% CI, false-pass count
- Per-role detail with parity/reconstructed breakdowns
- Per-model disagree rates
- Pair table (A5) for candidate second-family selection
- Supply metrics from BANKER_STATE.json
- Content signals (C3)
- Counterfactual stub (A7)

### State paths

| Path | Purpose | Written by |
|---|---|---|
| `/home/ultron/pp_shadow_out/state.json` | Budget counter (`calls_today`, `budget_calls`, `date`) | shadow provider |
| `/home/ultron/pp_shadow_out/decisions.jsonl` | Immutable decision log (append-only) | all replay tools, tail loop |
| `/home/ultron/pp_shadow_out/health.jsonl` | Per-model health window | shadow provider |
| `/home/ultron/pp_shadow_out/reports/` | Generated markdown reports | report generator |
| `/home/ultron/pp_shadow_out/tail_loop.log` | Tail loop stdout/stderr | tail loop |
| `/home/ultron/pp_m1_out/run/lock` | Run lock (read-only by shadow) | pp-m1 production |

### Budget management

- Budget resets daily (ET midnight) in state.json.
- All replay tools and the tail loop share the same counter.
- To check: `cat /home/ultron/pp_shadow_out/state.json`
- To raise: edit `budget_calls` in state.json (takes effect immediately).

### What it never does

- Writes to the bank, the ledger, the seal, the record DB, BANK.json, or any production path
- Makes paid model calls (xAI, OpenAI, Anthropic, Google, ElevenLabs)
- Changes any verdict or gate in production
- Pushes to remote (all commits are local to pp-shadow worktree)
- Installs crontabs or systemd units
