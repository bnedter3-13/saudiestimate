# Record-keeping run report (2026-11-26)

In this run the executing agents had no git access and made no commits.
This prompt was committed by the user before the run (Step 0; hash filled
in by the user). All files written in this run were delivered as one
patch; the order in which they were written within the run is not
recorded.

Clarification: in this run 'delivered as one patch' means the files
were written directly in the workspace by the executing agent through
a file shell and delivered to the user for review and commit; the
agent performed no git operation. This describes the original run.
The present pre-commit correction pass used read-only Git metadata
commands and edited only the sanitized copy; it staged and committed
nothing.

## Who executed this run

The council run (`./council.sh` with this prompt) was started by the user on 2026-11-26 and stopped at its OpenAI check with `PREFLIGHT FAILED: HTTP 401 invalid_api_key`, before any model was called. This run was then executed by a single agent (Claude, in the user's chat) working on the files in the workspace through a file shell, without the council's Seatbelt isolation and without git. The 26 processed v2 Parquet files were copied to the agent's workspace to compute the Part 4 check; their combined SHA-256 list matched on both sides.

Files opened: the reports and source files cited in Parts 1-4; `data/processed/v2/moj_sales_2020_q1.parquet` … `moj_sales_2026_q2.parquet` (26 files, columns `reference_id`, `flag_duplicate_reference`, `flag_blank_row`, `source_line`, `is_training_eligible`, `is_evaluation_eligible`); the four CSV files and three report files of Part 3 (size, first lines, `n` column). Not opened: any raw file, `data/processed/holdout/`, and any file whose name contains 2026-Q3.

## Step 0

`reports/diagnostics/prompts/record_keeping_2026-11-26.md` exists and was not modified. SHA-256 `f64432b6e8dfaaaf05be3aec2b6c3514574cea328ed89828a21ecad08c6d18ef`, identical to the prompt this run executed. Line 28 of that file reads `RUN_DATE = 2026-11-25`; this run took place on 2026-11-26 and used RUN_DATE = 2026-11-26, as that line instructs ("Change this one line if you run on another day"). The committed prompt file was not edited. Commit: 75d8fe79380c84055ee3a4ed152ff06faea65f02 (2026-11-26T00:01:38+03:00) as printed by the user's terminal in the original run; independently verified by a read-only `git log -1` on the original Buffalo repository during this correction pass.

## Files written

| Part | Path | SHA-256 |
| --- | --- | --- |
| 1 | `reports/audit/arms_rule_amendment_2026-11-26.md` | `cc86fdd04668cb591a07ba8df6874363a404d2138127ff945f078339a59bab60` |
| 2 | `reports/diagnostics/ledger_and_evidence_addendum_2026-11-26.md` | `866b79ef5721cf45613eeeb58cf02e61978f0531c1f47b8a56ca1ad7a721349b` |
| 3 | `reports/diagnostics/untracked_preservation_2026-11-26.md` | `695c86b3ecc6ad1b0c0c298908723815dba7153919749c3fc16f4495aea239bb` |
| 4 | `reports/audit/decisions.md` (new file) | `ad3455c175f2734f71b15568d5377b20de2255b6995d6bff4c9c820b94edfc64` |
| 5 | `reports/diagnostics/record_keeping_2026-11-26_run.md` (this file) | not stated inside itself |

No existing file was modified.

## Part 1 checks

- Quote (a) = `reports/audit/arms_rule_2026-11-24.md:4-5`; quote (b) = `src/saudiestimate/ingest_v2.py:161-165`; item 4 original text = `arms_rule_2026-11-24.md:8-10`. Each compared byte for byte with the source lines: identical.
- Item 4: the affected-sample definition appears in the original rule (lines 8-10). Same meaning: kept "(unchanged from the original rule)" and quoted it. Wording differs: the original says "eligibility changed", the amendment "training eligibility changed" (see Unexpected).
- Item 9 evidence: `q1_corrections_sim_2026-11-24.md` item 3, line 233: 2023-Q2 current 213, without-extra 213, changes 0 (SHA-256 `79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a`, equal to the value cited in `preblockA_evidence_2026-11-24.md:289`); `preblockA_evidence_2026-11-24.md` item 4, lines 259-261: bulk flag changes 0, eligible 38039 before and after (SHA-256 `92b0e284c9e49051045d85dae557c2ae6acfc994a232c77fabcf9f89f100399a`, equal to the value cited in `preblockA_evidence_addendum_2026-11-24.md:3`).
- Apart from the inserted quotes and evidence, and RUN_DATE, the amendment text equals the prompt text line for line.
- Byte scan: valid UTF-8; ASCII only; no CJK, Cyrillic or other unexpected bytes.
- Proposed commit message: "Register arms rule amendment (2026-11-26). Byte scan: ASCII only; no CJK, Cyrillic or other unexpected bytes."

## Part 2 checks

- 2.1: every constant reference found by the search is in the tables; no UNAVAILABLE answer.
- Byte scan: valid UTF-8; ASCII and Arabic only; no unexpected bytes.
- Proposed commit message: "Add ledger and evidence addendum (2026-11-26)"

## Part 3 checks

- Five files listed; four CSV files skipped with the reason in the manifest.
- Row-level check: the three report files hold aggregated or narrative content only.
- SHA-256 of each file computed on the working copy (manifest table). On 2026-11-26, the five staged byte streams matched the manifest SHA-256 column and the working-copy bytes. macOS birth times were filled in the manifest. The Part 3 commit contained exactly those five files and the manifest.
- Byte scan of the manifest: valid UTF-8; ASCII plus U+00B2; no unexpected bytes.
- Proposed commit message (from the prompt): "Retroactively track historical holdout code and reports (committed 2026-11-26; original dates = file mtimes, not git dates)"

## Part 4 checks

Check run before Block A was written. Result, 26 files:

| Quarter | Rows | reference_id null | reference_id empty string | Non-empty reference_id | Non-empty values repeated within quarter | Rows carrying a repeated non-empty value | sum(flag_duplicate_reference) | File SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2020-Q1 | 80635 | 0 | 1 | 80634 | 0 | 0 | 0 | ea755c865632110c194edd1c8a6fd42e4b2be79da62ae691701e500b32cf893a |
| 2020-Q2 | 49618 | 0 | 0 | 49618 | 0 | 0 | 0 | 19008d34683db4ae83d15e329b9efb4bce60853fa8e5756f13ef49d174ac56b2 |
| 2020-Q3 | 64317 | 0 | 1 | 64316 | 0 | 0 | 0 | acada73d39811b6be82b68dbe63934d006d17741f73f0d679e3e9a4969e1dd0b |
| 2020-Q4 | 82244 | 0 | 1 | 82243 | 0 | 0 | 0 | 17c20ebf3bcde75e74a431fb223d8d67986020749c6b00b2d3ad786c142f9291 |
| 2021-Q1 | 92963 | 0 | 0 | 92963 | 0 | 0 | 0 | fbb8ccb5a03781cb5b04feb12d58a6e6e1d733dfcec32f249956578e0513c089 |
| 2021-Q2 | 66672 | 0 | 1 | 66671 | 0 | 0 | 0 | 680782c692d3eb27b7f3ff0e08a276e17f127c90cf16b1c4fa4fe65ccb0bc356 |
| 2021-Q3 | 55911 | 0 | 0 | 55911 | 0 | 0 | 0 | 58cd376584ffc1a0e7aea91dbe4bc09180655c5b79d15d97c81a40b8b93c3f38 |
| 2021-Q4 | 66339 | 0 | 1 | 66338 | 0 | 0 | 0 | 9331fe5f4fa81a73cdef184bc8b7dbd222b48934a0e65647bffca025742aa9a9 |
| 2022-Q1 | 71252 | 0 | 1 | 71251 | 0 | 0 | 0 | 651317a13c8a8511005ed5260177af6c2c7d41c54a115b0f50e0a1dbeeb9cd96 |
| 2022-Q2 | 53016 | 0 | 0 | 53016 | 0 | 0 | 0 | 7f67e161dc9df30374c9ebebf5988173b6b5884cd705da1f0ee4cf657aa0c650 |
| 2022-Q3 | 45976 | 0 | 0 | 45976 | 0 | 0 | 0 | 44f50622bbf6d599a7445a6c3da6cab10ffe1425ef3e089ba9a388a84c0eeb3f |
| 2022-Q4 | 43512 | 0 | 1 | 43511 | 0 | 0 | 0 | af79fa85dd02a12111fd789bd055ae51979d6b050302f8f239a18c5ca3e9124b |
| 2023-Q1 | 44091 | 0 | 0 | 44091 | 0 | 0 | 0 | 00cb2b35499c72eb6bfad8c39f55d578b4bcbfc6876ecf3f431c1b2d9f70c399 |
| 2023-Q2 | 38811 | 0 | 0 | 38811 | 0 | 0 | 0 | fd574a8274510fbceaea6db4e0c742634d8a26b2b901276563a125e2234cb25d |
| 2023-Q3 | 48545 | 0 | 0 | 48545 | 0 | 0 | 0 | 4535371c43c529fe8f7f192ab3dd5e0bbacc9776b82944b7dc0d6e8646ba82fd |
| 2023-Q4 | 52342 | 0 | 1 | 52341 | 0 | 0 | 0 | 8e681f6261408369e5269d10095bc10d548787b2540f5f96c19aba9529a088f2 |
| 2024-Q1 | 59099 | 0 | 0 | 59099 | 0 | 0 | 0 | 2af78fa4766fe1f7124add584dada833fd9c52fc5538990b743ce2365e28e626 |
| 2024-Q2 | 48272 | 0 | 1 | 48271 | 0 | 0 | 0 | 066867ae9a189553ec131539612baae2fc1c9a26cfde54661adb80177d92e0df |
| 2024-Q3 | 69021 | 0 | 1 | 69020 | 0 | 0 | 0 | cb0d744763848061b3ebae8d6995fb6c7ef7d18ebb18f8399bc54f21cdf5a284 |
| 2024-Q4 | 72939 | 0 | 1 | 72938 | 0 | 0 | 0 | 680064423b49fd5649e34efb8c162197e094376974bc62b41e8b6446bfb7b017 |
| 2025-Q1 | 65729 | 0 | 1 | 65728 | 0 | 0 | 0 | fe85d4ad02cab129bc2928454312f20704326146bd05f4aeedf9fb6e58ee59ae |
| 2025-Q2 | 42518 | 0 | 0 | 42518 | 0 | 0 | 0 | 7cf7c8ee451c4b0d6170276db549509eadea05d8935bf9e8b3ee372ae362d18f |
| 2025-Q3 | 48820 | 0 | 0 | 48820 | 0 | 0 | 0 | bbbce30fe4acbdcdf863ab72bb4764d6b3d9dd8a281e36efb2dbe78bcd147d85 |
| 2025-Q4 | 44490 | 0 | 0 | 44490 | 0 | 0 | 0 | 84cfbe14df3312a3ff3cf30a485785f2ae3683524d3e8283783f40260a21bbba |
| 2026-Q1 | 32587 | 0 | 1 | 32586 | 0 | 0 | 0 | 0e940032da21be0b84206f3d65bdb0ef5eda738e86a2dcf2fbf32642dc0a61d5 |
| 2026-Q2 | 34664 | 0 | 0 | 34664 | 0 | 0 | 0 | 4361841d99caf87add63756c614516f73bbc5d6e2b56bc533a10a3c6aba7633b |
| Total | 1474383 | 0 | 13 | 1474370 | 0 | 0 | 0 | |

Non-empty reference_id values present in more than one quarter: 0

Rows with an empty-string reference_id: 13, all with `flag_blank_row = True`, `is_training_eligible = False`, `is_evaluation_eligible = False`; source lines 80636, 64318, 82245, 66673, 66340, 71253, 43513, 52343, 48273, 69022, 72940, 65730, 32588 (the same lines as `eligibility_2023q1_2026-11-24.md` item 6).

Code used (`refcheck.py`, run on the 26 copied files):

```python
"""Part 4 check: reference_id duplicates and flag_duplicate_reference, 26 processed v2 files."""
import glob, hashlib, os, re, sys
import pandas as pd
d = sys.argv[1]
files = sorted(glob.glob(os.path.join(d, "moj_sales_*.parquet")))
assert not any(re.search(r"2026[-_]q3", f, re.I) for f in files)
files = [f for f in files if re.search(r"moj_sales_(\d{4})_q([1-4])\.parquet$", f)]
assert len(files) == 26, len(files)
seen = {}
rows = []
for f in files:
    y, q = re.search(r"moj_sales_(\d{4})_q([1-4])", f).groups(); per = f"{y}-Q{q}"
    sha = hashlib.sha256(open(f, "rb").read()).hexdigest()
    df = pd.read_parquet(f, columns=["reference_id", "flag_duplicate_reference"])
    r = df["reference_id"]
    s = r[r.notna()].astype(str)
    ne = s[s.str.strip() != ""]
    vc = ne.value_counts()
    dup_vals = int((vc > 1).sum()); dup_rows = int(vc[vc > 1].sum())
    for v in ne.unique(): seen.setdefault(v, set()).add(per)
    rows.append((per, len(df), int(r.isna().sum()), int((r.notna() & (r.astype(str).str.strip() == "")).sum()),
                 len(ne), dup_vals, dup_rows, int(df["flag_duplicate_reference"].sum()), sha))
cross = {v: p for v, p in seen.items() if len(p) > 1}
print("| Quarter | Rows | reference_id null | reference_id empty string | Non-empty reference_id | Non-empty values repeated within quarter | Rows carrying a repeated non-empty value | sum(flag_duplicate_reference) | File SHA-256 |")
print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
for t in rows: print("| " + " | ".join(str(x) for x in t) + " |")
tot = [sum(t[i] for t in rows) for i in (1, 2, 3, 4, 5, 6, 7)]
print("| Total | " + " | ".join(str(x) for x in tot) + " | |")
print()
print(f"Non-empty reference_id values present in more than one quarter: {len(cross)}")
for v, p in list(sorted(cross.items()))[:10]: print(f"- {v}: {sorted(p)}")
```

- Every file:line cited in Block A was re-read and matches.
- Byte scan of Block A: valid UTF-8; ASCII, Arabic, U+2014 (em dash, from the prompt's section title), U+2026 (ellipsis), U+00D7 (multiplication sign); no CJK, Cyrillic or other unexpected bytes.
- Proposed commit message: "Add Block A (2026-11-26) to reports/audit/decisions.md. Byte scan: no CJK, Cyrillic or other unexpected bytes."

Byte-scan code used for all files:

```python
"""Report every non-ASCII character by Unicode block; flag CJK, Cyrillic and anything outside Arabic / Latin."""
import sys, unicodedata, collections
def block(c):
    o = ord(c)
    if o < 0x80: return "ASCII"
    if 0x80 <= o <= 0x24F: return "Latin"
    if 0x600 <= o <= 0x6FF or 0x750 <= o <= 0x77F or 0x8A0 <= o <= 0x8FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF: return "Arabic"
    if 0x400 <= o <= 0x52F: return "Cyrillic (unexpected)"
    if 0x2E80 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0x3040 <= o <= 0x30FF: return "CJK/Hangul/Kana (unexpected)"
    if 0x2000 <= o <= 0x206F: return "General punctuation"
    return "other (unexpected)"
for path in sys.argv[1:]:
    text = open(path, encoding="utf-8").read()  # fails on invalid UTF-8
    cnt = collections.Counter(); chars = collections.defaultdict(set)
    for c in text:
        b = block(c); cnt[b] += 1
        if b != "ASCII": chars[b].add("U+%04X %s" % (ord(c), unicodedata.name(c, "?")))
    bad = [b for b in cnt if "unexpected" in b]
    print(path, "| valid UTF-8 | blocks:", dict(cnt), "| unexpected:", bad or "none")
    for b in chars:
        if b not in ("Arabic",): print("   ", b, sorted(chars[b]))
```

## Outstanding items at the fifth commit

| File | Item | Status |
| --- | --- | --- |
| `ledger_and_evidence_addendum_2026-11-26.md` | 2.4 | A4 diagnostic script path, SHA-256 and tracking commit remain UNAVAILABLE because the script was not found. The Part 2 file is committed; any later correction requires a dated addendum. |
| this file | fifth commit | Commit hash and timestamp are UNAVAILABLE until this file is committed; record them externally or in a dated addendum, not by editing this committed report. |

Part 3 untracked status, staged SHA-256 comparisons and birth times were filled and checked before its commit. Part 4 item 6 contains the verified Part 1 amendment commit hash.

[Post-run addition, 2026-11-26:] The Part 4 check was independently
reproduced by the reviewer on 2026-11-26 with the same result (0
duplicate non-empty reference_id values within and across quarters;
13 empty-string rows with the expected exclusion flags). This is a
reported reviewer result; this correction pass did not rerun the Parquet
check.

## Corrections before commit (2026-11-26)

The correction draft was prepared in a sanitized independent repository
copy and then applied by the user to the original Buffalo workspace.
SHA-256 values below refer to the files committed or ready for commit
in Buffalo.

| File | Change | New SHA-256 |
| --- | --- | --- |
| `reports/audit/arms_rule_amendment_2026-11-26.md` | Corrected pre-commit status and appended Unexpected. | `cc86fdd04668cb591a07ba8df6874363a404d2138127ff945f078339a59bab60` |
| `reports/diagnostics/ledger_and_evidence_addendum_2026-11-26.md` | Recorded the true root, clarified Part 2 commit, and included full original-repository search output. | `866b79ef5721cf45613eeeb58cf02e61978f0531c1f47b8a56ca1ad7a721349b` |
| `reports/diagnostics/untracked_preservation_2026-11-26.md` | Filled working-copy birth times and untracked status, then verified staged SHA-256 for five files. | `695c86b3ecc6ad1b0c0c298908723815dba7153919749c3fc16f4495aea239bb` |
| `reports/audit/decisions.md` | Updated cross-file hashes, verified Step 0, expanded item 9, and filled the Part 1 commit hash. | `ad3455c175f2734f71b15568d5377b20de2255b6995d6bff4c9c820b94edfc64` |
| `reports/diagnostics/record_keeping_2026-11-26_run.md` | Added this correction record and updated the files table. | Self-SHA-256 cannot be stored inside this file without changing that SHA-256; compute externally after writing. |

The source `data/audit/paste_batch_2026-11-22.md` is tracked in the
original repository (verified by `git ls-files --stage`), so no copy
was created. The original-repository Step 0 commit was verified as
`75d8fe79380c84055ee3a4ed152ff06faea65f02`. The root is
`f98cd37b359698035cd1ae3e0b7e2058d1f508ec`. The Git search
contains checkpoint commits and does not by itself establish that
47c3f80 is the earliest holdout designation.

## Commit record after corrections (original Buffalo repository)

| Part | Full commit hash | Commit time (Asia/Riyadh) | Check |
| --- | --- | --- | --- |
| 1 | `6882296e2eb766532a736b71626948f87b12acd0` | 2026-11-26T19:24:53+03:00 | Only the amendment; committed SHA-256 matches the files table; commit message ends with the byte-scan result. |
| 2 | `d1c1494ba7b144971f66e9b09a2259ca8643c31e` | 2026-11-26T20:50:15+03:00 | Only the ledger addendum; committed SHA-256 matches the files table; commit message ends with the byte-scan result. |
| 3 | `a6d29fcac26129429d696875a675db72a945bc9a` | 2026-11-26T20:57:18+03:00 | Exactly five historical code/report files and the manifest; staged SHA-256 values matched; commit message ends with the byte-scan result. |
| 4 | `aefe70cbf8319177d8c28594189cb4b4c696f093` | 2026-11-26T20:58:55+03:00 | Only decisions.md; it cites the tracked audit source and the Part 1 commit; commit message ends with the byte-scan result. |

The fifth commit is PENDING at writing time. This report's own SHA-256
is computed externally after final edits, because storing it inside the
file would change the hash.

## Unexpected

- The council run stopped at its OpenAI check (`HTTP 401 invalid_api_key`); this run was executed by a single agent without the council's isolation (see "Who executed this run").
- Step 0: the committed prompt (`reports/diagnostics/prompts/record_keeping_2026-11-26.md:28`) still reads `RUN_DATE = 2026-11-25`, while its file name and every file written in this run use 2026-11-26.
- Part 1, item 4: the original rule says "whose eligibility changed"; the amendment says "whose training eligibility changed".
- Part 1: the original rule (`arms_rule_2026-11-24.md:6`) says "paired difference vs A"; amendment item 1 defines a difference of medians.
- Part 2.3: the 40-row count is in `eligibility_2023q1_2026-11-24.md` item 4 (line 276); the group-size explanation is at `preblockA_evidence_addendum_2026-11-24.md:116`.
- Part 2.4: the A4 diagnostic script was not found in the working tree.
- Part 3: the CSV folder `reports/baseline-final-holdout-2025-q2/` was skipped (single-sale groups).
- Part 3: `area_holdout.py` SHA-256 equals the evaluation-code SHA-256 in `reports/area-baseline-final-holdout-2025-q3.md:12`.
- Part 4: `data/processed/v2/moj_sales_2025_q2.parquet` and `moj_sales_2025_q3.parquet` have the same SHA-256 as the holdout processed files recorded in `reports/baseline-final-holdout-2025-q2.md:5` and `reports/area-baseline-final-holdout-2025-q3.md:11`.
- Block A item 9: `ingest_v2.py:50-51` says config.py must remain unchanged because its hash is part of the 2025-Q2/Q3 freezes; `tests/test_baseline.py:193` asserts 2025-Q2 is in `config.HOLDOUT_PERIODS`.

- Pre-commit correction pass: the original repository was used only for read-only Git metadata; the edited files are in the sanitized independent copy. Its Git history is not evidence for the original repository.
- This report's own SHA-256 is recorded externally after writing because it cannot be embedded in this file as a stable value.
