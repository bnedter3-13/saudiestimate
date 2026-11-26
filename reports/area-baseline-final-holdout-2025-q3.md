# Area-aware baseline: final 2025-Q3 holdout

This is the first and only evaluation of the area-aware candidate on 2025-Q3. Training and code matched the earlier area freeze before the holdout was opened. The original model is compared on exactly the same Q3 sales and the same refitted training quarters.

## Provenance and scope

- Official Ministry of Justice dataset: https://open.data.gov.sa/en/datasets/view/5948497a-d84f-45a4-944c-50c59cff9629/resources
- Official CSV and local raw file have the same SHA-256: `37388aebd1bdb7e31d80c6316867c3ba04121fb70deefd5c310aa6397b2dee5a`.
- Freeze: `reports/area-baseline-freeze.json`; training: 2024-Q4, 2025-Q1, 2025-Q2 (155,978 eligible sales).
- Q3 source rows: 48,820; dates: 2025-07-01 to 2025-09-30.
- Processed Q3 SHA-256: `bbbce30fe4acbdcdf863ab72bb4764d6b3d9dd8a281e36efb2dbe78bcd147d85`.
- Evaluation code SHA-256: `3671277a42daf356b3c9e09657795c8e9ef671fee6d0d6483480abd59d11d3e2`.

## Headline results

| Model and cohort | Sales | Coverage | MdAPE | Within ±20% | Median signed error |
|---|---:|---:|---:|---:|---:|
| Original / primary | 44,016 | 100.0% | 30.4% | 38.7% | 0.2% |
| Area-aware / primary | 44,016 | 100.0% | 28.1% | 40.9% | 0.7% |
| Original / filtered | 41,587 | 100.0% | 28.6% | 40.3% | 0.0% |
| Area-aware / filtered | 41,587 | 100.0% | 26.0% | 42.6% | 0.0% |

Area-specific lookup was used for 72.1% of primary sales; remaining sales used the unchanged fallback.

### Primary results by area band

| Area (m²) | Sales | Original MdAPE | Area-aware MdAPE |
|---|---:|---:|---:|
| <100 | 1,306 | 40.7% | 37.6% |
| 100–199 | 6,581 | 20.4% | 16.7% |
| 200–399 | 11,286 | 31.6% | 30.6% |
| 400–799 | 19,940 | 31.7% | 30.0% |
| 800–1,599 | 4,128 | 32.2% | 30.8% |
| ≥1,600 | 775 | 95.8% | 82.5% |

The primary cohort includes price outliers and bulk clusters; the filtered cohort excludes them using their recorded price and can look more favorable. MdAPE and within ±20% are computed among estimated sales; coverage counts every scoped sale.

## Interpretation

This single quarter tests the frozen candidate. Do not tune area bands on Q3 and then re-report Q3 as an untouched holdout. Data lack building type, age, condition and other property features, so this remains a coarse estimate rather than a property appraisal.
