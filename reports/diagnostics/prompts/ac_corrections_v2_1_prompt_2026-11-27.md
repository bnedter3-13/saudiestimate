# SaudiEstimate - apply 2023-Q1 corrections a + c as processed version v2.1 (prompt, 2026-11-27)

Precondition: the user commits this prompt before Phase 1 starts. The user owns all commits; the executor does not stage or commit. Phase 2 (real data) starts only after the Phase 1 code is committed and reviewed.

## Governing documents (read first; do not edit)

- `reports/audit/decisions_addendum_2026-11-27_arms_results.md` (commit e035514; SHA-256 `b6a8d36933ab37215eab3842c0a60d59088d2ab5bcd132031d8d81f2f555cac9`). It records a applied, b not applied, c applied, final configuration ac.
- `reports/audit/arms_rule_amendment2_2026-11-27.md` (commit fe67ed2f; SHA-256 `17571c13d6374a74affff8960c3d265a46b377a359142b3759703f87e2bed64f`). It defines a as two changes together.
- `reports/diagnostics/q1_corrections_sim_2026-11-24.md` (SHA-256 `79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a`). Selectors, and the repeat key without extra fields.
- `src/saudiestimate/arms_2023q1.py` (commit 3ba85ea; SHA-256 `9b33abf6ed4bb98d2d44af4f1e0d177f189b0d70a0ff765f4f805762cd97c755`). This is the tested implementation of the selectors and overrides.
- `reports/experiments/arms-2023q1-2026-11-27/results.json` (commit 8f15b77). Changed-row counts under a (5,389) and c (110).
- `src/saudiestimate/ingest_v2.py` (frozen) and `src/saudiestimate/ingest_v2_run.py` (post-freeze entry point; reserved-quarter guard).

Where these documents and this prompt differ, the documents win; report the difference under Unexpected and stop.

## Fixed constraints

- Do not modify any existing file, in particular `ingest_v2.py`, `ingest_v2_run.py`, `config.py`, `arms_2023q1.py`, any freeze or manifest, and any test.
- Do not write to, rename or delete anything in the raw data folder or `data/processed/v2/`. v2 stays the record of the frozen pipeline.
- Corrected outputs go to a new folder: `data/processed/v2_1/` for data and `reports/ingest-v2_1/` for reports. Refuse if either exists; never overwrite.
- b is excluded: `flag_price_at_floor` and the 5,000 floor are unchanged.
- No model is fitted, no freeze is changed, and no evaluation is run. Moving consumers from v2 to v2.1 is a separate decision.
- Reserved quarters are `ingest_v2_run.reserved_quarters()`, which always contains 2026-Q3 and 2026-Q4. No file whose name or path names a reserved quarter is opened, hashed or listed by content, and no `holdout` folder is entered.

## Definitions

### a (2023-Q1 only)

- Selector, as in the simulation and `arms_2023q1.selectors`: `property_type_ar == "شقة"` and `property_class == "agricultural"`, on the frozen ingest output of `MOJ-Sales-2023-Q1.csv`.
- Both changes are required (amendment 2):
  - (i) the rows are in scope when eligibility is recomputed;
  - (ii) `property_class = "residential"`.
- `property_class_ar` keeps the published label "زراعي". No column is added; the number of corrected rows is recorded in `MANIFEST.json`.
- Training cohort only, as tested in the arms experiment, where the evaluation rows were identical across arms. `is_training_eligible` and `training_exclusion_reasons` are recomputed with the frozen `FLAGS`/`COHORTS`; rows with other exclusion reasons stay excluded. `is_evaluation_eligible` and `evaluation_exclusion_reasons` stay exactly as in v2.

### c (quarters with extra source fields)

- Repeat key: `RAW_FIELDS` without `reference_id`, without the extra fields. This is `raw_and_bulk` in the simulation report.
- From the raw file aligned by `source_line`, recompute three columns exactly as the frozen code does (`ingest_v2.py:391-398`), with only the key changed. `live = ~flag_blank_row`:
  - `repeat_group_size` = group size over the key, `.where(live, 0)`, as int64. It is 0 on non-live rows;
  - `flag_repeated_row = live & (repeat_group_size >= 2)`;
  - `flag_bulk_cluster = live & (repeat_group_size >= Thresholds().bulk_cluster_min_rows)`.
