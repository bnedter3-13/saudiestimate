# Record-keeping evidence addendum (2026-11-26)

This addendum supplements, without editing, `reports/diagnostics/holdout_ledger_2026-11-24.md` (commit `a5e7407c8679d14700c23fdf5a380ca46aae8f97`) and `reports/diagnostics/ledger_and_evidence_addendum_2026-11-26.md`. The checks below used code and Git metadata only. No 2026-Q3 data file was opened.

## A4 diagnostic script

`reports/diagnostics/preblockA_evidence_addendum_2026-11-24.md:62-65` (commit `bcff382d3527d985a115eaf1de39fbfefea39410`) quotes diagnostic script lines 180-181, including `p.eq(5000).sum()`, but supplies no script path.

The exact expression was sought in the Buffalo working tree and the task's local documents, including hidden and untracked `*.py`, `*.sh`, `*.txt`, and `*.ipynb` files outside `data/`. The only matching current project source was the quotation in the report; no matching script was found. A Git history search of these code extensions and direct searches of 21 distinct Conductor checkpoint worktree trees (39 snapshots) and four checkpoint index trees found no matching script.

**Result:** the script's path, SHA-256, and tracking commit remain **UNAVAILABLE**. The quoted expression does not establish that a script file was saved. This is a bounded search result, not proof that no copy exists anywhere.

## Holdout designations before commit 47c3f80

The parent of `47c3f80e286851b98f6742bc72f2643a81aa76ca`, commit `0516d51f9ecee284ff0612106324233b48f22c7a`, has no `HOLDOUT_PERIODS` in `src/saudiestimate/config.py`. The `47c3f80` diff adds `HOLDOUT_PERIODS = ["2025-Q2"]`. Thus `47c3f80` remains the first ordinary commit on that branch containing the designation.

Conductor checkpoint commits also reference separate **worktree tree objects**. Those objects contain code with designations before `47c3f80` was committed:

| Period | Earliest observed checkpoint snapshot in the 39 inspected | Worktree tree and code evidence | Snapshot time (Asia/Riyadh) |
| --- | --- | --- | --- |
| 2025-Q2 | `db83441d070ad18c1ec8d81f4be42ca9aeb2f31a` | `1ae2b8b9e9dff45aa0fbc094057a7adf37f69664:src/saudiestimate/config.py:35`, `HOLDOUT_PERIODS = ["2025-Q2"]` | 2026-11-19T00:50:05+03:00 |
| 2025-Q3 | `c74552a029d7430aa8722e2816d5f7a1eab9d6c3` | `58c16d19de5615875b4f0bbe244ea52cfa306370:src/saudiestimate/area_freeze.py:23`, `NEXT_HOLDOUT = "2025-Q3"` | 2026-11-20T16:33:07+03:00 |
| 2026-Q3 | `900bb5025bbf4659831d0a4e50218eb2a98fb72a` | `5734a9fe10d7d168571d5439006b47c154ad4998:src/saudiestimate/chrono_experiment.py:41`, `RESERVED_HOLDOUT = "2026-Q3"` | 2026-11-20T22:34:57+03:00 |

`47c3f80` was committed at 2026-11-20T23:05:46+03:00. The checkpoint timestamps are taken from the `created` field in their commit subjects. Direct `git show <worktree-tree>:<code-path>` checks confirmed the quoted lines. These snapshots prove the code was present by those capture times; they do **not** prove when each designation was first written or that it was already in the ordinary branch history.

**Correction to the ledger:** the statement that `47c3f80` is the "earliest tracked evidence" is too broad for 2025-Q2 and 2026-Q3, because earlier checkpoint worktree objects contain those designations. For 2025-Q3, the ledger recorded the designation date as UNAVAILABLE; the checkpoint establishes an observed upper bound of 2026-11-20T16:33:07+03:00, not the original creation date. `area_freeze.py` was subsequently added to the ordinary branch in commit `a6d29fcac26129429d696875a675db72a945bc9a` on 2026-11-26; that retrospective commit is not its designation date. The original ledger stays unchanged.

## Unexpected

- The full `git log --all -S` outputs were recorded in the earlier addendum, but their commit subjects alone did not expose the code inside Conductor's separately referenced worktree trees. Inspecting those trees changed the chronology finding.
- A4's quoted script lines have no located source file in the inspected scope. Their provenance remains unresolved.
