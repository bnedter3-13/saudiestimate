SaudiEstimate — RULE AMENDMENT + RECORD-KEEPING (council version: files only; final).

HOW THIS RUN WORKS: you work on a copy of the repository. The copy has no git
history and nothing here is committed. Write and check files only. The user
committed this prompt (Step 0) BEFORE this run. After reviewing the resulting
patch, the user applies it and commits Parts 1, 2, 3, 4 and the run report,
in that order.
- Never write a hash, SHA-256, count or check result that you did not compute
  in this run. If you cannot run commands, write PENDING (needs a command)
  in its place for the next reviewer to compute; never estimate.
- Anything that needs git history, the git index, or a commit that does not
  exist yet: write UNAVAILABLE (needs git; filled in by the user after
  applying the patch). Commit hashes quoted in this prompt (11ea6d01,
  a5e7407c, bcff382d, 47c3f80) were given by the user; cite them as given and
  mark them "not verified in this run".
- Write a run report reports/diagnostics/record_keeping_RUN_DATE_run.md:
  for each of Step 0 and Parts 1-4, the files written, the SHA-256 of each,
  every check result, and the commit message the user should use. List every
  UNAVAILABLE and PENDING item with its file and item number, so the user can
  fill each one before the commit that contains it. The run report must
  include this paragraph verbatim:
  "In this run the executing agents had no git access and made no commits.
  This prompt was committed by the user before the run (Step 0; hash filled
  in by the user). All files written in this run were delivered as one
  patch; the order in which they were written within the run is not
  recorded."

RUN_DATE = 2026-11-25 (Asia/Riyadh). Change this one line if you run on another
day. Every new file name, section title and commit message below uses
RUN_DATE. The existing reports cited below keep their 2026-11-24 names.

Do not modify any existing tracked file, data, or test. Single exception:
reports/audit/decisions.md, which you create if it does not exist and only
append to if it does (Part 4). Do not open any 2026-Q3 data file. Do not write
or run any arms script in this run.

"Unexpected" rule (applies to every report): end each report with a section
titled "Unexpected" that lists, without interpretation, every result, file
state or deviation this prompt did not anticipate, and every UNAVAILABLE
answer. Write "none" if there is nothing.

Report every file written with its SHA-256 and the result of the checks
required before it (in the run report).

STEP 0 — Prompt first (already done by the user before this run)
The user saved this prompt verbatim to
reports/diagnostics/prompts/record_keeping_RUN_DATE.md and committed it alone
before starting this run. If that file exists, do not modify it; record in
the run report whether its content matches this prompt (trailing newlines
aside). If it is missing, do not create it; record that under Unexpected.

PART 1 — Arms rule amendment (the user commits it alone, right after Step 0)
Save as reports/audit/arms_rule_amendment_RUN_DATE.md. Do not edit
reports/audit/arms_rule_2026-11-24.md (commit 11ea6d01).
Before finishing this part:
- Insert into item 3 two verbatim quotes with file:line: (a) the evaluation-
  rows passage of arms_rule_2026-11-24.md (11ea6d01); (b) the COHORTS
  definition in src/saudiestimate/ingest_v2.py showing is_evaluation_eligible.
- Item 4: check whether the affected-sample definition appears in 11ea6d01
  with the same meaning. If yes, keep "(unchanged from the original rule)"
  and quote it; if not, delete that parenthesis and keep the definition.
- Item 9: cite both evidence reports with path + SHA-256:
  q1_corrections_sim_2026-11-24.md item 3 (2023-Q2: 213 -> 213) and
  preblockA_evidence_2026-11-24.md item 4 (2023-Q3: 0 flag changes,
  eligible 38,039 unchanged).
- Scan the file for CJK, Cyrillic, or other unexpected non-Arabic/non-Latin
  bytes; state the result in the run report and in the proposed commit
  message.
---
Amendment to arms_rule_2026-11-24.md (commit 11ea6d01). Drafted 2026-11-24,
committed RUN_DATE. Registered before any arms script exists. Where this text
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
   [Quote (a): ...] [Quote (b): ...]

4. Affected sample (unchanged from the original rule): 2024 validation rows
   in districts containing at least one 2023-Q1 row whose training
   eligibility changed under that arm.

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
---

PART 2 — Addenda (one report; the user commits it)
Save as reports/diagnostics/ledger_and_evidence_addendum_RUN_DATE.md,
referencing holdout_ledger_2026-11-24.md (a5e7407c) and
preblockA_evidence_addendum_2026-11-24.md (bcff382d) without editing them.
2.1 Module table, split in two:
    - Definitions: constant name, file:line where defined.
    - Readers: module, constant:line, "imported by current v2 pipeline entry
      point?" = yes / no / UNAVAILABLE, with the import line or search
      evidence; "used only by the one-time 2026-Q3 holdout runner?" =
      yes / no / UNAVAILABLE.
2.2 Whether 47c3f80 is the repository's first commit: UNAVAILABLE (needs git
    log; filled in by the user).
2.3 A6 note, verbatim, with citation inside the note:
    "These 40 rows fall in groups smaller than the 20-row threshold under the
    current key, so the flag does not reach them
    (eligibility_2023q1_2026-11-24.md, item 4)."
2.4 A4: diagnostic script path + SHA-256; the commit hash that tracks it:
    UNAVAILABLE (needs git).
2.5 A5 edge cases as observations (pattern unchanged): 6-digit leading field
    (e.g. "000164/ 30102/ 0301/ 1429"), trailing "هـ", irregular spacing.
2.6 Ledger line for area_freeze.py: "untracked as of this commit; to be
    tracked in Part 3".
