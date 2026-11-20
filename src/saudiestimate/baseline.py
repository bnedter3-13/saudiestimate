"""Transparent median price-per-m² baseline with a hierarchical fallback.

For each sale the estimate is the median price per m² of the training sales
in the most specific group with at least ``min_sales`` sales:

    district (class, region, city, district)
    -> city (class, region, city)
    -> region (class, region)
    -> national (class)

Estimated price = estimated price per m² x area.

Cohorts (columns set by ``saudiestimate.ingest``):
    training  ``is_training_eligible``    the rows medians are computed from
    primary   ``is_evaluation_eligible``  headline evaluation: every valid
              single-property residential sale, outliers and bulk sales included
    filtered  ``is_training_eligible``    secondary evaluation on clean rows only

Commands:
    python -m saudiestimate.baseline explore --train 2024-Q4 --eval 2025-Q1
    python -m saudiestimate.baseline freeze                    # final training: 2024-Q4 + 2025-Q1
    python -m saudiestimate.baseline holdout --eval 2025-Q2    # once, after freezing
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from saudiestimate.config import (
    DATA_PROCESSED,
    DATA_RAW,
    HOLDOUT_PERIODS,
    RAW_SHA256,
    REPORTS_DIR,
    ROOT,
    TRAINING_CLASSES,
)
from saudiestimate.ingest import (
    CLASS_CODES,
    FLAGS,
    HoldoutError,
    Thresholds,
    check_not_holdout,
    reason_order,
    sha256_file,
)

__all__ = ["HoldoutError", "FreezeError", "BaselineRules"]  # HoldoutError re-exported

MODELS_DIR = ROOT / "models"
PACKAGE_DIR = Path(__file__).resolve().parent
FREEZE_JSON = REPORTS_DIR / "baseline-freeze.json"
FINAL_TRAIN_PERIODS = ("2024-Q4", "2025-Q1")

# Group keys per level, most specific first. Region is part of every key so
# that same-named cities/districts in different regions are never merged.
LEVEL_KEYS: dict[str, list[str]] = {
    "district": ["property_class", "region_key", "city_key", "district_key"],
    "city": ["property_class", "region_key", "city_key"],
    "region": ["property_class", "region_key"],
    "national": ["property_class"],
}
ALL_KEYS = LEVEL_KEYS["district"]
TARGET = "price_per_m2"

COHORT_COLUMNS = {
    "training": "is_training_eligible",
    "primary": "is_evaluation_eligible",
    "filtered": "is_training_eligible",
}
COHORT_LABELS = {
    "primary": "**Primary**: all valid single-property residential sales",
    "filtered": "Filtered (secondary): training-eligible sales only",
}
HEADLINE_METRICS = {
    "coverage": "share of cohort sales that received an estimate",
    "mdape": "median of |estimate / actual − 1| over estimated sales",
    "within_20pct": "share of estimated sales with |estimate / actual − 1| ≤ 0.20",
    "median_pct_error": "median of (estimate / actual − 1); positive = estimates too high",
}
# Source files whose contents determine the results; hashed into the freeze
CODE_FILES = ("arabic.py", "config.py", "ingest.py", "baseline.py")


@dataclass(frozen=True)
class BaselineRules:
    """Every rule the baseline uses. The defaults are the frozen values."""

    levels: tuple[str, ...] = ("district", "city", "region", "national")
    min_sales: int = 10  # minimum training sales for a group's median to be used
    # "أخرى" (Other) is a catch-all, not a place: never estimate at district level from it
    skip_unknown_district: bool = True
    classes: tuple[str, ...] = tuple(CLASS_CODES[c] for c in TRAINING_CLASSES)

    @classmethod
    def from_dict(cls, d: dict) -> "BaselineRules":
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()})

    def as_json(self) -> dict:
        return json.loads(json.dumps(asdict(self)))


class FreezeError(RuntimeError):
    """Raised when the current code, rules or inputs differ from the freeze record."""


# --------------------------------------------------------------------------- data


def scope_rows(df: pd.DataFrame, rules: BaselineRules = BaselineRules(), cohort: str = "training") -> pd.DataFrame:
    """Rows of ``cohort``, always restricted to single-property sales of the
    in-scope classes with a positive price per m²."""
    mask = (
        df[COHORT_COLUMNS[cohort]]
        & (df["property_count"] == 1)
        & df["property_class"].isin(rules.classes)
        & df[TARGET].notna()
        & (df[TARGET] > 0)
    )
    return df.loc[mask.fillna(False).astype(bool)]


def period_stem(period: str) -> str:
    m = re.fullmatch(r"(\d{4})-?Q([1-4])", period.strip(), flags=re.I)
    if not m:
        raise ValueError(f"Period must look like 2024-Q4, got {period!r}")
    return f"moj_sales_{m.group(1)}_q{m.group(2)}"


def raw_name(period: str) -> str:
    year, q = period_stem(period).removeprefix("moj_sales_").split("_")
    return f"MOJ-Sales-{year}-{q.upper()}.csv"


def load_period(period: str, processed_dir: Path = DATA_PROCESSED, allow_holdout: bool = False) -> pd.DataFrame:
    check_not_holdout(period, allow_holdout)
    return pd.read_parquet(Path(processed_dir) / f"{period_stem(period)}.parquet")


def load_periods(periods: Sequence[str], processed_dir: Path = DATA_PROCESSED) -> pd.DataFrame:
    """Concatenate training quarters. Holdout quarters are always refused,
    and every period is checked before any file is read."""
    for p in periods:
        check_not_holdout(p)
    return pd.concat([load_period(p, processed_dir) for p in periods], ignore_index=True)


# --------------------------------------------------------------------------- fit / predict


def fit(train: pd.DataFrame | Sequence[pd.DataFrame], rules: BaselineRules = BaselineRules()) -> pd.DataFrame:
    """Lookup table: one row per (level, group) with >= min_sales training sales.

    Several quarters are pooled: every training sale counts once, whatever its quarter.
    """
    if not isinstance(train, pd.DataFrame):
        train = pd.concat(list(train), ignore_index=True)
    rows = scope_rows(train, rules, "training")
    tables = []
    for level in rules.levels:
        keys = LEVEL_KEYS[level]
        src = rows
        if level == "district" and rules.skip_unknown_district:
            src = rows[~rows["flag_district_unknown"]]
        g = src.groupby(keys, sort=True)[TARGET].agg(n_train="size", median_ppm="median").reset_index()
        g = g[g["n_train"] >= rules.min_sales]
        g.insert(0, "level", level)
        tables.append(g)
    table = pd.concat(tables, ignore_index=True)
    return table.reindex(columns=["level", *ALL_KEYS, "n_train", "median_ppm"])


def predict(table: pd.DataFrame, rows: pd.DataFrame, rules: BaselineRules = BaselineRules()) -> pd.DataFrame:
    """Estimate price per m² and price for ``rows`` (index preserved).

    Rows with no usable group at any level get NaN and level "none".
    """
    out = pd.DataFrame(
        {"pred_ppm": np.nan, "level": "none", "n_train": 0}, index=rows.index
    ).astype({"pred_ppm": "float64", "level": "str", "n_train": "int64"})
    for level in rules.levels:
        keys = LEVEL_KEYS[level]
        t = table.loc[table["level"] == level, [*keys, "n_train", "median_ppm"]]
        cand = rows[keys].merge(t, on=keys, how="left", validate="many_to_one")
        cand.index = rows.index
        if level == "district" and rules.skip_unknown_district:
            cand.loc[rows["flag_district_unknown"].to_numpy(), "median_ppm"] = np.nan
        take = out["pred_ppm"].isna() & cand["median_ppm"].notna()
        out.loc[take, "pred_ppm"] = cand.loc[take, "median_ppm"]
        out.loc[take, "level"] = level
        out.loc[take, "n_train"] = cand.loc[take, "n_train"].astype("int64")
    out["pred_price"] = out["pred_ppm"] * rows["area_m2"]
    return out


# --------------------------------------------------------------------------- metrics


def error_metrics(actual: pd.Series, pred: pd.Series) -> dict:
    """Headline metrics (see HEADLINE_METRICS). Percentage error is the same for
    price per m² and price because both use the sale's own area."""
    ok = pred.notna() & actual.notna()
    pe = pred[ok] / actual[ok] - 1
    ape = pe.abs()
    tol = 1e-9  # so an error of exactly 20% counts as within 20% despite float rounding
    nan = float("nan")
    n = int(len(actual))
    return {
        "n": n,
        "n_predicted": int(ok.sum()),
        "coverage": float(ok.sum() / n) if n else nan,
        "mdape": float(ape.median()) if ok.any() else nan,
        "within_20pct": float((ape <= 0.20 + tol).mean()) if ok.any() else nan,
        "median_pct_error": float(pe.median()) if ok.any() else nan,
        "within_10pct": float((ape <= 0.10 + tol).mean()) if ok.any() else nan,  # secondary
    }


