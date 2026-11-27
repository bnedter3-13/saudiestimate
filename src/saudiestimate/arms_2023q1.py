"""2023-Q1 corrections arms experiment (arms A, a, b, c, abc).

Governing documents (read-only here):
- reports/audit/arms_rule_2026-11-24.md (commit 11ea6d01)
- reports/audit/arms_rule_amendment_2026-11-26.md (commit 6882296e)
- reports/audit/arms_rule_amendment2_2026-11-27.md (commit fe67ed2f)
- reports/diagnostics/q1_corrections_sim_2026-11-24.md (arm selectors, eligible())
- reports/diagnostics/prompts/arms_2023q1_2026-11-27.md (commit 9378d62)

Every arm changes 2023-Q1 rows only, in memory. Nothing is written except a new
report folder; no model artifact and no processed data are written.

Estimator entry point (amendment 1, item 2), identical for every arm:
- src/saudiestimate/chrono_experiment.py:188-191, CANDIDATES["area_hierarchical"]
  = fit_area_model(tr, HIER_RULES) / predict_area_model(m, x)
- src/saudiestimate/area_baseline.py:32-44 (fit_area_model) and :47-68 (predict_area_model)
The file:line values are re-derived at run time with ``inspect`` and written to
the report; a mismatch with the values above stops the run.

Usage (Phase 2, by the user only): python -m saudiestimate.arms_2023q1 --input-dir <folder>
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import platform
import re
import stat
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from saudiestimate import area_baseline
from saudiestimate import chrono_experiment as ce
from saudiestimate import ingest_v2 as iv
from saudiestimate.baseline import scope_rows
from saudiestimate.config import REPORTS_DIR

EXPERIMENT_ID = "arms-2023q1-2026-11-27"
OUT_DIR = REPORTS_DIR / "experiments" / EXPERIMENT_ID

# --------------------------------------------------------------------------- periods

TRAIN_PERIODS = tuple(f"{y}-Q{q}" for y in range(2020, 2024) for q in range(1, 5))  # 16 quarters
EVAL_PERIODS = ("2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4")
ALLOWED_PERIODS = TRAIN_PERIODS + EVAL_PERIODS
CORRECTION_PERIOD = "2023-Q1"
# Named explicitly so the refusal message is specific; the allow-list refuses them anyway.
RESERVED_PERIODS = frozenset(iv.V2_RESERVED_HOLDOUTS | {"2025-Q2", "2025-Q3", "2026-Q3", "2026-Q4"})

RAW_FILE = "MOJ-Sales-2023-Q1.csv"
# Quarter names in either order: 2026-Q3, 2026_q3, 2026Q3, Q3-2026, q3_2026, Q3 2026.
_YEAR_FIRST = re.compile(r"(?<!\d)(\d{4})[-_ ]?[Qq]([1-4])(?!\d)")
_QUARTER_FIRST = re.compile(r"(?<![0-9A-Za-z])[Qq]([1-4])[-_ ]?(\d{4})(?!\d)")


def quarters_named(text: str) -> list[str]:
    """Every quarter a string names, as YYYY-QN, in either written order. No I/O."""
    found = [f"{m.group(1)}-Q{m.group(2)}" for m in _YEAR_FIRST.finditer(text)]
    found += [f"{m.group(2)}-Q{m.group(1)}" for m in _QUARTER_FIRST.finditer(text)]
    return found

# Processed v2 file SHA-256 per quarter, copied from
# reports/diagnostics/record_keeping_2026-11-26_run.md, Part 4 table (last column).
# Phase 1 builds this check only; the real Parquet files are hashed in Phase 2.
EXPECTED_PROCESSED_SHA256: dict[str, str] = {
    "2020-Q1": "ea755c865632110c194edd1c8a6fd42e4b2be79da62ae691701e500b32cf893a",
    "2020-Q2": "19008d34683db4ae83d15e329b9efb4bce60853fa8e5756f13ef49d174ac56b2",
    "2020-Q3": "acada73d39811b6be82b68dbe63934d006d17741f73f0d679e3e9a4969e1dd0b",
    "2020-Q4": "17c20ebf3bcde75e74a431fb223d8d67986020749c6b00b2d3ad786c142f9291",
    "2021-Q1": "fbb8ccb5a03781cb5b04feb12d58a6e6e1d733dfcec32f249956578e0513c089",
    "2021-Q2": "680782c692d3eb27b7f3ff0e08a276e17f127c90cf16b1c4fa4fe65ccb0bc356",
    "2021-Q3": "58cd376584ffc1a0e7aea91dbe4bc09180655c5b79d15d97c81a40b8b93c3f38",
    "2021-Q4": "9331fe5f4fa81a73cdef184bc8b7dbd222b48934a0e65647bffca025742aa9a9",
    "2022-Q1": "651317a13c8a8511005ed5260177af6c2c7d41c54a115b0f50e0a1dbeeb9cd96",
    "2022-Q2": "7f67e161dc9df30374c9ebebf5988173b6b5884cd705da1f0ee4cf657aa0c650",
    "2022-Q3": "44f50622bbf6d599a7445a6c3da6cab10ffe1425ef3e089ba9a388a84c0eeb3f",
    "2022-Q4": "af79fa85dd02a12111fd789bd055ae51979d6b050302f8f239a18c5ca3e9124b",
    "2023-Q1": "00cb2b35499c72eb6bfad8c39f55d578b4bcbfc6876ecf3f431c1b2d9f70c399",
    "2023-Q2": "fd574a8274510fbceaea6db4e0c742634d8a26b2b901276563a125e2234cb25d",
    "2023-Q3": "4535371c43c529fe8f7f192ab3dd5e0bbacc9776b82944b7dc0d6e8646ba82fd",
    "2023-Q4": "8e681f6261408369e5269d10095bc10d548787b2540f5f96c19aba9529a088f2",
    "2024-Q1": "2af78fa4766fe1f7124add584dada833fd9c52fc5538990b743ce2365e28e626",
    "2024-Q2": "066867ae9a189553ec131539612baae2fc1c9a26cfde54661adb80177d92e0df",
    "2024-Q3": "cb0d744763848061b3ebae8d6995fb6c7ef7d18ebb18f8399bc54f21cdf5a284",
    "2024-Q4": "680064423b49fd5649e34efb8c162197e094376974bc62b41e8b6446bfb7b017",
}

# --------------------------------------------------------------------------- rule constants

ARMS = ("A", "a", "b", "c", "abc")
DECIDED = ("a", "b", "c")  # abc is information only (amendment 1, item 11)
EXPECTED_A_CHANGED = 5389  # amendment 2, item 4(i)
SIM_CHANGED = {"a": 5389, "b": 1090, "c": 110, "abc": 6581}  # simulation item 2, for comparison only
APARTMENT = "شقة"
THRESHOLD_FULL_PP = 0.5
THRESHOLD_AFFECTED_PP = 1.5
MIN_AFFECTED_ROWS = 30
BOOTSTRAP_SEEDS = (20261124, 20261125, 20261126)
BOOTSTRAP_REPS = 2000
DISTRICT = ["region_key", "city_key", "district_key"]
ROW_ID = ["source_file", "source_line"]

ESTIMATOR = ce.CANDIDATES["area_hierarchical"]
ENTRY_POINT_EXPECTED = {
    "chrono_experiment.CANDIDATES['area_hierarchical']": "src/saudiestimate/chrono_experiment.py:188-191",
    "area_baseline.fit_area_model": "src/saudiestimate/area_baseline.py:32-44",
    "area_baseline.predict_area_model": "src/saudiestimate/area_baseline.py:47-68",
}


class ArmsError(RuntimeError):
    """Raised when a rule of the arms prompt or the decision rule would be broken."""


# --------------------------------------------------------------------------- allow-list (no I/O)


def stem(period: str) -> str:
    year, q = period.split("-")
    return f"moj_sales_{year}_{q.lower()}"


def check_period(period: str) -> None:
    """Refuse every quarter outside the allow-list. Pure string check; no I/O."""
    if period in RESERVED_PERIODS:
        raise ArmsError(f"{period} is a reserved or consumed holdout and may not be read")
    if period not in ALLOWED_PERIODS:
        raise ArmsError(f"{period} is outside the arms allow-list 2020-Q1..2024-Q4")


def check_path_components(path: Path | str) -> None:
    """Refuse any path component that names a quarter outside the allow-list. No I/O."""
    for part in Path(path).parts:
        for q in quarters_named(part):
            check_period(q)


def expected_names() -> set[str]:
    """The 41 file names the input folder must contain, and nothing else."""
    names = {RAW_FILE}
    for p in ALLOWED_PERIODS:
        check_period(p)
        names |= {f"{stem(p)}.parquet", f"{stem(p)}.summary.json"}
    return names


def check_input_dir(input_dir: Path | str) -> Path:
    """Names-only and lstat checks, before any file is opened.

    Refuses: path components naming a disallowed quarter, a folder that is a
    symbolic link or not a directory, any entry other than the 41 expected names,
    any missing name, and any allowed name that is not a regular file (including
    a symbolic link).
    """
    d = Path(input_dir)
    check_path_components(d.resolve(strict=False))
    check_path_components(d)
    st = os.lstat(d)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise ArmsError(f"{d} must be a real directory, not a link or a file")
    present = set(os.listdir(d))  # names only; nothing is opened
    for name in sorted(present):
        for q in quarters_named(name):
            if q in RESERVED_PERIODS or q not in ALLOWED_PERIODS:
                raise ArmsError(f"input folder contains {name!r}, which names {q}; refused before any file is opened")
    expected = expected_names()
    extra, missing = present - expected, expected - present
    if extra:
        raise ArmsError(f"input folder contains unexpected entries {sorted(extra)}; refused before any file is opened")
    if missing:
        raise ArmsError(f"input folder is missing {sorted(missing)}")
    for name in sorted(expected):
        mode = os.lstat(d / name).st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            raise ArmsError(f"{name} must be a regular file, not a symbolic link or other entry")
    return d


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_inputs(input_dir: Path, expected: dict[str, str] = EXPECTED_PROCESSED_SHA256) -> dict:
    """Hash checks, done before any Parquet is parsed. Returns the hashes for the report."""
    if set(expected) != set(ALLOWED_PERIODS):
        raise ArmsError("expected-hash table does not cover exactly 2020-Q1..2024-Q4")
    processed = {}
    for p in ALLOWED_PERIODS:
        check_period(p)
        actual = sha256_file(input_dir / f"{stem(p)}.parquet")
        if actual != expected[p]:
            raise ArmsError(f"{stem(p)}.parquet: SHA-256 {actual} differs from the Part 4 value {expected[p]}")
        processed[p] = actual
    summary = json.loads((input_dir / f"{stem(CORRECTION_PERIOD)}.summary.json").read_text(encoding="utf-8"))
    raw_sha = sha256_file(input_dir / RAW_FILE)
    if raw_sha != summary.get("source_sha256"):
        raise ArmsError(f"{RAW_FILE}: SHA-256 {raw_sha} differs from source_sha256 in the 2023-Q1 summary")
    return {"processed": processed, "raw_2023_q1": raw_sha}


def load_quarter(input_dir: Path, period: str) -> pd.DataFrame:
    check_period(period)
    path = Path(input_dir) / f"{stem(period)}.parquet"
    check_path_components(path)
    df = pd.read_parquet(path)
    df.insert(0, "period", period)
    return df


# --------------------------------------------------------------------------- eligibility (simulation logic)


def eligibility_reasons(d: pd.DataFrame, scope_override=None, floor_override=None, bulk_override=None) -> pd.Series:
    """Training exclusion reasons, as in eligible() of q1_corrections_sim_2026-11-24.md,
    using the frozen FLAGS and COHORTS of ingest_v2. Empty string = eligible."""
    live = ~d["flag_blank_row"].fillna(False).astype(bool)
    in_scope = d["property_class_ar"].fillna("").str.strip().isin(iv.TRAINING_CLASSES)
    if scope_override is not None:
        in_scope = in_scope | scope_override
    scope = np.where(live & ~in_scope, iv.OUT_OF_SCOPE, "")
    _ok_col, _reasons_col, idx = iv.COHORTS["training"]
    parts = [scope]
    for fl in iv.FLAGS:
        name = fl[0]
        if not fl[idx]:
            continue
        values = d[name].fillna(False).astype(bool)
        if name == "flag_price_at_floor" and floor_override is not None:
            values = floor_override
        if name == "flag_bulk_cluster" and bulk_override is not None:
            values = bulk_override
        parts.append(np.where(values, name.removeprefix("flag_"), ""))
    joined = [";".join(x for x in row if x) for row in zip(*parts)]
    return pd.Series(joined, index=d.index, dtype="str")


def eligible(d: pd.DataFrame, **overrides) -> pd.Series:
    return eligibility_reasons(d, **overrides).eq("")


def baseline_guard(quarters: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Arm A: recomputed eligibility must equal the stored value on every training row."""
    mismatches = {}
    for p in TRAIN_PERIODS:
        d = quarters[p]
        mismatches[p] = int((eligible(d) != d["is_training_eligible"].astype(bool)).sum())
    bad = {p: n for p, n in mismatches.items() if n}
    if bad:
        raise ArmsError(f"baseline guard failed: recomputed is_training_eligible differs from stored {bad}")
    return mismatches


