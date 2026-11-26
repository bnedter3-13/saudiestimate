# Holdout record: 2025-Q2 (mislabeled file, then final evaluation)

Hand-written record of the two file attempts on 2026-11-19. The first attempt stopped before evaluation because the supplied file contained 2024-Q2 sales. The final evaluation used a different file with 2025-Q2 dates; see the final section below.

## Steps, in order

1. **Freeze verified before Q2 was opened.** `verify_freeze(reports/baseline-freeze.json)` passed. Code checksums, `BaselineRules`, `Thresholds`, flag policy, raw and processed training files (2024-Q4, 2025-Q1), and the refitted lookup table (1,421 district, 141 city, 13 region, 1 national groups) all matched the freeze of 2026-11-19.
2. **Checksum recorded** at 2026-11-19T02:17:40Z:
   - Source: `/Users/bk/saudiestimate/data/raw/MOJ-Sales-2025-Q2.csv`, 6,239,510 bytes, modified 2026-10-27 21:35.
   - SHA-256: `8f9a072f5e20e14feab43fb3e4e6fc9a7490f24efce9798512329181b037c3f0`
3. **Ingested with the frozen code**, using `python -m saudiestimate.ingest --file MOJ-Sales-2025-Q2.csv --source … --sha256 8f9a07…c3f0 --final-holdout`. The format parsed without errors: the same ten-column header, UTF-8 BOM and CRLF line endings. Unlike the other quarters, it has no trailing blank row. The processed file's SHA-256 is `b289806bd558688390d41e5fca14faf5fc0dbb460cf240af6fb3fedf5616b872`. (The generated `ingest-summary-2025-q2.md` says "matches the audit". It only matches the checksum supplied on the command line; this file was never audited.)
4. **Stopped.** All 47,518 rows have `flag_date_outside_period`, so 0 rows are training- or evaluation-eligible. The holdout run (`baseline holdout --eval 2025-Q2`) was **not** executed, and no estimates or errors were computed on this file.

## Why the file is not 2025-Q2

Only dates and reference numbers were checked. Prices were not looked at for this diagnosis.

| Check | Result |
|---|---|
| Gregorian dates | 2024-04-01 to 2024-06-30 (Apr 12,895 · May 20,454 · Jun 14,169) |
| Hijri dates | 1445/09/22 to 1445/12/24, consistent with 2024, not 2025 |
| Reference numbers | 21,756,950 to 24,280,007, below the 2024-Q4 range (24.2M to 27.0M) and the 2025-Q1 range (24.9M to 28.7M) |
| Overlap with `MOJ-Sales-2024-Q2.csv` | 47,211 of 47,518 reference numbers (99.4%) also appear in the 2024-Q2 file (48,271 rows) |
| Overlap with the training quarters | 0 shared reference numbers |

The file is a second, slightly different export of **2024-Q2** sales saved under the 2025-Q2 name. Its sales come before the training period, so it could not be a forward holdout even if its dates were accepted. The baseline's chronology check would also have refused it, because training ends 2025-03-31.

## Status after the first attempt

- No model output was produced on this file, and the frozen rules, code and freeze record were not changed.
- Only ingestion-level counts of this file were seen. These are in `reports/ingest-summary-2025-q2.md` and are 2024-Q2 data in any case. The real 2025-Q2 quarter remains unseen and is still usable as the holdout.

## Leftovers after the first attempt (subsequently preserved or replaced)

- `data/raw/MOJ-Sales-2025-Q2.csv`: a copy of the mislabeled file. Ingestion never overwrites an existing raw file, so remove this copy before ingesting a correct 2025-Q2 file.
- `data/processed/moj_sales_2025_q2.parquet` and `.summary.json`.
- `reports/ingest-summary-2025-q2.md`: tracked, and describes the mislabeled file.

## Correct file and final evaluation

1. The user downloaded `Transactions sale for real estate CSV.csv` from the Saudi Open Data Platform page titled "الصفقات العقارية 2025 الربع الثاني" (Ministry of Justice). The downloaded file is 5,653,283 bytes with SHA-256 `de0d53a171a05f4af6a15817df15b3239e1f5d337fedf44c80af76d2ff828b97`. It has the same ten-column header as the training data. All 42,518 rows are dated 2025-04-01 through 2025-06-30; none are outside the named quarter.
2. The previously ingested, mislabeled raw and processed files were moved to `data/quarantine/mislabeled-2025-q2-contains-2024-q2/`. Its ingestion summary was preserved as `reports/ingest-summary-2025-q2-mislabeled-2024-q2.md`. No frozen code or training input changed.
3. `verify_freeze` passed before the correct file was ingested. Ingestion copied the downloaded CSV to `data/raw/MOJ-Sales-2025-Q2.csv` after checking the supplied SHA-256. It produced 38,282 primary evaluation-eligible rows and 37,130 filtered rows. Processed Parquet SHA-256: `7cf7c8ee451c4b0d6170276db549509eadea05d8935bf9e8b3ee372ae362d18f`.
4. The one-time `baseline holdout --eval 2025-Q2` run passed its internal freeze verification and chronology check. The final results are in `reports/baseline-final-holdout-2025-q2.md`: primary coverage 100.0%, MdAPE 28.4%, within ±20% 39.6%, median signed error -2.4%. Filtered MdAPE is 27.6%.

The generated `reports/ingest-summary-2025-q2.md` says the SHA-256 "matches the audit" because that is fixed wording in the frozen ingestion code. For this file, it means only that the SHA-256 matched the value supplied on the command line. No independent audit of 2025-Q2 was performed before evaluation.