def evaluate(
    table: pd.DataFrame, eval_df: pd.DataFrame, rules: BaselineRules = BaselineRules(), cohort: str = "primary"
) -> pd.DataFrame:
    """Rows of the evaluation cohort joined with predictions and per-row errors."""
    rows = scope_rows(eval_df, rules, cohort)
    res = pd.concat([rows, predict(table, rows, rules)], axis=1)
    res["pct_error"] = res["pred_ppm"] / res[TARGET] - 1
    res["abs_pct_error"] = res["pct_error"].abs()
    return res


def metrics_by(res: pd.DataFrame, keys: list[str], display: list[str]) -> pd.DataFrame:
    """Metrics per group, with display names and share estimated at each level."""
    recs = []
    for k, g in res.groupby(keys, sort=False):
        rec = dict(zip(keys, k if isinstance(k, tuple) else (k,)))
        for d in display:
            rec[d] = g[d].mode().iat[0]  # most common display spelling
        rec.update(error_metrics(g[TARGET], g["pred_ppm"]))
        rec["median_actual_ppm"] = float(g[TARGET].median())
        for level in LEVEL_KEYS:
            rec[f"share_{level}"] = float((g["level"] == level).mean())
        recs.append(rec)
    if not recs:
        return pd.DataFrame(columns=[*keys, *display, "n", "mdape"])
    return pd.DataFrame(recs).sort_values("n", ascending=False, kind="stable").reset_index(drop=True)