2.7 Unexpected (complete, no interpretation):
    - Ledger: original 2025-Q2 and 2025-Q3 holdout reports UNAVAILABLE in git;
      area_freeze.py / area_holdout.py untracked as of this commit,
      designation dates UNAVAILABLE; 2025-Q2 and 2025-Q3 designated holdout
      then used in training; all tracked designations trace to 47c3f80;
      every UNAVAILABLE answer from 2.1.
    - A5: pattern-before-count NOT demonstrable (same file and commit).
    - A1: 2023-Q1 uses a different 13-column schema; 2023-Q2 and 2023-Q3 add
      "نوع العقار".
    - Pre-registration of C1-C3 NOT demonstrable from repository history.

PART 3 — Preserve untracked history (manifest only; the user adds the files)
These files are already in the copy. Do not modify, move, rename or rewrite
any of them; the user adds them with git byte-for-byte. Whether each is
untracked: UNAVAILABLE (needs git). Files:
- src/saudiestimate/area_freeze.py
- src/saudiestimate/area_holdout.py
- reports/baseline-final-holdout-2025-q2.md
- reports/holdout-2025-q2-record.md
- reports/area-baseline-final-holdout-2025-q3.md
- reports/baseline-final-holdout-2025-q2/ (four CSV files of city and
  district metrics): include only if every file holds aggregated metrics
  and no row-level or transaction data; otherwise skip the folder and list
  it with the reason.
Before finishing this part:
- Confirm each report file contains no row-level data (file size + first
  lines); record the result.
- Compute SHA-256 of each file now. The index comparison after git add is
  UNAVAILABLE here; the user repeats it.
Manifest in the same commit:
reports/diagnostics/untracked_preservation_RUN_DATE.md with a table of
path, SHA-256, size, mtime, and birth time (macOS: label it "birth";
other systems: label it "ctime"). These are the times of the working copy,
not of the originals; say so in the table header. Include this sentence
verbatim:
"Filesystem times may reflect later copies; original dates cannot be proven
from the filesystem." List anything skipped (data, caches, secrets) with
the reason.
Proposed commit message for the user: "Retroactively track historical
holdout code and reports (committed RUN_DATE; original dates = file mtimes,
not git dates)".

PART 4 — Block A in reports/audit/decisions.md (the user commits it separately)
Create reports/audit/decisions.md if it does not exist; if it exists, only
append. Before writing Block A, run one check on the 26 processed v2 files
(2020-Q1 -> 2026-Q2, no 2026-Q3): non-empty reference_id duplicates within
each quarter and across quarters; sum of flag_duplicate_reference per
quarter. Record the result in Block A item 2.
Append a dated section "Block A — RUN_DATE", each item with a file:line
or report path + SHA/commit citation:
1. Date parsing verified for all 26 quarters; 13 NaT rows = trailing blank
   lines, already excluded. Cite paste_batch_2026-11-22.md item 1 (count)
   and eligibility_2023q1_2026-11-24.md item 6 (flag_blank_row = True on
   all 13).
2. reference_id: state exactly what the Part 4 check shows (within-quarter
   and cross-quarter, empty strings excluded); a transaction reference, not
   a deed number. Do not claim more than the check shows.
3. 2025-Q2 is present in the source (42,518 rows); 26 quarters 2020-Q1 ->
   2026-Q2 plus sealed 2026-Q3 = 27.
4. Bulk detection: "The active mechanism is flag_bulk_cluster. The fallback
   (plan key + 14-day window) is a design that was neither implemented nor
   adopted; this is a recorded, justified omission. The trigger for
   revisiting the repeat key was gap (c). The window question is recorded
   now as an open question for GP2."
5. 2023-Q1 root cause: 5,424 apartments labeled agricultural (C1 evidence);
   10,000 price pattern (hypothesis, mechanism unconfirmed); repeat key
   widened by extra_fields (110 rows).
6. Decision rule: cite arms_rule_2026-11-24.md (11ea6d01) AND the Part 1
   amendment commit (write UNAVAILABLE (needs git); the user fills it in);
   include amendment item 9 verbatim and the pre-declared expectation.
7. Pre-registration of C1-C3 not demonstrable from repository history; from
   now on every prompt is committed before its run (first applied: this
   prompt, committed by the user before this run; Step 0 commit hash:
   UNAVAILABLE (needs git); the user fills it in).
8. Holdout ledger: cite holdout_ledger_2026-11-24.md and the Part 2 addendum;
   2025-Q2, 2025-Q3, 2026-Q3 are consumed; no untouched test period
   currently exists.
9. Holdout source: quote src/saudiestimate/config.py:35
   (HOLDOUT_PERIODS = ["2025-Q2"]) as a stale value. Decision: the single
   protection source is V2_RESERVED_HOLDOUTS. The fix, with a test proving
   2025-Q2 is trainable and 2026-Q3 is blocked, is done in a later commit
   after Block A. Only the final test period remains open.
Notes in Block A:
- Historical code kept as-is (area_freeze.py, chrono_experiment.py are
  records, not edited).
- Naming: *_raw = raw field in the repeat key, *_ar = processed output
  column; exception: reported_price_per_m2_raw maps to itself.
- Seeds: "The three-seed rule was agreed in chat before any result; the
  amendment moves it into registered text and does not cancel it."
- Naming distinction: arms evaluation rows (2024-Q1..Q4,
  is_evaluation_eligible) are not VALIDATION_PERIOD in chrono_experiment.py
  (2026-Q2); each is named for its own role.
Scan Block A for unexpected non-Arabic/non-Latin bytes before finishing.

The user's commit order after this run: Part 1, Part 2, Part 3, Part 4, then
the run report (Step 0 was committed before the run).
