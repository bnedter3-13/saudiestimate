"""The portable checker reads Git and explicit training mappings, never Q3."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("portable_freeze_verify", ROOT / "tools/portable_freeze_verify.py")
assert SPEC and SPEC.loader
pv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pv)


@pytest.fixture
def relocated(tmp_path):
    clone = tmp_path / "different-home" / "project"
    clone.parent.mkdir()
    subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(clone)], check=True)
    return clone


def test_git_only_verifies_relocated_clone_without_training_or_holdout(relocated, monkeypatch):
    opened = []
    original = pv._sha_file

    def audit(path, anchor):
        opened.append(Path(path))
        return original(path, anchor)

    monkeypatch.setattr(pv, "_sha_file", audit)
    result = pv.verify(repo=relocated)
    assert result["outcome"] == "match" and result["scope"] == "git"
    assert result["freeze_is_ancestor"]
    assert len(result["checks"]) == 2 + 8 + 6 + 1
    assert all(path.is_relative_to(relocated) for path in opened)
    assert all("2026-Q3.csv" not in str(path) for path in opened)


def test_full_scope_detects_changed_model_and_missing_training_mappings(tmp_path):
    model = "area_hierarchical_base.csv"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    (model_dir / model).write_bytes(b"changed model")
    result = pv.verify(repo=ROOT, scope="full", model_dir=model_dir)
    by_id = {item["id"]: item["status"] for item in result["checks"]}
    assert result["outcome"] == "mismatch"
    assert by_id["model:" + model] == "mismatch"
    assert by_id["raw:2024-Q3"] == "not_supplied"


def test_git_only_rejects_changed_checkout_without_changing_git_blob(relocated):
    path = relocated / "reports/freezes" / pv.FREEZE_ID / "freeze.md"
    path.write_bytes(path.read_bytes() + b"x")
    result = pv.verify(repo=relocated)
    assert result["outcome"] == "mismatch"
    assert {x["id"]: x["status"] for x in result["checks"]}["freeze_readme:checkout"] == "mismatch"


def test_symlink_to_reserved_file_is_rejected_without_opening_it(relocated, tmp_path, monkeypatch):
    reserved = tmp_path / "MOJ-Sales-2026-Q3.csv"
    reserved.write_text("must not be read")
    protected = relocated / "src/saudiestimate/chrono_freeze.py"
    protected.unlink()
    protected.symlink_to(reserved)
    opened = []
    original = pv._sha_file

    def audit(path, anchor):
        opened.append(Path(path))
        return original(path, anchor)

    monkeypatch.setattr(pv, "_sha_file", audit)
    result = pv.verify(repo=relocated)
    assert result["outcome"] == "mismatch"
    assert {x["id"]: x["status"] for x in result["checks"]}[
        "code:src/saudiestimate/chrono_freeze.py:checkout"] == "unsafe_path"
    assert reserved not in opened and protected in opened


def test_full_scope_without_mappings_is_incomplete_and_git_scope_rejects_them():
    result = pv.verify(repo=ROOT, scope="full")
    assert result["outcome"] == "incomplete"
    assert {x["id"]: x["status"] for x in result["checks"]}["raw:2024-Q3"] == "not_supplied"
    with pytest.raises(ValueError, match="scope full"):
        pv.verify(repo=ROOT, scope="git", raw_dir=ROOT / "data/raw")


def test_mapped_training_symlink_cannot_redirect_to_reserved_file(tmp_path, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    reserved = tmp_path / "MOJ-Sales-2026-Q3.csv"
    reserved.write_text("reserved")
    (raw_dir / "MOJ-Sales-2024-Q3.csv").symlink_to(reserved)
    opened = []
    original = pv._sha_file

    def audit(path, anchor):
        opened.append(Path(path))
        return original(path, anchor)

    monkeypatch.setattr(pv, "_sha_file", audit)
    result = pv.verify(repo=ROOT, scope="full", raw_dir=raw_dir)
    by_id = {item["id"]: item["status"] for item in result["checks"]}
    assert by_id["raw:2024-Q3"] == "unsafe_path"
    assert reserved not in opened


def test_mapped_root_name_does_not_make_training_file_unsafe(tmp_path):
    base = tmp_path / "2026-Q3" / "raw"
    base.mkdir(parents=True)
    (base / "MOJ-Sales-2024-Q3.csv").write_bytes(b"training test")
    result = pv.verify(repo=ROOT, scope="full", raw_dir=base)
    assert {item["id"]: item["status"] for item in result["checks"]}[
        "raw:2024-Q3"] == "mismatch"


def test_intermediate_checkout_symlink_is_rejected(relocated):
    package = relocated / "src/saudiestimate"
    moved = relocated / "src/package-moved"
    package.rename(moved)
    package.symlink_to(moved, target_is_directory=True)
    result = pv.verify(repo=relocated)
    assert result["outcome"] == "mismatch"
    assert {item["id"]: item["status"] for item in result["checks"]}[
        "code:src/saudiestimate/chrono_freeze.py:checkout"] == "unsafe_path"


def test_git_read_error_is_not_misreported_as_drift(relocated, monkeypatch):
    original = pv._blob
    head = pv._git(relocated, "rev-parse", "HEAD").decode().strip()

    def broken(repo, commit, path):
        if commit == head and path.endswith("chrono_freeze.py"):
            raise ValueError("Git read failed")
        return original(repo, commit, path)

    monkeypatch.setattr(pv, "_blob", broken)
    with pytest.raises(ValueError, match="Git read failed"):
        pv.verify(repo=relocated)


def test_optional_evidence_file_name_must_match(tmp_path):
    wrong = tmp_path / "wrong.json"
    wrong.write_text("{}")
    with pytest.raises(ValueError, match="evidence filename"):
        pv.verify(repo=ROOT, scope="full", evidence_file=wrong)