# --------------------------------------------------------------------------- report


def _pct(x: float) -> str:
    return "–" if pd.isna(x) else f"{x * 100:.1f}%"


def _signed(x: float) -> str:
    return "–" if pd.isna(x) else f"{x * 100:+.1f}%"


METRIC_HEADER = [
    "| | Sales | Coverage | MdAPE | Within ±20% | Median signed error |",
    "|---|---:|---:|---:|---:|---:|",
]


def _metrics_row(label: str, m: dict) -> str:
    return (
        f"| {label} | {m['n']:,} | {_pct(m['coverage'])} | {_pct(m['mdape'])} | "
        f"{_pct(m['within_20pct'])} | {_signed(m['median_pct_error'])} |"
    )


LIMITATIONS = [
    "- **No property features.** The data have no building/land type, age, built area, rooms or condition. A villa and an empty plot in the same district get the same price per m², which is the main source of error.",
    "- **Area is used linearly.** Price per m² usually falls as plot size grows, so large plots are overestimated and small ones underestimated.",
    "- **No time adjustment.** Training medians are applied unchanged to later sales, so market drift shows up as signed error.",
    "- **The filtered cohort is optimistic.** It drops sales by their own price. The primary cohort does not, but it still excludes invalid rows, multi-property sales and non-residential classes.",
    "- **Repeated sales** remain in training (below the bulk threshold) and in both evaluation cohorts, which can tilt medians and errors.",
    "- **Location is coarse.** District is the finest level, 'Other' sales are located only to city, and districts are matched by normalized text.",
    "- **No uncertainty.** The baseline gives point estimates only; `n_train` is the only signal of reliability.",
    "- **Unverified source semantics.** Provenance, currency, area unit and multi-property meaning are unverified (see `reports/data-audit-2025-q1.md`).",
]


def rules_markdown(rules: BaselineRules) -> list[str]:
    return [
        "1. Target: price per m² = `price_sar / area_m2` (currency and unit assumed SAR and m², unverified).",
        "2. Training rows: `is_training_eligible`, property count 1, class in "
        f"`{list(rules.classes)}`, positive price per m². Several training quarters are pooled; each sale counts once.",
        f"3. For every group at each level, compute the **median** training price per m². Keep the group only if it has **≥ {rules.min_sales}** training sales.",
        "4. Groups, most specific first (keys are the normalized matching keys from ingestion):",
        "   - `district`: property class + region + city + district",
        "   - `city`: property class + region + city",
        "   - `region`: property class + region",
        "   - `national`: property class",
        f"5. District 'أخرى' (Other) is {'never used' if rules.skip_unknown_district else 'used'} at district level, in fitting or in estimating; those sales start at city level.",
        "6. Each sale gets the median of the first level, in the order above, whose group is in the lookup table. A sale with no match at any level stays unestimated: it counts against coverage and is never dropped.",
        "7. Estimated price = estimated price per m² × the sale's area. There is no time adjustment, no area adjustment and no shrinkage.",
        "8. Evaluation cohorts: **primary** = `is_evaluation_eligible` (valid single-property residential sales, *including* those with outlier or bulk-cluster flags); "
        "**filtered** = `is_training_eligible` (secondary, optimistic). Both also require property count 1, an in-scope class and a positive price per m².",
        "9. Headline metrics, per sale: " + "; ".join(f"*{k}* = {v}" for k, v in HEADLINE_METRICS.items()) + ".",
        "",
        f"Rule values: `{asdict(rules)}`",
    ]


