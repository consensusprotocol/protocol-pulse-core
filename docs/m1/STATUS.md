STEP 1: CONTRACT.md written from the release code (the pin's fields, the 20+1 sealed rows, their producers and costs); freshness next

# Milestone 1: status

Line 1 is always one of: "STEP n: <state>", "BLOCKED: <blocker>", "DELIVERED: <...>", "FAILED: <stage>: <error>".

## Log
- 2026-12-02 13:23 ET: STEP 0. Worktrees: /home/ultron/worktrees/pp-m1 (branch pp-m1 from a5e264277) and /home/ultron/worktrees/pp-m1-release (branch m1-release from 0ab66236c). Outputs: /home/ultron/pp_m1_out. pp-pathc's uncommitted work is untouched (status unchanged after the worktree add).
- 13:30 ET: STEP 1. docs/m1/CONTRACT.md. Found in the code: pp-ingest's adapter drops every moment 12 h after its video's publish time whatever horizon is asked (ingest/ledger.py:278-284, 337-338), so path C's wider windows were never wider; the takeaway's binding cap is 20 words (B's house style and value verdict), not the release's 30.
