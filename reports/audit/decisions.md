# Decisions

## Block A — 2026-11-26

1. Date parsing verified for all 26 quarters; 13 NaT rows = trailing blank
   lines, already excluded.
   - Count: `data/audit/paste_batch_2026-11-22.md`, item 1 (lines 48-77; NaT column sums to 13); SHA-256 `a8ffffd63fe2376b1fa1a15bcb4905c96176b08b02f5232a919ec10112968707`.
   - `flag_blank_row = True` on all 13: `reports/diagnostics/eligibility_2023q1_2026-11-24.md`, item 6 (lines 325-343; `is_training_eligible = False` on all 13); SHA-256 `d6ad2210d596288b763e2e60cf2a02b7d1931fbead135a1a9398a258cb00ac3a`.

2. reference_id. Check run on 2026-11-26 over the 26 processed v2 files
   `data/processed/v2/moj_sales_2020_q1.parquet` … `moj_sales_2026_q2.parquet`
   (no 2026-Q3 file), with null and empty-string values excluded:
   - Within each quarter: 0 non-empty reference_id values occur more than once (all 26 quarters).
   - Across quarters: 0 non-empty reference_id values occur in more than one quarter.
   - `sum(flag_duplicate_reference)`: 0 in every quarter.
   - Excluded: 13 rows with an empty-string reference_id (one in each of 13 quarters) and 0 null rows; all 13 have `flag_blank_row = True` and are the source lines listed in `eligibility_2023q1_2026-11-24.md` item 6.
   - Per-quarter table, file SHA-256 values and code: `reports/diagnostics/record_keeping_2026-11-26_run.md`, Part 4.
   reference_id is a transaction reference, not a deed number: the raw header is "الرقم المرجعي للصفقة" (`reports/diagnostics/preblockA_evidence_addendum_2026-11-24.md:9`). The check shows uniqueness of non-empty values in these 26 files only.

3. 2025-Q2 is present in the source (42,518 rows; `data/audit/paste_batch_2026-11-22.md:73`); 26 quarters
   2020-Q1 -> 2026-Q2 plus sealed 2026-Q3 = 27.

4. Bulk detection: "The active mechanism is flag_bulk_cluster. The fallback
   (plan key + 14-day window) is a design that was neither implemented nor
   adopted; this is a recorded, justified omission. The trigger for
   revisiting the repeat key was gap (c). The window question is recorded
   now as an open question for GP2."

5. 2023-Q1 root cause:
   - 5,424 apartments labeled agricultural (C1 evidence): `reports/diagnostics/q1_corrections_sim_2026-11-24.md:250` (شقة × agricultural, 5,424 rows) and `:259` (C1 PASS, ratio 0.932098); SHA-256 `79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a`.
   - 10,000 price pattern (hypothesis, mechanism unconfirmed): `reports/diagnostics/preblockA_evidence_2026-11-24.md:282` (2023-Q1: 1,408 rows at 10,000; 0 rows in the bins below); SHA-256 `92b0e284c9e49051045d85dae557c2ae6acfc994a232c77fabcf9f89f100399a`.
   - Repeat key widened by extra_fields (110 rows): `reports/diagnostics/q1_corrections_sim_2026-11-24.md:232` (2023-Q1 bulk-flag changes = 110).

6. Decision rule: `reports/audit/arms_rule_2026-11-24.md` (commit 11ea6d01, given by the user; not verified in this run; SHA-256 `4785b8b308f2519e1dbbff83a0591f2999e324afef56a84cec0bfcb98ae2e3d8`) AND the Part 1 amendment `reports/audit/arms_rule_amendment_2026-11-26.md` (SHA-256 `cc86fdd04668cb591a07ba8df6874363a404d2138127ff945f078339a59bab60`; commit 6882296e2eb766532a736b71626948f87b12acd0, 2026-11-26T19:24:53+03:00; verified with `git log` on the original Buffalo repository).
   Amendment item 9, verbatim:
   "9. Asymmetry justification: (a) and (c) rest on independent direct evidence
   (C1 area profile; 110-row group check; zero change in 2023-Q2 and
   2023-Q3), so the arms act only as a harm guard. (b) rests on a hypothesis
   with unconfirmed mechanism, so it must show improvement to be applied."
   Pre-declared expectation, verbatim:
   "Pre-declared expectation (recorded before any result): (a) and (c) are the
   more likely to be applied; (b) is less likely because its evidence is a
   hypothesis."

