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

Default: 400 Heimdall calls/day. Stored in state.json. Resets on date change (ET).
