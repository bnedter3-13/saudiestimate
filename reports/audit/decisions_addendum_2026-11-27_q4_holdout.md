# Decision addendum: 2026-Q4 reserved as the next evaluation quarter (2026-11-27)

This addendum supplements `reports/audit/decisions.md` item 8 and `reports/audit/decisions_addendum_2026-11-26_entrypoint.md` (commit `c4e9e4148cfeefe2a1d0fff72edeb4879ecb9be9`). The committed files and frozen code remain unchanged. When this addendum was written, no file whose name identifies 2026-Q4 existed in the `buffalo` working tree (checked by file name only, 2026-11-27), and the user states that no 2026-Q4 data had been downloaded or viewed.

## Decision

1. 2026-Q4 (transactions dated 2026-10-01 to 2026-12-31) is reserved as the next evaluation quarter. Block A item 8 records that 2025-Q2, 2025-Q3 and 2026-Q3 are consumed and that no untouched test period exists; 2026-Q4 fills that gap.
2. No 2026-Q4 row may be used for training, tuning, selection, threshold setting or exploratory analysis.
3. The final model, its rules, code and artifacts are frozen before any 2026-Q4 file is opened. 2026-Q4 is evaluated once, with results reported as observed.
4. The post-freeze entry point `src/saudiestimate/ingest_v2_run.py` refuses 2026-Q4 in the same way as 2026-Q3. Its fixed safety invariant becomes `{"2026-Q3", "2026-Q4"}`, evaluated at call time together with `V2_RESERVED_HOLDOUTS`.

## Source file

- The quarter ends on 2026-12-31. A file published before then, or a monthly or partial update, is not the complete 2026-Q4 file. It is not the evaluation file, and it stays sealed under item 2.
- The SHA-256 of the evaluation file is recorded only after the quarter has ended and the complete official file has been identified. Computing the hash reads the file's bytes but does not parse or interpret its rows, and no row is displayed. The hash is committed before the evaluation run.
- No publication date for the complete file is assumed. The Ministry of Justice describes the registered real-estate transactions dataset as updated monthly; no confirmed date for a complete 2026-Q4 file was found.

## Unexpected

- The project relies on file names to identify a quarter. A monthly or partial update may carry a name that does not state a quarter. The entry point's exact `MOJ-Sales-YYYY-QN.csv` name rule refuses such names before input/output. A mislabelled file whose name states another quarter cannot be detected by name alone.
