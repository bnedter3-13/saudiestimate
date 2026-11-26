# SaudiEstimate - second addendum to the v2 holdout guard fix prompt (2026-11-27)

This addendum amends `reports/diagnostics/prompts/v2_holdout_guard_fix_2026-11-26_addendum.md` (commit `400ea981a4c4a5b58250cd051fb7b90db72f740e`) and follows `reports/audit/decisions_addendum_2026-11-27_q4_holdout.md`. All other requirements and safety boundaries of the original prompt and the first addendum remain in force. The user commits this addendum before execution. The executor does not stage or commit.

## Changes

1. Fixed invariant: wherever the first addendum or the run instruction says `V2_RESERVED_HOLDOUTS | {"2026-Q3"}`, use `V2_RESERVED_HOLDOUTS | {"2026-Q3", "2026-Q4"}`, evaluated at call time. Never remove either quarter, even temporarily. Do not modify `V2_RESERVED_HOLDOUTS` or any frozen file to add 2026-Q4.
2. Name and path checks: every rule that refuses a recognizable 2026-Q3 name, path component or resolved symbolic-link target applies equally to 2026-Q4 (`2026-Q4`, `2026-q4`, `2026_q4`). This includes the dangling-link rule: refuse with `HoldoutError` naming 2026-Q4 before any source `stat` or open.
3. Date guard after parsing: after the frozen `ingest_csv()` returns, and before any output is written, refuse with `HoldoutError` if any non-blank row has a `transaction_date` inside a reserved quarter. Write nothing in that case. This is a second line of defence against a mislabelled file. It is not a before-I/O guard, and it must not be described as one.
4. Tests (synthetic temporary inputs only): add 2026-Q4 refusal tests matching the 2026-Q3 ones, including a declared 2025-Q1 name with a 2026-Q4 source path and a dangling link to a nonexistent 2026-Q4 target. Add a test in which a synthetic file named for 2025-Q2 contains one row dated in 2026-Q4: the run is refused and no output file exists afterwards. Keep the existing 2026-Q3 tests and the 2025-Q2 acceptance test.
5. Data boundary: no real 2026-Q4 file exists in the repository; none may be downloaded, opened, hashed or parsed during this work.

## Unexpected

Record any new mismatch or safety limitation. If implementing these changes would require editing frozen code or opening protected data, stop and explain why.
