# Holdout evaluation: frozen `area_hierarchical` on 2026-Q3

Generated once by `python -m saudiestimate.chrono_holdout`; do not edit by hand. Freeze: `freeze.json` (frozen 2026-11-20). The freeze was verified before this quarter was read. Results are reported as observed.

## Source

- Raw file SHA-256 `aa290f55c0152050050422ad2041e222b692e1e1c50a39c461ba128459a4aff1` matched the official record and the command-line value.
- Rows: 30,348 (blank 0); primary 27,785; filtered 26,460; dates 2026-07-01 – 2026-09-30.
- Processed SHA-256 `6dadb665abe7883d3f40a54be21ef188e61e5e81476d8d3d42240f5833f7cb55`.

## Headline results

| | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Within ±10% |
|---|---:|---:|---:|---:|---:|---:|
| `area_hierarchical` **(frozen model)**, primary | 27,785 | 100.0% | 31.1% | 38.8% | +4.0% | 23.1% |
| `area_hierarchical` **(frozen model)**, filtered | 26,460 | 100.0% | 29.1% | 40.3% | +2.5% | 24.2% |
| `national` (comparator), primary | 27,785 | 100.0% | 86.1% | 8.5% | +80.6% | 4.9% |
| `national` (comparator), filtered | 26,460 | 100.0% | 82.3% | 8.9% | +62.5% | 5.1% |
| `hierarchical` (comparator), primary | 27,785 | 100.0% | 33.9% | 35.3% | +4.8% | 20.2% |
| `hierarchical` (comparator), filtered | 26,460 | 100.0% | 32.2% | 36.6% | +2.9% | 21.1% |

Cluster bootstrap (3,371 districts, 1,000 replicates, seed 20261120), 95% intervals for primary MdAPE:

- `area_hierarchical`: 28.2% – 35.0%
- `national`: 79.5% – 127.5%
- `hierarchical`: 30.8% – 37.5%
- difference `area_hierarchical - national`: -94.7% – -48.4%
- difference `area_hierarchical - hierarchical`: -3.9% – -1.7%

### By region (primary, frozen model)

| Region | Sales | MdAPE | Within ±20% | Median signed error | national MdAPE | hierarchical MdAPE |
|---|---:|---:|---:|---:|---:|---:|
| منطقة مكة المكرمه | 8,549 | 21.1% | 48.4% | +4.7% | 70.7% | 25.1% |
| منطقة الشرقية | 4,245 | 27.0% | 42.3% | +0.0% | 68.6% | 31.3% |
| منطقة القصيم | 2,741 | 42.0% | 32.7% | +4.5% | 519.5% | 43.2% |
| منطقة المدينة المنوره | 2,280 | 24.3% | 45.3% | +1.3% | 71.7% | 27.4% |
| منطقة الرياض | 2,143 | 43.9% | 28.9% | +9.8% | 257.5% | 42.3% |
| منطقة عسير | 2,102 | 52.5% | 25.1% | +12.6% | 109.0% | 52.0% |
| منطقة حائل | 1,603 | 31.1% | 38.5% | +0.0% | 931.7% | 31.8% |
| منطقة جازان | 1,393 | 29.2% | 40.3% | +0.0% | 78.2% | 30.6% |
| منطقة الجوف | 930 | 65.9% | 19.6% | +64.7% | 685.8% | 65.9% |
| منطقة نجران | 530 | 65.6% | 21.5% | +0.0% | 666.7% | 68.5% |
| منطقة تبوك | 491 | 41.0% | 28.3% | +9.5% | 105.6% | 41.9% |
| منطقة الحدود الشمالية | 479 | 57.1% | 20.0% | +11.7% | 1274.5% | 58.1% |
| منطقة الباحة | 299 | 53.7% | 21.7% | +7.3% | 226.8% | 65.5% |

### By area (primary, frozen model)

| Area (m²) | Sales | MdAPE | Within ±20% | Median signed error | national MdAPE | hierarchical MdAPE |
|---|---:|---:|---:|---:|---:|---:|
| <100 | 1,172 | 26.7% | 42.9% | -5.6% | 78.0% | 29.0% |
| 100–199 | 4,119 | 17.9% | 53.7% | -3.6% | 67.9% | 22.9% |
| 200–399 | 6,978 | 35.1% | 35.9% | +2.9% | 84.1% | 36.6% |
| 400–799 | 12,266 | 34.3% | 36.2% | +6.5% | 198.1% | 37.1% |
| 800–1,599 | 2,687 | 32.0% | 37.9% | +11.1% | 195.4% | 35.9% |
| ≥1,600 | 563 | 96.2% | 17.9% | +96.2% | 324.2% | 100.0% |

