# Arms experiment arms-2023q1-2026-11-27

Governing rule: arms_rule_2026-11-24.md, amendment 1 (2026-11-26), amendment 2 (2026-11-27).

## Estimator entry point

- `chrono_experiment.CANDIDATES['area_hierarchical']`: `src/saudiestimate/chrono_experiment.py:188-191`
- `area_baseline.fit_area_model`: `src/saudiestimate/area_baseline.py:32-44`
- `area_baseline.predict_area_model`: `src/saudiestimate/area_baseline.py:47-68`

## Amendment 2 checks (recorded before metrics)

- (i) 2023-Q1 rows whose training eligibility changes under arm a: 5389
- (ii) of these, entering scope_rows(..., "training"): 5389; not entering: 0 {"property_count != 1": 0, "price_per_m2 missing or non-positive": 0, "property_class not in HIER_RULES.classes": 0}

Evaluation rows: 218287 in 5880 districts. Bootstrap: seeds [20261124, 20261125, 20261126], 2000 replicates each, pooled.

## Results

| Arm | Changed 2023-Q1 rows | MdAPE full (%) | d full (pp) | 95% CI full | Affected n | MdAPE affected, arm (%) | MdAPE affected, A (%) | d affected (pp) | 95% CI affected | Decision |
|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|
| A | 0 | 34.64 | | | | | | | | baseline |
| a | 5389 | 34.38 | -0.262 | [-0.434, -0.022] | 71456 | 24.23 | 24.64 | -0.415 | [-0.924, 0.000] | applied |
| b | 1090 | 34.62 | -0.017 | [-0.036, 0.006] | 14765 | 40.88 | 41.26 | -0.378 | [-0.567, 0.025] | not applied |
| c | 110 | 34.64 | -0.004 | [-0.040, 0.000] | 6343 | 43.98 | 44.05 | -0.070 | [-0.074, 0.000] | applied |
| abc | 6581 | 34.38 | -0.265 | [-0.450, -0.037] | 87934 | 27.78 | 28.29 | -0.511 | [-0.933, 0.000] | information only |

Final configuration: ac, MdAPE 34.38% (reporting only).

## Unexpected

- None recorded
