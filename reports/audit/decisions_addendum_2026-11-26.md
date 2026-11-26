# Block A decision 9 addendum (2026-11-26)

This is a dated correction to `reports/audit/decisions.md` (Block A, item 9; commit `aefe70cbf8319177d8c28594189cb4b4c696f093`). The committed decision file is not edited. No 2026-Q3 data file was opened to prepare this addendum.

## Correction

Item 9 says the later v2 holdout fix updates `tests/test_baseline.py:193` in the same commit. **Replace that future instruction:** keep the assertion at `tests/test_baseline.py:193` unchanged, because it verifies the historical baseline rule in `config.HOLDOUT_PERIODS`. The later fix commit instead adds or updates a **v2-specific** test in that same commit. The rest of item 9, including the decision that `V2_RESERVED_HOLDOUTS` is the v2 protection source, remains in force.

## Evidence and implementation boundary

- `src/saudiestimate/config.py:35` contains `HOLDOUT_PERIODS = ["2025-Q2"]`. Its historical freeze hash must remain unchanged.
- `tests/test_baseline.py:193` checks that historical value. Changing this assertion while leaving `config.py` unchanged would erase a valid legacy test.
- `src/saudiestimate/ingest_v2.py:39,183-187` currently imports and enforces the legacy constant, so its v2 `run()` path still rejects 2025-Q2. Its v2-specific guard at lines 179-182 rejects 2026-Q3 even with `allow_holdout=True`; `ingest_csv()` also guards that period at lines 315-316.
- The later fix should remove the legacy holdout decision from the v2 path without changing `config.py` or the legacy `src/saudiestimate/ingest.py` / baseline behavior. A v2 test must show that 2025-Q2 is allowed by the v2 guard and that 2026-Q3 is rejected before a file is opened, including with the historical override.
- `ingest_v2.py:543` still describes `--final-holdout` as allowing a `HOLDOUT_PERIODS` quarter. The later fix must reconcile this CLI/API wording and behavior with the single v2 protection source; it must never make the flag bypass the 2026-Q3 guard.

The fix itself belongs in a later, separate commit after its prompt is committed. A future addendum records that fix commit and date; this addendum records the decision correction only.

## Unexpected

- The committed item 9 instructed a change to a legacy test even though `config.py` was to remain unchanged. This addendum resolves the inconsistency without rewriting the committed decision.
