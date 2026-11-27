"""Post-freeze v2 entry point ingest_v2_run (synthetic temporary files only).

Refusal tests use nonexistent reserved-quarter paths and dangling links; no
file named for a reserved quarter is ever created. Date-guard tests use
synthetic rows only.
"""
import builtins
import csv
import hashlib
import os

import pandas as pd
import pytest

import saudiestimate.ingest_v2 as iv2
import saudiestimate.ingest_v2_run as r
from saudiestimate import config

Q3, Q4 = "2026-Q3", "2026-Q4"
Z = "0" * 64


def write_rows(path, rows, header=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(header or list(iv2.SOURCE_COLUMNS))
        w.writerows(rows)
    return path


def ordinary_row(ref="201", date="2025/04/01"):
    return ["منطقة الرياض", "الرياض", "الرياض/النرجس", ref, date, "1446/10/03", "سكني", "1", "1,000,000", "500"]


def outputs(tmp_path):
    return {"processed_dir": tmp_path / "out" / "processed", "reports_dir": tmp_path / "out" / "reports"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def leftovers(folder):
    """Staging folders or partial files left anywhere under folder."""
    return sorted(str(p) for p in folder.rglob("*") if r.STAGING_PREFIX in p.name or p.name.endswith(".partial"))


def refused_without_io(**kwargs):
    """Call r.run with every file-opening or stat entry point replaced by a
    recorder that raises; restore them, then return the exception raised.
    The patches are undone before any assertion, so pytest can report failures."""
    calls = []

    def boom(*a, **k):
        calls.append(a[:1])
        raise AssertionError("file I/O before the guard refused")

    targets = [(builtins, "open"), (os, "open"), (os, "stat"), (r, "_open_regular"), (r, "make_staging_dir"),
               (iv2, "ingest_csv"), (iv2, "sha256_file")]
    saved = [(obj, attr, getattr(obj, attr)) for obj, attr in targets]
    for obj, attr in targets:
        setattr(obj, attr, boom)
    try:
        r.run(**kwargs)
    except Exception as e:  # noqa: BLE001 - returned for the caller to assert on
        err = e
    else:
        err = None
    finally:
        for obj, attr, value in saved:
            setattr(obj, attr, value)
    assert not calls, f"file I/O before refusal: {calls}"
    assert err is not None, "run() did not refuse"
    return err


def assert_reserved(err, quarter):
    assert type(err) is iv2.HoldoutError, repr(err)
    assert quarter in str(err)


# --------------------------------------------------------------------------- acceptance


def test_ordinary_2025_q2_row_is_ingested_and_training_eligible(tmp_path):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    summary = r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    df = pd.read_parquet(tmp_path / "out" / "processed" / "moj_sales_2025_q2.parquet")
    assert summary["rows"]["source_rows"] == len(df) == 1
    assert bool(df.loc[0, "is_training_eligible"])
    assert summary["source_sha256"] == sha(src)
    assert sha(tmp_path / "raw" / "MOJ-Sales-2025-Q2.csv") == sha(src)  # published raw copy
    assert (tmp_path / "out" / "processed" / "moj_sales_2025_q2.summary.json").is_file()
    assert (tmp_path / "out" / "reports" / "ingest-summary-2025-q2.md").is_file()
    assert leftovers(tmp_path) == []
    # The historical baseline setting is unchanged and still governs the frozen command.
    assert config.HOLDOUT_PERIODS == ["2025-Q2"]
    with pytest.raises(iv2.HoldoutError, match="HOLDOUT_PERIODS"):
        iv2.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw2", tmp_path / "p2", tmp_path / "r2", expected_sha256=sha(src))


def test_existing_raw_file_is_used_in_place(tmp_path):
    raw = write_rows(tmp_path / "raw" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    before = sha(raw)
    r.run("MOJ-Sales-2025-Q2.csv", None, tmp_path / "raw", expected_sha256=before, **outputs(tmp_path))
    assert sha(raw) == before
    assert (tmp_path / "out" / "processed" / "moj_sales_2025_q2.parquet").is_file()
    assert leftovers(tmp_path) == []


def test_reserved_set_includes_fixed_invariant_even_if_mutable_set_changes(monkeypatch):
    monkeypatch.setattr(iv2, "V2_RESERVED_HOLDOUTS", frozenset())
    assert r.reserved_quarters() == {Q3, Q4}
    monkeypatch.setattr(iv2, "V2_RESERVED_HOLDOUTS", frozenset({"2025-Q4"}))
    assert r.reserved_quarters() == {Q3, Q4, "2025-Q4"}
    assert iv2.V2_RESERVED_HOLDOUTS == frozenset({"2025-Q4"})  # never modified by the entry point


# --------------------------------------------------------------------------- refusals before I/O


@pytest.mark.parametrize("name,quarter", [
    ("MOJ-Sales-2026-Q3.csv", Q3), ("moj-sales-2026-q3.csv", Q3), ("MOJ_Sales_2026_q3.csv", Q3), ("MOJ-Sales-2026Q3.csv", Q3),
    ("MOJ-Sales-2026-Q4.csv", Q4), ("moj-sales-2026-q4.csv", Q4), ("MOJ_Sales_2026_q4.csv", Q4), ("MOJ-Sales-2026Q4.csv", Q4),
])
def test_reserved_declared_name_is_refused_before_io(tmp_path, name, quarter):
    assert_reserved(refused_without_io(name=name, source=tmp_path / "missing.csv", raw_dir=tmp_path / "raw",
                                       expected_sha256=Z, **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("source,quarter", [
    ("MOJ-Sales-2026-Q3.csv", Q3), ("moj_sales_2026_q3.csv", Q3), ("x-2026-q3.csv", Q3), ("Q3-2026.csv", Q3),
    ("store_2026_Q3/MOJ-Sales-2025-Q1.csv", Q3),
    ("MOJ-Sales-2026-Q4.csv", Q4), ("moj_sales_2026_q4.csv", Q4), ("x-2026-q4.csv", Q4), ("Q4-2026.csv", Q4),
    ("store_2026_Q4/MOJ-Sales-2025-Q1.csv", Q4),
])
def test_reserved_source_path_with_ordinary_declared_name_is_refused_before_io(tmp_path, source, quarter):
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=tmp_path / source, raw_dir=tmp_path / "raw",
                                       expected_sha256=Z, **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("folder,quarter", [("2026-q3", Q3), ("2026_Q4", Q4)])
def test_reserved_source_directory_is_refused_before_io(tmp_path, folder, quarter):
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=tmp_path / folder, raw_dir=tmp_path / "raw",
                                       expected_sha256=Z, **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("folder,quarter", [("raw_2026_Q3", Q3), ("raw-2026-q4", Q4)])
def test_reserved_destination_folder_is_refused_before_io(tmp_path, folder, quarter):
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", raw_dir=tmp_path / folder,
                                       expected_sha256=Z, **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("target,quarter", [("MOJ-Sales-2026-Q3.csv", Q3), ("MOJ-Sales-2026-Q4.csv", Q4)])
def test_dangling_source_link_to_reserved_target_is_refused(tmp_path, target, quarter):
    link = tmp_path / "innocent.csv"
    os.symlink(tmp_path / target, link)  # target does not exist
    assert os.path.islink(link) and not os.path.exists(link)
    err = refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=link, raw_dir=tmp_path / "raw",
                             expected_sha256=Z, **outputs(tmp_path))
    assert type(err) is iv2.HoldoutError
    assert quarter in str(err) and "link target" in str(err)


@pytest.mark.parametrize("q", ["q3", "q4"])
def test_relative_dangling_link_and_linked_folder_are_refused(tmp_path, q):
    quarter = f"2026-{q.upper()}"
    rel = tmp_path / "rel.csv"
    os.symlink(f"sub/moj-sales-2026-{q}.csv", rel)
    folder = tmp_path / "rawlink"
    os.symlink(tmp_path / f"store_2026_{q}", folder)
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=rel, raw_dir=tmp_path / "raw",
                                       expected_sha256=Z, **outputs(tmp_path)), quarter)
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", raw_dir=folder, expected_sha256=Z,
                                       **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("target,quarter", [("MOJ-Sales-2026-Q3.csv", Q3), ("MOJ-Sales-2026-Q4.csv", Q4)])
def test_destination_file_link_to_reserved_target_is_refused(tmp_path, target, quarter):
    raw = tmp_path / "raw"
    raw.mkdir()
    os.symlink(tmp_path / target, raw / "MOJ-Sales-2025-Q1.csv")
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", raw_dir=raw, expected_sha256=Z,
                                       **outputs(tmp_path)), quarter)