- Both cohorts' eligibility and reasons are recomputed with the frozen `FLAGS`/`COHORTS`. `flag_bulk_cluster` excludes training only, so a change in evaluation eligibility from c is Unexpected; stop.
- Alignment guard (as in `arms_2023q1.raw_and_bulk`): the raw rows align with the v2 rows by `source_line`, and the current-key `repeat_group_size` recomputed from raw equals the v2 value on every row. Stop otherwise.

## Phase 1 - code and synthetic tests (isolated copy, no `data` folder)

1. Add `src/saudiestimate/ingest_v2_1.py` and `tests/test_ingest_v2_1.py`. Reuse the helpers in `ingest_v2` (`read_raw_rows`, `ingest_csv`, `FLAGS`, `COHORTS`, `Thresholds`, `SPECIAL_COLUMNS`, `EXTRA_OUTPUT_COLUMNS`) and in `ingest_v2_run` (`reserved_quarters`, `quarters_in`, `resolve_checked`, `check_row_dates`, `check_output_dir`). Do not copy and edit their code.
2. Recompute check: with no correction applied, the module's eligibility recomputation must reproduce the v2 columns exactly. This is the baseline guard on every quarter it touches.
3. Quarter scope, decided by evidence, not assumed:
   - (e1) Code evidence: c can change rows only in quarters whose `SPECIAL_COLUMNS` layout has extra fields (2023-Q1, 2023-Q2, 2023-Q3). For every other quarter the key with and without extra fields is the same list, and a test proves it.
   - (e2) Data evidence, in Phase 2: for 2023-Q1, 2023-Q2 and 2023-Q3, compare v2 and v2.1 row by row, keyed by `source_file` + `source_line`, over every column. Equal counts before and after are not evidence. List every changed row's column set.
   - (e3) a is applied to 2023-Q1 only. For 2023-Q2 and 2023-Q3, count rows matching the a selector read-only and report the count. If it is not zero, do not apply a there; record it under Unexpected for a separate decision.
4. Output construction for the 26 quarters 2020-Q1..2026-Q2:
   - Inherited quarters (no changed row in (e2), and every quarter outside (e1)): both the Parquet file and its `summary.json` are copied byte for byte into `v2_1/`, with SHA-256 checked before and after. Both hashes are recorded.
   - Corrected quarters: a new Parquet file with exactly the v2 columns, in the v2 order and with the v2 dtypes; no column is added or removed. Also a new `summary.json` with:
     - `"version": "v2.1"`;
     - `"corrections"`: the corrections applied to that quarter;
     - `"v2_parquet_sha256"` and `"v2_summary_sha256"` (the v2 files it replaces);
     - `source_sha256`.
   - `v2_1/MANIFEST.json`, one entry per quarter:
     - `copied` or `corrected`;
     - v2 and v2.1 SHA-256 of both the Parquet and the summary file;
     - rows corrected by a, rows changed by c, and eligibility transitions.
   - A byte-identical copy of `MANIFEST.json` is written to `reports/ingest-v2_1/MANIFEST.json`, because the data folder is not committed.
   - Writing and publishing (two folders, so publishing is not one atomic step):
     - Run id: each run creates a random run id. Every output is first written into two private staging folders next to the targets, on the same file system:
       - `data/processed/.v2_1-staging-<run_id>/`;
       - `reports/.ingest-v2_1-staging-<run_id>/`.

       Each staging folder holds a `RUN_ID` file, and `MANIFEST.json` records the run id.
     - Publishing starts only after every check in items 5-9 has passed. Order:
       - (P1) rename the data staging folder to `data/processed/v2_1/`;
       - (P2) rename the reports staging folder to `reports/ingest-v2_1/`.
     - No replacement:
       - immediately before each rename, the target must not exist, checked with `lstat`; an existing target, even an empty folder, is refused;
       - the remaining check-then-rename race is recorded as a limit, as in `ingest_v2_run`.
     - Failure handling:
       - before P1, the staging folders are removed and nothing is published;
       - if P2 fails, P1 is rolled back: `data/processed/v2_1/` is renamed back to its staging name, then both staging folders are removed;
       - if the rollback itself fails, the run stops with an "incomplete publish" error that names the folders left behind, and removes nothing else.
     - Detecting an incomplete publish after a sudden interruption (power loss or a killed process, where no cleanup runs):
       - at the start of every run, before any input is opened, the module refuses with an "incomplete publish" error if any of these holds:
         - a staging folder matching either prefix exists;
         - exactly one of the two targets exists;
         - both targets exist but their `RUN_ID` files or manifests differ.
       - The module never deletes a target in that state; the user inspects and removes it.
       - A read-only `--verify-published` mode reports `complete` only when all of these hold:
         - both targets exist and no staging folder exists;
         - the two `RUN_ID` files match, and the two `MANIFEST.json` files are byte-identical;
         - every file the manifest lists for `data/processed/v2_1/` (Parquet and `summary.json` for all 26 quarters) exists as a regular file;
         - each such file's SHA-256 equals its manifest value;
         - the folder holds no file the manifest does not list, other than `RUN_ID` and `MANIFEST.json`.

         Any missing, extra or mismatched file is reported by name, with the result `incomplete`.
