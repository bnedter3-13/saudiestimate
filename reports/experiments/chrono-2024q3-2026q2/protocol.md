# Protocol: provisional chronological baseline experiment, 2024-Q3 to 2026-Q2

Written on 2026-11-20 **before** any model in this experiment was fit or scored. The run manifest records this file's SHA-256, so any later edit is detectable. This is an experiment. It does not approve pooling other historical quarters.

## Scope and data

- Quarters: 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1 (development) and 2026-Q2 (validation for this experiment). No 2023 data and no quarter before 2024-Q3.
- **2026-Q3 is never read.** The code accepts only the eight quarters above, named explicitly, and never lists directories.
- Inputs are the v2 processed Parquet files in `data/processed/v2/`. They are produced by `ingest_v2.py`, which is not modified here. Every raw CSV SHA-256 and processed Parquet SHA-256 is checked against fixed constants taken from the official-source records and the processing log. A mismatch stops the run.
- The frozen v1 pipeline (`ingest.py`, `baseline.py`, `area_baseline.py`, their freezes and reports) is used read-only. The v2 Parquet for 2024-Q4 through 2025-Q3 is byte-identical to the v1 output.

## Cohorts (unchanged from the frozen policy)

- **Training rows:** `is_training_eligible`. These are single-property residential sales with no integrity, outlier or bulk-cluster flags.
- **Primary evaluation (headline):** `is_evaluation_eligible`. These are valid single-property residential sales, including outliers and bulk clusters.
- **Filtered evaluation (secondary):** `is_training_eligible` rows of the predicted quarter.
- Commercial, agricultural and multi-property sales are out of scope.

## Chronology and leakage rules

1. A model that predicts quarter *t* is fit only on quarters strictly before *t*. The window is expanding and starts at 2024-Q3.
2. Development uses rolling-origin folds: 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4 and 2026-Q1. Each is predicted from all earlier development quarters.
3. Validation: 2026-Q2 is predicted from 2024-Q3 through 2026-Q1 (seven quarters).
4. **Features allowed:** property class, region, city and district keys, the "Other" district flag, and sale area (used for area bands and to convert price per m² to price).
5. **Not allowed as features:**
   - the target: `price_sar` and `price_per_m2`
   - fields derived from the target: `reported_price_per_m2_raw`; price and price-per-m² flags; `repeat_group_size`, `flag_repeated_row` and `flag_bulk_cluster`, because their grouping includes price
   - identifiers and ordering: `reference_id` (which increases over time), `source_file`, `source_line`
   - dates: `transaction_date`, `hijri_date` (used only to check the split)
   - fields available only in some quarters: the 2023 fields `property_type_ar`, `plan_ar`, `parcel_ar`, `source_district_ar`, `reported_price_per_m2_raw`. The code asserts that these are absent.
6. Ingestion computes the bulk and outlier flags of the predicted quarter from that quarter's own data. They are used only to define the filtered cohort and the diagnostics, never to make predictions.

## Candidate models (fixed now)

| ID | Model | Code reused unchanged |
|---|---|---|
| `national` | National median price per m² of the training rows (simple baseline) | `baseline.fit/predict` with levels `("national",)` |
| `hierarchical` | Frozen rules: district → city → region → national, at least 10 sales per group, "Other" district skipped at district level | `baseline.fit/predict` with `BaselineRules()` |
| `area_hierarchical` | District × area-band median (bands 0, 100, 200, 400, 800, 1600 m², at least 10 sales) ahead of the `hierarchical` fallback | `area_baseline.fit_area_model/predict_area_model` |

There is no tuning of bands, minimum group sizes or levels.

## Metrics and selection rule (fixed now)

- **Headline metrics:**
  - coverage
  - MdAPE: the median of |estimate ÷ actual − 1|
  - share within ±20%
  - median signed error
- Secondary: share within ±10%.
- **Selection:** the candidate with the lowest unweighted mean primary-cohort MdAPE across the six development folds. A tie within 0.1 percentage points goes to the simpler model (`national` < `hierarchical` < `area_hierarchical`). The selection is written to the results *before* the validation quarter is scored. All candidates are still reported on 2026-Q2 for comparison, but the selection does not change.
- **Uncertainty:** validation MdAPE, and the MdAPE difference between the selected model and `hierarchical`, get 95% intervals from a cluster bootstrap that resamples (region, city, district) groups (1,000 replicates, seed 20261120).
- **Breakdowns:** by region, by area band, by fallback level, and for cities with at least 300 sales. Property type is not published for these quarters, so area band is the only property grouping the data supports.

## Identical-looking sales across quarters (diagnostic)

- A **twin** is a predicted-quarter sale with the same region, city, district, class, property count, price and area as at least one training-eligible sale in (a) the immediately previous quarter and (b) any training quarter. Reference numbers must differ; overlap of reference numbers is checked separately.
- Metrics are reported separately for twins and non-twins. Price is part of the twin definition, so this is a diagnostic only and is never used to filter or predict.

## Assumptions and their expected effects

1. **Processed version:** v2 is used. For 2024-Q4 through 2025-Q3 it is byte-identical to v1, so this choice has no effect there.
2. **Thresholds:** the ingestion thresholds and flag policy were set while inspecting 2025-Q1, which is a development quarter. They are kept as they are.
3. **2026-Q2 has already been seen.** Its summary statistics were viewed during the data audits: flag rates, a residential median price per m² of 949, district continuity, and a cross-quarter identical-sale share of 8.4%. The choice of 2024-Q3 to 2026-Q2 was informed by those audits. **2026-Q2 is therefore a validation quarter for this experiment, not an untouched holdout.**
4. **Holdout status of earlier quarters:** 2025-Q2 and 2025-Q3 were earlier frozen holdouts. Here they are ordinary development quarters. `config.HOLDOUT_PERIODS` still lists 2025-Q2, so this experiment loads files through its own allowlist rather than the frozen loaders, which would refuse that quarter.
5. **Drift:** there is no time adjustment, and every training quarter has equal weight. Market drift will appear as signed error, and older quarters may pull estimates toward older price levels. A diagnostic using only the last four quarters is reported for the development folds only. It is not part of selection and is not run on 2026-Q2.
6. **Locations:** location keys are the ingestion's normalized text. Within 2024-Q3 to 2026-Q2 the audits found 90–95% district continuity. Yanbu (ينبع) first appears in 2024-Q4, and these rows fall back to coarser levels until enough history exists.
7. **Units:** SAR and m² are assumed, as before. They are unverified.