### By city (primary, frozen model)

| City (≥300 sales) | Sales | MdAPE | Within ±20% | Median signed error | national MdAPE | hierarchical MdAPE |
|---|---:|---:|---:|---:|---:|---:|
| جده | 4,565 | 15.7% | 60.4% | +2.2% | 70.9% | 16.7% |
| المدينة المنورة | 1,938 | 21.8% | 48.0% | +0.6% | 64.9% | 26.1% |
| الطائف | 1,513 | 57.0% | 24.6% | +38.7% | 60.6% | 58.7% |
| مكة المكرمة | 1,411 | 20.9% | 49.0% | +0.0% | 56.7% | 25.7% |
| الدمام | 949 | 22.2% | 47.1% | +3.2% | 54.8% | 35.1% |
| بريده | 820 | 32.1% | 39.4% | +0.7% | 97.0% | 34.4% |
| الهفوف | 722 | 26.8% | 41.4% | +5.6% | 45.8% | 30.9% |
| حفر الباطن | 667 | 44.1% | 28.6% | -1.4% | 509.4% | 43.3% |
| القريات | 628 | 75.7% | 21.3% | +65.9% | 685.8% | 75.7% |
| حائل | 622 | 28.6% | 40.0% | +0.0% | 182.7% | 27.6% |
| الخبر | 590 | 18.2% | 52.9% | -7.2% | 66.1% | 22.0% |
| ابها | 526 | 37.9% | 32.7% | +1.6% | 51.3% | 40.6% |
| خميس مشيط | 493 | 42.1% | 28.0% | +16.7% | 51.5% | 45.4% |
| بقعاء | 455 | 32.4% | 38.7% | +3.7% | 1344.4% | 32.8% |
| المذنب | 452 | 60.1% | 23.5% | +35.6% | 965.1% | 60.2% |
| جيزان | 430 | 18.2% | 52.8% | +4.6% | 75.4% | 23.6% |
| الخرج | 429 | 32.6% | 31.9% | +0.4% | 114.2% | 32.3% |
| العارضه | 409 | 19.8% | 50.9% | -8.0% | 65.6% | 19.8% |
| تبوك | 395 | 39.1% | 31.4% | +13.3% | 73.5% | 40.7% |
| البدائع | 394 | 81.9% | 18.8% | +55.0% | 1364.7% | 77.1% |
| نجران | 387 | 58.5% | 24.5% | -3.3% | 448.9% | 62.3% |
| عرعر | 340 | 54.1% | 20.0% | +7.7% | 1606.2% | 57.1% |

### By fallback level (primary, frozen model)

| Level | Sales | MdAPE | Within ±20% | Median signed error |
|---|---:|---:|---:|---:|
| `district_area` | 19,839 | 23.8% | 45.2% | +3.3% |
| `city` | 5,068 | 52.2% | 22.4% | +11.1% |
| `district` | 2,875 | 50.9% | 23.9% | +3.0% |
| `region` | 3 | 62.0% | 0.0% | +51.8% |

## Identical-looking sales (diagnostic)

- Reference numbers shared with training: 0.
- Twins of a 2026-Q2 training sale: 3,068 (11.0%); twins of any training sale: 5,712 (20.6%).

| | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Within ±10% |
|---|---:|---:|---:|---:|---:|---:|
| Twin of a 2026-Q2 sale | 3,068 | 100.0% | 20.0% | 50.6% | +4.5% | 35.7% |
| Not a 2026-Q2 twin | 24,717 | 100.0% | 32.9% | 37.4% | +3.9% | 21.5% |
| Twin of any training sale | 5,712 | 100.0% | 20.0% | 50.3% | +4.2% | 34.4% |
| Not a twin of any training sale | 22,073 | 100.0% | 34.7% | 35.9% | +3.9% | 20.2% |

## Known limitations (from the freeze)

Riyadh's sales volume falls sharply across the training period, for an unknown cause. Some regions and the largest plots were weak in validation. See `freeze.md`.
