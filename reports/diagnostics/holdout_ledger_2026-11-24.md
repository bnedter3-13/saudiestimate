# Holdout and test period ledger

Sources: code, Git history, and committed reports. No 2026-Q3 data file was opened. The 2026-Q3 result below is a citation to an existing committed report, not a recalculation.

## Designations and subsequent use

| Period | Where designated (file:line; commit/date) | Evaluation evidence (committed reports) | Later training evidence (file:line; commit/date) |
| --- | --- | --- | --- |
| 2025-Q2 | `src/saudiestimate/config.py:35`, `HOLDOUT_PERIODS`; earliest tracked evidence: 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2) | Original holdout evaluation report: UNAVAILABLE in committed reports. Later chronological development-fold evaluation: `reports/experiments/chrono-2024q3-2026q2/report.md:48`, area_hierarchical MdAPE 25.7%; 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). | Yes: `reports/experiments/chrono-2024q3-2026q2/report.md:49` trains the 2025-Q3 fold on 2025-Q2; `src/saudiestimate/chrono_experiment.py:38` includes 2025-Q2 in development periods; `reports/freezes/chrono-area-2024q3-2026q2/freeze.md:24` includes 37,130 eligible rows. Tracked at 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). The older `src/saudiestimate/area_freeze.py:22` also lists 2025-Q2 in training, but that file is untracked (commit/date UNAVAILABLE). |
| 2025-Q3 | `src/saudiestimate/area_freeze.py:23`, `NEXT_HOLDOUT`; commit/date UNAVAILABLE because this code file is untracked. Later `src/saudiestimate/chrono_experiment.py:38` lists 2025-Q3 as a development period; 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). | Original area holdout evaluation report: UNAVAILABLE in committed reports. Later chronological development-fold evaluation: `reports/experiments/chrono-2024q3-2026q2/report.md:49`, area_hierarchical MdAPE 27.1%; 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). | Yes: `reports/experiments/chrono-2024q3-2026q2/report.md:50` trains the 2025-Q4 fold on 2025-Q3; `src/saudiestimate/chrono_experiment.py:38` includes 2025-Q3 in development periods; `reports/freezes/chrono-area-2024q3-2026q2/freeze.md:25` includes 41,587 eligible rows. Tracked at 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). |
| 2026-Q3 | `src/saudiestimate/chrono_experiment.py:41`, `RESERVED_HOLDOUT`; `src/saudiestimate/ingest_v2.py:52`, `V2_RESERVED_HOLDOUTS`; `src/saudiestimate/chrono_freeze.py:41`, `HOLDOUT_PERIOD`. Earliest tracked evidence: 47c3f80e286851b98f6742bc72f2643a81aa76ca \| 2026-11-20T23:05:46+03:00 \| Freeze area_hierarchical chronological baseline (2024-Q3 to 2026-Q2). | Yes: `reports/freezes/chrono-area-2024q3-2026q2/holdout-2026-q3.md:12-18`, frozen area_hierarchical primary MdAPE 31.1% on 27,785 sales; b2b12c7658c4da71b410e61959eae4efda30c4b2 \| 2026-11-21T15:06:32+03:00 \| Record one-time 2026-Q3 holdout result for frozen area_hierarchical. | No later training use established in committed code/reports. `src/saudiestimate/chrono_experiment.py:38-41` excludes 2026-Q3 from development/validation; `reports/freezes/chrono-area-2024q3-2026q2/freeze.md:97-109` records one-time holdout plan. |

## Tracked holdout-named report files

| Tracked path | Commit/date |
| --- | --- |
| reports/freezes/chrono-area-2024q3-2026q2/holdout-2026-q3.claim.json | b2b12c7658c4da71b410e61959eae4efda30c4b2 \| 2026-11-21T15:06:32+03:00 \| Record one-time 2026-Q3 holdout result for frozen area_hierarchical |
| reports/freezes/chrono-area-2024q3-2026q2/holdout-2026-q3.json | b2b12c7658c4da71b410e61959eae4efda30c4b2 \| 2026-11-21T15:06:32+03:00 \| Record one-time 2026-Q3 holdout result for frozen area_hierarchical |
| reports/freezes/chrono-area-2024q3-2026q2/holdout-2026-q3.md | b2b12c7658c4da71b410e61959eae4efda30c4b2 \| 2026-11-21T15:06:32+03:00 \| Record one-time 2026-Q3 holdout result for frozen area_hierarchical |