@pytest.mark.parametrize("folder,quarter", [("out_2026q3", Q3), ("out_2026q4", Q4)])
def test_reserved_output_folder_is_refused(tmp_path, folder, quarter):
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", raw_dir=tmp_path / "raw", expected_sha256=Z,
                                       processed_dir=tmp_path / folder, reports_dir=tmp_path / "rep"), quarter)


@pytest.mark.parametrize("source,quarter", [("MOJ-Sales-2026-Q3.csv", Q3), ("MOJ-Sales-2026-Q4.csv", Q4)])
def test_guard_holds_when_mutable_set_is_emptied(tmp_path, monkeypatch, source, quarter):
    monkeypatch.setattr(iv2, "V2_RESERVED_HOLDOUTS", frozenset())
    assert_reserved(refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=tmp_path / source,
                                       raw_dir=tmp_path / "raw", expected_sha256=Z, **outputs(tmp_path)), quarter)


# --------------------------------------------------------------------------- date guard (after parsing)


@pytest.mark.parametrize("date,quarter", [("2026/10/15", Q4), ("2026/12/31", Q4), ("2026/08/01", Q3)])
def test_row_dated_in_reserved_quarter_is_refused_and_nothing_is_written(tmp_path, date, quarter):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row(), ordinary_row(ref="202", date=date)])
    with pytest.raises(iv2.HoldoutError) as e:
        r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert quarter in str(e.value) and "Date guard" in str(e.value)
    assert not (tmp_path / "raw").exists()  # no permanent raw copy
    assert not (tmp_path / "out").exists()  # no outputs
    assert leftovers(tmp_path) == []  # staging folder removed


