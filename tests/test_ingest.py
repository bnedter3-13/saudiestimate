import hashlib

import pandas as pd
import pytest

from conftest import HEADER, ROWS, write_csv
from saudiestimate import config
from saudiestimate.ingest import (
    ChecksumError,
    HoldoutError,
    SchemaError,
    Thresholds,
    build_summary,
    ensure_raw_file,
    ingest_csv,
    parse_number,
    run,
)


@pytest.fixture
def df(sample_csv):
    return ingest_csv(sample_csv).set_index("reference_id", drop=False)


# ---------------------------------------------------------------- parsing


def test_parse_number_valid_and_invalid():
    got = parse_number(pd.Series(["1,800,000", "760.50", "6,388.25", "311", " 42 ", "", "abc", "1,2,3", "-5", "12,34", "1.2.3"]))
    assert got.iloc[:5].tolist() == [1_800_000, 760.5, 6388.25, 311, 42]
    assert got.iloc[5:].isna().all()


def test_bom_header_and_types(df):
    assert len(df) == len(ROWS)  # one output row per source row
    assert df["source_line"].tolist() == list(range(2, len(ROWS) + 2))
    row = df.loc["1001"]
    assert row["price_sar"] == 1_800_000
    assert row["area_m2"] == 348.75
    assert row["property_count"] == 1
    assert row["transaction_date"] == pd.Timestamp("2025-01-01")
    assert row["hijri_date"] == "1446/07/01"
    assert row["is_training_eligible"]
    assert row["training_exclusion_reasons"] == ""


def test_csv_without_bom_also_parses(tmp_path):
    out = ingest_csv(write_csv(tmp_path / "MOJ-Sales-2025-Q1.csv", ROWS[:1], bom=False))
    assert out.loc[0, "region_ar"] == "منطقة الرياض"


