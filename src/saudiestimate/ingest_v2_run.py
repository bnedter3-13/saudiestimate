"""Designated post-freeze v2 ingestion entry point.

``ingest_v2.py`` is part of the 2026-Q3 freeze (its SHA-256 is recorded in
``reports/freezes/chrono-area-2024q3-2026q2/freeze.json``) and cannot change.
This module is the designated post-freeze v2 entry point. It reuses the frozen
parsing and summary helpers of ``ingest_v2`` and never calls the frozen
``ingest_v2.run()``.

Holdout policy: the reserved quarters are ``ingest_v2.V2_RESERVED_HOLDOUTS``
together with the fixed safety invariant ``{"2026-Q3", "2026-Q4"}``, evaluated
at every call. Both quarters stay blocked even if the mutable set is changed.
``config.HOLDOUT_PERIODS`` (the historical baseline's 2025-Q2) is not
consulted, so 2025-Q2 is ordinary v2 input here. There is no override option.

Order of operations in ``run()``:

1. Before any source or destination file is opened, hashed or copied, the
   declared name, the destination (``raw_dir``) path, the source path and every
   symbolic-link target met while resolving them are checked component by
   component. Recognizable reserved-quarter spellings (``2026-Q3``,
   ``2026-q4``, ``2026_q3``, ``2026Q4``, ``Q3-2026`` ...) are refused, as is a
   source path that names a different quarter from the declared name.
2. Output folders are checked (explicit, outside protected folders) and no
   output file may already exist.
3. A missing raw file is copied, with its SHA-256 verified, into a private
   staging folder next to ``raw_dir`` (outside it, on the same file system).
   An existing raw file is verified in place and never modified.
4. The frozen ``ingest_csv()`` parses the staged or existing file. Date guard:
   if any non-blank row is dated inside a reserved quarter, the run is refused
   and nothing is written. This is a second line of defence against a
   mislabelled file; it runs after the file has been read and is not a
   before-I/O guard.
5. Outputs are created exclusively, then the staged raw file is published to
   ``raw_dir`` with a hard link, which fails rather than replace an existing
   file. Any failure removes the staging folder and any output this run created.

Limits (see the run report): path checks cannot recognise renamed or
hard-linked copies of protected bytes, and the open-time identity check
narrows but does not remove a path-swap race. Use this command only where
real reserved-quarter data is absent or inaccessible.

The historical command ``python -m saudiestimate.ingest_v2`` and direct calls
to the frozen ``ingest_v2.ingest_csv()`` keep their behaviour: the frozen
``run()`` refuses 2025-Q2 under ``config.HOLDOUT_PERIODS`` unless
``--final-holdout`` is given, checks only the declared name before hashing a
source, and its period pattern misses lower-case and underscore spellings.

Usage:
    python -m saudiestimate.ingest_v2_run --file MOJ-Sales-2025-Q2.csv \\
        --source <dir or file> --sha256 <audited hash> \\
        --processed-dir <new folder> --reports-dir <new folder>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path

import pandas as pd

import saudiestimate.ingest_v2 as iv2
from saudiestimate.config import DATA_RAW, RAW_SHA256, ROOT

HoldoutError = iv2.HoldoutError
ChecksumError = iv2.ChecksumError

# Fixed safety invariant, added to the mutable frozen set at every call.
FIXED_RESERVED = frozenset({"2026-Q3", "2026-Q4"})
STAGING_PREFIX = ".ingest_v2_run-staging-"

_NAME_RE = re.compile(r"MOJ-Sales-(\d{4})-Q([1-4])\.csv")
# A quarter mentioned anywhere in one path component: 2026-Q3, 2026_q4, 2026Q3,
# 2026 q4, 2026.q3, Q3-2026, q4_2026 ... Digits must not continue either side.
_QUARTER_RES = (
    re.compile(r"(?<![0-9])(20\d{2})[-_ .]?[qQ]([1-4])(?![0-9])"),
    re.compile(r"(?<![0-9A-Za-z])[qQ]([1-4])[-_ .]?(20\d{2})(?![0-9])"),
)
_MAX_LINKS = 40
_CHUNK = 1 << 20

# Output folders that must never receive new files, relative to ROOT.
_FORBIDDEN_OUTPUT_DIRS = (
    Path("data") / "processed" / "v2",
    Path("data") / "processed" / "holdout",
    Path("data") / "raw",
    Path("reports") / "freezes",
    Path("reports") / "experiments",
    Path("reports") / "ingest-v2",
    Path("models") / "frozen",
)


class PathRuleError(ValueError):
    """A declared name, path or output folder breaks the entry point's rules."""


