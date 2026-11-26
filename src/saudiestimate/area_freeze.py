"""Freeze and verify the area-aware baseline before a new 2025-Q3 holdout.

This is a separate version. It never changes the original baseline freeze and
never opens 2025-Q3. The already-seen 2025-Q2 quarter may enter training here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from saudiestimate.area_baseline import AREA_BINS, fit_area_model
from saudiestimate.baseline import BaselineRules, _flag_policy, scope_rows
from saudiestimate.config import DATA_PROCESSED, DATA_RAW, RAW_SHA256, REPORTS_DIR, ROOT
from saudiestimate.ingest import Thresholds, sha256_file

TRAIN_PERIODS = ("2024-Q4", "2025-Q1", "2025-Q2")
NEXT_HOLDOUT = "2025-Q3"
Q2_SHA256 = "de0d53a171a05f4af6a15817df15b3239e1f5d337fedf44c80af76d2ff828b97"
FREEZE_PATH = REPORTS_DIR / "area-baseline-freeze.json"
REPORT_PATH = REPORTS_DIR / "area-baseline-freeze.md"
BASE_TABLE_PATH = ROOT / "models/area_baseline_base_2024q4_2025q2.csv"
AREA_TABLE_PATH = ROOT / "models/area_baseline_district_area_2024q4_2025q2.csv"
CODE_NAMES = ("arabic.py", "config.py", "ingest.py", "baseline.py", "area_baseline.py", "area_freeze.py")


class AreaFreezeError(RuntimeError):
    """An input, rule, code file, or model artifact differs from the freeze."""


def table_bytes(table: pd.DataFrame) -> bytes:
    return table.to_csv(index=False, lineterminator="\n").encode("utf-8")


def _period_paths(period: str, raw_dir: Path, processed_dir: Path) -> tuple[Path, Path, Path]:
    year, quarter = period.split("-")
    raw = raw_dir / f"MOJ-Sales-{period}.csv"
    stem = f"moj_sales_{year}_{quarter.lower()}"
    return raw, processed_dir / f"{stem}.parquet", processed_dir / f"{stem}.summary.json"


def build_area_freeze(
    raw_dir: Path = DATA_RAW, processed_dir: Path = DATA_PROCESSED
) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Fit only the declared training quarters and fingerprint every dependency."""
    raw_dir, processed_dir = Path(raw_dir), Path(processed_dir)
    rules = BaselineRules()
    inputs, frames = [], []
    for period in TRAIN_PERIODS:
        raw, processed, summary_path = _period_paths(period, raw_dir, processed_dir)
        expected = Q2_SHA256 if period == "2025-Q2" else RAW_SHA256[raw.name]
        raw_hash = sha256_file(raw)
        if raw_hash != expected:
            raise AreaFreezeError(f"{period}: raw checksum differs from the recorded source")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if summary["source_sha256"] != raw_hash:
            raise AreaFreezeError(f"{period}: ingestion summary has a different source checksum")
        frame = pd.read_parquet(processed)
        dates = frame["transaction_date"].dropna()
        year, quarter = period.split("-Q")
        start = pd.Timestamp(int(year), 3 * (int(quarter) - 1) + 1, 1)
        end = start + pd.offsets.QuarterEnd()
        if dates.empty or not dates.between(start, end).all():
            raise AreaFreezeError(f"{period}: processed transaction dates lie outside the quarter")
        frames.append(frame)
        inputs.append({
            "period": period,
            "raw_file": f"data/raw/{raw.name}",
            "raw_sha256": raw_hash,
            "processed_file": f"data/processed/{processed.name}",
            "processed_sha256": sha256_file(processed),
            "summary_file": f"data/processed/{summary_path.name}",
            "summary_sha256": sha256_file(summary_path),
            "training_rows": int(len(scope_rows(frame, rules, "training"))),
        })

    model = fit_area_model(pd.concat(frames, ignore_index=True), rules)
    base_bytes = table_bytes(model.base_table)
    area_bytes = table_bytes(model.area_table)
    package_dir = Path(__file__).resolve().parent
    freeze = {
        "version": "area-baseline-v1",
        "status": "frozen",
        "train_periods": list(TRAIN_PERIODS),
        "holdout_period": NEXT_HOLDOUT,
        "rules": rules.as_json(),
        "area_bins_m2": [*AREA_BINS[:-1], "inf"],
        "ingestion_thresholds": asdict(Thresholds()),
        "flag_policy": _flag_policy(),
        "inputs": inputs,
        "total_training_rows": sum(item["training_rows"] for item in inputs),
        "base_lookup": {
            "file": str(BASE_TABLE_PATH.relative_to(ROOT)),
            "sha256": hashlib.sha256(base_bytes).hexdigest(),
            "groups": {level: int((model.base_table["level"] == level).sum()) for level in rules.levels},
        },
        "area_lookup": {
            "file": str(AREA_TABLE_PATH.relative_to(ROOT)),
            "sha256": hashlib.sha256(area_bytes).hexdigest(),
            "groups": int(len(model.area_table)),
        },
        "code_sha256": {
            f"src/saudiestimate/{name}": sha256_file(package_dir / name) for name in CODE_NAMES
        },
    }
    return freeze, model.base_table, model.area_table


