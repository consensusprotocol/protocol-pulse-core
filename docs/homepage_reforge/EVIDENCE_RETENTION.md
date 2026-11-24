# EVIDENCE RETENTION — proposal (not applied)

**Status: proposal for the owner.** Nothing has been deleted, no history rewritten, nothing force-pushed. The production SQLite sidecar files stay untouched. Measured 2026-11-24 17:28 EST from `git ls-files` in this worktree.

## 1. Today

| Tracked in `docs/homepage_reforge/` | Files | Size |
|---|---|---|
| Full-resolution PNG screenshots (viewport and full page) | 72 | 65.1 MB |
| Contact sheets (PNG) | 20 | 46.2 MB |
| Everything else: Markdown, JSON metrics, evidence text, prototypes, tools | 81 | 2.0 MB |

`git count-objects -vH` (the whole repository's object store, shared by every branch and worktree; not this branch alone): count: 3549; size: 175.05 MiB; in-pack: 68118; packs: 8; size-pack: 1.67 GiB; prune-packable: 0; garbage: 0; size-garbage: 0 bytes

The full-resolution PNGs are most of the branch's weight, and every re-capture adds another full set: a `full.png` of a long mobile page at 3× DPR runs 1–8 MB. The record a reviewer actually needs is smaller:
- the contact sheets;
- the `metrics.json` files;
- a way to prove that a given PNG is the one that was measured.

## 2. Proposal (applies to captures made after the owner approves it)

1. **Full-resolution PNGs stay on Ultron, outside git.** They go to a dedicated archive path, e.g. `/home/ultron/artifacts/homepage-reforge/<run-id>/`, with the same layout as `screenshots/`.
   - A run is made read-only once complete (`chmod -R a-w`).
   - The worktree keeps a local copy for convenience; `screenshots/**/full*.png` and `*_viewport.png` are no longer committed.
2. **The repository keeps:**
   - **compact** contact sheets, viewport and full page per viewport. Today's sheets are lossless PNG up to 3960 × 14088 px, which is why they total the size shown in §1. The proposal stores sheets as JPEG (PIL, already installed) at ≤ 1600 px wide and quality 82. The size per sheet is an estimate, to be measured on the first run;
   - every `metrics.json`;
   - the evidence text files;
   - an **evidence manifest**.
3. **The evidence manifest**, `evidence/MANIFEST.json`, one entry per artifact:
   - archive path, size in bytes, pixel size, **SHA-256**;
   - capture metadata: target URL, viewport key, DPR, throttle, `captured_at_et`;
   - the tool and its git commit (`tools/capture.py@<sha>`);
   - the `metrics.json` entry it belongs to.

   `sha256sum -c` against the manifest proves an archived PNG is the measured one. `capture.py verify` would learn to read the manifest: a small follow-up, not done here.
4. **Retention.** Archive runs are kept at least 90 days, or until the integration sign-off, whichever is later. Contact sheets, metrics and the manifest stay in git permanently.
5. **What is already committed stays as it is:** no deletion, no history rewrite, no force-push. Five commits on this branch already contain the PNGs. If their size matters for the eventual push, that is a separate owner decision. The proposal cannot shrink existing history without rewriting it, and that is excluded.

## 3. In this session

D's captures follow the **current** convention (PNGs under `screenshots/D/`), because this proposal is not yet approved. As a pilot, they also get a manifest with SHA-256 and capture metadata (`evidence/D/MANIFEST.json`), so the owner can judge the format on real data.