7. Pre-registration of C1-C3 not demonstrable from repository history; from
   now on every prompt is committed before its run (first applied: this
   prompt, `reports/diagnostics/prompts/record_keeping_2026-11-26.md`, committed by the user before this run; Step 0 commit
   75d8fe79380c84055ee3a4ed152ff06faea65f02, 2026-11-26T00:01:38+03:00, verified by read-only `git log -1 --format=%H%n%cI%n%s` on the original Buffalo repository on 2026-11-26).

8. Holdout ledger: `reports/diagnostics/holdout_ledger_2026-11-24.md` (commit a5e7407c, given by the user; not verified in this run; SHA-256 `1d85e03cb81df9eb1b704047a97bff597e9841bd068e240d1d3e79a6d6998afe`) and the Part 2 addendum `reports/diagnostics/ledger_and_evidence_addendum_2026-11-26.md` (SHA-256 `866b79ef5721cf45613eeeb58cf02e61978f0531c1f47b8a56ca1ad7a721349b`).
   2025-Q2, 2025-Q3, 2026-Q3 are consumed; no untouched test period
   currently exists.

9. Holdout source: `src/saudiestimate/config.py:35` is a stale value:
   ```
   HOLDOUT_PERIODS = ["2025-Q2"]
   ```
   Decision: the single protection source is V2_RESERVED_HOLDOUTS
   (`src/saudiestimate/ingest_v2.py:52`). The fix, with a test proving
   2025-Q2 is trainable and 2026-Q3 is blocked, is done in a later commit
   after Block A. Only the final test period remains open.

   This decision interacts with two recorded facts:
   `src/saudiestimate/ingest_v2.py:50-51` states `config.py` must remain
   unchanged because its hash is part of the 2025-Q2/Q3 freezes, and
   `tests/test_baseline.py:193` asserts `"2025-Q2"` is in
   `config.HOLDOUT_PERIODS`. Therefore the later fix commit updates
   `tests/test_baseline.py:193` in the same commit, and the hashes recorded
   in the freeze manifests refer to the state at freeze time and are not
   invalidated retroactively; a dated addendum records the fix date.

### Notes

- Historical code kept as-is (area_freeze.py, chrono_experiment.py are
  records, not edited).
- Naming: *_raw = raw field in the repeat key, *_ar = processed output
  column; exception: reported_price_per_m2_raw maps to itself.
- Seeds: "The three-seed rule was agreed in chat before any result; the
  amendment moves it into registered text and does not cancel it."
- Naming distinction: arms evaluation rows (2024-Q1..Q4,
  is_evaluation_eligible) are not VALIDATION_PERIOD in chrono_experiment.py
  (2026-Q2); each is named for its own role.

### Unexpected

- Item 9: `src/saudiestimate/ingest_v2.py:50-51`:
  ```
  # This quarter is the next untouched model holdout. Historical config.py must
  # remain unchanged because its hash is part of the 2025-Q2/Q3 freezes.
  ```
- Item 9: `tests/test_baseline.py:193` asserts `"2025-Q2" in config.HOLDOUT_PERIODS`.
- Item 9: `src/saudiestimate/ingest_v2.py:183-187` raises HoldoutError for any `HOLDOUT_PERIODS` quarter unless `allow_holdout` is set.
- Item 2: the processed file `data/processed/v2/moj_sales_2025_q2.parquet` has SHA-256 `7cf7c8ee451c4b0d6170276db549509eadea05d8935bf9e8b3ee372ae362d18f`, equal to the holdout processed file SHA-256 stated in `reports/baseline-final-holdout-2025-q2.md:5`; `moj_sales_2025_q3.parquet` has `bbbce30fe4acbdcdf863ab72bb4764d6b3d9dd8a281e36efb2dbe78bcd147d85`, equal to `reports/area-baseline-final-holdout-2025-q3.md:11`.
- Item 6: the original rule (`arms_rule_2026-11-24.md:6`) says "paired difference vs A"; amendment item 1 defines a difference of medians, not a median of paired differences.