def verify_area_freeze(path: Path = FREEZE_PATH) -> dict:
    """Rebuild from training data and fail before any future holdout is opened."""
    saved = json.loads(Path(path).read_text(encoding="utf-8"))
    current, base, area = build_area_freeze()
    if {k: v for k, v in saved.items() if k != "frozen_on"} != current:
        raise AreaFreezeError("Area freeze differs from current code, rules, or training inputs")
    for entry, content in ((saved["base_lookup"], table_bytes(base)), (saved["area_lookup"], table_bytes(area))):
        artifact = ROOT / entry["file"]
        if not artifact.is_file() or artifact.read_bytes() != content:
            raise AreaFreezeError(f"Frozen lookup artifact differs: {artifact}")
    return saved


def run_freeze() -> dict:
    """Write a new freeze once; never overwrite an earlier record or model."""
    destinations = (FREEZE_PATH, REPORT_PATH, BASE_TABLE_PATH, AREA_TABLE_PATH)
    if any(path.exists() for path in destinations):
        raise FileExistsError("Area freeze already exists; verify it rather than overwrite it")
    freeze, base, area = build_area_freeze()
    freeze["frozen_on"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    BASE_TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    BASE_TABLE_PATH.write_bytes(table_bytes(base))
    AREA_TABLE_PATH.write_bytes(table_bytes(area))
    FREEZE_PATH.write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(
        "# Area baseline freeze\n\n"
        f"Frozen at {freeze['frozen_on']} after the original 2025-Q2 holdout. "
        f"Train: {', '.join(TRAIN_PERIODS)} ({freeze['total_training_rows']:,} eligible sales). "
        f"Reserved holdout: **{NEXT_HOLDOUT}**. No {NEXT_HOLDOUT} data were read.\n\n"
        "The area lookup uses left-closed bands [0,100), [100,200), [200,400), "
        "[400,800), [800,1600), [1600,inf) m² and requires at least 10 training sales "
        "per district and band. Other rows use the unchanged district → city → region → "
        "national fallback. Only single-property residential training-eligible sales fit "
        "the medians.\n\n"
        f"Area lookup groups: {freeze['area_lookup']['groups']:,}; "
        f"SHA-256 `{freeze['area_lookup']['sha256']}`. "
        f"Base lookup SHA-256 `{freeze['base_lookup']['sha256']}`.\n\n"
        f"Complete input, code, rule and policy checksums: `{FREEZE_PATH.relative_to(ROOT)}`. "
        "Run `python -m saudiestimate.area_freeze verify` immediately before "
        "opening the 2025-Q3 holdout. The original baseline freeze and Q2 final result "
        "remain separate and unchanged.\n",
        encoding="utf-8",
    )
    verify_area_freeze()
    return freeze


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "verify"))
    args = parser.parse_args()
    if args.action == "freeze":
        result = run_freeze()
        print({"train_periods": result["train_periods"], "total_training_rows": result["total_training_rows"], "holdout_period": result["holdout_period"]})
    else:
        result = verify_area_freeze()
        print({"status": result["status"], "holdout_period": result["holdout_period"]})


if __name__ == "__main__":
    main()
