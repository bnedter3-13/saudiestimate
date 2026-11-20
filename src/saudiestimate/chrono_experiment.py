"""Provisional chronological baseline experiment: 2024-Q3 to 2026-Q2.

Protocol: ``reports/experiments/chrono-2024q3-2026q2/protocol.md`` (written
before any result). This module only *reuses* the frozen baseline code
(``baseline.fit/predict``, ``area_baseline``); it changes no frozen file,
freeze record or historical report.

Safety rules enforced in code:
- Only the eight quarters in ``ALLOWED_PERIODS`` can be loaded, by name. No
  directory is ever listed, so the reserved 2026-Q3 holdout cannot be read.
- Each processed file's SHA-256 is checked *before* it is parsed.
- Prediction functions receive a feature-only view; targets, identifiers,
  dates, target-derived flags and quarter-specific fields are never passed.
- A model that predicts quarter t is fit on quarters strictly before t.

Usage:
    python -m saudiestimate.chrono_experiment --raw-dir /path/to/raw/csvs
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from saudiestimate.area_baseline import AREA_BINS, area_band, fit_area_model, predict_area_model
from saudiestimate.baseline import BaselineRules, error_metrics, fit, lookup_csv_bytes, predict, scope_rows
from saudiestimate.config import DATA_PROCESSED, REPORTS_DIR, ROOT

EXPERIMENT_ID = "chrono-2024q3-2026q2"
DEV_PERIODS = ("2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1")
VALIDATION_PERIOD = "2026-Q2"
ALLOWED_PERIODS = DEV_PERIODS + (VALIDATION_PERIOD,)
RESERVED_HOLDOUT = "2026-Q3"  # never read by this module

V2_DIR = DATA_PROCESSED / "v2"
OUT_DIR = REPORTS_DIR / "experiments" / EXPERIMENT_ID
MODEL_DIR = ROOT / "models" / "experiments" / EXPERIMENT_ID
PROTOCOL_PATH = OUT_DIR / "protocol.md"

# (raw CSV SHA-256 = official download, processed v2 Parquet SHA-256), from
# official-quarter-verification.json, official-2026-q2-q3-verification.json
# (2026-Q2 entry only) and quarter-processing-progress.json; cross-checked 2026-11-20.
INPUT_SHA256: dict[str, tuple[str, str]] = {
    "2024-Q3": ("ebe150d3fca4dd43e69e3e5825182dc0c2378ea0abbdbb540b63985d9f1eac83", "cb0d744763848061b3ebae8d6995fb6c7ef7d18ebb18f8399bc54f21cdf5a284"),
    "2024-Q4": ("f7a12d5d4708566af287bde6cb0f9b34076da9b72cfcf7d36ec4286c6638c9bd", "680064423b49fd5649e34efb8c162197e094376974bc62b41e8b6446bfb7b017"),
    "2025-Q1": ("1791ffb992ba7790b8ff541c6adc52b70b1fa5e0bdbe95a480e228e25b0b4f79", "fe85d4ad02cab129bc2928454312f20704326146bd05f4aeedf9fb6e58ee59ae"),
    "2025-Q2": ("de0d53a171a05f4af6a15817df15b3239e1f5d337fedf44c80af76d2ff828b97", "7cf7c8ee451c4b0d6170276db549509eadea05d8935bf9e8b3ee372ae362d18f"),
    "2025-Q3": ("37388aebd1bdb7e31d80c6316867c3ba04121fb70deefd5c310aa6397b2dee5a", "bbbce30fe4acbdcdf863ab72bb4764d6b3d9dd8a281e36efb2dbe78bcd147d85"),
    "2025-Q4": ("0af69b0962325d60fa2990fea45c525a9cc3ef68d4b9c5ef2c19b611d39d49a1", "84cfbe14df3312a3ff3cf30a485785f2ae3683524d3e8283783f40260a21bbba"),
    "2026-Q1": ("db1f89126a918b6524a393389dde89c3b88a967733b4f2bca56d440efba0b444", "0e940032da21be0b84206f3d65bdb0ef5eda738e86a2dcf2fbf32642dc0a61d5"),
    "2026-Q2": ("83a2f1d8a6b867eb1734f4d3c6ef68a9a4d400dda06a46d7a379309c53b9f1e4", "4361841d99caf87add63756c614516f73bbc5d6e2b56bc533a10a3c6aba7633b"),
}
OFFICIAL_URLS = {
    "2024-Q3": "https://open.data.gov.sa/data/api/v1/datasets/b6ee330e-9bb0-4174-ad94-42dd27faadf0/resources/ae3adc2d-63d8-45f1-bc91-67509b5ce3a3/download",
    "2024-Q4": "https://open.data.gov.sa/data/api/v1/datasets/65b73189-cd27-4afa-9afd-b3a62ccdafaa/resources/03a04085-293a-4c7a-af05-93cabc3d4e0e/download",
    "2025-Q1": "https://open.data.gov.sa/data/api/v1/datasets/0fd9a088-8bd9-4d8a-8d69-63eac103238d/resources/5121cedb-4ce3-4628-b09f-d53b1d651471/download",
    "2025-Q2": "https://open.data.gov.sa/data/api/v1/datasets/ad218919-2014-4917-a85d-d4ec1a43c050/resources/99eb8144-610d-4460-9d4d-54372a659c23/download",
    "2025-Q3": "https://open.data.gov.sa/data/api/v1/datasets/5948497a-d84f-45a4-944c-50c59cff9629/resources/0c60620f-fc62-4994-8bbb-b25bc79ee74a/download",
    "2025-Q4": "https://open.data.gov.sa/data/api/v1/datasets/596f7335-afa5-4cb3-80a3-a1a67b947c35/resources/ce73fbce-c63b-409a-9562-68324ec8e51c/download",
    "2026-Q1": "https://open.data.gov.sa/data/api/v1/datasets/543ceeeb-4c3d-410e-a43a-dd2bdef1ab3c/resources/25824f74-127d-4798-9c2b-4bda4c62a53c/download",
    "2026-Q2": "https://open.data.gov.sa/data/api/v1/datasets/34e1da80-d4cd-4d65-bdc8-a8d48a7e7ee2/resources/64f2ef20-70e5-4efd-8c91-bcd07136c370/download",
}

# The only columns a prediction may see.
FEATURES = ("property_class", "region_key", "city_key", "district_key", "flag_district_unknown", "area_m2")
# Columns fit() needs in addition to the features (target and cohort definition).
TRAIN_EXTRA = ("price_per_m2", "is_training_eligible", "property_count")
# Fields published only for 2023; must not exist in any input of this experiment.
QUARTER_SPECIFIC = ("property_type_ar", "plan_ar", "parcel_ar", "source_district_ar", "reported_price_per_m2_raw")
TWIN_KEYS = ["region_key", "city_key", "district_key", "property_class", "property_count", "price_sar", "area_m2"]
BAND_LABELS = {0: "<100", 1: "100–199", 2: "200–399", 3: "400–799", 4: "800–1,599", 5: "≥1,600"}
MODEL_ORDER = ("national", "hierarchical", "area_hierarchical")  # simplest first (tie-break)
TIE_TOLERANCE = 0.001  # 0.1 percentage points of MdAPE
BOOTSTRAP_REPS = 1000
BOOTSTRAP_SEED = 20261120
CODE_FILES = ("chrono_experiment.py", "baseline.py", "area_baseline.py", "arabic.py", "config.py", "ingest.py", "ingest_v2.py")


class ExperimentError(RuntimeError):
    """Raised when a rule of the experiment protocol would be broken."""


# --------------------------------------------------------------------------- inputs


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_period(period: str) -> None:
    """Refuse anything outside the explicit allowlist (including 2026-Q3)."""
    if period == RESERVED_HOLDOUT:
        raise ExperimentError(f"{period} is the reserved holdout and may not be read by this experiment")
    if period not in ALLOWED_PERIODS:
        raise ExperimentError(f"{period} is not one of the experiment quarters {ALLOWED_PERIODS}")


def stem(period: str) -> str:
    year, q = period.split("-")
    return f"moj_sales_{year}_{q.lower()}"


def quarter_bounds(period: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    p = pd.Period(period.replace("-", ""), freq="Q")
    return p.start_time.normalize(), p.end_time.normalize()


def load_quarter(
    period: str, processed_dir: Path = V2_DIR, expected: dict[str, tuple[str, str]] = INPUT_SHA256
) -> pd.DataFrame:
    """Verify, then read one processed quarter. The checksum is checked before parsing."""
    check_period(period)
    path = Path(processed_dir) / f"{stem(period)}.parquet"
    actual = sha256_file(path)
    if actual != expected[period][1]:
        raise ExperimentError(f"{path.name}: SHA-256 {actual} does not match the recorded {expected[period][1]}")
    summary = json.loads((Path(processed_dir) / f"{stem(period)}.summary.json").read_text(encoding="utf-8"))
    if summary["source_sha256"] != expected[period][0]:
        raise ExperimentError(f"{period}: processed summary is not linked to the official raw file")
    df = pd.read_parquet(path)
    present = [c for c in QUARTER_SPECIFIC if c in df.columns]
    if present:
        raise ExperimentError(f"{period}: quarter-specific fields present {present}; excluded by protocol")
    live = ~df["flag_blank_row"]
    lo, hi = quarter_bounds(period)
    dates = df.loc[live, "transaction_date"]
    if dates.isna().any() or dates.min() < lo or dates.max() > hi:
        raise ExperimentError(f"{period}: non-blank rows dated outside the quarter")
    df.insert(0, "period", period)
    return df


def verify_raw(raw_dir: Path, periods: Sequence[str] = ALLOWED_PERIODS,
               expected: dict[str, tuple[str, str]] = INPUT_SHA256) -> dict[str, bool]:
    """Optionally re-hash the raw CSVs, by explicit name only."""
    out = {}
    for period in periods:
        check_period(period)
        out[period] = sha256_file(Path(raw_dir) / f"MOJ-Sales-{period}.csv") == expected[period][0]
    if not all(out.values()):
        raise ExperimentError(f"raw checksum mismatch: {[p for p, ok in out.items() if not ok]}")
    return out


# --------------------------------------------------------------------------- leakage-safe views


def training_view(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[:, list(FEATURES) + list(TRAIN_EXTRA)]


def feature_view(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[:, list(FEATURES)]


@dataclass(frozen=True)
class Candidate:
    name: str
    description: str
    fit: Callable[[pd.DataFrame], object]
    predict: Callable[[object, pd.DataFrame], pd.DataFrame]


NATIONAL_RULES = BaselineRules(levels=("national",))
HIER_RULES = BaselineRules()

CANDIDATES: dict[str, Candidate] = {
    "national": Candidate(
        "national", "national median price per m² (simple baseline)",
        lambda tr: fit(tr, NATIONAL_RULES), lambda m, x: predict(m, x, NATIONAL_RULES),
    ),
    "hierarchical": Candidate(
        "hierarchical", "district → city → region → national medians (frozen rules)",
        lambda tr: fit(tr, HIER_RULES), lambda m, x: predict(m, x, HIER_RULES),
    ),
    "area_hierarchical": Candidate(
        "area_hierarchical", "district × area-band median ahead of the hierarchical fallback",
        lambda tr: fit_area_model(tr, HIER_RULES), lambda m, x: predict_area_model(m, x),
    ),
}


def assert_chronological(train: pd.DataFrame, target: pd.DataFrame) -> None:
    t_live = train.loc[~train["flag_blank_row"], "transaction_date"]
    e_live = target.loc[~target["flag_blank_row"], "transaction_date"]
    if not t_live.max() < e_live.min():
        raise ExperimentError(f"training ends {t_live.max().date()}, not before target starts {e_live.min().date()}")
    if set(train["period"]) & set(target["period"]):
        raise ExperimentError("target quarter appears in training data")


def score(train: pd.DataFrame, target: pd.DataFrame, names: Sequence[str] = MODEL_ORDER) -> dict[str, dict[str, pd.DataFrame]]:
    """Fit each candidate on ``train`` and predict both cohorts of ``target``.

    Returns {model: {cohort: rows-with-predictions}}. Predictions see features only.
    """
    assert_chronological(train, target)
    tv = training_view(train)
    out: dict[str, dict[str, pd.DataFrame]] = {}
    for name in names:
        cand = CANDIDATES[name]
        model = cand.fit(tv)
        out[name] = {}
        for cohort in ("primary", "filtered"):
            rows = scope_rows(target, HIER_RULES, cohort)
            pred = cand.predict(model, feature_view(rows))
            res = rows.join(pred[["pred_ppm", "level", "n_train"]])
            res["pct_error"] = res["pred_ppm"] / res["price_per_m2"] - 1
            res["abs_pct_error"] = res["pct_error"].abs()
            out[name][cohort] = res
        out[name]["_model"] = model  # type: ignore[assignment]
    return out


def select_model(dev_mdape: dict[str, list[float]]) -> tuple[str, dict[str, float]]:
    """Lowest mean development MdAPE; ties within TIE_TOLERANCE go to the simpler model."""
    means = {m: float(np.mean(v)) for m, v in dev_mdape.items()}
    best = min(means.values())
    for m in MODEL_ORDER:
        if m in means and means[m] <= best + TIE_TOLERANCE:
            return m, means
    raise ExperimentError("no candidate")


# --------------------------------------------------------------------------- diagnostics


def twin_flags(target_rows: pd.DataFrame, previous: pd.DataFrame | None, train: pd.DataFrame) -> pd.DataFrame:
    """Identical-looking sales: same location, class, count, price and area as a
    training-eligible sale in the previous quarter / any training quarter."""
    def keyset(df: pd.DataFrame | None) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame(columns=TWIN_KEYS + ["hit"])
        k = df.loc[df["is_training_eligible"], TWIN_KEYS].drop_duplicates()
        return k.assign(hit=True)
    out = pd.DataFrame(index=target_rows.index)
    for label, src in (("twin_prev", previous), ("twin_any", train)):
        m = target_rows[TWIN_KEYS].merge(keyset(src), on=TWIN_KEYS, how="left")
        out[label] = m["hit"].fillna(False).astype(bool).to_numpy()
    return out


def cluster_bootstrap(ape: dict[str, np.ndarray], groups: np.ndarray, pairs: Sequence[tuple[str, str]],
                      reps: int = BOOTSTRAP_REPS, seed: int = BOOTSTRAP_SEED) -> dict:
    """95% intervals for MdAPE per model and for MdAPE differences, resampling groups."""
    codes, _ = pd.factorize(pd.Series(groups))
    order = np.argsort(codes, kind="stable")
    counts = np.bincount(codes)
    parts = np.split(order, np.cumsum(counts)[:-1])
    rng = np.random.default_rng(seed)
    meds = {m: np.empty(reps) for m in ape}
    for r in range(reps):
        idx = np.concatenate([parts[g] for g in rng.integers(0, len(parts), len(parts))])
        for m, a in ape.items():
            meds[m][r] = np.nanmedian(a[idx])
    ci = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    return {
        "reps": reps, "seed": seed, "groups": int(len(parts)),
        "mdape_ci": {m: ci(v) for m, v in meds.items()},
        "diff_ci": {f"{a} - {b}": ci(meds[a] - meds[b]) for a, b in pairs},
    }


def breakdown(res: pd.DataFrame, by: str, display: str | None = None) -> pd.DataFrame:
    recs = []
    for key, g in res.groupby(by, sort=True, dropna=False):
        rec = {by: key}
        if display:
            rec[display] = g[display].mode().iat[0]
        rec.update(error_metrics(g["price_per_m2"], g["pred_ppm"]))
        recs.append(rec)
    return pd.DataFrame(recs).sort_values("n", ascending=False, kind="stable").reset_index(drop=True)


def quarter_counts(df: pd.DataFrame) -> dict:
    live = ~df["flag_blank_row"]
    return {
        "source_rows": int(len(df)),
        "blank_rows": int(df["flag_blank_row"].sum()),
        "non_blank": int(live.sum()),
        "training_eligible": int(df["is_training_eligible"].sum()),
        "primary_eval": int(len(scope_rows(df, HIER_RULES, "primary"))),
        "filtered_eval": int(len(scope_rows(df, HIER_RULES, "filtered"))),
        "date_min": str(df.loc[live, "transaction_date"].min().date()),
        "date_max": str(df.loc[live, "transaction_date"].max().date()),
    }


def exclusion_counts(df: pd.DataFrame, col: str) -> dict[str, int]:
    r = df.loc[df[col] != "", col].str.split(";").explode()
    return {k: int(v) for k, v in r.value_counts().items()}


# --------------------------------------------------------------------------- run


def _metrics(res: pd.DataFrame) -> dict:
    return error_metrics(res["price_per_m2"], res["pred_ppm"])


def run(
    processed_dir: Path = V2_DIR,
    out_dir: Path = OUT_DIR,
    model_dir: Path = MODEL_DIR,
    raw_dir: Path | None = None,
    expected: dict[str, tuple[str, str]] = INPUT_SHA256,
    bootstrap_reps: int = BOOTSTRAP_REPS,
    run_date: str | None = None,
) -> dict:
    out_dir, model_dir = Path(out_dir), Path(model_dir)
    protocol = out_dir / "protocol.md"
    if not protocol.is_file():
        raise ExperimentError("protocol.md must exist before the experiment runs")
    raw_checked = verify_raw(raw_dir, expected=expected) if raw_dir else None

    data = {p: load_quarter(p, processed_dir, expected) for p in ALLOWED_PERIODS}
    results: dict = {
        "experiment": EXPERIMENT_ID,
        "dev_periods": list(DEV_PERIODS),
        "validation_period": VALIDATION_PERIOD,
        "reserved_holdout_not_read": RESERVED_HOLDOUT,
        "quarters": {p: quarter_counts(d) for p, d in data.items()},
        "training_exclusions": {p: exclusion_counts(d, "training_exclusion_reasons") for p, d in data.items()},
        "evaluation_exclusions": {p: exclusion_counts(d, "evaluation_exclusion_reasons") for p, d in data.items()},
    }

    # ---- development: rolling-origin folds, expanding window
    folds, dev_mdape, trailing = [], {m: [] for m in MODEL_ORDER}, []
    for i, target_p in enumerate(DEV_PERIODS[1:], start=1):
        train_ps = DEV_PERIODS[:i]
        train = pd.concat([data[p] for p in train_ps], ignore_index=True)
        target = data[target_p]
        scored = score(train, target)
        tw = twin_flags(scored["national"]["primary"], data[DEV_PERIODS[i - 1]], train)
        for m in MODEL_ORDER:
            for cohort in ("primary", "filtered"):
                met = _metrics(scored[m][cohort])
                folds.append({"target": target_p, "train": "+".join(train_ps), "train_rows": int(train["is_training_eligible"].sum()),
                              "model": m, "cohort": cohort, **met})
            dev_mdape[m].append(_metrics(scored[m]["primary"])["mdape"])
        results.setdefault("dev_twins", {})[target_p] = {
            "primary_rows": int(len(tw)), "twin_prev": int(tw["twin_prev"].sum()), "twin_any": int(tw["twin_any"].sum())}
        if len(train_ps) > 4:  # trailing-4-quarter diagnostic (development only, not used for selection)
            t4 = pd.concat([data[p] for p in train_ps[-4:]], ignore_index=True)
            s4 = score(t4, target)
            for m in MODEL_ORDER:
                trailing.append({"target": target_p, "train": "+".join(train_ps[-4:]), "model": m,
                                 "expanding_mdape": _metrics(scored[m]["primary"])["mdape"],
                                 "trailing4_mdape": _metrics(s4[m]["primary"])["mdape"],
                                 "expanding_signed": _metrics(scored[m]["primary"])["median_pct_error"],
                                 "trailing4_signed": _metrics(s4[m]["primary"])["median_pct_error"]})
    selected, dev_means = select_model(dev_mdape)
    results["development"] = {"folds": folds, "mean_primary_mdape": dev_means, "trailing4_diagnostic": trailing}
    results["selection"] = {"rule": "lowest mean development primary MdAPE; ties within 0.1 pp go to the simpler model",
                            "selected": selected, "decided_before_validation": True}
    # Persist the selection before the validation quarter is scored.
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "selection.json").write_text(json.dumps(results["selection"] | {"mean_primary_mdape": dev_means}, indent=2) + "\n", encoding="utf-8")

    # ---- validation: 2026-Q2 from all development quarters
    train = pd.concat([data[p] for p in DEV_PERIODS], ignore_index=True)
    target = data[VALIDATION_PERIOD]
    scored = score(train, target)
    val = {m: {c: _metrics(scored[m][c]) for c in ("primary", "filtered")} for m in MODEL_ORDER}
    results["validation"] = {"train_periods": list(DEV_PERIODS), "train_rows": int(train["is_training_eligible"].sum()), "metrics": val}

    # reference overlap and twins
    ref_overlap = int(len(set(target["reference_id"]) & set(train["reference_id"]) - {""}))
    prim = scored[selected]["primary"].copy()
    tw = twin_flags(prim, data[DEV_PERIODS[-1]], train)
    prim = prim.join(tw)
    twins = {"reference_id_overlap_with_training": ref_overlap, "primary_rows": int(len(prim))}
    for flag in ("twin_prev", "twin_any"):
        twins[flag] = int(prim[flag].sum())
        twins[f"{flag}_metrics"] = {"twin": _metrics(prim[prim[flag]]), "not_twin": _metrics(prim[~prim[flag]])}
    twins["within_quarter_repeated_rows"] = int(prim["flag_repeated_row"].sum())
    twins["twins_also_bulk_in_target"] = int((prim["twin_any"] & prim["flag_bulk_cluster"]).sum())
    results["validation"]["twins"] = twins

    # bootstrap
    groups = (prim["region_key"] + "|" + prim["city_key"] + "|" + prim["district_key"]).to_numpy()
    ape = {m: scored[m]["primary"].loc[prim.index, "abs_pct_error"].to_numpy() for m in MODEL_ORDER}
    others = [m for m in MODEL_ORDER if m != selected]
    results["validation"]["bootstrap"] = cluster_bootstrap(ape, groups, [(selected, o) for o in others], reps=bootstrap_reps)

    # breakdowns (primary cohort): selected model, with comparison columns
    def add_band(df: pd.DataFrame) -> pd.DataFrame:
        return df.assign(area_band=area_band(df["area_m2"]).map(BAND_LABELS))
    tables = {}
    for name, by, disp in (("region", "region_key", "region_ar"), ("area_band", "area_band", None),
                           ("level", "level", None), ("city", "city_key", "city_ar")):
        base = breakdown(add_band(scored[selected]["primary"]), by, disp)
        for m in others:
            cmp_ = breakdown(add_band(scored[m]["primary"]), by)[[by, "mdape", "within_20pct", "median_pct_error"]] if by != "level" else None
            if cmp_ is not None:
                base = base.merge(cmp_.rename(columns={c: f"{m}_{c}" for c in ("mdape", "within_20pct", "median_pct_error")}), on=by, how="left")
        tables[name] = base
    band_order = {label: k for k, label in BAND_LABELS.items()}
    tables["area_band"] = tables["area_band"].sort_values("area_band", key=lambda s: s.map(band_order)).reset_index(drop=True)
    fold_df = pd.DataFrame(folds)
    tables["folds"] = fold_df

    for name, t in tables.items():
        t.to_csv(out_dir / f"{'validation_by_' + name if name != 'folds' else 'development_folds'}.csv",
                 index=False, encoding="utf-8-sig", float_format="%.6g")
    model_dir.mkdir(parents=True, exist_ok=True)
    lookups = {}
    for m in MODEL_ORDER:
        model = scored[m]["_model"]
        if m == "area_hierarchical":
            for part, t in (("base", model.base_table), ("district_area", model.area_table)):
                b = t.to_csv(index=False).encode("utf-8"); (model_dir / f"{m}_{part}.csv").write_bytes(b)
                lookups[f"{m}_{part}"] = hashlib.sha256(b).hexdigest()
        else:
            b = lookup_csv_bytes(model); (model_dir / f"{m}.csv").write_bytes(b)
            lookups[m] = hashlib.sha256(b).hexdigest()

    (out_dir / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(report_markdown(results, tables, data), encoding="utf-8")

    pkg = Path(__file__).resolve().parent
    manifest = {
        "experiment": EXPERIMENT_ID,
        "run_date": run_date or dt.date.today().isoformat(),
        "protocol_sha256": sha256_file(protocol),
        "inputs": {p: {"official_url": OFFICIAL_URLS.get(p), "raw_sha256": expected[p][0],
                       "raw_rehashed_and_matched": None if raw_checked is None else raw_checked[p],
                       "processed_file": f"data/processed/v2/{stem(p)}.parquet", "processed_sha256": expected[p][1]}
                   for p in ALLOWED_PERIODS},
        "code_sha256": {f"src/saudiestimate/{f}": sha256_file(pkg / f) for f in CODE_FILES},
        "lookup_sha256_validation_fit": lookups,
        "outputs_sha256": {f.name: sha256_file(f) for f in sorted(out_dir.iterdir()) if f.is_file() and f.name not in ("manifest.json",)},
        "environment": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__},
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return results


# --------------------------------------------------------------------------- report


def _p(x) -> str:
    return "–" if x is None or pd.isna(x) else f"{x * 100:.1f}%"


def _s(x) -> str:
    return "–" if x is None or pd.isna(x) else f"{x * 100:+.1f}%"


def _row(label: str, m: dict) -> str:
    return (f"| {label} | {m['n']:,} | {_p(m['coverage'])} | {_p(m['mdape'])} | {_p(m['within_20pct'])} | "
            f"{_s(m['median_pct_error'])} | {_p(m['within_10pct'])} |")


HEAD = ["| | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Within ±10% |",
        "|---|---:|---:|---:|---:|---:|---:|"]


def report_markdown(r: dict, tables: dict[str, pd.DataFrame], data: dict[str, pd.DataFrame]) -> str:
    sel = r["selection"]["selected"]
    v = r["validation"]
    L = [
        f"# Provisional chronological baseline experiment ({EXPERIMENT_ID})",
        "",
        "Generated by `python -m saudiestimate.chrono_experiment`; do not edit by hand. The rules are in `protocol.md`, "
        "written before any result. Input and output checksums are in `manifest.json`.",
        "",
        f"> **2026-Q2 is the validation quarter for this experiment, not an untouched holdout.** Its summary statistics were "
        f"seen during the data audits that chose this period. **{RESERVED_HOLDOUT} was not read.** No 2023 data were used.",
        "",
        "## Data",
        "",
        "| Quarter | Role | Source rows | Blank | Training-eligible | Primary eval | Filtered eval | Dates |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for p, c in r["quarters"].items():
        role = "validation" if p == VALIDATION_PERIOD else ("development (train only)" if p == DEV_PERIODS[0] else "development")
        L.append(f"| {p} | {role} | {c['source_rows']:,} | {c['blank_rows']} | {c['training_eligible']:,} | "
                 f"{c['primary_eval']:,} | {c['filtered_eval']:,} | {c['date_min']} – {c['date_max']} |")
    dev_q = r["quarters"]
    L += ["", f"Final validation fit: {v['train_rows']:,} training-eligible sales from {DEV_PERIODS[0]} to {DEV_PERIODS[-1]}. "
          f"Validation: {dev_q[VALIDATION_PERIOD]['primary_eval']:,} primary and {dev_q[VALIDATION_PERIOD]['filtered_eval']:,} filtered sales.",
          "", "### Exclusions", "",
          "A row can have several reasons. Training excludes every listed reason. The primary evaluation excludes only integrity and scope reasons.", "",
          "| Reason | " + " | ".join(ALLOWED_PERIODS) + " |", "|---|" + "---:|" * len(ALLOWED_PERIODS)]
    reasons = sorted({k for d in r["training_exclusions"].values() for k in d}, key=lambda k: -sum(d.get(k, 0) for d in r["training_exclusions"].values()))
    for k in reasons:
        L.append(f"| `{k}` | " + " | ".join(f"{r['training_exclusions'][p].get(k, 0):,}" for p in ALLOWED_PERIODS) + " |")
    L += ["", "Source checksums (raw SHA-256 = official download; processed = v2 Parquet) are in `manifest.json`.", ""]

    L += ["## Development (rolling origin, expanding window)", "",
          "| Predicted quarter | Training quarters | Training rows | national | hierarchical | area_hierarchical |",
          "|---|---|---:|---:|---:|---:|"]
    f = pd.DataFrame(r["development"]["folds"])
    for t in DEV_PERIODS[1:]:
        g = f[(f.target == t) & (f.cohort == "primary")].set_index("model")
        L.append(f"| {t} | {g.iloc[0]['train'].replace('+', ' + ')} | {int(g.iloc[0]['train_rows']):,} | " +
                 " | ".join(f"{_p(g.loc[m, 'mdape'])}" for m in MODEL_ORDER) + " |")
    means = r["development"]["mean_primary_mdape"]
    L += ["| **Mean primary MdAPE** | | | " + " | ".join(f"**{_p(means[m])}**" for m in MODEL_ORDER) + " |", "",
          f"Selected by the pre-registered rule, before validation: **`{sel}`**.", "",
          "Signed error (primary cohort) by development fold:", "",
          "| Predicted quarter | national | hierarchical | area_hierarchical |", "|---|---:|---:|---:|"]
    for t in DEV_PERIODS[1:]:
        g = f[(f.target == t) & (f.cohort == "primary")].set_index("model")
        L.append(f"| {t} | " + " | ".join(_s(g.loc[m, "median_pct_error"]) for m in MODEL_ORDER) + " |")
    if r["development"]["trailing4_diagnostic"]:
        L += ["", "Diagnostic only, not used for selection or run on validation: trailing four quarters instead of an expanding window.", "",
              "| Predicted quarter | Model | Expanding MdAPE | Trailing-4 MdAPE | Expanding signed | Trailing-4 signed |", "|---|---|---:|---:|---:|---:|"]
        for d in r["development"]["trailing4_diagnostic"]:
            L.append(f"| {d['target']} | {d['model']} | {_p(d['expanding_mdape'])} | {_p(d['trailing4_mdape'])} | {_s(d['expanding_signed'])} | {_s(d['trailing4_signed'])} |")

    L += ["", f"## Validation: {VALIDATION_PERIOD}", "", *HEAD]
    for m in MODEL_ORDER:
        for c in ("primary", "filtered"):
            mark = " **(selected)**" if m == sel else ""
            L.append(_row(f"`{m}`{mark}, {c}", v["metrics"][m][c]))
    b = v["bootstrap"]
    L += ["", f"Cluster bootstrap over {b['groups']:,} (region, city, district) groups, {b['reps']:,} replicates, seed {b['seed']}. 95% intervals for primary MdAPE:", ""]
    L += [f"- `{m}`: {_p(lo)} – {_p(hi)}" for m, (lo, hi) in b["mdape_ci"].items()]
    L += [f"- difference `{k}`: {_s(lo)} – {_s(hi)} (negative means the selected model is better)" for k, (lo, hi) in b["diff_ci"].items()]

    def table(name: str, label: str, key: str, display: str | None, minimum: int = 0) -> list[str]:
        t = tables[name]
        t = t[t["n"] >= minimum]
        others = [m for m in MODEL_ORDER if m != sel and f"{m}_mdape" in t.columns]
        hdr = f"| {label} | Sales | MdAPE | Within ±20% | Median signed error | " + " | ".join(f"{m} MdAPE" for m in others) + " |"
        out = [hdr, "|---|---:|---:|---:|---:|" + "---:|" * len(others)]
        for _, x in t.iterrows():
            name_ = x[display] if display else x[key]
            out.append(f"| {name_} | {int(x['n']):,} | {_p(x['mdape'])} | {_p(x['within_20pct'])} | {_s(x['median_pct_error'])} | " +
                       " | ".join(_p(x[f'{m}_mdape']) for m in others) + " |")
        return out

    L += ["", f"### By region (primary, `{sel}`)", "", *table("region", "Region", "region_key", "region_ar")]
    L +=["", f"### By area band (primary, `{sel}`). Property type is not published for these quarters.", "",
          *table("area_band", "Area (m²)", "area_band", None)]
    L += ["", f"### By fallback level used (primary, `{sel}`)", "", "| Level | Sales | MdAPE | Within ±20% | Median signed error |", "|---|---:|---:|---:|---:|"]
    for _, x in tables["level"].iterrows():
        L.append(f"| `{x['level']}` | {int(x['n']):,} | {_p(x['mdape'])} | {_p(x['within_20pct'])} | {_s(x['median_pct_error'])} |")
    L += ["", f"### Cities with at least 300 primary sales (`{sel}`); all cities are in `validation_by_city.csv`", "",
          *table("city", "City", "city_key", "city_ar", minimum=300)]

    t = v["twins"]
    L += ["", "## Identical-looking sales across quarters", "",
          f"- Reference numbers shared between {VALIDATION_PERIOD} and the training quarters: **{t['reference_id_overlap_with_training']}**.",
          f"- {VALIDATION_PERIOD} primary sales with an identical (region, city, district, class, count, price, area) training-eligible sale in "
          f"{DEV_PERIODS[-1]}: **{t['twin_prev']:,}** ({t['twin_prev'] / t['primary_rows']:.1%}). In any training quarter: **{t['twin_any']:,}** ({t['twin_any'] / t['primary_rows']:.1%}).",
          f"- {t['twins_also_bulk_in_target']:,} of the any-quarter twins are also in a bulk cluster within {VALIDATION_PERIOD}. "
          f"{t['within_quarter_repeated_rows']:,} primary sales repeat another {VALIDATION_PERIOD} sale except for the reference number.", "",
          *HEAD, _row("Twin of a previous-quarter sale", t["twin_prev_metrics"]["twin"]), _row("Not a previous-quarter twin", t["twin_prev_metrics"]["not_twin"]),
          _row("Twin of any training sale", t["twin_any_metrics"]["twin"]), _row("Not a twin of any training sale", t["twin_any_metrics"]["not_twin"]), "",
          "Twin shares in the development folds (primary cohort):", "", "| Predicted quarter | Primary rows | Previous-quarter twins | Any-training twins |", "|---|---:|---:|---:|"]
    for q, d in r["dev_twins"].items():
        L.append(f"| {q} | {d['primary_rows']:,} | {d['twin_prev']:,} ({d['twin_prev'] / d['primary_rows']:.1%}) | {d['twin_any']:,} ({d['twin_any'] / d['primary_rows']:.1%}) |")
    L += ["", "Price is part of the twin definition, so twins are a diagnostic only. They are not removed from training or evaluation. "
          "A median model cannot copy an individual earlier sale, but a model that memorizes sales could. Any later, more flexible model must report results without these twins.", ""]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw-dir", type=Path, help="directory with MOJ-Sales-YYYY-Qn.csv to re-hash (by explicit name)")
    args = ap.parse_args(argv)
    r = run(raw_dir=args.raw_dir)
    sel = r["selection"]["selected"]
    print(json.dumps({"selected": sel, "validation": r["validation"]["metrics"][sel]}, indent=2))


if __name__ == "__main__":
    main()