def cohort_report(
    title: str,
    note: str,
    train_desc: str,
    train_df: pd.DataFrame,
    eval_df: pd.DataFrame,
    rules: BaselineRules,
    csv_dir: Path,
) -> tuple[str, dict[str, pd.DataFrame], dict]:
    """Markdown report plus tables for both evaluation cohorts."""
    table = fit(train_df, rules)
    res = {c: evaluate(table, eval_df, rules, c) for c in ("primary", "filtered")}
    head = {c: error_metrics(r[TARGET], r["pred_ppm"]) for c, r in res.items()}
    p = res["primary"]
    train_rows = scope_rows(train_df, rules, "training")
    tl = table.groupby("level").size()
    rel = csv_dir.relative_to(ROOT) if csv_dir.is_relative_to(ROOT) else csv_dir

    L = [
        f"# {title}",
        "",
        "Generated by `python -m saudiestimate.baseline`; do not edit by hand.",
        "",
        note,
        "",
        "## Data",
        "",
        f"- Training: {train_desc}. {len(train_rows):,} training-eligible sales "
        f"({train_rows['transaction_date'].min().date()} to {train_rows['transaction_date'].max().date()}).",
        f"- Evaluation: {len(p):,} primary-cohort sales, {len(res['filtered']):,} of them also in the filtered cohort "
        f"({p['transaction_date'].min().date()} to {p['transaction_date'].max().date()}).",
        f"- Lookup table: {', '.join(f'{tl.get(lv, 0):,} {lv}' for lv in rules.levels)} groups.",
        "",
        "## Headline results",
        "",
        *METRIC_HEADER,
        *(_metrics_row(COHORT_LABELS[c], head[c]) for c in ("primary", "filtered")),
        "",
        "The **primary** cohort is the headline result. It keeps sales that a deployed estimate could not filter out by price, "
        "such as sales at the 5,000 floor, extreme prices, implausible price per m² and bulk clusters. "
        "The **filtered** cohort is the same set as the training data. It is reported to show how much that filtering flatters the errors.",
        "",
        "### Primary-cohort sales that the filtered cohort leaves out",
        "",
        "Rows can appear under several reasons.",
        "",
        "| Training-exclusion reason | Sales | Coverage | MdAPE | Within ±20% | Median signed error |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    extra = p[~p["is_training_eligible"]]
    L.append(_metrics_row("*any reason*", error_metrics(extra[TARGET], extra["pred_ppm"])))
    extra_reasons = extra["training_exclusion_reasons"].str.split(";")
    for reason in reason_order("training"):
        m = extra_reasons.apply(lambda xs, r=reason: r in xs)
        if m.any():
            g = extra[m]
            L.append(_metrics_row(f"`{reason}`", error_metrics(g[TARGET], g["pred_ppm"])))

    comps = {
        "Baseline (district → city → region → national)": rules,
        "City → region → national (no district level)": replace(rules, levels=("city", "region", "national")),
        "National median only": replace(rules, levels=("national",)),
    }
    L += ["", "### Comparators (primary cohort)", "", *METRIC_HEADER]
    for label, r in comps.items():
        rr = evaluate(fit(train_df, r), eval_df, r, "primary")
        L.append(_metrics_row(label, error_metrics(rr[TARGET], rr["pred_ppm"])))

    L += ["", "### By fallback level used (primary cohort)", "", *METRIC_HEADER]
    for level in [*LEVEL_KEYS, "none"]:
        g = p[p["level"] == level]
        if len(g):
            L.append(_metrics_row(f"`{level}` ({len(g) / len(p) * 100:.1f}% of sales)", error_metrics(g[TARGET], g["pred_ppm"])))

    tables = {"lookup": table, **{f"rows_{c}": r for c, r in res.items()}}
    for c, r in res.items():
        tables[f"city_{c}"] = metrics_by(r, ["region_key", "city_key"], ["region_ar", "city_ar"])
        tables[f"district_{c}"] = metrics_by(r, ["region_key", "city_key", "district_key"], ["city_ar", "district_ar"])
    city = tables["city_primary"]
    cityf = tables["city_filtered"].set_index(["region_key", "city_key"])["mdape"]
    L += [
        "",
        "## By city (primary cohort)",
        "",
        f"Cities with ≥ 300 primary sales. All cities, for both cohorts, are in `{rel}/city_metrics_{{primary,filtered}}.csv`.",
        "",
        "| City | Region | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Filtered MdAPE | At district level |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in city[city["n"] >= 300].iterrows():
        fm = cityf.get((r.region_key, r.city_key), float("nan"))
        L.append(
            f"| {r.city_ar} | {r.region_ar} | {r.n:,} | {_pct(r.coverage)} | {_pct(r.mdape)} | {_pct(r.within_20pct)} | "
            f"{_signed(r.median_pct_error)} | {_pct(fm)} | {_pct(r.share_district)} |"
        )

    district = tables["district_primary"]
    big = district[district["n"] >= 30]

    def level_used(r) -> str:
        return max(LEVEL_KEYS, key=lambda lv: r[f"share_{lv}"])

    spread = (
        ", ".join(f"{q} {_pct(big['mdape'].quantile(x))}" for q, x in (("p10", 0.1), ("median", 0.5), ("p90", 0.9)))
        if len(big)
        else "none"
    )
    L += [
        "",
        "## By district (primary cohort)",
        "",
        f"{len(district):,} districts have primary sales. {len(big):,} have ≥ 30, and {int((district['n'] < 10).sum()):,} have fewer than 10, where any per-district error is noise. "
        f"All districts, for both cohorts, are in `{rel}/district_metrics_{{primary,filtered}}.csv`.",
        "",
        f"Spread of MdAPE across districts with ≥ 30 sales: {spread}.",
        "",
        "### 15 largest districts",
        "",
        "| City | District | Sales | Level used | MdAPE | Within ±20% | Median signed error |",
        "|---|---|---:|---|---:|---:|---:|",
    ]
    for _, r in district.head(15).iterrows():
        L.append(f"| {r.city_ar} | {r.district_ar} | {r.n:,} | {level_used(r)} | {_pct(r.mdape)} | {_pct(r.within_20pct)} | {_signed(r.median_pct_error)} |")
    L += [
        "",
        "### 10 highest-error districts with ≥ 30 sales",
        "",
        "| City | District | Sales | Level used | MdAPE | Median signed error |",
        "|---|---|---:|---|---:|---:|",
    ]
    for _, r in big.sort_values("mdape", ascending=False).head(10).iterrows():
        L.append(f"| {r.city_ar} | {r.district_ar} | {r.n:,} | {level_used(r)} | {_pct(r.mdape)} | {_signed(r.median_pct_error)} |")
    L += ["", "## Exact rules", "", *rules_markdown(rules), "", "## Limitations", "", *LIMITATIONS]
    return "\n".join(L) + "\n", tables, head


def _write_tables(tables: dict, csv_dir: Path) -> None:
    csv_dir.mkdir(parents=True, exist_ok=True)
    for c in ("primary", "filtered"):
        for kind in ("city", "district"):
            tables[f"{kind}_{c}"].to_csv(
                csv_dir / f"{kind}_metrics_{c}.csv", index=False, encoding="utf-8-sig", float_format="%.6g"
            )


def _check_chronology(train_df: pd.DataFrame, eval_df: pd.DataFrame) -> None:
    t_max, e_min = train_df["transaction_date"].max(), eval_df["transaction_date"].min()
    if not t_max < e_min:
        raise ValueError(f"Training data ({t_max.date()}) must end before evaluation data ({e_min.date()}) starts")


def _periods_tag(periods: Sequence[str]) -> str:
    return "_".join(period_stem(p).removeprefix("moj_sales_") for p in periods)


def run_explore(
    train_periods: Sequence[str],
    eval_period: str,
    rules: BaselineRules = BaselineRules(),
    processed_dir: Path = DATA_PROCESSED,
    reports_dir: Path = REPORTS_DIR,
    models_dir: Path = MODELS_DIR,
) -> dict:
    """Exploratory run on non-holdout quarters (never reads HOLDOUT_PERIODS)."""
    train_df = load_periods(train_periods, processed_dir)
    eval_df = load_period(eval_period, processed_dir)
    _check_chronology(train_df, eval_df)
    name = f"baseline-{'+'.join(p.lower() for p in train_periods)}-to-{eval_period.lower()}"
    csv_dir = Path(reports_dir) / name
    note = (
        f"> **Exploratory, not a final result.** The ingestion thresholds were set after inspecting 2025-Q1, so {eval_period} is not an untouched holdout. "
        f"The frozen final evaluation (`reports/baseline-freeze.md`) trains on {' + '.join(FINAL_TRAIN_PERIODS)} and evaluates on "
        f"{', '.join(HOLDOUT_PERIODS)}. The code refuses to read that quarter outside the frozen holdout run."
    )
    report, tables, head = cohort_report(
        f"Baseline (exploratory): trained on {' + '.join(train_periods)}, evaluated on {eval_period}",
        note, " + ".join(train_periods), train_df, eval_df, rules, csv_dir,
    )
    _write_tables(tables, csv_dir)
    (Path(reports_dir) / f"{name}.md").write_text(report, encoding="utf-8")
    Path(models_dir).mkdir(parents=True, exist_ok=True)
    (Path(models_dir) / f"baseline_ppm_medians_{_periods_tag(train_periods)}.csv").write_bytes(lookup_csv_bytes(tables["lookup"]))
    return {"report": str(Path(reports_dir) / f"{name}.md"), **head}


# --------------------------------------------------------------------------- freeze


def code_sha256(package_dir: Path = PACKAGE_DIR) -> dict[str, str]:
    return {f"src/saudiestimate/{f}": sha256_file(Path(package_dir) / f) for f in CODE_FILES}


def lookup_csv_bytes(table: pd.DataFrame) -> bytes:
    """Canonical serialisation of the lookup table (hashed in the freeze)."""
    return table.to_csv(index=False).encode("utf-8")


def _flag_policy() -> list[dict]:
    return [{"flag": n, "excludes_training": tr, "excludes_evaluation": ev} for n, tr, ev, _ in FLAGS]


def build_freeze(
    train_periods: Sequence[str] = FINAL_TRAIN_PERIODS,
    rules: BaselineRules = BaselineRules(),
    processed_dir: Path = DATA_PROCESSED,
    raw_dir: Path = DATA_RAW,
    frozen_on: str | None = None,
) -> tuple[dict, pd.DataFrame]:
    """Record everything that determines the final baseline, verifying the inputs."""
    inputs = []
    for period in train_periods:
        check_not_holdout(period)
        stem, name = period_stem(period), raw_name(period)
        raw_sha = sha256_file(Path(raw_dir) / name)
        if RAW_SHA256.get(name) != raw_sha:
            raise FreezeError(f"{name}: SHA-256 {raw_sha} is not the audited value in config.RAW_SHA256")
        summary = json.loads((Path(processed_dir) / f"{stem}.summary.json").read_text(encoding="utf-8"))
        if summary["source_sha256"] != raw_sha:
            raise FreezeError(f"{stem}.summary.json was not produced from the audited {name}")
        df = load_period(period, processed_dir)
        inputs.append(
            {
                "period": period,
                "raw_file": f"data/raw/{name}",
                "raw_sha256": raw_sha,
                "processed_file": f"data/processed/{stem}.parquet",
                "processed_sha256": sha256_file(Path(processed_dir) / f"{stem}.parquet"),
                "training_rows": int(len(scope_rows(df, rules, "training"))),
                "primary_eval_rows": int(len(scope_rows(df, rules, "primary"))),
            }
        )
    table = fit(load_periods(train_periods, processed_dir), rules)
    freeze = {
        "status": "frozen",
        "frozen_on": frozen_on or dt.date.today().isoformat(),
        "train_periods": list(train_periods),
        "holdout_periods": list(HOLDOUT_PERIODS),
        "rules": rules.as_json(),
        "ingestion_thresholds": asdict(Thresholds()),
        "flag_policy": _flag_policy(),
        "headline_metrics": HEADLINE_METRICS,
        "headline_cohort": "primary",
        "inputs": inputs,
        "lookup_table": {
            "file": f"models/baseline_ppm_medians_{_periods_tag(train_periods)}.csv",
            "sha256": hashlib.sha256(lookup_csv_bytes(table)).hexdigest(),
            "groups": {lv: int((table["level"] == lv).sum()) for lv in rules.levels},
        },
        "code_sha256": code_sha256(),
    }
    return freeze, table


def verify_freeze(
    freeze: dict, processed_dir: Path = DATA_PROCESSED, raw_dir: Path = DATA_RAW
) -> tuple[BaselineRules, pd.DataFrame]:
    """Raise FreezeError listing every difference from the freeze record."""
    problems = []
    rules = BaselineRules.from_dict(freeze["rules"])
    if BaselineRules().as_json() != freeze["rules"]:
        problems.append("BaselineRules defaults differ from the frozen rules")
    if asdict(Thresholds()) != freeze["ingestion_thresholds"]:
        problems.append("ingestion Thresholds differ")
    if _flag_policy() != freeze["flag_policy"]:
        problems.append("flag training/evaluation policy differs")
    current_code = code_sha256()
    for path, sha in freeze["code_sha256"].items():
        if current_code.get(path) != sha:
            problems.append(f"{path} changed since the freeze")
    for inp in freeze["inputs"]:
        raw = Path(raw_dir) / Path(inp["raw_file"]).name
        proc = Path(processed_dir) / Path(inp["processed_file"]).name
        if not raw.exists() or sha256_file(raw) != inp["raw_sha256"]:
            problems.append(f"{inp['raw_file']} missing or changed")
        if not proc.exists() or sha256_file(proc) != inp["processed_sha256"]:
            problems.append(f"{inp['processed_file']} missing or changed")
    if problems:
        raise FreezeError("Freeze check failed:\n- " + "\n- ".join(problems))
    table = fit(load_periods(freeze["train_periods"], processed_dir), rules)
    if hashlib.sha256(lookup_csv_bytes(table)).hexdigest() != freeze["lookup_table"]["sha256"]:
        raise FreezeError("Refitted lookup table differs from the frozen one")
    return rules, table


def freeze_markdown(freeze: dict) -> str:
    rules = BaselineRules.from_dict(freeze["rules"])
    hp = freeze["holdout_periods"][0]
    lt = freeze["lookup_table"]
    L = [
        "# Baseline freeze record",
        "",
        "Generated by `python -m saudiestimate.baseline freeze`; do not edit by hand. Machine-readable copy: `reports/baseline-freeze.json`.",
        "",
        f"**Status: {freeze['status'].upper()}** on {freeze['frozen_on']}. Everything below is fixed for the final evaluation on "
        f"{', '.join(freeze['holdout_periods'])}. The holdout run checks the code, rules, thresholds, inputs and refitted lookup table "
        "against this record, and refuses to read the holdout if anything differs.",
        "",
        "## Final training data",
        "",
        "| Period | Raw file | Raw SHA-256 | Processed file | Processed SHA-256 | Training sales | Primary-cohort sales |",
        "|---|---|---|---|---|---:|---:|",
        *(
            f"| {i['period']} | `{i['raw_file']}` | `{i['raw_sha256']}` | `{i['processed_file']}` | `{i['processed_sha256']}` | "
            f"{i['training_rows']:,} | {i['primary_eval_rows']:,} |"
            for i in freeze["inputs"]
        ),
        "",
        f"Training pools {' + '.join(freeze['train_periods'])}: {sum(i['training_rows'] for i in freeze['inputs']):,} sales. "
        f"Lookup table `{lt['file']}` (Git-ignored, reproducible): "
        + ", ".join(f"{n:,} {lv}" for lv, n in lt["groups"].items())
        + f" groups. SHA-256 of its canonical CSV: `{lt['sha256']}`.",
        "",
        "## Exact rules",
        "",
        *rules_markdown(rules),
        "",
        "## Ingestion thresholds",
        "",
        *(f"- `{k}` = {v:,}" for k, v in freeze["ingestion_thresholds"].items()),
        "",
        "## Flag policy",
        "",
        "| Flag | Excludes from training | Excludes from evaluation |",
        "|---|:---:|:---:|",
        *(
            f"| `{f['flag']}` | {'yes' if f['excludes_training'] else '–'} | {'yes' if f['excludes_evaluation'] else '–'} |"
            for f in freeze["flag_policy"]
        ),
        "",
        "Sales of a class outside the training classes (`out_of_scope_class`) are excluded from both cohorts.",
        "",
        f"## Headline metrics ({freeze['headline_cohort']} cohort; filtered cohort reported alongside)",
        "",
        *(f"- **{k}**: {v}" for k, v in freeze["headline_metrics"].items()),
        "",
        "## Code checksums",
        "",
        *(f"- `{p}`: `{s}`" for p, s in freeze["code_sha256"].items()),
        "",
        "## Holdout procedure (do once)",
        "",
        f"1. Obtain `MOJ-Sales-{hp}.csv`, compute its SHA-256 and record it in the holdout report. Do not add it to `config.py`, because that would break the freeze.",
        f"2. Ingest it with the frozen code: `python -m saudiestimate.ingest --file MOJ-Sales-{hp}.csv --source <dir> --sha256 <hash> --final-holdout`.",
        f"3. Run `python -m saudiestimate.baseline holdout --eval {hp}`. It verifies this record before reading {hp}, evaluates both cohorts, and refuses to overwrite an existing holdout report.",
        "4. Report the result as it comes out. Any rule change after seeing it needs a new, later holdout quarter.",
        "",
        "## Changes that invalidate this freeze",
        "",
        "Any edit to the files listed under code checksums, to `BaselineRules`, `Thresholds` or the flag policy, or to the raw or processed training files. "
        "Re-freezing before the holdout is allowed, but it must be recorded. After the holdout has been seen, re-freezing it is not allowed.",
        "",
        "## Limitations",
        "",
        *LIMITATIONS,
    ]
    return "\n".join(L) + "\n"


def run_freeze(
    train_periods: Sequence[str] = FINAL_TRAIN_PERIODS,
    processed_dir: Path = DATA_PROCESSED,
    raw_dir: Path = DATA_RAW,
    reports_dir: Path = REPORTS_DIR,
    models_dir: Path = MODELS_DIR,
    frozen_on: str | None = None,
) -> dict:
    freeze, table = build_freeze(train_periods, BaselineRules(), processed_dir, raw_dir, frozen_on)
    Path(models_dir).mkdir(parents=True, exist_ok=True)
    Path(reports_dir).mkdir(parents=True, exist_ok=True)
    (Path(models_dir) / Path(freeze["lookup_table"]["file"]).name).write_bytes(lookup_csv_bytes(table))
    (Path(reports_dir) / "baseline-freeze.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (Path(reports_dir) / "baseline-freeze.md").write_text(freeze_markdown(freeze), encoding="utf-8")
    return freeze


def run_final_holdout(
    eval_period: str,
    freeze_path: Path = FREEZE_JSON,
    processed_dir: Path = DATA_PROCESSED,
    raw_dir: Path = DATA_RAW,
    reports_dir: Path = REPORTS_DIR,
) -> dict:
    """The one-time final evaluation. Verifies the freeze before reading the holdout."""
    freeze = json.loads(Path(freeze_path).read_text(encoding="utf-8"))
    if eval_period.upper() not in {p.upper() for p in freeze["holdout_periods"]}:
        raise HoldoutError(f"{eval_period} is not a frozen holdout period {freeze['holdout_periods']}")
    name = f"baseline-final-holdout-{eval_period.lower()}"
    report_path = Path(reports_dir) / f"{name}.md"
    if report_path.exists():
        raise FileExistsError(f"{report_path} exists: the holdout is evaluated once")
    rules, _ = verify_freeze(freeze, processed_dir, raw_dir)  # before the holdout is read
    train_df = load_periods(freeze["train_periods"], processed_dir)
    eval_df = load_period(eval_period, processed_dir, allow_holdout=True)
    _check_chronology(train_df, eval_df)
    note = (
        f"> **Final holdout evaluation.** Rules, thresholds, code and training inputs were verified against "
        f"`reports/baseline-freeze.md` (frozen {freeze['frozen_on']}) before {eval_period} was read. "
        f"Holdout processed file SHA-256: `{sha256_file(Path(processed_dir) / f'{period_stem(eval_period)}.parquet')}`."
    )
    report, tables, head = cohort_report(
        f"Baseline final holdout: trained on {' + '.join(freeze['train_periods'])}, evaluated on {eval_period}",
        note, " + ".join(freeze["train_periods"]), train_df, eval_df, rules, Path(reports_dir) / name,
    )
    _write_tables(tables, Path(reports_dir) / name)
    report_path.write_text(report, encoding="utf-8")
    return {"report": str(report_path), **head}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("explore", help="exploratory run on non-holdout quarters")
    e.add_argument("--train", nargs="+", default=["2024-Q4"])
    e.add_argument("--eval", dest="eval_period", default="2025-Q1")
    f = sub.add_parser("freeze", help="fit the final baseline and write the freeze record")
    f.add_argument("--train", nargs="+", default=list(FINAL_TRAIN_PERIODS))
    h = sub.add_parser("holdout", help="one-time frozen evaluation on a holdout quarter")
    h.add_argument("--eval", dest="eval_period", required=True)
    args = p.parse_args(argv)
    if args.cmd == "explore":
        print(run_explore(args.train, args.eval_period))
    elif args.cmd == "freeze":
        fr = run_freeze(args.train)
        print(json.dumps({k: fr[k] for k in ("train_periods", "lookup_table")}, ensure_ascii=False, indent=2))
    else:
        print(run_final_holdout(args.eval_period))


if __name__ == "__main__":
    main()
