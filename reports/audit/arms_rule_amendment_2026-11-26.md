Amendment to arms_rule_2026-11-24.md (commit 11ea6d01). Drafted 2026-11-24,
To be committed by the user; commit date and hash UNAVAILABLE at writing time.
Registered before any arms script exists. Where this text
conflicts with the original, this wins.

1. Difference: d = MdAPE(arm) - MdAPE(A), in percentage points. Each MdAPE is
   the median APE over the same evaluation rows (difference of medians, not
   median of paired differences). Positive d = arm is worse.

2. Model: every arm, including A, uses the same estimator, area_hierarchical
   (the method of the frozen chrono-area baseline), refit on that arm's
   training rows with identical settings. The estimator entry point is quoted
   with file:line in the arms script. No other estimator is evaluated under
   this rule.

3. Evaluation rows are identical across all arms: 2024 validation rows
   (2024-Q1..2024-Q4) with is_evaluation_eligible == True in the v2 processed
   files. Arms change training eligibility for 2020-Q1..2023-Q4 only.
   Mandatory guard: the evaluation-row set recomputed for each arm must match,
   row by row (source_file + source_line), the stored
   is_evaluation_eligible == True rows of the four 2024 files; any mismatch
   invalidates all arms. Periods come from arms_rule_2026-11-24.md
   (11ea6d01), not from chrono_experiment.py.

   Quote (a), reports/audit/arms_rule_2026-11-24.md:4-5 (commit 11ea6d01):
   ```
   - Training 2020-Q1..2023-Q4, evaluation on 2024 validation only. No test or
     holdout period is read.
   ```

   Quote (b), src/saudiestimate/ingest_v2.py:161-165:
   ```
   COHORTS = {
       # cohort -> (eligibility column, reasons column, FLAGS index of its "excludes" bool)
       "training": ("is_training_eligible", "training_exclusion_reasons", 1),
       "evaluation": ("is_evaluation_eligible", "evaluation_exclusion_reasons", 2),
   }
   ```

4. Affected sample (unchanged from the original rule): 2024 validation rows
   in districts containing at least one 2023-Q1 row whose training
   eligibility changed under that arm.

   Original text, reports/audit/arms_rule_2026-11-24.md:8-10 (commit 11ea6d01):
   ```
   - Thresholds: 0.5 pp on the full validation sample; 1.5 pp on the affected
     sample = 2024 validation rows in districts containing at least one
     2023-Q1 row whose eligibility changed under that arm.
   ```

5. Bootstrap: cluster bootstrap resampling districts with replacement; in
   each replicate both medians are recomputed on the identical resampled
   rows. Three bootstrap seeds (20261124, 20261125, 20261126), 2,000
   replicates each. Bootstrap seeds only; the model is deterministic or its
   seed is fixed. The 6,000 replicate d-values are pooled into one
   distribution, and the 95% percentile CI is computed on the pooled values.

6. Thresholds unchanged: 0.5 pp on the full evaluation sample; 1.5 pp on the
   affected sample.

7. (a), (c): rejected if CI_low(d) > +threshold on either sample (harm).
   Otherwise applied.

8. (b): applied only if CI_high(d) < -threshold on either sample
   (improvement) AND CI_low(d) > +threshold fails on both samples (no harm).
   Otherwise not applied.

9. Asymmetry justification: (a) and (c) rest on independent direct evidence
   (C1 area profile; 110-row group check; zero change in 2023-Q2 and
   2023-Q3), so the arms act only as a harm guard. (b) rests on a hypothesis
   with unconfirmed mechanism, so it must show improvement to be applied.

   Evidence:
   - reports/diagnostics/q1_corrections_sim_2026-11-24.md, item 3 (2023-Q2:
     213 -> 213); SHA-256
     79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a.
   - reports/diagnostics/preblockA_evidence_2026-11-24.md, item 4 (2023-Q3:
     0 flag changes, eligible 38,039 unchanged); SHA-256
     92b0e284c9e49051045d85dae557c2ae6acfc994a232c77fabcf9f89f100399a.

10. Small affected sample: if an arm's affected sample has fewer than 30
    evaluation rows, the full sample is the only decision sample in both the
    harm and improvement tests; this is recorded in Unexpected.

11. Interaction: each of (a), (b), (c) is decided independently against A;
    this does not test interactions. abc is reported for information only
    and decides nothing. The final configuration is the set of corrections
    decided in 7-8; it is evaluated once for reporting, not as a second gate.

12. No estimator, period, sample, sign, threshold, bootstrap setting, or
    default changes after results.

Pre-declared expectation (recorded before any result): (a) and (c) are the
more likely to be applied; (b) is less likely because its evidence is a
hypothesis.

### Unexpected

- Quotes inserted into item 3 (two passages).
- Item 4: kept "(unchanged from the original rule)"; the wording delta ("eligibility" vs "training eligibility") is recorded in the run report.
- Header at writing stated a commit date; corrected pre-commit to pending; commit date and hash UNAVAILABLE at writing.
- No arms script exists as of this commit.
