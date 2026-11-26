"""One-time 2025-Q3 evaluation of the frozen area-aware baseline."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from saudiestimate.area_baseline import AreaModel, area_band, predict_area_model
from saudiestimate.area_freeze import (
    AREA_TABLE_PATH,
    BASE_TABLE_PATH,
    FREEZE_PATH,
    NEXT_HOLDOUT,
    TRAIN_PERIODS,
    verify_area_freeze,
)
from saudiestimate.baseline import BaselineRules, TARGET, error_metrics, predict, scope_rows
from saudiestimate.config import DATA_PROCESSED, DATA_RAW, REPORTS_DIR
from saudiestimate.ingest import sha256_file

Q3_SHA256 = "37388aebd1bdb7e31d80c6316867c3ba04121fb70deefd5c310aa6397b2dee5a"
SOURCE_URL = "https://open.data.gov.sa/en/datasets/view/5948497a-d84f-45a4-944c-50c59cff9629/resources"
RAW_PATH = DATA_RAW / "MOJ-Sales-2025-Q3.csv"
PROCESSED_PATH = DATA_PROCESSED / "moj_sales_2025_q3.parquet"
SUMMARY_PATH = DATA_PROCESSED / "moj_sales_2025_q3.summary.json"
REPORT_PATH = REPORTS_DIR / "area-baseline-final-holdout-2025-q3.md"


def _pct(value: float) -> str:
    return "–" if pd.isna(value) else f"{value * 100:.1f}%"


def _row(label: str, metrics: dict) -> str:
    return (
        f"| {label} | {metrics['n']:,} | {_pct(metrics['coverage'])} | "
        f"{_pct(metrics['mdape'])} | {_pct(metrics['within_20pct'])} | "
        f"{_pct(metrics['median_pct_error'])} |"
    )


def _check_holdout_source() -> str:
    raw_hash = sha256_file(RAW_PATH)
    if raw_hash != Q3_SHA256:
        raise ValueError("Q3 raw file differs from the official CSV checked before evaluation")
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    if summary["source_sha256"] != raw_hash:
        raise ValueError("Q3 processed summary is not linked to the verified raw file")
    return raw_hash


def run() -> Path:
    """Verify frozen training artifacts before opening Q3; never overwrite a result."""
    if REPORT_PATH.exists():
        raise FileExistsError(f"One-time holdout report already exists: {REPORT_PATH}")
    freeze = verify_area_freeze()
    if freeze["holdout_period"] != NEXT_HOLDOUT or tuple(freeze["train_periods"]) != TRAIN_PERIODS:
        raise ValueError("The area freeze declares a different evaluation protocol")
    raw_hash = _check_holdout_source()
    base = pd.read_csv(BASE_TABLE_PATH)
    area = pd.read_csv(AREA_TABLE_PATH)
    rules = BaselineRules.from_dict(freeze["rules"])
    model = AreaModel(base, area, rules)
    frame = pd.read_parquet(PROCESSED_PATH)
    ingested = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    if len(frame) != ingested["rows"]["source_rows"]:
        raise ValueError("Q3 processed row count differs from its ingestion summary")
    dates = frame["transaction_date"].dropna()
    if dates.empty or not dates.between(pd.Timestamp("2025-07-01"), pd.Timestamp("2025-09-30")).all():
        raise ValueError("Holdout dates are not all in 2025-Q3")
    if dates.min() <= pd.Timestamp("2025-06-30"):
        raise ValueError("Holdout overlaps the training period")

    lines = [
        "# Area-aware baseline: final 2025-Q3 holdout",
        "",
        "This is the first and only evaluation of the area-aware candidate on 2025-Q3. "
        "Training and code matched the earlier area freeze before the holdout was opened. "
        "The original model is compared on exactly the same Q3 sales and the same refitted training quarters.",
        "",
        "## Provenance and scope",
        "",
        f"- Official Ministry of Justice dataset: {SOURCE_URL}",
        f"- Official CSV and local raw file have the same SHA-256: `{raw_hash}`.",
        f"- Freeze: `{FREEZE_PATH.relative_to(FREEZE_PATH.parents[1])}`; training: {', '.join(TRAIN_PERIODS)} "
        f"({freeze['total_training_rows']:,} eligible sales).",
        f"- Q3 source rows: {len(frame):,}; dates: {dates.min().date()} to {dates.max().date()}.",
        f"- Processed Q3 SHA-256: `{sha256_file(PROCESSED_PATH)}`.",
        f"- Evaluation code SHA-256: `{sha256_file(Path(__file__))}`.",
        "",
        "## Headline results",
        "",
        "| Model and cohort | Sales | Coverage | MdAPE | Within ±20% | Median signed error |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for cohort in ("primary", "filtered"):
        rows = scope_rows(frame, rules, cohort)
        base_pred = predict(base, rows, rules)
        area_pred = predict_area_model(model, rows)
        if not base_pred.index.equals(area_pred.index):
            raise ValueError("Model predictions are not aligned")
        base_metrics = error_metrics(rows[TARGET], base_pred["pred_ppm"])
        area_metrics = error_metrics(rows[TARGET], area_pred["pred_ppm"])
        lines.extend([
            _row(f"Original / {cohort}", base_metrics),
            _row(f"Area-aware / {cohort}", area_metrics),
        ])
        if cohort == "primary":
            share = (area_pred["level"] == "district_area").mean() if len(rows) else float("nan")
            lines.extend([
                "",
                f"Area-specific lookup was used for {_pct(share)} of primary sales; remaining sales used the unchanged fallback.",
                "",
                "### Primary results by area band",
                "",
                "| Area (m²) | Sales | Original MdAPE | Area-aware MdAPE |",
                "|---|---:|---:|---:|",
            ])
            band = area_band(rows["area_m2"])
            labels = ("<100", "100–199", "200–399", "400–799", "800–1,599", "≥1,600")
            for number, label in enumerate(labels):
                mask = band == number
                n = int(mask.sum())
                old = error_metrics(rows.loc[mask, TARGET], base_pred.loc[mask, "pred_ppm"])
                new = error_metrics(rows.loc[mask, TARGET], area_pred.loc[mask, "pred_ppm"])
                lines.append(f"| {label} | {n:,} | {_pct(old['mdape'])} | {_pct(new['mdape'])} |")
            lines.extend([
                "",
                "The primary cohort includes price outliers and bulk clusters; the filtered cohort excludes them "
                "using their recorded price and can look more favorable. MdAPE and within ±20% are computed "
                "among estimated sales; coverage counts every scoped sale.",
            ])
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This single quarter tests the frozen candidate. Do not tune area bands on Q3 and then re-report Q3 "
        "as an untouched holdout. Data lack building type, age, condition and other property features, "
        "so this remains a coarse estimate rather than a property appraisal.",
        "",
    ])
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    return REPORT_PATH


if __name__ == "__main__":
    print(run())
