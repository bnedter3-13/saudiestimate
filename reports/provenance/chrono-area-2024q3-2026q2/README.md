# Provenance evidence for freeze `chrono-area-2024q3-2026q2`

The files in this folder are **byte-identical copies** of evidence that was produced outside this repository, in `/Users/bk/Documents/Codex/2026-11-18/referenced-chatgpt-conversation-this-is-an/outputs/`. They were copied on 2026-11-21, and `cmp` confirmed that each copy is identical to its original. The copies make the evidence reviewable in Git. The freeze record (`reports/freezes/chrono-area-2024q3-2026q2/freeze.json`) is **not** changed and still refers to the original absolute path.

| File | SHA-256 | What it supports |
|---|---|---|
| `official-2026-q2-q3-verification.json` | `8022a09dcff078e980dac9081e75460f006da1331eaa2c81d38977d5e599074a` | The official 2026-Q2 download URL and checksum used in training, and the official 2026-Q3 checksum that the one-time holdout runner compares against. It equals `holdout_source.official_record_sha256` in `freeze.json`. |
| `official-quarter-verification.json` | `5312649ab2f9d88ebfae5b4227f991c25090c820636ca9c6eacf8e0ecb414557` | Official portal URLs, byte counts and SHA-256 values for 2020-Q1 to 2026-Q1, including the training quarters 2024-Q3 to 2026-Q1 (constants in `chrono_experiment.INPUT_SHA256`) |
| `official-quarter-verification.md` | `4c6e862a6701dd5c15fb88ff322af660dba34f86788c734f5b906198ddcfdb0f` | A readable summary of the JSON above |
| `quarter-processing-progress.json` | `8e0ae87dcd2854e583e2456f732350b99680dc36d0a8b0942a496b91ed8853ed` | Processed v2 Parquet SHA-256 values for each quarter (the second element of `INPUT_SHA256`) |

## Checking a copy

```
shasum -a 256 reports/provenance/chrono-area-2024q3-2026q2/official-2026-q2-q3-verification.json
python3 -c "import json;print(json.load(open('reports/freezes/chrono-area-2024q3-2026q2/freeze.json'))['holdout_source']['official_record_sha256'])"
```

The two values must be equal.

## What these files are not

- They contain no transaction rows, prices or areas. They hold metadata only: URLs, checksums, row counts and date ranges.
- They are not the processed data or the model artifacts. Those live in the Git-ignored `data/` and `models/` folders. See "Reproducibility limits" in the commit message and `freeze.md`.
