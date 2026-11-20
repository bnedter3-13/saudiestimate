"""The publisher's 2023 layouts map to the common sale fields without loss."""

import csv
import hashlib

import pandas as pd
import pytest

from saudiestimate.ingest import ingest_csv as ingest_frozen_csv
from saudiestimate.ingest_v2 import (
    Q1_2023_COLUMNS,
    Q2_Q3_2023_COLUMNS,
    HoldoutError,
    SchemaError,
    ingest_csv,
    run,
)


def write_rows(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\r\n")
        writer.writerow(header)
        writer.writerows(rows)
    return path


def test_2023_q1_keeps_original_fields_and_has_no_hijri_date(tmp_path):
    path = write_rows(
        tmp_path / "MOJ-Sales-2023-Q1.csv",
        list(Q1_2023_COLUMNS)[:-2] + ["المساحة ", "سعر المتر المربع"],
        [
            ["101", "منطقة الرياض", "الرياض", "حي/النرجس", "مخطط/123", "قطعة 4", "1/1/2023", "سكني", "قطعة أرض", "1", "1000000", "500", "2000"],
            ["102", "منطقة الرياض", "الرياض", "حي/أخرى", "مخطط/أخرى", "قطعة 5", "3/31/2023", "سكني", "شقة", "1", "600000", "200", "3000"],
            ["", "", "", "", "", "", "", "", "", "", "", "", ""],
        ],
    )
    df = ingest_csv(path)
    assert len(df) == 3
    assert df["source_line"].tolist() == [2, 3, 4]
    first, last = df.iloc[0], df.iloc[1]
    assert first["transaction_date"] == pd.Timestamp("2023-01-01")
    assert last["transaction_date"] == pd.Timestamp("2023-03-31")
    assert first["source_district_ar"] == "حي/النرجس"
    assert first["city_district_ar"] == "الرياض/النرجس"
    assert first["district_ar"] == "النرجس"
    assert first["plan_ar"] == "مخطط/123"
    assert first["parcel_ar"] == "قطعة 4"
    assert first["property_type_ar"] == "قطعة أرض"
    assert first["reported_price_per_m2_raw"] == "2000"
    assert first["hijri_date"] == ""
    assert not df.loc[:1, ["flag_missing_value", "flag_invalid_hijri_date", "flag_invalid_date", "flag_malformed_row"]].any().any()
    assert df.loc[:1, "is_training_eligible"].all()
    assert last["flag_district_unknown"]
    assert df.iloc[2]["flag_blank_row"]
    assert df.iloc[2]["training_exclusion_reasons"] == "blank_row"


@pytest.mark.parametrize("quarter,date", [("Q2", "2023/04/01"), ("Q3", "2023/07/01")])
def test_2023_q2_q3_property_type_does_not_create_false_repeat(tmp_path, quarter, date):
    path = write_rows(
        tmp_path / f"MOJ-Sales-2023-{quarter}.csv",
        list(Q2_Q3_2023_COLUMNS),
        [
            ["منطقة الرياض", "الرياض", "الرياض/النرجس", "101", date, "1444/09/10", "سكني", "قطعة أرض", "1", "1000000", "500"],
            ["منطقة الرياض", "الرياض", "الرياض/النرجس", "102", date, "1444/09/10", "سكني", "شقة", "1", "1000000", "500"],
        ],
    )
    df = ingest_csv(path)
    assert df["property_type_ar"].tolist() == ["قطعة أرض", "شقة"]
    assert df["transaction_date"].eq(pd.Timestamp(date.replace("/", "-"))).all()
    assert df["repeat_group_size"].eq(1).all()
    assert not df["flag_repeated_row"].any()
    assert df["is_training_eligible"].all()


def test_2023_layout_must_match_its_named_quarter(tmp_path):
    path = write_rows(tmp_path / "MOJ-Sales-2023-Q4.csv", list(Q2_Q3_2023_COLUMNS), [])
    with pytest.raises(SchemaError):
        ingest_csv(path)


def test_v2_writes_q1_processed_file_with_extra_fields(tmp_path):
    source = write_rows(
        tmp_path / "MOJ-Sales-2023-Q1.csv",
        list(Q1_2023_COLUMNS)[:-2] + ["المساحة ", "سعر المتر المربع"],
        [["101", "منطقة الرياض", "الرياض", "حي/النرجس", "مخطط/123", "قطعة 4", "1/1/2023", "سكني", "قطعة أرض", "1", "1000000", "500", "2000"]],
    )
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    summary = run(source.name, source, tmp_path / "raw", tmp_path / "processed", tmp_path / "reports", expected_sha256=sha)
    processed = pd.read_parquet(tmp_path / "processed" / "moj_sales_2023_q1.parquet")
    assert summary["rows"]["source_rows"] == len(processed) == 1
    assert processed.loc[0, "source_district_ar"] == "حي/النرجس"
    assert processed.loc[0, "property_type_ar"] == "قطعة أرض"
    assert processed.loc[0, "is_training_eligible"]
    assert (tmp_path / "processed" / "moj_sales_2023_q1.summary.json").is_file()
    assert (tmp_path / "reports" / "ingest-summary-2023-q1.md").is_file()


def test_v2_keeps_existing_layout_output_identical(sample_csv):
    pd.testing.assert_frame_equal(ingest_csv(sample_csv), ingest_frozen_csv(sample_csv))


def test_optional_2023_source_details_do_not_exclude_sale(tmp_path):
    path = write_rows(
        tmp_path / "MOJ-Sales-2023-Q1.csv",
        list(Q1_2023_COLUMNS)[:-2] + ["المساحة ", "سعر المتر المربع"],
        [["101", "منطقة الرياض", "الرياض", "حي/النرجس", "", "", "1/1/2023", "سكني", "", "1", "1000000", "500", ""]],
    )
    row = ingest_csv(path).iloc[0]
    assert row["plan_ar"] == row["parcel_ar"] == row["property_type_ar"] == ""
    assert not row["flag_missing_value"]
    assert row["is_training_eligible"]


def test_v2_blocks_new_holdout_even_with_historical_override(tmp_path):
    with pytest.raises(HoldoutError, match="2026-Q3"):
        run(
            "MOJ-Sales-2026-Q3.csv",
            tmp_path / "missing.csv",
            tmp_path / "raw",
            tmp_path / "processed",
            tmp_path / "reports",
            allow_holdout=True,
            expected_sha256="0" * 64,
        )
    assert not (tmp_path / "processed").exists()
    with pytest.raises(HoldoutError, match="2026-Q3"):
        ingest_csv(tmp_path / "MOJ-Sales-2026-Q3.csv")
