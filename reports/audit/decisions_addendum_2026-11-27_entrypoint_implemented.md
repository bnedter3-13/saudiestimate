# Decision addendum: post-freeze v2 entry point implemented (2026-11-27)

This addendum records the implementation required by `reports/audit/decisions.md` item 9, as corrected by `reports/audit/decisions_addendum_2026-11-26.md` (commit `db7d4e116f4f0e70921fcc7cee9a992d4e72c796`), `reports/audit/decisions_addendum_2026-11-26_entrypoint.md` (commit `c4e9e4148cfeefe2a1d0fff72edeb4879ecb9be9`) and `reports/audit/decisions_addendum_2026-11-27_q4_holdout.md` (commit `53acb2f9c7f359d5cda016c1750073b489cae2c6`). The committed files are not edited.

## Implementation

- Commit `40657389fbc7b38d8ba4161791912f2a2d0243db` (2026-11-27 03:18:58 +0300) adds:
  - `src/saudiestimate/ingest_v2_run.py`, SHA-256 `6fbf918b6fd821ab728d3ce05df29d4b03af996b43acba4b2911847d86470e78`.
  - `tests/test_ingest_v2_run.py`, SHA-256 `2cc129b49088e9a438696c2c4012d0ee8c08286f477d4b514ab2b34cba403d43`.
- Governing prompts, committed before the implementation:
  - `reports/diagnostics/prompts/v2_holdout_guard_fix_2026-11-26.md` (commit `7f9fcfe0ee3b40bddf4408caeeb9f3a5ca14f651`);
  - `reports/diagnostics/prompts/v2_holdout_guard_fix_2026-11-26_addendum.md` (commit `400ea981a4c4a5b58250cd051fb7b90db72f740e`);
  - `reports/diagnostics/prompts/v2_holdout_guard_fix_2026-11-27_addendum_q4.md` (commit `b76019006f435376c33d2a95a1f5e0bff16727d4`).
- `ingest_v2_run` is the designated post-freeze v2 entry point. Its reserved quarters are `ingest_v2.V2_RESERVED_HOLDOUTS | {"2026-Q3", "2026-Q4"}`, evaluated at call time. The fixed quarters are the safety invariant recorded in the entry-point and 2026-Q4 addenda. No option bypasses them.
- 2025-Q2 is ordinary input for the new entry point only.
- The frozen `src/saudiestimate/ingest_v2.py` (SHA-256 `932855eb4a8068726dc382b247b6a2df721ede964396c211d15e4bc8aa3d9d6b`), `config.py` and the freeze manifests are unchanged. `tests/test_chrono_freeze.py::test_repository_freeze_matches_current_code` passes.
- The historical command `python -m saudiestimate.ingest_v2` and direct calls to the frozen `ingest_v2.ingest_csv()` keep their historical behaviour and limitations. They are not repaired:
  - the frozen `run()` refuses 2025-Q2 under `config.HOLDOUT_PERIODS` unless `--final-holdout` is given;
  - it checks only the declared name before a source may be hashed;
  - its period pattern misses lower-case and underscore spellings.

## Verification

- Executor's isolated copy, which had no data folder:
  - focused tests: 70 passed;
  - freeze tripwire: 1 passed;
  - `tests/test_chrono_freeze.py` and `tests/test_baseline.py`: 52 passed, 1 skipped (the baseline freeze record was not in the package).
- User's repository, after applying the reviewed diff (SHA-256 `69fe5014e308e1625b2b08625cc75a0ac4392351da15c9b748922d02d2bd0416`):
  - `test_protected_output_folders_are_refused[data/processed/v2]` failed. The entry point refused correctly, but the test's final assertion checked for a file under the real repository, and that file already existed.
  - The test was corrected in two lines to check `tmp_path` only. The test file's SHA-256 changed from `c0c4732da2524bfd4ceade4f7493a369cf72b2dc177e9b80d736ed4a642a3eef` to `2cc129b4...3d43`. The code file was unchanged.
  - After the correction: focused tests 70 passed; freeze tripwire passed; `tests/test_chrono_freeze.py` and `tests/test_baseline.py` 53 passed (the baseline tripwire ran).

## Limitations

- Path checks cannot recognise renamed or hard-linked copies of protected bytes, or names that encode a quarter differently.
- The open-time identity check narrows a path-swap race but does not remove it.
- The date guard runs after the file has been read. It is a second line of defence, not a before-I/O guard.
- No real-data ingestion has been run with this new entry point. Such a run needs its own committed prompt.

## Unexpected

- The failing test's existence check looked up file metadata at a real data path, `data/processed/v2/moj_sales_2025_q1.parquet` (a 2025-Q1 file, not a reserved quarter). The file was not opened or changed. The corrected test no longer touches repository paths.