def test_existing_raw_file_with_reserved_date_is_refused_and_left_untouched(tmp_path):
    raw = write_rows(tmp_path / "raw" / "MOJ-Sales-2025-Q2.csv", [ordinary_row(date="2026/11/02")])
    before = sha(raw)
    with pytest.raises(iv2.HoldoutError, match=Q4):
        r.run("MOJ-Sales-2025-Q2.csv", None, tmp_path / "raw", expected_sha256=before, **outputs(tmp_path))
    assert sha(raw) == before
    assert not (tmp_path / "out").exists()
    assert leftovers(tmp_path) == []


def test_date_guard_ignores_blank_and_unparseable_rows(tmp_path):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv",
                     [ordinary_row(), ordinary_row(ref="203", date="not a date"), [""] * 10])
    r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert (tmp_path / "out" / "processed" / "moj_sales_2025_q2.parquet").is_file()


# --------------------------------------------------------------------------- staging, cleanup, publish


def test_staging_folder_is_outside_raw_on_the_same_file_system(tmp_path, monkeypatch):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    seen = []
    real_stage = r.stage_copy

    def spy(s, staging, name, expected):
        seen.append(staging)
        return real_stage(s, staging, name, expected)

    monkeypatch.setattr(r, "stage_copy", spy)
    r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    (staging,) = seen
    raw = tmp_path / "raw"
    assert staging.parent == tmp_path and staging.name.startswith(r.STAGING_PREFIX)
    assert raw not in staging.parents
    assert os.stat(tmp_path).st_dev == os.stat(raw).st_dev
    assert not staging.exists()


def test_staging_on_another_file_system_is_refused(tmp_path, monkeypatch):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    real_stat = os.stat

    def fake_stat(p, *a, **k):
        st = real_stat(p, *a, **k)
        if r.STAGING_PREFIX in str(p):
            return os.stat_result((st.st_mode, st.st_ino, st.st_dev + 1) + tuple(st)[3:])
        return st

    monkeypatch.setattr(os, "stat", fake_stat)
    with pytest.raises(r.PathRuleError, match="same file system"):
        r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    monkeypatch.undo()
    assert leftovers(tmp_path) == []
    assert not (tmp_path / "raw").exists() and not (tmp_path / "out").exists()


def test_error_during_copy_leaves_no_staging_partial_or_raw_file(tmp_path, monkeypatch):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])

    def failing_copy(fin, fout):
        fout.write(fin.read(10))
        raise OSError("simulated disk error during copy")

    monkeypatch.setattr(r, "_copy_stream", failing_copy)
    with pytest.raises(OSError, match="simulated disk error"):
        r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert leftovers(tmp_path) == []
    assert not (tmp_path / "raw").exists() and not (tmp_path / "out").exists()


def test_source_changed_during_copy_is_refused_with_no_leftovers(tmp_path, monkeypatch):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    real_copy = r._copy_stream

    def tampered_copy(fin, fout):
        real_copy(fin, fout)
        fout.write(b"extra row appended while copying\r\n")
        return hashlib.sha256(b"different").hexdigest()

    monkeypatch.setattr(r, "_copy_stream", tampered_copy)
    with pytest.raises(r.ChecksumError, match="source changed while copying"):
        r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert leftovers(tmp_path) == []
    assert not (tmp_path / "raw").exists() and not (tmp_path / "out").exists()