def test_wrong_header_is_rejected(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(HEADER.replace("السعر", "Price") + "\n", encoding="utf-8")
    with pytest.raises(SchemaError):
        ingest_csv(path)


def test_display_names_kept_beside_keys(df):
    row = df.loc["1002"]
    assert row["city_district_ar"] == "مكة المكرمة/ حى العزيزية"  # trimmed, otherwise original
    assert row["district_ar"] == "حى العزيزية"
    assert row["district_key"] == "العزيزيه"
    assert row["region_ar"] == "منطقة مكة المكرمة"
    # REGION_MAP variant and the canonical spelling share a key
    assert row["region_key"] == "منطقه مكه المكرمه"
    assert not row["flag_district_city_mismatch"]


# ---------------------------------------------------------------- blank trailing row


def test_blank_trailing_row_is_kept_and_flagged(df):
    blank = df[df["flag_blank_row"]]
    assert len(blank) == 1
    row = blank.iloc[0]
    assert row["source_line"] == len(ROWS) + 1
    assert not row["is_training_eligible"]
    assert row["training_exclusion_reasons"] == "blank_row"  # no noise from other flags
    assert not row["is_evaluation_eligible"]
    assert row["evaluation_exclusion_reasons"] == "blank_row"
    other_flags = [c for c in df.columns if c.startswith("flag_") and c != "flag_blank_row"]
    assert not row[other_flags].any()


# ---------------------------------------------------------------- multi-property


def test_multi_property_kept_with_totals_untouched(df):
    row = df.loc["1003"]
    assert row["property_count"] == 2
    assert row["price_sar"] == 2_490_000  # not divided: meaning is unverified
    assert row["area_m2"] == 1250.0
    assert row["flag_multi_property"]
    assert not row["is_training_eligible"]
    assert row["training_exclusion_reasons"] == "multi_property"
    # multi-property sales are out of BOTH cohorts: their price/area meaning is unverified
    assert not row["is_evaluation_eligible"]
    assert row["evaluation_exclusion_reasons"] == "multi_property"


# ---------------------------------------------------------------- invalid values


def test_invalid_numeric_values_flagged(df):
    assert df.loc["1004", "flag_invalid_price"] and pd.isna(df.loc["1004", "price_sar"])
    assert df.loc["1005", "flag_invalid_area"] and df.loc["1005", "flag_missing_value"]
    assert pd.isna(df.loc["1005", "price_per_m2"])
    r = df.loc["1006"]
    assert r["flag_invalid_price"] and r["flag_invalid_property_count"]
    assert pd.isna(r["property_count"])
    for ref in ("1004", "1005", "1006"):
        assert not df.loc[ref, "is_training_eligible"]
        assert not df.loc[ref, "is_evaluation_eligible"]  # invalid values exclude from both


def test_dates_and_suspicious_values(df):
    r = df.loc["1010"]
    assert r["flag_date_outside_period"]
    assert r["flag_invalid_hijri_date"]
    assert r["flag_price_at_floor"]
    assert r["district_key"] == "الشلال"
    assert r["training_exclusion_reasons"].split(";") == ["date_outside_period", "invalid_hijri_date", "price_at_floor"]
    # integrity flags still exclude from evaluation; the price flag does not
    assert r["evaluation_exclusion_reasons"].split(";") == ["date_outside_period", "invalid_hijri_date"]


def test_price_outlier_excludes_from_training_only(df):
    r = df.loc["1011"]
    assert r["flag_price_at_floor"]
    assert r["training_exclusion_reasons"] == "price_at_floor"
    assert not r["is_training_eligible"]
    assert r["is_evaluation_eligible"] and r["evaluation_exclusion_reasons"] == ""


@pytest.mark.parametrize(
    "thresholds, flag",
    [
        (Thresholds(price_extreme=1_000_000), "flag_price_extreme"),
        (Thresholds(area_tiny=400), "flag_area_tiny"),
        (Thresholds(area_huge=300), "flag_area_huge"),
        (Thresholds(ppm_low=6_000), "flag_ppm_low"),
        (Thresholds(ppm_high=1_000), "flag_ppm_high"),
    ],
)
def test_every_outlier_flag_is_training_only(sample_csv, thresholds, flag):
    r = ingest_csv(sample_csv, thresholds).set_index("reference_id").loc["1001"]
    assert r[flag]
    assert not r["is_training_eligible"]
    assert r["is_evaluation_eligible"]


def test_q4_date_bounds(tmp_path):
    q4_row = ROWS[0].replace("2025/01/01", "2024/10/01")
    path = write_csv(tmp_path / "MOJ-Sales-2024-Q4.csv", [q4_row, ROWS[0]])
    out = ingest_csv(path)
    assert not out.loc[0, "flag_date_outside_period"]
    assert out.loc[1, "flag_date_outside_period"]


# ---------------------------------------------------------------- repeated rows and scope


def test_repeated_rows_flagged_not_dropped(df):
    pair = df.loc[["1007", "1008"]]
    assert pair["flag_repeated_row"].all()
    assert (pair["repeat_group_size"] == 2).all()
    assert pair["is_training_eligible"].all()  # small repeats are informational only
    assert not pair["flag_bulk_cluster"].any()


def test_bulk_cluster_threshold(sample_csv):
    out = ingest_csv(sample_csv, Thresholds(bulk_cluster_min_rows=2)).set_index("reference_id")
    assert out.loc[["1007", "1008"], "flag_bulk_cluster"].all()
    assert not out.loc[["1007", "1008"], "is_training_eligible"].any()
    assert out.loc[["1007", "1008"], "is_evaluation_eligible"].all()


def test_out_of_scope_class_and_unknown_district(df):
    r = df.loc["1009"]
    assert r["property_class"] == "commercial"
    assert r["flag_district_unknown"]
    assert r["training_exclusion_reasons"] == "out_of_scope_class"
    assert r["evaluation_exclusion_reasons"] == "out_of_scope_class"


def test_summary_counts_add_up(sample_csv, df):
    s = build_summary(df.reset_index(drop=True), sample_csv, "x", Thresholds())
    rows = s["rows"]
    assert rows["source_rows"] == len(ROWS)
    assert rows["blank_rows"] == 1
    assert rows["training_eligible"] + rows["training_excluded"] == rows["source_rows"]
    assert rows["evaluation_eligible"] + rows["evaluation_excluded"] == rows["source_rows"]
    assert rows["training_eligible"] == 4  # 1001, 1002, 1007, 1008
    assert rows["evaluation_eligible"] == 5  # ... plus 1011 at the price floor
    assert sum(s["training_first_reason"].values()) == rows["training_excluded"]
    assert sum(s["evaluation_first_reason"].values()) == rows["evaluation_excluded"]
    assert "price_at_floor" not in s["evaluation_exclusion_reason_counts"]


def test_training_cohort_is_subset_of_evaluation_cohort(df):
    assert not (df["is_training_eligible"] & ~df["is_evaluation_eligible"]).any()


# ---------------------------------------------------------------- raw copy + checksum


def test_ensure_raw_file_copies_and_verifies(tmp_path, sample_csv):
    sha = hashlib.sha256(sample_csv.read_bytes()).hexdigest()
    raw = tmp_path / "raw"
    dest = ensure_raw_file(sample_csv.name, raw_dir=raw, source=sample_csv.parent, expected_sha256=sha)
    assert dest.read_bytes() == sample_csv.read_bytes()
    # second run: already present, verified, not re-copied
    assert ensure_raw_file(sample_csv.name, raw_dir=raw, expected_sha256=sha) == dest


def test_ensure_raw_file_rejects_mismatch(tmp_path, sample_csv):
    raw = tmp_path / "raw"
    with pytest.raises(ChecksumError):
        ensure_raw_file(sample_csv.name, raw_dir=raw, source=sample_csv, expected_sha256="0" * 64)
    assert not (raw / sample_csv.name).exists()
    with pytest.raises(FileNotFoundError):
        ensure_raw_file(sample_csv.name, raw_dir=raw, expected_sha256="0" * 64)


def test_run_writes_outputs(tmp_path, sample_csv, monkeypatch):
    sha = hashlib.sha256(sample_csv.read_bytes()).hexdigest()
    monkeypatch.setitem(config.RAW_SHA256, sample_csv.name, sha)
    s = run(sample_csv.name, sample_csv, tmp_path / "raw", tmp_path / "processed", tmp_path / "reports")
    out = pd.read_parquet(tmp_path / "processed" / "moj_sales_2025_q1.parquet")
    assert len(out) == s["rows"]["source_rows"] == len(ROWS)
    assert (tmp_path / "processed" / "moj_sales_2025_q1.summary.json").exists()
    assert (tmp_path / "reports" / "ingest-summary-2025-q1.md").exists()


def test_ingest_refuses_holdout_quarter_before_touching_it(tmp_path):
    # The source does not exist: the holdout guard must fire before any open/hash/copy.
    with pytest.raises(HoldoutError):
        run("MOJ-Sales-2025-Q2.csv", tmp_path / "missing", tmp_path / "raw", tmp_path / "p", tmp_path / "r")
    assert not (tmp_path / "raw").exists()