# --------------------------------------------------------------------------- selectors


def raw_and_bulk(raw: pd.DataFrame, d: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Repeat key without the 2023-Q1 extra fields (simulation report, raw_and_bulk).

    Returns (without-extra group size, recomputed current group size, without-extra bulk mask).
    """
    if len(raw) != len(d) or not raw["source_line"].reset_index(drop=True).eq(d["source_line"].reset_index(drop=True)).all():
        raise ArmsError(f"{CORRECTION_PERIOD}: raw/processed row alignment by source_line failed")
    raw = raw.set_axis(d.index)
    s = {c: raw[c].str.strip() for c in iv.RAW_FIELDS}
    extra = [c for c in raw.columns if c in iv.EXTRA_OUTPUT_COLUMNS]
    live = ~d["flag_blank_row"].fillna(False).astype(bool)
    common = [c for c in iv.RAW_FIELDS if c != "reference_id"]
    common_values = pd.concat(s, axis=1)
    size = common_values.groupby(common, sort=False)["reference_id"].transform("size").where(live, 0).astype("int64")
    all_values = pd.concat([common_values, raw[extra].apply(lambda col: col.str.strip())], axis=1)
    full_size = all_values.groupby(common + extra, sort=False)["reference_id"].transform("size").where(live, 0).astype("int64")
    if not full_size.eq(d["repeat_group_size"]).all():
        n = int(full_size.ne(d["repeat_group_size"]).sum())
        raise ArmsError(f"{CORRECTION_PERIOD}: recomputed current repeat_group_size differs from stored on {n} rows")
    return size, full_size, size.ge(iv.Thresholds().bulk_cluster_min_rows) & live


def selectors(d: pd.DataFrame, bulk_without_extra: pd.Series) -> dict[str, pd.Series]:
    """Selectors copied from the simulation report (scenarios())."""
    return {
        "a": d["property_type_ar"].eq(APARTMENT).fillna(False) & d["property_class"].eq("agricultural").fillna(False),
        "b": d["price_sar"].eq(10000).fillna(False) & ~d["flag_blank_row"].fillna(False).astype(bool),
        "c": bulk_without_extra,
    }


def apply_arm(d: pd.DataFrame, arm: str, sel: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.Series]:
    """Return (2023-Q1 rows under ``arm``, recomputed training exclusion reasons).

    ``arm`` is "A" or any combination of the letters a, b, c ("abc", or "ac" for a
    final configuration). Only ``is_training_eligible``, ``training_exclusion_reasons``
    and, when a is included, ``property_class`` of the a-selected rows change.
    """
    if arm == "A":
        return d.copy(), eligibility_reasons(d)
    if not arm or set(arm) - set("abc") or len(set(arm)) != len(arm):
        raise ArmsError(f"unknown arm {arm!r}")
    kw = {}
    if "a" in arm:
        kw["scope_override"] = sel["a"]  # amendment 2, item 2(i)
    if "b" in arm:
        kw["floor_override"] = d["flag_price_at_floor"].fillna(False).astype(bool) | sel["b"]
    if "c" in arm:
        kw["bulk_override"] = sel["c"]
    reasons = eligibility_reasons(d, **kw)
    out = d.copy()
    out["is_training_eligible"] = reasons.eq("")
    if "training_exclusion_reasons" in out:
        out["training_exclusion_reasons"] = reasons
    if "a" in arm:
        out.loc[sel["a"], "property_class"] = "residential"  # amendment 2, item 2(ii)
    return out, reasons


def changed_rows(d: pd.DataFrame, arm_df: pd.DataFrame) -> pd.Series:
    return arm_df["is_training_eligible"].astype(bool) != d["is_training_eligible"].astype(bool)


def amendment2_checks(d: pd.DataFrame, arm_df: pd.DataFrame, expected: int = EXPECTED_A_CHANGED) -> dict:
    """Amendment 2, item 4: (i) stop unless exactly ``expected`` rows change; (ii) record estimator entry."""
    ch = changed_rows(d, arm_df)
    n = int(ch.sum())
    if n != expected:
        raise ArmsError(f"amendment 2 check (i): {n} 2023-Q1 rows change eligibility under arm a, expected {expected}")
    rows = arm_df.loc[ch]
    entered = scope_rows(rows, ce.HIER_RULES, "training")
    left = rows.drop(index=entered.index)
    ppm = left["price_per_m2"]
    breakdown = {
        "property_count != 1": int((left["property_count"] != 1).sum()),
        "price_per_m2 missing or non-positive": int((ppm.isna() | (ppm <= 0)).sum()),
        "property_class not in HIER_RULES.classes": int((~left["property_class"].isin(ce.HIER_RULES.classes)).sum()),
    }
    return {"changed": n, "entered_training_scope": int(len(entered)), "not_entered": int(len(left)),
            "not_entered_by_condition": breakdown, "note": "conditions overlap when a row fails more than one"}


# --------------------------------------------------------------------------- evaluation


def evaluation_rows(quarters: dict[str, pd.DataFrame]) -> pd.DataFrame:
    target = pd.concat([quarters[p] for p in EVAL_PERIODS], ignore_index=True)
    return target.loc[target["is_evaluation_eligible"].fillna(False).astype(bool)]


def evaluation_guard(per_arm: dict[str, pd.DataFrame], target: pd.DataFrame) -> pd.DataFrame:
    """Same evaluation rows for every arm; every row in scope_rows(primary); no duplicates."""
    ref = None
    for arm, ev in per_arm.items():
        ids = pd.MultiIndex.from_frame(ev[ROW_ID])
        if ids.has_duplicates:
            raise ArmsError(f"arm {arm}: duplicate evaluation row ids")
        if ref is None:
            ref = ids
        elif not ids.sort_values().equals(ref.sort_values()):
            raise ArmsError(f"evaluation-row guard failed: arm {arm} has a different evaluation set; all arms invalid")
    primary = scope_rows(target, ce.HIER_RULES, "primary")
    first = next(iter(per_arm.values()))
    if len(primary) != len(first) or not pd.MultiIndex.from_frame(primary[ROW_ID]).sort_values().equals(ref.sort_values()):
        raise ArmsError("evaluation-row guard failed: evaluation rows differ from scope_rows(target, HIER_RULES, 'primary')")
    return first


def fit_and_predict(train: pd.DataFrame, ev: pd.DataFrame) -> pd.Series:
    """One fit on all training quarters; returns APE per evaluation row (index of ``ev``)."""
    model = ESTIMATOR.fit(ce.training_view(train))
    pred = ESTIMATOR.predict(model, ce.feature_view(ev))
    if pred["pred_ppm"].isna().any():
        raise ArmsError(f"{int(pred['pred_ppm'].isna().sum())} evaluation rows have no prediction; all arms invalid")
    return (pred["pred_ppm"] / ev["price_per_m2"] - 1).abs()


def entry_points() -> dict[str, str]:
    """file:line of the estimator entry point, derived from the current code."""
    def loc(obj) -> str:
        lines, start = inspect.getsourcelines(obj)
        path = Path(inspect.getsourcefile(obj)).resolve()
        rel = path.relative_to(Path(ce.__file__).resolve().parents[2]).as_posix()
        return f"{rel}:{start}-{start + len(lines) - 1}"

    src = Path(ce.__file__).read_text(encoding="utf-8").splitlines()
    i = next(n for n, line in enumerate(src) if line.strip().startswith('"area_hierarchical": Candidate('))
    j = next(n for n in range(i, len(src)) if src[n].strip() == "),")
    found = {
        "chrono_experiment.CANDIDATES['area_hierarchical']": f"src/saudiestimate/chrono_experiment.py:{i + 1}-{j + 1}",
        "area_baseline.fit_area_model": loc(area_baseline.fit_area_model),
        "area_baseline.predict_area_model": loc(area_baseline.predict_area_model),
    }
    if found != ENTRY_POINT_EXPECTED:
        raise ArmsError(f"estimator entry point moved: {found} != {ENTRY_POINT_EXPECTED}")
    return found


# --------------------------------------------------------------------------- bootstrap and decisions


def bootstrap_d(ape_arm: np.ndarray, ape_base: np.ndarray, clusters: np.ndarray,
                seeds: Sequence[int] = BOOTSTRAP_SEEDS, reps: int = BOOTSTRAP_REPS) -> np.ndarray:
    """Cluster bootstrap by district; both medians on the same resampled rows.

    Returns the pooled d values (percentage points), len(seeds) * reps of them.
    """
    ape_arm, ape_base = np.asarray(ape_arm, float), np.asarray(ape_base, float)
    if len(ape_arm) != len(ape_base) or len(ape_arm) != len(clusters) or len(ape_arm) == 0:
        raise ArmsError("bootstrap inputs must be non-empty and aligned")
    codes, _ = pd.factorize(pd.Series(clusters))
    order = np.argsort(codes, kind="stable")
    parts = np.split(order, np.cumsum(np.bincount(codes))[:-1])
    out = np.empty(len(seeds) * reps)
    k = 0
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for _ in range(reps):
            idx = np.concatenate([parts[g] for g in rng.integers(0, len(parts), len(parts))])
            out[k] = (np.median(ape_arm[idx]) - np.median(ape_base[idx])) * 100
            k += 1
    return out


def percentile_ci(d: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def decision_samples(affected_n: int) -> tuple[str, ...]:
    """Amendment 1, item 10: fewer than 30 affected rows -> full sample only."""
    return ("full",) if affected_n < MIN_AFFECTED_ROWS else ("full", "affected")


THRESHOLDS = {"full": THRESHOLD_FULL_PP, "affected": THRESHOLD_AFFECTED_PP}


def harm(ci: dict[str, tuple[float, float]], samples: Sequence[str]) -> bool:
    return any(ci[s][0] > THRESHOLDS[s] for s in samples)


def improvement(ci: dict[str, tuple[float, float]], samples: Sequence[str]) -> bool:
    return any(ci[s][1] < -THRESHOLDS[s] for s in samples)


def decide(correction: str, ci: dict[str, tuple[float, float]], affected_n: int) -> str:
    """Amendment 1, items 7, 8 and 10."""
    samples = decision_samples(affected_n)
    if correction in ("a", "c"):
        return "rejected" if harm(ci, samples) else "applied"
    if correction == "b":
        return "applied" if improvement(ci, samples) and not harm(ci, samples) else "not applied"
    raise ArmsError(f"{correction!r} is not decided by the rule")


def final_arm(decisions: dict[str, str]) -> str:
    applied = "".join(c for c in DECIDED if decisions[c] == "applied")
    return applied or "A"


# --------------------------------------------------------------------------- run


def build_training(quarters: dict[str, pd.DataFrame], q1_arm: pd.DataFrame) -> pd.DataFrame:
    frames = [q1_arm if p == CORRECTION_PERIOD else quarters[p] for p in TRAIN_PERIODS]
    return pd.concat(frames, ignore_index=True)


def run(input_dir: Path | str, out_dir: Path = OUT_DIR, expected_sha: dict[str, str] = EXPECTED_PROCESSED_SHA256,
        expected_a_changed: int = EXPECTED_A_CHANGED, reps: int = BOOTSTRAP_REPS,
        seeds: Sequence[int] = BOOTSTRAP_SEEDS) -> dict:
    out_dir = Path(out_dir)
    check_path_components(out_dir)
    if out_dir.exists():
        raise ArmsError(f"{out_dir} exists; this run never overwrites")
    d_in = check_input_dir(input_dir)  # names and lstat only; before any file, code included, is read
    entry = entry_points()
    hashes = verify_inputs(d_in, expected_sha)
    unexpected: list[str] = []

    quarters = {p: load_quarter(d_in, p) for p in ALLOWED_PERIODS}
    guard = baseline_guard(quarters)

    d = quarters[CORRECTION_PERIOD]
    raw = iv.read_raw_rows(d_in / RAW_FILE)
    _size, _full, bulk_wo_extra = raw_and_bulk(raw, d)
    sel = selectors(d, bulk_wo_extra)

    q1 = {arm: apply_arm(d, arm, sel)[0] for arm in ARMS}
    for arm in ARMS:  # every quarter except 2023-Q1 is untouched by construction (build_training)
        if not q1[arm].index.equals(d.index):
            raise ArmsError(f"arm {arm}: 2023-Q1 rows were added or dropped")
    changed = {arm: changed_rows(d, q1[arm]) for arm in ARMS}
    a2 = amendment2_checks(d, q1["a"], expected_a_changed)  # recorded before any metric
    for arm, n in SIM_CHANGED.items():
        if int(changed[arm].sum()) != n:
            unexpected.append(f"arm {arm}: {int(changed[arm].sum())} rows change eligibility; the simulation reported {n}")

    target = pd.concat([quarters[p] for p in EVAL_PERIODS], ignore_index=True)
    ev = evaluation_guard({arm: evaluation_rows(quarters) for arm in ARMS}, target)
    ev = ev.copy()
    clusters = ev[DISTRICT].astype(str).agg("\x1f".join, axis=1).to_numpy()

    ape = {}
    for arm in ARMS:
        train = build_training(quarters, q1[arm])
        ce.assert_chronological(train, target)
        ape[arm] = fit_and_predict(train, ev)

    results: dict = {"arms": {}, "decisions": {}}
    base = ape["A"].to_numpy()
    results["arms"]["A"] = {"mdape_full": float(np.median(base))}
    for arm in ARMS[1:]:
        q1_changed = d.loc[changed[arm], DISTRICT].drop_duplicates()
        aff = ev[DISTRICT].merge(q1_changed, on=DISTRICT, how="left", indicator=True)["_merge"].eq("both").to_numpy()
        a_arm = ape[arm].to_numpy()
        rec = {"changed_2023q1_rows": int(changed[arm].sum()), "affected_n": int(aff.sum()),
               "mdape_full": float(np.median(a_arm)),
               "d_full_pp": float((np.median(a_arm) - np.median(base)) * 100)}
        ci = {"full": percentile_ci(bootstrap_d(a_arm, base, clusters, seeds, reps))}
        if aff.any():
            rec["mdape_affected"] = float(np.median(a_arm[aff]))
            rec["mdape_A_affected"] = float(np.median(base[aff]))
            rec["d_affected_pp"] = float((np.median(a_arm[aff]) - np.median(base[aff])) * 100)
            ci["affected"] = percentile_ci(bootstrap_d(a_arm[aff], base[aff], clusters[aff], seeds, reps))
        rec["ci95_pp"] = ci
        if aff.sum() < MIN_AFFECTED_ROWS:
            unexpected.append(f"arm {arm}: affected sample has {int(aff.sum())} rows (< {MIN_AFFECTED_ROWS}); full sample is the only decision sample")
        if arm in DECIDED:
            results["decisions"][arm] = decide(arm, ci, int(aff.sum()))
        results["arms"][arm] = rec

    final = final_arm(results["decisions"])
    ape_final = ape[final] if final in ape else fit_and_predict(build_training(quarters, apply_arm(d, final, sel)[0]), ev)
    results["final_configuration"] = {"arm": final, "mdape_full": float(np.median(ape_final)),
                                      "note": "evaluated once for reporting only (amendment 1, item 11)"}

    manifest = {
        "experiment": EXPERIMENT_ID, "input_dir": str(d_in), "input_sha256": hashes,
        "entry_point": entry, "baseline_guard_mismatches": guard, "amendment2_checks": a2,
        "evaluation_rows": int(len(ev)), "evaluation_districts": int(len(set(clusters))),
        "seeds": list(seeds), "reps_per_seed": reps,
        "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
        "unexpected": unexpected,
    }
    out_dir.mkdir(parents=True, exist_ok=False)
    (out_dir / "results.json").write_text(json.dumps({**manifest, **results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(report_markdown(manifest, results), encoding="utf-8")
    return {**manifest, **results}


def _f(x: float) -> str:
    return f"{x:.3f}"


def _pct(x: float) -> str:
    return f"{x * 100:.2f}"


def report_markdown(m: dict, r: dict) -> str:
    lines = [f"# Arms experiment {EXPERIMENT_ID}", "",
             "Governing rule: arms_rule_2026-11-24.md, amendment 1 (2026-11-26), amendment 2 (2026-11-27).", "",
             "## Estimator entry point", ""]
    lines += [f"- `{k}`: `{v}`" for k, v in m["entry_point"].items()]
    lines += ["", "## Amendment 2 checks (recorded before metrics)", "",
              f"- (i) 2023-Q1 rows whose training eligibility changes under arm a: {m['amendment2_checks']['changed']}",
              f"- (ii) of these, entering scope_rows(..., \"training\"): {m['amendment2_checks']['entered_training_scope']}; "
              f"not entering: {m['amendment2_checks']['not_entered']} "
              f"{json.dumps(m['amendment2_checks']['not_entered_by_condition'], ensure_ascii=False)}",
              "", f"Evaluation rows: {m['evaluation_rows']} in {m['evaluation_districts']} districts. "
              f"Bootstrap: seeds {m['seeds']}, {m['reps_per_seed']} replicates each, pooled.", "",
              "## Results", "",
              "| Arm | Changed 2023-Q1 rows | MdAPE full (%) | d full (pp) | 95% CI full | Affected n "
              "| MdAPE affected, arm (%) | MdAPE affected, A (%) | d affected (pp) | 95% CI affected | Decision |",
              "|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|",
              f"| A | 0 | {_pct(r['arms']['A']['mdape_full'])} | | | | | | | | baseline |"]
    for arm in ARMS[1:]:
        a = r["arms"][arm]
        cf = a["ci95_pp"]["full"]
        ca = a["ci95_pp"].get("affected")
        lines.append(
            f"| {arm} | {a['changed_2023q1_rows']} | {_pct(a['mdape_full'])} | {_f(a['d_full_pp'])} | [{_f(cf[0])}, {_f(cf[1])}] "
            f"| {a['affected_n']} | {_pct(a['mdape_affected']) if 'mdape_affected' in a else ''} "
            f"| {_pct(a['mdape_A_affected']) if 'mdape_A_affected' in a else ''} "
            f"| {_f(a['d_affected_pp']) if 'd_affected_pp' in a else ''} "
            f"| {f'[{_f(ca[0])}, {_f(ca[1])}]' if ca else ''} | {r['decisions'].get(arm, 'information only')} |")
    fc = r["final_configuration"]
    lines += ["", f"Final configuration: {fc['arm']}, MdAPE {_pct(fc['mdape_full'])}% (reporting only).", "",
              "## Unexpected", ""]
    lines += [f"- {u}" for u in m["unexpected"]] or ["- None recorded"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input-dir", required=True, type=Path)
    args = ap.parse_args(argv)
    r = run(args.input_dir)
    print(json.dumps({"decisions": r["decisions"], "final": r["final_configuration"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