# --------------------------------------------------------------------------- guard


def reserved_quarters() -> frozenset[str]:
    """Reserved quarters for this call: the frozen mutable set plus the fixed invariant."""
    return frozenset(p.upper() for p in iv2.V2_RESERVED_HOLDOUTS) | FIXED_RESERVED


def quarters_in(text: str) -> set[str]:
    """Every quarter a single path component or name mentions, as 'YYYY-QN'."""
    found = {f"{y}-Q{q}" for y, q in _QUARTER_RES[0].findall(text)}
    found |= {f"{y}-Q{q}" for q, y in _QUARTER_RES[1].findall(text)}
    return found


def _check_text(label: str, path: Path | str, declared: str | None, reserved: frozenset[str]) -> None:
    """Check every component of a path (lexically; no filesystem access)."""
    for part in Path(path).parts:
        named = quarters_in(part)
        hit = sorted(named & reserved)
        if hit:
            raise HoldoutError(
                f"{hit[0]} is reserved; refused {label} {str(path)!r} before any file was opened or hashed "
                "(ingest_v2_run, the designated post-freeze v2 entry point)."
            )
        if declared is not None and named - {declared}:
            raise PathRuleError(
                f"{label} {str(path)!r} names {', '.join(sorted(named - {declared}))}, "
                f"not the declared quarter {declared}"
            )


def resolve_checked(label: str, path: Path | str, declared: str | None, reserved: frozenset[str]) -> Path:
    """Resolve symbolic links one component at a time, checking each link target
    before it is followed. Uses only lstat/readlink on path components; never
    opens or stats a link target's content. A dangling link is checked like any other."""
    path = Path(os.path.abspath(path))
    _check_text(label, path, declared, reserved)
    resolved = Path(path.anchor)
    pending = list(path.parts[1:])
    hops = 0
    while pending:
        part = pending.pop(0)
        if part in ("", "."):
            continue
        if part == "..":
            resolved = resolved.parent
            continue
        candidate = resolved / part
        try:
            mode = os.lstat(candidate).st_mode
        except FileNotFoundError:
            resolved = candidate
            continue
        if stat.S_ISLNK(mode):
            hops += 1
            if hops > _MAX_LINKS:
                raise PathRuleError(f"{label} {str(path)!r}: too many symbolic links")
            target = Path(os.readlink(candidate))
            _check_text(f"{label} link target", target, declared, reserved)
            if target.is_absolute():
                resolved = Path(target.anchor)
                pending = list(target.parts[1:]) + pending
            else:
                pending = list(target.parts) + pending
        else:
            resolved = candidate
    _check_text(f"{label} resolved", resolved, declared, reserved)
    return resolved


def declared_period(name: str, reserved: frozenset[str]) -> str:
    """Validate the declared raw file name and return its quarter."""
    hit = sorted(quarters_in(name) & reserved)
    if hit:
        raise HoldoutError(f"{hit[0]} is reserved; refused declared name {name!r} before any I/O.")
    m = _NAME_RE.fullmatch(name)
    if not m:
        raise PathRuleError(f"declared name {name!r} must match MOJ-Sales-YYYY-QN.csv exactly")
    period = f"{m.group(1)}-Q{m.group(2)}"
    if period in reserved:  # unreachable after the check above; kept as a second barrier
        raise HoldoutError(f"{period} is reserved; refused before any I/O.")
    return period


def check_row_dates(df: pd.DataFrame, reserved: frozenset[str]) -> None:
    """Date guard: refuse if any non-blank row is dated inside a reserved quarter.

    Runs after the file has been parsed, so it is not a before-I/O guard."""
    dates = df.loc[~df["flag_blank_row"], "transaction_date"].dropna()
    if dates.empty:
        return
    quarters = {f"{p.year}-Q{p.quarter}" for p in dates.dt.to_period("Q").unique()}
    hit = sorted(quarters & reserved)
    if hit:
        n = int(dates.dt.to_period("Q").astype(str).str.replace("Q", "-Q").isin(hit).sum())
        raise HoldoutError(
            f"{hit[0]} is reserved; {n} row(s) of {df['source_file'].iloc[0]} are dated inside a reserved quarter. "
            "Date guard after parsing: nothing was written."
        )


# --------------------------------------------------------------------------- outputs