def test_publish_never_replaces_a_raw_file_that_appeared_meanwhile(tmp_path, monkeypatch):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q2.csv", [ordinary_row()])
    dest = tmp_path / "raw" / "MOJ-Sales-2025-Q2.csv"
    real_parse = iv2.ingest_csv

    def parse_then_race(path, thresholds):
        df = real_parse(path, thresholds)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"written by someone else")
        return df

    monkeypatch.setattr(iv2, "ingest_csv", parse_then_race)
    with pytest.raises(FileExistsError):
        r.run("MOJ-Sales-2025-Q2.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert dest.read_bytes() == b"written by someone else"
    assert not any((tmp_path / "out").rglob("*.*"))  # outputs created by this run were removed
    assert leftovers(tmp_path) == []


def test_checksum_mismatch_writes_nothing(tmp_path):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q1.csv", [ordinary_row(date="2025/01/05")])
    with pytest.raises(r.ChecksumError):
        r.run("MOJ-Sales-2025-Q1.csv", src, tmp_path / "raw", expected_sha256=Z, **outputs(tmp_path))
    assert not (tmp_path / "raw").exists()
    assert not (tmp_path / "out").exists()
    assert leftovers(tmp_path) == []


# --------------------------------------------------------------------------- other path rules


def test_source_naming_another_quarter_is_refused_before_io(tmp_path):
    err = refused_without_io(name="MOJ-Sales-2025-Q1.csv", source=tmp_path / "MOJ-Sales-2025-Q2.csv",
                             raw_dir=tmp_path / "raw", expected_sha256=Z, **outputs(tmp_path))
    assert type(err) is r.PathRuleError and "2025-Q2" in str(err)


@pytest.mark.parametrize("name", ["sales.csv", "MOJ-Sales-2025-Q1.CSV", "x/MOJ-Sales-2025-Q1.csv", "MOJ-Sales-2025-Q5.csv"])
def test_declared_name_must_match_exactly(tmp_path, name):
    err = refused_without_io(name=name, raw_dir=tmp_path / "raw", expected_sha256=Z, **outputs(tmp_path))
    assert type(err) is r.PathRuleError


@pytest.mark.parametrize("rel", ["data/processed/v2", "data/processed/holdout", "reports/freezes/x", "reports/experiments",
                                 "models/frozen", "reports/ingest-v2"])
def test_protected_output_folders_are_refused(tmp_path, rel):
    with pytest.raises(r.PathRuleError, match="protected folder"):
        r.run("MOJ-Sales-2025-Q1.csv", None, tmp_path / "raw", expected_sha256=Z,
              processed_dir=tmp_path / rel, reports_dir=tmp_path / "rep", root=tmp_path)
    assert not (tmp_path / rel / "moj_sales_2025_q1.parquet").exists()


def test_output_directory_is_required(tmp_path):
    with pytest.raises(r.PathRuleError, match="explicit"):
        r.run("MOJ-Sales-2025-Q1.csv", None, tmp_path / "raw", expected_sha256=Z)


def test_existing_output_is_not_overwritten(tmp_path):
    src = write_rows(tmp_path / "src" / "MOJ-Sales-2025-Q1.csv", [ordinary_row(date="2025/01/05")])
    existing = tmp_path / "out" / "processed" / "moj_sales_2025_q1.parquet"
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b"keep me")
    with pytest.raises(FileExistsError):
        r.run("MOJ-Sales-2025-Q1.csv", src, tmp_path / "raw", expected_sha256=sha(src), **outputs(tmp_path))
    assert existing.read_bytes() == b"keep me"
    assert not (tmp_path / "raw").exists()  # refused before the source was copied
    assert not (tmp_path / "out" / "reports").exists()
    assert leftovers(tmp_path) == []


def test_open_refuses_a_final_symbolic_link(tmp_path):
    real = tmp_path / "real.csv"
    real.write_text("x")
    link = tmp_path / "link.csv"
    os.symlink(real, link)
    with pytest.raises(OSError):
        r._open_regular(link)


def test_open_refuses_identity_mismatch(tmp_path, monkeypatch):
    f = tmp_path / "a.csv"
    f.write_text("x")
    other = os.stat(tmp_path)
    monkeypatch.setattr(os, "stat", lambda *a, **k: other)
    with pytest.raises(r.PathRuleError, match="changed between validation and open"):
        r._open_regular(f)


# --------------------------------------------------------------------------- CLI


def test_cli_has_no_override_and_names_itself(capsys):
    with pytest.raises(SystemExit):
        r.main(["--help"])
    help_text = " ".join(capsys.readouterr().out.split())
    assert "Designated post-freeze v2 ingestion entry point" in help_text
    assert "2026-Q3 and 2026-Q4" in help_text
    assert "--final-holdout" not in help_text
    with pytest.raises(SystemExit):
        r.main(["--file", "MOJ-Sales-2025-Q1.csv", "--processed-dir", "p", "--reports-dir", "q", "--final-holdout"])
