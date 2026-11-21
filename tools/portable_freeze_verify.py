"""Read-only byte checks for a relocated chronological freeze checkout on POSIX.

This checks consistency with a selected Git commit and recorded SHA-256 values.
It does not authenticate the commit, reproduce training, or intentionally name
the Q3 holdout. Caller-supplied mappings may alias or copy its bytes.
No SaudiEstimate modules are imported and no project files are written.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys


FREEZE_COMMIT = "47c3f80e286851b98f6742bc72f2643a81aa76ca"
FREEZE_ID = "chrono-area-2024q3-2026q2"
FREEZE_PATH = f"reports/freezes/{FREEZE_ID}/freeze.json"
REPO = Path(__file__).resolve().parents[1]


class MissingGitPath(ValueError):
    """A named file is absent from one Git tree."""


def _git(repo: Path, *args: str) -> bytes:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull)
    p = subprocess.run(["git", "--no-pager", "--no-optional-locks", "-C", str(repo),
                        "-c", "core.fsmonitor=false", *args], capture_output=True,
                       check=False, env=env)
    if p.returncode:
        raise ValueError(f"Git could not read {' '.join(args[:2])}")
    return p.stdout


def _blob(repo: Path, commit: str, path: str) -> bytes:
    entry = _git(repo, "ls-tree", "-z", commit, "--", path)
    if not entry:
        raise MissingGitPath(f"Git path absent: {path}")
    if not entry.endswith(b"\0") or entry.count(b"\0") != 1:
        raise ValueError(f"Missing or ambiguous Git tree entry: {path}")
    metadata, actual = entry[:-1].split(b"\t", 1)
    mode, kind, object_id = metadata.split(b" ")
    if actual.decode() != path or mode not in {b"100644", b"100755"} or kind != b"blob":
        raise ValueError(f"Git path is not a regular file: {path}")
    return _git(repo, "cat-file", "blob", object_id.decode())


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path, anchor: Path) -> str:
    """Hash with directory descriptors; reject symlinks beneath the anchor."""
    if os.open not in os.supports_dir_fd or not all(
            hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW")):
        raise OSError("Secure file reads require POSIX openat, O_DIRECTORY and O_NOFOLLOW")
    parts = path.relative_to(anchor).parts
    if not parts or any(part in {".", ".."} for part in parts):
        raise ValueError("File is outside its mapped root")
    if any("2026-q3" in part.lower() for part in parts):
        raise ValueError("Reserved quarter path is not allowed")
    directory = os.open(anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
    finally:
        os.close(directory)
    digest = hashlib.sha256()
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError("Mapped object is not a regular file")
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(value: str, prefix: str) -> str:
    """Accept only paths in a known repository subtree, never a stored absolute path."""
    if not isinstance(value, str):
        raise ValueError("Expected a relative path string")
    path = PurePosixPath(value)
    if (path.is_absolute() or ".." in path.parts
            or "\\" in value or ":" in value or not value.startswith(prefix)
            or path.as_posix() != value):
        raise ValueError(f"Invalid recorded relative path: {value!r}")
    return value


def _digest(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("Expected a recorded lowercase SHA-256 digest")
    return value


def _check_file(base: Path | None, name: str, expected: str) -> str:
    _digest(expected)
    if base is None:
        return "not_supplied"
    if PurePosixPath(name).name != name:
        return "unsafe_path"
    base = Path(base).resolve()
    path = base / name
    try:
        return "match" if _sha_file(path, base) == expected else "mismatch"
    except FileNotFoundError:
        return "missing"
    except OSError as exc:
        return "unsafe_path" if exc.errno in {errno.ELOOP, errno.ENOTDIR} else "unreadable"
    except ValueError:
        return "unsafe_path"


def _checkout_status(repo: Path, path: str, expected: bytes) -> str:
    checkout = repo / path
    try:
        return "match" if _sha_file(checkout, repo) == _sha(expected) else "mismatch"
    except FileNotFoundError:
        return "missing"
    except OSError as exc:
        return "unsafe_path" if exc.errno in {errno.ELOOP, errno.ENOTDIR} else "unreadable"
    except ValueError:
        return "unsafe_path"


def verify(
    repo: Path = REPO,
    head: str = "HEAD",
    scope: str = "git",
    raw_dir: Path | None = None,
    processed_dir: Path | None = None,
    model_dir: Path | None = None,
    evidence_file: Path | None = None,
) -> dict:
    """Check pinned Git files and explicitly mapped training or model files."""
    repo = Path(repo).resolve()
    if os.open not in os.supports_dir_fd or not all(
            hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW")):
        raise OSError("Portable freeze checking requires a POSIX system with secure openat support")
    if scope not in {"git", "full"}:
        raise ValueError("Scope must be git or full")
    if scope == "git" and any(x is not None for x in (raw_dir, processed_dir, model_dir, evidence_file)):
        raise ValueError("Local mappings require --scope full")
    if not isinstance(head, str) or re.fullmatch(r"[A-Za-z0-9_./-]+", head) is None or head.startswith("-"):
        raise ValueError("Invalid head ref")
    frozen_commit = _git(repo, "rev-parse", "--verify", "--end-of-options",
                         f"{FREEZE_COMMIT}^{{commit}}").decode().strip()
    head_commit = _git(repo, "rev-parse", "--verify", "--end-of-options",
                       f"{head}^{{commit}}").decode().strip()
    record_bytes = _blob(repo, frozen_commit, FREEZE_PATH)
    record = json.loads(record_bytes)
    if not isinstance(record, dict) or record.get("freeze_id") != FREEZE_ID or record.get("holdout_period") != "2026-Q3":
        raise ValueError("Unexpected freeze identity or holdout period")
    periods = record.get("train_periods", [])
    if (not isinstance(periods, list) or len(periods) != len(set(periods))
            or len(periods) != 8 or any(not isinstance(p, str) or re.fullmatch(r"20\d\d-Q[1-4]", p) is None for p in periods)
            or "2026-Q3" in periods or set(periods) != set(record.get("inputs", {}))):
        raise ValueError("Invalid training-quarter inventory")
    if (not isinstance(record.get("code_sha256"), dict) or len(record["code_sha256"]) != 8
            or not isinstance(record.get("artifacts"), dict) or len(record["artifacts"]) != 4
            or not isinstance(record.get("experiment"), dict)
            or not isinstance(record["experiment"].get("files_sha256"), dict)
            or len(record["experiment"]["files_sha256"]) != 6):
        raise ValueError("Incomplete frozen inventory")
    for period in periods:
        item = record["inputs"][period]
        if not isinstance(item, dict):
            raise ValueError("Invalid input record")
        for field in ("raw_sha256", "processed_sha256", "summary_sha256"):
            _digest(item[field])
    for value in record["code_sha256"].values():
        _digest(value)
    for value in record["experiment"]["files_sha256"].values():
        _digest(value)
    for item in record["artifacts"].values():
        _digest(item["sha256"])
    _digest(record["holdout_source"]["official_record_sha256"])

    checks: list[dict[str, str]] = []
    drift: list[str] = []

    def tracked(identity: str, path: str, expected: str | None) -> None:
        content = _blob(repo, frozen_commit, path)
        status = "present" if expected is None else (
            "match" if _sha(content) == _digest(expected) else "mismatch")
        checks.append({"id": identity, "tier": "git", "status": status,
                       "basis": "presence at pinned commit" if expected is None else "recorded SHA-256"})
        checkout_status = _checkout_status(repo, path, content)
        if checkout_status != "match":
            checks.append({"id": identity + ":checkout", "tier": "git", "status": checkout_status,
                           "basis": "working tree versus pinned Git blob"})
        try:
            if _blob(repo, head_commit, path) != content:
                drift.append(path)
        except MissingGitPath:
            drift.append(path)

    tracked("freeze_record", FREEZE_PATH, None)
    tracked("freeze_readme", f"reports/freezes/{FREEZE_ID}/freeze.md", None)
    for path, expected in record["code_sha256"].items():
        tracked("code:" + path, _relative(path, "src/saudiestimate/"), expected)
    exp_id = record["experiment"]["id"]
    if re.fullmatch(r"[a-z0-9-]+", exp_id) is None:
        raise ValueError("Invalid experiment ID")
    for name, expected in record["experiment"]["files_sha256"].items():
        if PurePosixPath(name).name != name:
            raise ValueError("Invalid experiment filename")
        path = f"reports/experiments/{exp_id}/{name}"
        tracked("experiment:" + name, _relative(path, f"reports/experiments/{exp_id}/"), expected)

    # The committed evidence copy is a metadata record, never the Q3 raw data.
    original_name = Path(record["holdout_source"]["official_record"]).name
    if original_name != "official-2026-q2-q3-verification.json":
        raise ValueError("Unexpected evidence filename")
    evidence_copy = f"reports/provenance/{FREEZE_ID}/{original_name}"
    tracked("evidence_copy", evidence_copy, record["holdout_source"]["official_record_sha256"])

    if scope == "full":
        def local(identity: str, base: Path | None, name: str, expected: str) -> None:
            checks.append({"id": identity, "tier": "local", "status": _check_file(
                base, name, expected), "basis": "recorded SHA-256"})

        for period in periods:
            item = record["inputs"][period]
            raw_name = f"MOJ-Sales-{period}.csv"
            if item["raw_file"] != raw_name:
                raise ValueError("Unexpected raw training filename")
            local(f"raw:{period}", raw_dir, raw_name, item["raw_sha256"])
            processed = _relative(item["processed_file"], "data/processed/v2/")
            if not processed.endswith(".parquet"):
                raise ValueError("Unexpected processed filename")
            local(f"processed:{period}", processed_dir, PurePosixPath(processed).name,
                  item["processed_sha256"])
            summary_name = PurePosixPath(processed).stem + ".summary.json"
            local(f"summary:{period}", processed_dir, summary_name, item["summary_sha256"])
        for name, item in record["artifacts"].items():
            path = _relative(item["file"], f"models/frozen/{FREEZE_ID}/")
            if PurePosixPath(path).name != name:
                raise ValueError("Unexpected model artifact filename")
            local("model:" + name, model_dir, name, item["sha256"])
        if evidence_file is not None and evidence_file.name != original_name:
            raise ValueError("Unexpected evidence filename")
        checks.append({"id": "evidence_original", "tier": "optional", "status": _check_file(
            evidence_file.parent if evidence_file is not None else None, original_name,
            record["holdout_source"]["official_record_sha256"]),
            "basis": "recorded SHA-256; original path is never followed"})

    required = {c["status"] for c in checks if c["tier"] != "optional"}
    optional = {c["status"] for c in checks if c["tier"] == "optional"}
    outcome = "mismatch" if required & {"mismatch", "unsafe_path", "unreadable"} or optional & {"mismatch", "unsafe_path", "unreadable"} else (
        "incomplete" if required & {"missing", "not_supplied"} else "match")
    try:
        _git(repo, "merge-base", "--is-ancestor", frozen_commit, head_commit)
        ancestry = True
    except ValueError:
        ancestry = False
    return {"scope": scope, "outcome": outcome, "freeze_commit": frozen_commit,
            "head_commit": head_commit, "freeze_is_ancestor": ancestry,
            "head_drift": sorted(drift), "checks": checks,
            "limits": ["The pin lives with this verifier; consistency is not independent authentication.",
                       "This tool does not rebuild the model or intentionally open the 2026-Q3 holdout.",
                       "An explicit mapping may alias or copy Q3 bytes; this cannot be inferred from its name.",
                       "Concurrent changes to the checkout or mapped directories can mix snapshots; use a static copy."]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--scope", choices=("git", "full"), default="git")
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--processed-dir", type=Path)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--evidence-file", type=Path)
    args = parser.parse_args(argv)
    try:
        result = verify(**vars(args))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        print(f"Verification unavailable: {exc}", file=sys.stderr)
        return 3
    counts = {status: sum(c["status"] == status for c in result["checks"])
              for status in ("match", "present", "mismatch", "missing", "not_supplied", "unsafe_path", "unreadable")}
    failures = [c for c in result["checks"] if c["status"] in {"mismatch", "missing", "not_supplied", "unsafe_path", "unreadable"}]
    print(json.dumps({k: v for k, v in result.items() if k != "checks"} | {"counts": counts,
                     "nonmatching_checks": failures}, indent=2))
    return {"match": 0, "mismatch": 1, "incomplete": 2}[result["outcome"]]


if __name__ == "__main__":
    raise SystemExit(main())
