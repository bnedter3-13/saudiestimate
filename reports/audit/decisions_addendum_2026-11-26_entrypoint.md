# Block A decision 9 addendum: post-freeze v2 entry point (2026-11-26)

This addendum supplements `reports/audit/decisions.md` item 9 and `reports/audit/decisions_addendum_2026-11-26.md`. The committed files and frozen code remain unchanged.

## Correction

`src/saudiestimate/ingest_v2.py` is itself part of the 2026-Q3 freeze. Its SHA-256 in `reports/freezes/chrono-area-2024q3-2026q2/freeze.json` is `932855eb4a8068726dc382b247b6a2df721ede964396c211d15e4bc8aa3d9d6b`, matching the current file. `tests/test_chrono_freeze.py::test_repository_freeze_matches_current_code` requires that match. The earlier plan to edit this file would break the recorded freeze.

For future post-freeze v2 ingestion, create a separate entry point `src/saudiestimate/ingest_v2_run.py` that composes the existing frozen helpers without modifying them. It is the new designated entry point for future v2 training ingestion. The historical command `python -m saudiestimate.ingest_v2` remains unchanged and still rejects 2025-Q2 under the legacy `config.HOLDOUT_PERIODS` rule. The "single protection source" decision applies to the new post-freeze entry point, whose holdout policy is `V2_RESERVED_HOLDOUTS`; it does not retroactively change frozen historical code.

The new entry point must refuse recognizable 2026-Q3 names and source paths before opening or hashing any candidate file, including case and separator variants and resolved symbolic links. Its holdout check uses `V2_RESERVED_HOLDOUTS` plus a fixed `2026-Q3` safety invariant, evaluated at call time. This explicit invariant is part of the post-freeze entry-point decision and keeps 2026-Q3 blocked even if the mutable set changes. It must never temporarily remove 2026-Q3 from `V2_RESERVED_HOLDOUTS`. Path checks and an open-file identity comparison cannot prove that arbitrary renamed or hard-linked copies are safe or eliminate a path-swap race; therefore execution and tests must use an environment where real 2026-Q3 data is absent or inaccessible. A verified source checksum is still required for 2025-Q2 when the historical checksum registry lacks it.

Do not change `config.py`, historical baseline code or tests, frozen code, or freeze manifests. The implementation prompt must be committed before the implementation run; the implementation itself belongs in a later, separate user commit.

## Unexpected

- The original implementation prompt requested a change to frozen `ingest_v2.py`. The executing agent correctly stopped before editing it.
- The old `ingest_v2.run()` checks the declared `name` before `ensure_raw_file()` may hash `source`; it does not establish a before-I/O guard for an unrelated source path. Its period regex also misses lower-case and underscore variants. The new entry point must address these cases without editing the frozen file.