def _manifest_dirs(root: Path) -> set[Path]:
    """Folders whose files are recorded in a freeze or experiment manifest."""
    dirs: set[Path] = set()
    manifests = list((root / "reports" / "freezes").glob("*/freeze.json"))
    manifests += list((root / "reports" / "experiments").glob("*/manifest.json"))
    for manifest in manifests:
        dirs.add(manifest.parent)
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise PathRuleError(f"cannot read manifest {manifest}: {e}") from e
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                stack.extend(x.values())
                stack.extend(k for k in x if isinstance(k, str))
            elif isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, str) and "/" in x and "://" not in x and re.fullmatch(r"[\w./~-]+", x):
                p = Path(x).expanduser()
                p = p if p.is_absolute() else root / p
                dirs.add(p.parent if "." in p.name else p)
    return dirs


def forbidden_output_dirs(root: Path = ROOT) -> set[Path]:
    dirs = {root / d for d in _FORBIDDEN_OUTPUT_DIRS} | _manifest_dirs(root)
    return {Path(os.path.realpath(d)) for d in dirs}


def check_output_dir(label: str, folder: Path | None, reserved: frozenset[str], root: Path = ROOT) -> Path:
    if folder is None:
        raise PathRuleError(f"an explicit {label} is required")
    resolved = resolve_checked(label, folder, None, reserved)
    for bad in forbidden_output_dirs(root):
        if resolved == bad or bad in resolved.parents:
            raise PathRuleError(f"{label} {str(folder)!r} is inside protected folder {bad}")
    return resolved


# --------------------------------------------------------------------------- file access


def _open_regular(path: Path):
    """Open a validated, resolved path for reading without following a final
    symbolic link, then compare the open file's identity with the path."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    f = os.fdopen(fd, "rb")
    try:
        opened = os.fstat(f.fileno())
        named = os.stat(path, follow_symlinks=False)
        if not stat.S_ISREG(opened.st_mode):
            raise PathRuleError(f"{path} is not a regular file")
        if (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino):
            raise PathRuleError(f"{path} changed between validation and open")
    except BaseException:
        f.close()
        raise
    return f


def _sha256_open(f) -> str:
    digest = hashlib.sha256()
    f.seek(0)
    for chunk in iter(lambda: f.read(_CHUNK), b""):
        digest.update(chunk)
    return digest.hexdigest()


def sha256_path(path: Path) -> str:
    with _open_regular(path) as f:
        return _sha256_open(f)


def _copy_stream(fin, fout) -> str:
    """Copy fin to fout in chunks; return the SHA-256 of the bytes written."""
    digest = hashlib.sha256()
    for chunk in iter(lambda: fin.read(_CHUNK), b""):
        digest.update(chunk)
        fout.write(chunk)
    return digest.hexdigest()


def _nearest_existing(path: Path) -> Path:
    while not os.path.lexists(path):
        path = path.parent
    return path


def make_staging_dir(dest: Path) -> Path:
    """Private staging folder next to raw_dir: outside it, on the same file system."""
    raw_dir = dest.parent
    parent = _nearest_existing(raw_dir.parent)
    staging = Path(tempfile.mkdtemp(prefix=STAGING_PREFIX, dir=parent))
    try:
        anchor = _nearest_existing(raw_dir)
        if os.stat(staging).st_dev != os.stat(anchor).st_dev:
            raise PathRuleError(f"staging folder {staging} is not on the same file system as {raw_dir}")
        if staging == raw_dir or raw_dir in staging.parents:
            raise PathRuleError(f"staging folder {staging} is inside {raw_dir}")
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return staging


def stage_copy(src: Path, staging: Path, name: str, expected: str) -> Path:
    """Copy src into the staging folder under the declared name, verifying SHA-256
    before and during the copy."""
    staged = staging / name
    with _open_regular(src) as f:
        if _sha256_open(f) != expected:
            raise ChecksumError(f"{src} does not match the audited SHA-256; not copied")
        f.seek(0)
        with open(staged, "xb") as out:
            written = _copy_stream(f, out)
    if written != expected:
        raise ChecksumError(f"copy of {src} does not match the audited SHA-256 (source changed while copying)")
    return staged


def publish(staged: Path, dest: Path) -> None:
    """Hard-link the staged file into raw_dir; fails rather than replace an existing file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.link(staged, dest)


# --------------------------------------------------------------------------- run


