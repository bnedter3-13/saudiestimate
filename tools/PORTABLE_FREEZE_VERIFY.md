# Portable freeze byte check

`portable_freeze_verify.py` checks the historical freeze at commit
`47c3f80e286851b98f6742bc72f2643a81aa76ca` without importing the model,
rebuilding it, or evaluating 2026-Q3. It is separate from the frozen source.
It runs on macOS and other POSIX systems with secure `openat` support; Windows
is not supported by this version.

## Git-only check

Run from this checkout or pass a relocated clone with `--repo`:

```sh
python tools/portable_freeze_verify.py --repo /path/to/clone
```

This checks the recorded code, experiment, and committed evidence digests against
the pinned Git commit, and compares protected checkout files with that commit.
It does not check training data or model artifacts. `present` means a file exists
at the commit but the freeze record has no separate digest for it.

## Full byte check

Provide directories containing only the eight named training quarters and the
four frozen model CSV files. These locations are explicit; the saved absolute
paths in `freeze.json` are never used as filesystem locations.

```sh
python tools/portable_freeze_verify.py --repo /path/to/clone --scope full \
  --raw-dir /path/to/training-raw \
  --processed-dir /path/to/training-processed-v2 \
  --model-dir /path/to/frozen-model-csvs
```

An original evidence metadata file can also be checked with `--evidence-file`.
This extra check is optional because a digest-matching copy is committed in the
repository. The tool explicitly reports when the original was not supplied.

Exit codes: `0` means the selected scope matched; `1` means a digest mismatch,
unsafe path, or unreadable file; `2` means a required local mapping or file is
missing; `3` means the check could not be performed because of an invalid
record, Git failure, or invalid argument.

A match is byte consistency with the selected Git commit. It does not prove
official source authenticity, the historical freeze date, model reproduction,
or that the one-time holdout ran once. It does not intentionally open the Q3
transaction file; a caller-supplied training mapping that is a hardlink or
copy of that file cannot be identified from its name alone. Symlinks below a
mapped directory are rejected. Run against a static checkout and static mapped
directories: concurrent file changes can mix snapshots in one report.
