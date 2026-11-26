# SaudiEstimate - v2 holdout guard fix (2026-11-26)

Precondition: the user commits this prompt file before the implementation run. If it is not committed, stop and ask the user to commit it. The user owns all implementation commits; do not stage or commit files.

## Objective

Make the v2 ingestion path use `V2_RESERVED_HOLDOUTS` as its holdout protection source. In v2, 2025-Q2 must be eligible for ordinary ingestion and training, while 2026-Q3 must remain blocked before any real source file is opened or hashed. Preserve the historical baseline behavior and frozen records.

This implements Block A item 9 of `reports/audit/decisions.md` as corrected by `reports/audit/decisions_addendum_2026-11-26.md` (commit `db7d4e116f4f0e70921fcc7cee9a992d4e72c796`). The addendum supersedes only the instruction to edit `tests/test_baseline.py:193`; that legacy assertion stays unchanged.

## Boundaries

- Do not open, copy, hash, parse, or inspect any real 2026-Q3 data file, including raw, processed, holdout, or Git blob content. A nonexistent path bearing that period may be used to test refusal before I/O.
- Do not modify `src/saudiestimate/config.py`, the historical `src/saudiestimate/ingest.py` or `src/saudiestimate/baseline.py`, `tests/test_baseline.py`, committed freeze manifests, or committed decision and prompt files.
- Do not run the actual ingestion pipeline on project data. Use only synthetic temporary fixtures for tests. Do not train a model.
- Keep the one-time frozen holdout runner's existing behavior intact. Do not make `allow_holdout=True` or `--final-holdout` bypass the v2 2026-Q3 guard.

## Implementation

1. Inspect `src/saudiestimate/ingest_v2.py` and the relevant tests. Remove its dependency on `config.HOLDOUT_PERIODS` for holdout decisions. Keep the v2 guard effective in both `run()` and `ingest_csv()`.
2. Preserve API/CLI compatibility where practical. If `allow_holdout` and `--final-holdout` remain accepted, update their description so they do not falsely claim to override v2's reserved quarter. Explain their resulting behavior. Do not silently weaken the guard.
3. Add or update v2-specific tests, preferably alongside the existing v2 tests in `tests/test_ingest_2023.py`. Prove:
   - 2025-Q2 is not rejected by the v2 holdout guard without an override, and a synthetic valid 2025-Q2 row can remain training-eligible.
   - 2026-Q3 is rejected before source I/O in `run()`, both with and without `allow_holdout=True`.
   - `ingest_csv()` rejects a nonexistent 2026-Q3 path before opening it.
   - Existing historical baseline tests and the one-time runner's focused tests still pass.
4. Run only focused tests that use synthetic fixtures. State the exact commands and results. Check that `config.py` and the other protected files are unchanged.
5. Run the text/byte scan on each changed file and report its result. Provide a concise list of changed files, a patch or diff for review, and any remaining caveat. Leave the changes uncommitted for the user.

## Unexpected

Record any unexpected behavior or needed scope change in the final report. If a requirement cannot be met without touching protected data or frozen files, stop and explain the blocker before proceeding.