## Modules reading holdout constants

The table records textual references in project Python modules. "Current pipeline" indicates code lineage, not proof of a deployed runtime. Untracked files have no verifiable repository commit/date.

| Module | Constant references (name:line) | Tracked | Pipeline status |
| --- | --- | --- | --- |
| src/saudiestimate/area_freeze.py | NEXT_HOLDOUT:23, NEXT_HOLDOUT:90, NEXT_HOLDOUT:143 | no | historical area baseline path; files untracked in this branch |
| src/saudiestimate/area_holdout.py | NEXT_HOLDOUT:14, NEXT_HOLDOUT:57 | no | historical area baseline path; files untracked in this branch |
| src/saudiestimate/baseline.py | HOLDOUT_PERIODS:41, HOLDOUT_PERIODS:486, HOLDOUT_PERIODS:550 | yes | legacy baseline path; runtime use in a current deployment not established |
| src/saudiestimate/chrono_experiment.py | RESERVED_HOLDOUT:41, RESERVED_HOLDOUT:104, RESERVED_HOLDOUT:333, RESERVED_HOLDOUT:481 | yes | v2 / chronological code; holdout runner already used for the one-time 2026-Q3 report |
| src/saudiestimate/chrono_freeze.py | RESERVED_HOLDOUT:41, HOLDOUT_PERIOD:41, HOLDOUT_PERIOD:144, HOLDOUT_PERIOD:167, HOLDOUT_PERIOD:218 | yes | v2 / chronological code; holdout runner already used for the one-time 2026-Q3 report |
| src/saudiestimate/chrono_holdout.py | HOLDOUT_PERIOD:39, V2_RESERVED_HOLDOUTS:61, V2_RESERVED_HOLDOUTS:62, HOLDOUT_PERIOD:62, V2_RESERVED_HOLDOUTS:66, HOLDOUT_PERIOD:115, HOLDOUT_PERIOD:171, HOLDOUT_PERIOD:180, HOLDOUT_PERIOD:189, HOLDOUT_PERIOD:201, HOLDOUT_PERIOD:203, HOLDOUT_PERIOD:206, HOLDOUT_PERIOD:210, HOLDOUT_PERIOD:226 | yes | v2 / chronological code; holdout runner already used for the one-time 2026-Q3 report |
| src/saudiestimate/config.py | HOLDOUT_PERIODS:35 | yes | configuration / shared constant source |
| src/saudiestimate/ingest.py | HOLDOUT_PERIODS:35, HOLDOUT_PERIODS:134, HOLDOUT_PERIODS:136, HOLDOUT_PERIODS:461 | yes | legacy baseline path; runtime use in a current deployment not established |
| src/saudiestimate/ingest_v2.py | HOLDOUT_PERIODS:39, V2_RESERVED_HOLDOUTS:52, V2_RESERVED_HOLDOUTS:179, HOLDOUT_PERIODS:183, HOLDOUT_PERIODS:185, V2_RESERVED_HOLDOUTS:315, HOLDOUT_PERIODS:543 | yes | v2 / chronological code; holdout runner already used for the one-time 2026-Q3 report |

## Evidence limits

- The 2025-Q2 original baseline holdout report and the 2025-Q3 area holdout report are present only as untracked local files in this branch; their results, commit hashes, and dates are not used as committed evidence here.
- `area_freeze.py` and `area_holdout.py` are untracked in this branch. Their code names the 2025-Q3 holdout, but Git cannot establish when that designation was made.
- The 2025-Q2 and 2025-Q3 MdAPE values above are later chronological development-fold results, not the original one-time holdout results.
- The 2026-Q2 period is labeled validation in the committed chronological experiment (`reports/experiments/chrono-2024q3-2026q2/report.md:5,18`), not an untouched holdout.
