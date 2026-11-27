Addendum to reports/audit/decisions.md (Block A, item 6). Drafted 2026-11-27, after the single arms run. To be committed by the user; commit hash UNAVAILABLE at writing time.

1. Sources.
   - Script and tests: commit 3ba85ea, "Add 2023-Q1 arms script and synthetic tests (Phase 1; no real data read)".
     - src/saudiestimate/arms_2023q1.py SHA-256 9b33abf6ed4bb98d2d44af4f1e0d177f189b0d70a0ff765f4f805762cd97c755.
     - tests/test_arms_2023q1.py SHA-256 8e4e72a7f68a09f54fb08869b696ae6f7756956a0de8bbaf0251d0d70796d8fd.
   - Results: commit 8f15b77, kept as produced by the run.
     - reports/experiments/arms-2023q1-2026-11-27/report.md SHA-256 66f1c48fcd8ea7e4be2eb55bc3dd7d8471124ebdce51ad1e2a576688f369c880.
     - reports/experiments/arms-2023q1-2026-11-27/results.json SHA-256 9ebcff59fd0cfc6650e710c9988f85e0864964dc75a95cb16a526bc451be1819.
   - Prompt: reports/diagnostics/prompts/arms_2023q1_2026-11-27.md (commit 9378d62; SHA-256 f2ebced63c3dc359b429addb4e9a564cd34be155e2ec99529746bce921a2e81a).
   - Rule: arms_rule_2026-11-24.md (commit 11ea6d01), amendment 1 (commit 6882296e) and amendment 2 (commit fe67ed2f).

2. Run.
   - The run was done once, by the user's local command, on 2026-11-27.
   - Input folder: /Users/bk/arms_input, separate from data/. Before the run, the script's own checks passed:
     - 41 expected names, all regular files;
     - 20 processed SHA-256 values equal to the record_keeping_2026-11-26_run.md Part 4 table;
     - raw 2023-Q1 SHA-256 equal to source_sha256 in moj_sales_2023_q1.summary.json (9202daf6c951252a88c0702e152e23cc1d11dab14eaeba067a41695f97d5cd6c).
   - No 2025 or 2026 quarter data file, and no holdout data file, was read.
   - Checks recorded before metrics:
     - amendment 2 (i): 5,389 rows change, as required;
     - amendment 2 (ii): all 5,389 entered scope_rows(..., "training"), none excluded;
     - baseline guard and evaluation-row guard passed;
     - changed-row counts for b (1,090), c (110) and abc (6,581) equal the simulation report.
   - Evaluation sample: 218,287 rows in 5,880 districts.
   - Bootstrap: seeds 20261124-20261126, 2,000 replicates each, pooled.
   - The run report's Unexpected section: none recorded.

3. Results (d in percentage points, 95% CI). MdAPE of arm A, full sample: 34.64%.

   | Arm | Changed 2023-Q1 rows | d full | CI full | Affected n | d affected | CI affected | Decision |
   | --- | ---: | ---: | --- | ---: | ---: | --- | --- |
   | a | 5,389 | -0.262 | [-0.434, -0.022] | 71,456 | -0.415 | [-0.924, 0.000] | applied |
   | b | 1,090 | -0.017 | [-0.036, 0.006] | 14,765 | -0.378 | [-0.567, 0.025] | not applied |
   | c | 110 | -0.004 | [-0.040, 0.000] | 6,343 | -0.070 | [-0.074, 0.000] | applied |
   | abc | 6,581 | -0.265 | [-0.450, -0.037] | 87,934 | -0.511 | [-0.933, 0.000] | information only |

4. Decisions (amendment 1, items 7, 8, 10 and 11). Every affected sample has 30 rows or more, so both samples are decision samples.
   - (a) applied: CI_low(d) is below +0.5 (full) and below +1.5 (affected), so the pre-registered harm-rejection condition was not met.
   - (b) not applied: CI_high(d) is above -0.5 (full) and above -1.5 (affected), so the pre-registered improvement condition was not met.
   - (c) applied: CI_low(d) is below both thresholds, so the pre-registered harm-rejection condition was not met.
   - Final configuration: a + c ("ac"). Full-sample MdAPE 34.38%, evaluated once for reporting only; it is not a second gate.

5. Limits of these results.
   - (a): the full-sample CI lies entirely below zero. This is evidence of improvement within this experiment only: these 2024 evaluation rows, the area_hierarchical estimator and this district cluster bootstrap. It is not a guarantee of improvement on other periods, estimators or the final holdout.
   - (c): applied under the rule's no-harm condition (amendment 1, item 7). Its estimated effect is near zero (d full -0.004 pp), so its application rests on the direct evidence in amendment 1, item 9, not on measured improvement.
   - CI bounds of exactly 0.000 (a, c and abc affected; c full): one possible explanation is that many replicates give d = 0 because most predictions are identical across arms. This explanation has not been verified.

6. Scope of this addendum.
   - It records the decisions only.
   - No ingestion code, processed file, freeze or model was changed by the run or by this addendum.
   - Applying a and c to the v2 pipeline is a separate later step, with its own committed prompt.
   - Nothing in the rule changes after results (amendment 1, item 12).
   - The pre-declared expectation, that (a) and (c) were more likely to be applied and (b) less likely, matched the outcome. This is recorded as a fact, not as support for the rule.

### Unexpected

- results.json records the absolute input path /Users/bk/arms_input, including the local user name. It was kept as produced, to preserve the single-run record.
