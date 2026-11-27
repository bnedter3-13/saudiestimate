Amendment 2 to arms_rule_2026-11-24.md (commit 11ea6d01) and arms_rule_amendment_2026-11-26.md (commit 6882296e). Drafted 2026-11-27, before any arms script exists and before any arms result. Where this text conflicts with the earlier two, this wins.

1. Problem found while drafting the arms prompt. Correction (a) is defined in reports/diagnostics/q1_corrections_sim_2026-11-24.md as a scope override on eligibility only. The estimator fixed by amendment 1, item 2 (area_hierarchical) fits on scope_rows(train, HIER_RULES, "training"). That function also requires property_class in HIER_RULES.classes, which is ("residential",):

   src/saudiestimate/baseline.py:122-128
   ```
       mask = (
           df[COHORT_COLUMNS[cohort]]
           & (df["property_count"] == 1)
           & df["property_class"].isin(rules.classes)
           & df[TARGET].notna()
           & (df[TARGET] > 0)
       )
   ```

   Arm (a)'s 5,424 rows keep property_class == "agricultural", so a scope override on eligibility alone would never reach the estimator, and arm a would equal arm A by construction.

2. Definition: in arm (a), and in abc, the selected 2023-Q1 rows (property_type_ar == "شقة" and property_class == "agricultural") need two in-memory changes, both required:
   (i) the eligibility scope override from the simulation (in_scope set to True for these rows when is_training_eligible is recomputed; the simulation tests scope on property_class_ar, so changing property_class alone does not change eligibility); and
   (ii) property_class set to "residential" before fit, so that the estimator's class filter admits them (the scope override alone does not reach the estimator).
   No raw column changes, and no feature column other than property_class changes; training eligibility and its reasons are recomputed for each arm. Rows with other remaining exclusion reasons stay excluded.

3. This states the meaning of correction (a) already recorded in decisions.md item 5 (apartments labeled agricultural). It changes no estimator, period, sample, sign, threshold, bootstrap setting or default.

4. Checks, recorded before results are computed:
   (i) Eligibility: under arm a, the number of 2023-Q1 rows whose recomputed is_training_eligible changes must equal 5,389 (rows becoming eligible in reports/diagnostics/q1_corrections_sim_2026-11-24.md, item 2). Any difference stops the run.
   (ii) Estimator entry: of the 5,389 rows whose training eligibility changes under arm a, the number that also enter scope_rows(..., "training") is recorded separately. scope_rows also requires property_count == 1 and a positive, non-missing price_per_m2, so this count may be lower than 5,389. Every difference is broken down by the condition that excludes the row.

### Unexpected

- The simulation's scope override and the estimator's class filter were defined separately; the gap was found before any arms script or result existed.