5. Guards before any file is opened:
   - Path components and file names are checked with `quarters_in` against `reserved_quarters()`.
   - Only names of the form `moj_sales_YYYY_qN.*` and `MOJ-Sales-YYYY-QN.csv` for the 26 quarters are accepted, by explicit name.
   - Every input is a regular file, checked with `lstat` before opening.
   - Output folders pass `check_output_dir` and must not exist.
6. Guards before parsing:
   - Each v2 Parquet file's SHA-256 equals the `record_keeping_2026-11-26_run.md` Part 4 value.
   - Each raw file used for c or a (2023-Q1, Q2, Q3) has a SHA-256 equal to `source_sha256` in its v2 summary.
7. Guards after reading:
   - Every one of the 26 v2 Parquet files is read after its hash check and before publishing, including the quarters that will be copied byte for byte. Columns read: `flag_blank_row`, `transaction_date`, `source_file`, `flag_date_outside_period`. On each file:
     - `check_row_dates` runs, so no non-blank row may be dated inside a reserved quarter;
     - every non-blank row with a date must lie in the file's own quarter unless `flag_date_outside_period` is True.
   - `check_row_dates` also runs on every frame produced for v2.1.
   - `flag_date_outside_period` and `transaction_date` in v2.1 equal v2 on every row.
   - Stop on any difference.
8. Measured counts, never derived. In Phase 2 they are computed on the real files and written to the report:
   - per quarter and per correction (a alone, c alone, a + c together): rows whose value changed in each changed column, and training/evaluation eligibility transitions (False->True, True->False);
   - consistency with the arms run: the training-eligibility changes under a alone must equal 5,389 and under c alone must equal 110 (results.json, commit 8f15b77). Stop otherwise;
   - the a + c count is measured and reported as observed, with no expected value;
   - 2023-Q1 under a + c is compared row by row, keyed by `source_line`, with the committed arms code (commit 3ba85ea) on the same verified inputs. `is_training_eligible` and `property_class` must be identical on every row; stop otherwise. The reference is computed as follows:
     - `d` = the v2 2023-Q1 frame;
     - `raw = ingest_v2.read_raw_rows(<verified MOJ-Sales-2023-Q1.csv>)`;
     - `bulk = arms_2023q1.raw_and_bulk(raw, d)[2]`;
     - `ref = arms_2023q1.apply_arm(d, "ac", arms_2023q1.selectors(d, bulk))[0]`.
   - 2023-Q1 eligible rows and median price per m2 of eligible rows: v2 vs v2.1.