def run(
    name: str,
    source: Path | None = None,
    raw_dir: Path = DATA_RAW,
    processed_dir: Path | None = None,
    reports_dir: Path | None = None,
    expected_sha256: str | None = None,
    root: Path = ROOT,
) -> dict:
    """Ingest one raw MOJ CSV with the frozen v2 helpers under the post-freeze guard."""
    reserved = reserved_quarters()
    # 1. declared name, destination and source: checked before any file I/O.
    #    The quarter-mismatch rule applies to the source path only.
    period = declared_period(name, reserved)
    dest = resolve_checked("destination", Path(raw_dir) / name, None, reserved)
    if dest.name != name:
        raise PathRuleError(f"destination {Path(raw_dir) / name} resolves to a different file name: {dest.name}")
    src = None
    if source is not None:
        src = resolve_checked("source", source, period, reserved)
        if os.path.isdir(src):
            src = resolve_checked("source", src / name, period, reserved)
    # 2. outputs: explicit, outside protected folders, never overwritten
    out_proc = check_output_dir("processed directory", processed_dir, reserved, root)
    out_rep = check_output_dir("reports directory", reports_dir, reserved, root)
    stem = iv2.output_stem(name)
    outputs = [
        out_proc / f"{stem}.parquet",
        out_proc / f"{stem}.summary.json",
        out_rep / f"ingest-summary-{stem.removeprefix('moj_sales_').replace('_', '-')}.md",
    ]
    existing = [str(p) for p in outputs if os.path.lexists(p)]
    if existing:
        raise FileExistsError(f"refusing to overwrite existing output: {', '.join(existing)}")
    expected = expected_sha256 or RAW_SHA256.get(name)
    if expected is None:
        raise ChecksumError(f"No audited SHA-256 for {name}; pass --sha256")

    staging = None
    created: list[Path] = []
    try:
        # 3. verify an existing raw file in place, or stage a verified copy (first file I/O)
        if os.path.lexists(dest):
            work = dest
        else:
            if src is None:
                raise FileNotFoundError(f"{dest} is missing; pass --source to copy it in")
            staging = make_staging_dir(dest)
            work = stage_copy(src, staging, name, expected)
        sha = sha256_path(work)
        if sha != expected:
            raise ChecksumError(f"{work} SHA-256 {sha} != audited {expected}")
        # 4. parse with the frozen helper (it applies its own V2_RESERVED_HOLDOUTS check), then the date guard
        thresholds = iv2.Thresholds()
        df = iv2.ingest_csv(work, thresholds)
        if sha256_path(work) != sha:
            raise ChecksumError(f"{work} changed while it was being read; nothing written")
        check_row_dates(df, reserved)
        summary = iv2.build_summary(df, work, sha, thresholds)
        # 5. outputs, exclusively; then publish the staged raw file without replacing anything
        out_proc.mkdir(parents=True, exist_ok=True)
        out_rep.mkdir(parents=True, exist_ok=True)
        with open(outputs[0], "xb") as f:
            created.append(outputs[0])
            df.to_parquet(f, index=False)
        with open(outputs[1], "x", encoding="utf-8") as f:
            created.append(outputs[1])
            f.write(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
        with open(outputs[2], "x", encoding="utf-8") as f:
            created.append(outputs[2])
            f.write(iv2.summary_markdown(summary))
        if staging is not None:
            publish(work, dest)
        created.clear()
        return summary
    finally:
        for p in created:  # only non-empty if the run failed after creating outputs
            p.unlink(missing_ok=True)
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(
        prog="python -m saudiestimate.ingest_v2_run",
        description=(
            "Designated post-freeze v2 ingestion entry point. Reserved quarters: "
            "ingest_v2.V2_RESERVED_HOLDOUTS plus the fixed invariant 2026-Q3 and 2026-Q4; "
            "no option bypasses them. 2025-Q2 is ordinary input here. "
            "The historical 'python -m saudiestimate.ingest_v2' is frozen and unchanged."
        ),
    )
    p.add_argument("--file", required=True, help="declared raw file name, exactly MOJ-Sales-YYYY-QN.csv")
    p.add_argument("--source", type=Path, help="file or directory to copy the raw file from if it is missing")
    p.add_argument("--raw-dir", type=Path, default=DATA_RAW, help="destination folder for the raw file")
    p.add_argument("--processed-dir", type=Path, required=True, help="new output folder (not data/processed/v2 or any frozen folder)")
    p.add_argument("--reports-dir", type=Path, required=True, help="new report folder (not reports/ingest-v2 or any frozen folder)")
    p.add_argument("--sha256", help="expected SHA-256 for a file not in config.RAW_SHA256")
    args = p.parse_args(argv)
    summary = run(args.file, args.source, args.raw_dir, args.processed_dir, args.reports_dir, args.sha256)
    print(json.dumps(summary["rows"], indent=2))


if __name__ == "__main__":
    main()
