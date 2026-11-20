"""Ingest MOJ quarterly CSVs, including the three official 2023 layouts.

This is a new ingestion version. The frozen ``ingest.py`` remains byte-identical
to the code used for the 2025-Q2/Q3 holdouts. V2 writes to separate output
folders so running it cannot replace those historical processed files.

Every source row, including blank and malformed ones, appears in the output
exactly once with its source line number. Nothing is dropped: problems are
recorded as boolean ``flag_*`` columns, and two cohorts are marked:

- ``is_training_eligible`` / ``training_exclusion_reasons``: clean rows the
  baseline may learn from (no integrity, scope, outlier or bulk flags).
- ``is_evaluation_eligible`` / ``evaluation_exclusion_reasons``: rows the
  baseline is scored on. Only integrity and scope flags exclude; outlier and
  bulk-cluster flags do not, because a real estimate cannot filter a sale by
  its own price.

Usage:
    python -m saudiestimate.ingest_v2 --file MOJ-Sales-2023-Q1.csv --sha256 AUDITED_HASH
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from saudiestimate.arabic import district_key, normalize_arabic, split_city_district
from saudiestimate.config import (
    DATA_PROCESSED,
    DATA_RAW,
    HOLDOUT_PERIODS,
    KEPT_CLASSES,
    RAW_SHA256,
    REGION_MAP,
    REPORTS_DIR,
    TRAINING_CLASSES,
)

DEFAULT_FILE = "MOJ-Sales-2023-Q1.csv"
V2_PROCESSED = DATA_PROCESSED / "v2"
V2_REPORTS = REPORTS_DIR / "ingest-v2"
# This quarter is the next untouched model holdout. Historical config.py must
# remain unchanged because its hash is part of the 2025-Q2/Q3 freezes.
V2_RESERVED_HOLDOUTS = frozenset({"2026-Q3"})

# Arabic source header -> English column name, in source order
SOURCE_COLUMNS = {
    "المنطقة": "region_raw",
    "المدينة": "city_raw",
    "المدينة / الحي": "city_district_raw",
    "الرقم المرجعي للصفقة": "reference_id",
    "تاريخ الصفقة ميلادي": "date_raw",
    "تاريخ الصفقة هجري": "hijri_date_raw",
    "تصنيف العقار": "property_class_raw",
    "عدد العقارات": "property_count_raw",
    "السعر": "price_raw",
    "المساحة": "area_raw",
}
RAW_FIELDS = list(SOURCE_COLUMNS.values())

# The publisher changed the layout for the first three quarters of 2023.
# Match both the period and the complete header; never guess a schema from a
# partial row. Keep the additional fields alongside the common output fields.
Q1_2023_COLUMNS = {
    "رقم مرجعي": "reference_id",
    "المنطقة": "region_raw",
    "المدينة": "city_raw",
    "الحي": "source_district_raw",
    "المخطط": "plan_raw",
    "رقم القطعة": "parcel_raw",
    "التاريخ": "date_raw",
    "تصنيف العقار": "property_class_raw",
    "نوع العقار": "property_type_raw",
    "عدد العقارات": "property_count_raw",
    "السعر بالريال السعودي": "price_raw",
    "المساحة": "area_raw",
    "سعر المتر المربع": "reported_price_per_m2_raw",
}
Q2_Q3_2023_COLUMNS = {
    **dict(list(SOURCE_COLUMNS.items())[:7]),
    "نوع العقار": "property_type_raw",
    **dict(list(SOURCE_COLUMNS.items())[7:]),
}
SPECIAL_COLUMNS = {
    "2023-Q1": Q1_2023_COLUMNS,
    "2023-Q2": Q2_Q3_2023_COLUMNS,
    "2023-Q3": Q2_Q3_2023_COLUMNS,
}
EXTRA_OUTPUT_COLUMNS = {
    "source_district_raw": "source_district_ar",
    "plan_raw": "plan_ar",
    "parcel_raw": "parcel_ar",
    "property_type_raw": "property_type_ar",
    "reported_price_per_m2_raw": "reported_price_per_m2_raw",
}

CLASS_CODES = {"سكني": "residential", "تجاري": "commercial", "زراعي": "agricultural"}
UNKNOWN_DISTRICT_KEYS = {"اخري", "اخرى"}  # "أخرى" = Other

# Plain number ("1250", "348.75") or correctly grouped thousands ("1,800,000.50")
_NUMBER_RE = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_HIJRI_RE = r"\d{4}/(?:0[1-9]|1[0-2])/(?:0[1-9]|[12]\d|30)"
_PERIOD_RE = re.compile(r"(\d{4})-Q([1-4])")


@dataclass(frozen=True)
class Thresholds:
    """Provisional plausibility limits, taken from reports/data-audit-2025-q1.md.

    Prices are assumed to be SAR and areas m² (unverified, see the audit).
    """

    price_floor: float = 5_000  # audited hard floor; rows at or below it are suspect
    price_extreme: float = 100_000_000
    area_tiny: float = 50
    area_huge: float = 1_000_000
    ppm_low: float = 10  # price per m²
    ppm_high: float = 50_000
    bulk_cluster_min_rows: int = 20  # identical-except-reference groups this big


# (flag column, excludes from training?, excludes from evaluation?, description).
# Order is the order of the *_exclusion_reasons strings and the summary waterfall.
# Integrity and scope flags exclude from both cohorts. Outlier and bulk flags
# exclude from training only. Informational flags exclude from neither.
FLAGS: list[tuple[str, bool, bool, str]] = [
    ("flag_blank_row", True, True, "every field empty"),
    ("flag_malformed_row", True, True, "wrong number of fields"),
    ("flag_missing_value", True, True, "a required field is empty"),
    ("flag_invalid_date", True, True, "Gregorian date not parseable in the source quarter's format"),
    ("flag_date_outside_period", True, True, "date outside the quarter named in the file name"),
    ("flag_invalid_hijri_date", True, True, "Hijri date not a valid YYYY/MM/DD"),
    ("flag_invalid_price", True, True, "price missing, malformed or not positive"),
    ("flag_invalid_area", True, True, "area missing, malformed or not positive"),
    ("flag_invalid_property_count", True, True, "property count missing, malformed or < 1"),
    ("flag_unknown_class", True, True, "property class not in KEPT_CLASSES"),
    ("flag_duplicate_reference", True, True, "reference number appears more than once"),
    ("flag_multi_property", True, True, "more than one property; price/area meaning unverified"),
    ("flag_bulk_cluster", True, False, "in a large group of rows identical except reference"),
    ("flag_price_at_floor", True, False, "price at or below the audited 5,000 floor"),
    ("flag_price_extreme", True, False, "price at or above the extreme threshold"),
    ("flag_area_tiny", True, False, "area below the tiny threshold"),
    ("flag_area_huge", True, False, "area at or above the huge threshold"),
    ("flag_ppm_low", True, False, "price per m² below the low threshold"),
    ("flag_ppm_high", True, False, "price per m² above the high threshold"),
    ("flag_repeated_row", False, False, "identical to another row except reference (informational)"),
    ("flag_district_unknown", False, False, "district is 'أخرى' (Other); city still usable"),
    ("flag_district_city_mismatch", False, False, "city part of city/district differs from city"),
]
OUT_OF_SCOPE = "out_of_scope_class"


COHORTS = {
    # cohort -> (eligibility column, reasons column, FLAGS index of its "excludes" bool)
    "training": ("is_training_eligible", "training_exclusion_reasons", 1),
    "evaluation": ("is_evaluation_eligible", "evaluation_exclusion_reasons", 2),
}


class HoldoutError(RuntimeError):
    """Raised when code would touch a quarter reserved for the final evaluation."""


def file_period(name: str) -> str | None:
    """'MOJ-Sales-2025-Q2.csv' -> '2025-Q2'."""
    m = _PERIOD_RE.search(Path(name).name)
    return f"{m.group(1)}-Q{m.group(2)}" if m else None


def check_not_holdout(period: str | None, allow_holdout: bool = False) -> None:
    if period and period.upper() in V2_RESERVED_HOLDOUTS:
        raise HoldoutError(
            f"{period} is reserved for the next model holdout; v2 ingestion is blocked until a new evaluation is frozen."
        )
    if period and period.upper() in {p.upper() for p in HOLDOUT_PERIODS} and not allow_holdout:
        raise HoldoutError(
            f"{period} is reserved for the final evaluation (config.HOLDOUT_PERIODS). "
            "It may only be read by the frozen final-holdout run."
        )


class ChecksumError(RuntimeError):
    """Raised when a raw file does not match its audited SHA-256."""


class SchemaError(ValueError):
    """Raised when the CSV header is not the expected MOJ header."""


# --------------------------------------------------------------------------- raw file


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_raw_file(
    name: str,
    raw_dir: Path = DATA_RAW,
    source: Path | None = None,
    expected_sha256: str | None = None,
) -> Path:
    """Make sure ``raw_dir/name`` exists, byte-identical to the audited file.

    If it is missing it is copied from ``source`` (a file, or a directory
    containing ``name``). The checksum is verified before and after copying;
    an existing file is never overwritten.
    """
    expected = expected_sha256 or RAW_SHA256.get(name)
    if expected is None:
        raise ChecksumError(f"No audited SHA-256 recorded for {name} in config.RAW_SHA256")
    dest = Path(raw_dir) / name

    if not dest.exists():
        if source is None:
            raise FileNotFoundError(f"{dest} is missing; pass --source to copy it in")
        src = Path(source)
        if src.is_dir():
            src = src / name
        if sha256_file(src) != expected:
            raise ChecksumError(f"{src} does not match the audited SHA-256; not copied")
        dest.parent.mkdir(parents=True, exist_ok=True)
        partial = dest.with_name(dest.name + ".partial")
        shutil.copyfile(src, partial)
        if sha256_file(partial) != expected:
            partial.unlink()
            raise ChecksumError(f"Copy of {src} does not match the audited SHA-256")
        partial.replace(dest)

    actual = sha256_file(dest)
    if actual != expected:
        raise ChecksumError(f"{dest} SHA-256 {actual} != audited {expected}")
    return dest


# --------------------------------------------------------------------------- parsing


def read_raw_rows(path: Path) -> pd.DataFrame:
    """Read every data line as strings, with its 1-based source line number.

    Uses the csv module so blank and short/long rows are kept rather than
    skipped or rejected. The UTF-8 BOM is removed by the ``utf-8-sig`` codec.
    """
    period = file_period(path.name)
    columns = SPECIAL_COLUMNS.get(period, SOURCE_COLUMNS)
    source_fields = list(columns.values())
    extra_fields = [name for name in source_fields if name not in RAW_FIELDS]
    n = len(source_fields)
    records, lines, widths = [], [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = [h.strip() for h in next(reader, [])]
        if header != list(columns):
            raise SchemaError(f"Unexpected header in {path}: {header}")
        for row in reader:
            lines.append(reader.line_num)
            widths.append(len(row))
            source = dict(zip(source_fields, (row + [""] * n)[:n]))
            if period == "2023-Q1":
                # Q1 has no Hijri column. Its district is a separate field of
                # the form "حي/<name>"; construct the common city/district
                # value while retaining the publisher's original field.
                district = re.sub(r"^حي\s*/\s*", "", source["source_district_raw"].strip())
                source["city_district_raw"] = (
                    f"{source['city_raw']}/{district}" if source["city_raw"].strip() and district else ""
                )
                source["hijri_date_raw"] = ""
            records.append(source)
    df = pd.DataFrame(records, columns=RAW_FIELDS + extra_fields, dtype="str")
    df.insert(0, "source_line", pd.array(lines, dtype="int64"))
    df["field_count"] = pd.array(widths, dtype="int64")
    df["expected_field_count"] = n
    return df


def parse_number(values: pd.Series) -> pd.Series:
    """Parse comma-grouped numbers to float; anything malformed becomes NaN."""
    s = values.astype("str").str.strip()
    ok = s.str.fullmatch(_NUMBER_RE)
    out = pd.Series(np.nan, index=s.index, dtype="float64")
    out[ok] = s[ok].str.replace(",", "", regex=False).astype("float64")
    return out


def _period_bounds(path: Path) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    m = _PERIOD_RE.search(Path(path).name)
    if not m:
        return None
    start = pd.Period(year=int(m.group(1)), quarter=int(m.group(2)), freq="Q")
    return start.start_time.normalize(), start.end_time.normalize()


def _keys(values: pd.Series, fn) -> pd.Series:
    """Apply a key function once per distinct value (fast on 65k rows)."""
    uniq = values.unique()
    return values.map(dict(zip(uniq, (fn(v) for v in uniq)))).astype("str")


def ingest_csv(path: Path, thresholds: Thresholds = Thresholds()) -> pd.DataFrame:
    """Parse and flag one raw MOJ CSV. Returns one output row per source row."""
    path = Path(path)
    if file_period(path.name) in V2_RESERVED_HOLDOUTS:
        raise HoldoutError(f"{file_period(path.name)} is reserved; do not parse it before the next model freeze")
    t = thresholds
    raw = read_raw_rows(path)
    s = {c: raw[c].str.strip() for c in RAW_FIELDS}
    period = file_period(path.name)
    extra_fields = [c for c in raw.columns if c in EXTRA_OUTPUT_COLUMNS]

    out = pd.DataFrame({"source_file": path.name, "source_line": raw["source_line"]})
    out["reference_id"] = s["reference_id"]
    for name in extra_fields:
        out[EXTRA_OUTPUT_COLUMNS[name]] = raw[name].str.strip()

    # Display names (outer whitespace trimmed only) and matching keys
    split = [split_city_district(v) for v in raw["city_district_raw"]]
    out["region_ar"] = s["region_raw"]
    out["city_ar"] = s["city_raw"]
    out["city_district_ar"] = s["city_district_raw"]
    out["district_ar"] = pd.Series([d for _, d in split], index=raw.index, dtype="str")
    district_city = pd.Series([c for c, _ in split], index=raw.index, dtype="str")
    out["region_key"] = _keys(s["region_raw"], lambda v: normalize_arabic(REGION_MAP.get(v, v)))
    out["city_key"] = _keys(s["city_raw"], normalize_arabic)
    out["district_key"] = _keys(out["district_ar"], district_key)

    # Dates
    date_format = "%m/%d/%Y" if period == "2023-Q1" else "%Y/%m/%d"
    out["transaction_date"] = pd.to_datetime(s["date_raw"], format=date_format, errors="coerce")
    out["hijri_date"] = s["hijri_date_raw"]

    # Class and numbers
    out["property_class_ar"] = s["property_class_raw"]
    out["property_class"] = s["property_class_raw"].map(CLASS_CODES).fillna("").astype("str")
    count = parse_number(s["property_count_raw"])
    count_ok = count.notna() & (count >= 1) & (count % 1 == 0)
    out["property_count"] = pd.array(count.where(count_ok), dtype="Int64")
    out["price_sar"] = parse_number(s["price_raw"])
    out["area_m2"] = parse_number(s["area_raw"])
    price_ok = out["price_sar"] > 0
    area_ok = out["area_m2"] > 0
    out["price_per_m2"] = (out["price_sar"] / out["area_m2"]).where(price_ok & area_ok)

    # ---- flags
    blank = pd.concat(s, axis=1).eq("").all(axis=1)
    live = ~blank  # every other flag applies to non-blank rows only
    f = {}
    f["flag_blank_row"] = blank
    f["flag_malformed_row"] = live & (raw["field_count"] != raw["expected_field_count"])
    required = [c for c in RAW_FIELDS if period != "2023-Q1" or c != "hijri_date_raw"]
    # Source-only details such as plan, parcel, property type and published
    # price/m² are optional metadata; an empty value must not discard a sale.
    # Q1's separate district remains required through city_district_raw.
    f["flag_missing_value"] = live & raw[required].apply(lambda col: col.str.strip().eq("")).any(axis=1)
    f["flag_invalid_date"] = live & out["transaction_date"].isna()
    bounds = _period_bounds(path)
    if bounds:
        d = out["transaction_date"]
        f["flag_date_outside_period"] = live & d.notna() & ((d < bounds[0]) | (d > bounds[1]))
    else:
        f["flag_date_outside_period"] = pd.Series(False, index=raw.index)
    f["flag_invalid_hijri_date"] = (
        live & ~s["hijri_date_raw"].str.fullmatch(_HIJRI_RE)
        if period != "2023-Q1" else pd.Series(False, index=raw.index)
    )
    f["flag_invalid_price"] = live & ~price_ok
    f["flag_invalid_area"] = live & ~area_ok
    f["flag_invalid_property_count"] = live & ~count_ok
    f["flag_unknown_class"] = live & ~s["property_class_raw"].isin(KEPT_CLASSES)

    ref = s["reference_id"]
    f["flag_duplicate_reference"] = live & (ref != "") & ref.duplicated(keep=False)

    f["flag_multi_property"] = live & count_ok & (count > 1)

    # Strict identity uses all available source fields. A common-field match
    # across vintages is a separate diagnostic: different parcels can be real
    # independent sales and must not be silently called exact repeats.
    same_fields = [c for c in RAW_FIELDS if c != "reference_id"] + extra_fields
    repeat_values = pd.concat([pd.concat(s, axis=1), raw[extra_fields].apply(lambda col: col.str.strip())], axis=1)
    group_size = (
        repeat_values.groupby(same_fields, sort=False)["reference_id"].transform("size").where(live, 0)
    )
    out["repeat_group_size"] = group_size.astype("int64")
    f["flag_repeated_row"] = live & (group_size >= 2)
    f["flag_bulk_cluster"] = live & (group_size >= t.bulk_cluster_min_rows)

    price, area, ppm = out["price_sar"], out["area_m2"], out["price_per_m2"]
    f["flag_price_at_floor"] = live & price_ok & (price <= t.price_floor)
    f["flag_price_extreme"] = live & price_ok & (price >= t.price_extreme)
    f["flag_area_tiny"] = live & area_ok & (area < t.area_tiny)
    f["flag_area_huge"] = live & area_ok & (area >= t.area_huge)
    f["flag_ppm_low"] = live & ppm.notna() & (ppm < t.ppm_low)
    f["flag_ppm_high"] = live & ppm.notna() & (ppm > t.ppm_high)

    f["flag_district_unknown"] = live & out["district_key"].isin(UNKNOWN_DISTRICT_KEYS)
    f["flag_district_city_mismatch"] = live & (
        _keys(district_city, normalize_arabic) != out["city_key"]
    )

    for name, *_ in FLAGS:
        out[name] = f[name].fillna(False).astype("bool")

    # ---- eligibility: training and evaluation cohorts
    in_scope = s["property_class_raw"].isin(TRAINING_CLASSES)
    scope = np.where(live & ~in_scope, OUT_OF_SCOPE, "")
    for ok_col, reasons_col, idx in COHORTS.values():
        parts = [scope] + [np.where(out[fl[0]], fl[0].removeprefix("flag_"), "") for fl in FLAGS if fl[idx]]
        joined = [";".join(x for x in row if x) for row in zip(*parts)]
        out[reasons_col] = pd.Series(joined, index=raw.index, dtype="str")
        out[ok_col] = out[reasons_col] == ""
    return out


# --------------------------------------------------------------------------- summary


def reason_order(cohort: str) -> list[str]:
    idx = COHORTS[cohort][2]
    return [OUT_OF_SCOPE] + [fl[0].removeprefix("flag_") for fl in FLAGS if fl[idx]]


def build_summary(df: pd.DataFrame, raw_path: Path, sha256: str, thresholds: Thresholds) -> dict:
    live = ~df["flag_blank_row"]
    dates = df.loc[live, "transaction_date"]
    summary = {
        "source_file": Path(raw_path).name,
        "source_sha256": sha256,
        "thresholds": asdict(thresholds),
        "training_classes": TRAINING_CLASSES,
        "rows": {
            "source_rows": int(len(df)),
            "blank_rows": int(df["flag_blank_row"].sum()),
            "non_blank_rows": int(live.sum()),
            "training_eligible": int(df["is_training_eligible"].sum()),
            "training_excluded": int((~df["is_training_eligible"]).sum()),
            "evaluation_eligible": int(df["is_evaluation_eligible"].sum()),
            "evaluation_excluded": int((~df["is_evaluation_eligible"]).sum()),
        },
        "date_range": [str(dates.min().date()), str(dates.max().date())] if dates.notna().any() else None,
        "by_class": {str(k): int(v) for k, v in df.loc[live, "property_class_ar"].value_counts().items()},
        "flag_counts": {n: int(df[n].sum()) for n, *_ in FLAGS},
    }
    for cohort, (ok_col, reasons_col, _) in COHORTS.items():
        order = reason_order(cohort)
        reasons = df[reasons_col].str.split(";").explode()
        first = df.loc[~df[ok_col], reasons_col].str.split(";").str[0]
        summary[f"{cohort}_exclusion_reason_counts"] = {r: int((reasons == r).sum()) for r in order}
        summary[f"{cohort}_first_reason"] = {r: int((first == r).sum()) for r in order if (first == r).any()}
    return summary


def summary_markdown(summary: dict) -> str:
    r = summary["rows"]
    descr = {n.removeprefix("flag_"): d for n, *_, d in FLAGS}
    descr[OUT_OF_SCOPE] = f"class not in scope {summary['training_classes']}"
    lines = [
        f"# Ingestion summary: {summary['source_file']}",
        "",
        "Generated by `python -m saudiestimate.ingest_v2`; do not edit by hand.",
        "",
        f"- SHA-256: `{summary['source_sha256']}` (matched the supplied or configured checksum)",
        f"- Date range: {summary['date_range'][0]} to {summary['date_range'][1]}" if summary["date_range"] else "- Date range: none",
        f"- Source rows: {r['source_rows']:,} (blank {r['blank_rows']:,}, non-blank {r['non_blank_rows']:,})",
        f"- Training-eligible: **{r['training_eligible']:,}**; excluded: {r['training_excluded']:,}",
        f"- Evaluation-eligible: **{r['evaluation_eligible']:,}**; excluded: {r['evaluation_excluded']:,}",
        "- All source rows are in the processed file. Exclusion only sets `is_training_eligible` / `is_evaluation_eligible` to false.",
        "",
        "## Exclusion reasons",
        "",
        "A row can have several reasons. *First* assigns each excluded row to its first reason in this order, so each *First* column sums to that cohort's excluded total. "
        "Outlier and bulk-cluster flags exclude from training only, because a real estimate cannot filter a sale by its own price.",
        "",
        "| Reason | Rows with reason | Training: excludes / first | Evaluation: excludes / first | Meaning |",
        "|---|---:|---:|---:|---|",
    ]
    ev_counts = summary["evaluation_exclusion_reason_counts"]
    for reason, n in summary["training_exclusion_reason_counts"].items():
        tf = summary["training_first_reason"].get(reason, 0)
        ev = f"yes / {summary['evaluation_first_reason'].get(reason, 0):,}" if reason in ev_counts else "no"
        lines.append(f"| `{reason}` | {n:,} | yes / {tf:,} | {ev} | {descr[reason]} |")
    lines += ["", "## Informational flags (exclude from neither cohort)", "", "| Flag | Rows |", "|---|---:|"]
    for name, ex_train, ex_eval, desc in FLAGS:
        if not ex_train and not ex_eval:
            lines.append(f"| `{name}` | {summary['flag_counts'][name]:,} |")
    lines += ["", "## Thresholds (frozen, see reports/baseline-freeze.md)", ""]
    lines += [f"- `{k}` = {v:,}" for k, v in summary["thresholds"].items()]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- CLI


def output_stem(name: str) -> str:
    return Path(name).name.split(".")[0].lower().replace("-", "_")


def run(
    name: str = DEFAULT_FILE,
    source: Path | None = None,
    raw_dir: Path = DATA_RAW,
    processed_dir: Path = V2_PROCESSED,
    reports_dir: Path = V2_REPORTS,
    allow_holdout: bool = False,
    expected_sha256: str | None = None,
) -> dict:
    check_not_holdout(file_period(name), allow_holdout)  # before the file is opened or hashed
    raw_path = ensure_raw_file(name, raw_dir=raw_dir, source=source, expected_sha256=expected_sha256)
    sha = sha256_file(raw_path)
    thresholds = Thresholds()
    df = ingest_csv(raw_path, thresholds)
    summary = build_summary(df, raw_path, sha, thresholds)

    stem = output_stem(name)
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(processed_dir / f"{stem}.parquet", index=False)
    (processed_dir / f"{stem}.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    Path(reports_dir).mkdir(parents=True, exist_ok=True)
    period = stem.removeprefix("moj_sales_").replace("_", "-")
    (Path(reports_dir) / f"ingest-summary-{period}.md").write_text(summary_markdown(summary), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default=DEFAULT_FILE, help="raw file name (must have an audited SHA-256)")
    p.add_argument("--source", type=Path, help="file or directory to copy the raw file from if missing")
    p.add_argument("--final-holdout", action="store_true", help="allow ingesting a HOLDOUT_PERIODS quarter")
    p.add_argument("--sha256", help="expected SHA-256 for a file not in config.RAW_SHA256 (holdout)")
    args = p.parse_args(argv)
    summary = run(args.file, args.source, allow_holdout=args.final_holdout, expected_sha256=args.sha256)
    print(json.dumps(summary["rows"], indent=2))


if __name__ == "__main__":
    main()