9. Unchanged-column guard: for every corrected quarter, every column outside the defined change set is identical to v2 on every row; stop otherwise. The change set is `property_class`, `repeat_group_size`, `flag_repeated_row`, `flag_bulk_cluster`, `is_training_eligible` and `training_exclusion_reasons`. The evaluation columns are outside it: `is_evaluation_eligible` and `evaluation_exclusion_reasons` must equal v2 on every row.
10. Tests use synthetic temporary data only (raw CSVs ingested with the frozen `ingest_csv`). They prove:
    - reserved quarters (2026-Q3, 2026-Q4, in every spelling `quarters_in` recognises) are refused before any file is opened or hashed, both as a file name and as a path component;
    - a `holdout` folder is refused;
    - an unexpected or symbolic-link input is refused before opening;
    - a hash mismatch stops before parsing;
    - the date guard stops after reading on a row dated inside a reserved quarter, including in an inherited quarter (one that would be copied byte for byte) containing a row dated in 2026-Q3 or 2026-Q4; nothing is published;
    - the recompute check reproduces ingest output exactly;
    - a needs both changes, a touches 2023-Q1 only, and a never changes evaluation eligibility or adds a column;
    - c changes only quarters with extra fields, and only the three repeat columns plus training eligibility and reasons;
    - c reproduces the frozen semantics: `repeat_group_size` is 0 and both flags are False on blank rows;
    - c never changes evaluation eligibility;
    - corrected files have exactly the v2 columns, order and dtypes;
    - a + c in 2023-Q1 matches `arms_2023q1.apply_arm(..., "ac", ...)` row by row, and a deliberate mismatch stops;
    - an a selector match in a synthetic 2023-Q2 is reported and not applied;
    - the unchanged-column guard and the arms-count guard stop on a mismatch;
    - inherited quarters have both files copied byte for byte, with both hashes in the manifest, and the reports copy of `MANIFEST.json` is byte-identical;
    - a failure injected after some outputs are written leaves no published folder and no staging folder, and a second run succeeds;
    - a failure injected in P2 rolls back P1: no target and no staging folder remain, and a second run succeeds;
    - an existing target, including an empty folder, is refused at P1 and at P2 without being replaced;
    - each simulated crash state is refused at the start of the next run with "incomplete publish", before any input is opened:
      - a leftover staging folder;
      - only the data target present;
      - only the reports target present;
      - both targets present with different `RUN_ID` files;
    - `--verify-published` reports `complete` only for a consistent pair, and reports `incomplete` with the file name when a listed file is missing, when a file's bytes differ from its manifest SHA-256, or when an unlisted file is present;
    - the date check on the 26 v2 files reads `flag_date_outside_period`: a row dated outside its file's quarter passes when it is flagged, and stops the run when it is not flagged;
    - existing output folders are refused and v2 files are never written.
11. Run the new tests, `tests/test_chrono_freeze.py::test_repository_freeze_matches_current_code`, `tests/test_ingest_v2_run.py` and `tests/test_arms_2023q1.py`. Name the test files explicitly.
12. Report:
    - new files with SHA-256, the diff, byte scan, exact test commands and results;
    - Unexpected;
    - a proposed commit message ending with "Byte scan: ...".

    Then stop.

## Phase 2 - run on real data (after the Phase 1 code is committed and reviewed)

- The user runs one command locally, with explicit `--raw-dir`, `--v2-dir`, `--out-dir` and `--reports-dir`. The executor provides the command and does not run it.
- Before the run, the user checks:
  - the module's SHA-256 equals the Phase 1 report value;
  - the two output folders do not exist.
- After the run:
  - every v2 file's SHA-256 is unchanged;
  - `MANIFEST.json` lists 26 quarters, and its copy in `reports/ingest-v2_1/` is byte-identical;
  - `--verify-published` reports `complete`;
  - the measured counts of item 8 are reviewed before any consumer uses v2.1.
- Commit: `reports/ingest-v2_1/` only, including the manifest copy. Data folders are not committed.
- End with Unexpected and a proposed commit message ending with "Byte scan: ...".
