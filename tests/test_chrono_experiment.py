"""Guards and logic of the provisional chronological experiment (synthetic data only)."""
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

import saudiestimate.chrono_experiment as ce
from saudiestimate.chrono_experiment import (
    ALLOWED_PERIODS,
    DEV_PERIODS,
    FEATURES,
    ExperimentError,
    check_period,
    cluster_bootstrap,
    feature_view,
    load_quarter,
    run,
    score,
    select_model,
    stem,
    twin_flags,
)


def sale(period, district, ppm, area=300.0, *, eligible=True, evaluable=True, day=10, ref=None, city="الرياض", count=1):
    start = pd.Period(period.replace("-", ""), freq="Q").start_time
    return {
        "period": period, "source_file": f"MOJ-Sales-{period}.csv", "source_line": 2,
        "reference_id": ref or f"{period}-{district}-{ppm}-{area}-{day}",
        "region_ar": "منطقة الرياض", "city_ar": city, "district_ar": district,
        "region_key": "منطقه الرياض", "city_key": city, "district_key": district,
        "transaction_date": start + pd.Timedelta(days=day), "property_class": "residential",
        "property_count": count, "price_sar": ppm * area, "area_m2": area, "price_per_m2": float(ppm),
        "flag_blank_row": False, "flag_district_unknown": district == "اخري", "flag_repeated_row": False,
        "flag_bulk_cluster": False, "is_training_eligible": eligible, "is_evaluation_eligible": evaluable,
        "training_exclusion_reasons": "" if eligible else "price_at_floor",
        "evaluation_exclusion_reasons": "" if evaluable else "invalid_area",
    }


def quarter(period, rows):
    df = pd.DataFrame(rows)
    df["property_count"] = df["property_count"].astype("Int64")
    return df


def synthetic(period, level=1000.0):
    rows = []
    for i in range(12):
        rows.append(sale(period, "النرجس", level + 10 * i, area=150 + i, day=i))
        rows.append(sale(period, "الملقا", 2 * level + 10 * i, area=500 + i, day=i))
    rows.append(sale(period, "النرجس", 5.0, eligible=False, day=20))  # price-floor sale: primary only
    rows.append(sale(period, "النرجس", 900.0, eligible=False, evaluable=False, day=21))  # invalid: neither
    rows.append(sale(period, "النرجس", 900.0, count=2, day=22))  # multi-property: excluded by scope
    return quarter(period, rows)


# ---------------------------------------------------------------- holdout and allowlist guards


def test_reserved_holdout_refused_before_any_file_access(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("file accessed")
    monkeypatch.setattr(ce, "sha256_file", boom)
    monkeypatch.setattr(pd, "read_parquet", boom)
    with pytest.raises(ExperimentError, match="reserved holdout"):
        load_quarter("2026-Q3", tmp_path)
    with pytest.raises(ExperimentError, match="reserved holdout"):
        ce.verify_raw(tmp_path, periods=["2026-Q3"])


@pytest.mark.parametrize("period", ["2023-Q1", "2023-Q4", "2024-Q2", "2026-Q4", "2020-Q1"])
def test_only_allowlisted_quarters_load(tmp_path, period):
    with pytest.raises(ExperimentError, match="not one of the experiment quarters"):
        check_period(period)


def test_no_2023_or_reserved_quarter_in_allowlist():
    assert not any(p.startswith("2023") for p in ALLOWED_PERIODS)
    assert "2026-Q3" not in ALLOWED_PERIODS and "2026-Q3" not in ce.INPUT_SHA256


def write_quarter(tmp_path, period, df):
    p = tmp_path / f"{stem(period)}.parquet"
    df.drop(columns=["period"]).to_parquet(p)
    raw_sha = hashlib.sha256(f"raw {period}".encode()).hexdigest()
    (tmp_path / f"{stem(period)}.summary.json").write_text(json.dumps({"source_sha256": raw_sha}))
    return raw_sha, hashlib.sha256(p.read_bytes()).hexdigest()


def test_checksum_checked_before_parsing(tmp_path, monkeypatch):
    write_quarter(tmp_path, "2024-Q3", synthetic("2024-Q3"))
    monkeypatch.setattr(pd, "read_parquet", lambda *a, **k: (_ for _ in ()).throw(AssertionError("parsed")))
    with pytest.raises(ExperimentError, match="does not match"):
        load_quarter("2024-Q3", tmp_path, {"2024-Q3": ("0" * 64, "0" * 64)})


def test_quarter_specific_fields_are_refused(tmp_path):
    df = synthetic("2024-Q3").assign(reported_price_per_m2_raw="1000")
    expected = {"2024-Q3": write_quarter(tmp_path, "2024-Q3", df)}
    with pytest.raises(ExperimentError, match="quarter-specific"):
        load_quarter("2024-Q3", tmp_path, expected)


def test_rows_outside_quarter_are_refused(tmp_path):
    df = synthetic("2024-Q3")
    df.loc[0, "transaction_date"] = pd.Timestamp("2024-10-01")
    expected = {"2024-Q3": write_quarter(tmp_path, "2024-Q3", df)}
    with pytest.raises(ExperimentError, match="outside the quarter"):
        load_quarter("2024-Q3", tmp_path, expected)


# ---------------------------------------------------------------- chronology and leakage


def test_training_must_precede_target():
    a, b = synthetic("2024-Q3"), synthetic("2024-Q4")
    score(a, b)  # fine
    with pytest.raises(ExperimentError):
        score(b, a)
    with pytest.raises(ExperimentError):
        score(pd.concat([a, b], ignore_index=True), b)


def test_predictions_use_features_only():
    train, target = synthetic("2024-Q3"), synthetic("2024-Q4")
    base = score(train, target)
    changed = target.copy()
    changed["price_per_m2"] = changed["price_per_m2"].sample(frac=1, random_state=1).to_numpy() * 7
    changed["price_sar"] = changed["price_sar"] * 3
    changed["reference_id"] = "x" + changed["reference_id"]
    changed["flag_bulk_cluster"] = True
    changed["flag_repeated_row"] = True
    again = score(train, changed)
    for m in ce.MODEL_ORDER:
        pd.testing.assert_series_equal(base[m]["primary"]["pred_ppm"], again[m]["primary"]["pred_ppm"])
    assert list(feature_view(target).columns) == list(FEATURES)


def test_cohorts_on_synthetic_target():
    out = score(synthetic("2024-Q3"), synthetic("2024-Q4"))
    assert len(out["hierarchical"]["primary"]) == 25  # 24 clean + floor sale
    assert len(out["hierarchical"]["filtered"]) == 24
    assert out["hierarchical"]["primary"]["pred_ppm"].notna().all()


def test_expanding_folds_never_include_target():
    for i, target in enumerate(DEV_PERIODS[1:], start=1):
        train = DEV_PERIODS[:i]
        assert target not in train and all(t < target for t in train)
    assert ce.VALIDATION_PERIOD not in DEV_PERIODS


# ---------------------------------------------------------------- selection, twins, bootstrap


def test_selection_prefers_simpler_model_on_tie():
    assert select_model({"national": [0.5], "hierarchical": [0.3005], "area_hierarchical": [0.3]})[0] == "hierarchical"
    assert select_model({"national": [0.5], "hierarchical": [0.32], "area_hierarchical": [0.30]})[0] == "area_hierarchical"
    assert select_model({"national": [0.2, 0.2], "hierarchical": [0.3, 0.1], "area_hierarchical": [0.25, 0.25]})[0] == "national"


def test_twin_flags():
    prev = quarter("2024-Q3", [sale("2024-Q3", "النرجس", 1000, 200), sale("2024-Q3", "الملقا", 2000, 300, eligible=False)])
    older = quarter("2024-Q3", [sale("2024-Q3", "العارض", 1500, 400)])
    target = quarter("2024-Q4", [sale("2024-Q4", "النرجس", 1000, 200), sale("2024-Q4", "الملقا", 2000, 300),
                                 sale("2024-Q4", "العارض", 1500, 400), sale("2024-Q4", "النرجس", 1001, 200)])
    t = twin_flags(target, prev, pd.concat([prev, older], ignore_index=True))
    assert t["twin_prev"].tolist() == [True, False, False, False]  # ineligible prior sale does not count
    assert t["twin_any"].tolist() == [True, False, True, False]


def test_cluster_bootstrap_is_deterministic_and_sane():
    rng = np.random.default_rng(0)
    a = rng.uniform(0, 1, 500); b = a + 0.1
    groups = np.repeat(np.arange(50), 10)
    r1 = cluster_bootstrap({"a": a, "b": b}, groups, [("a", "b")], reps=200, seed=1)
    r2 = cluster_bootstrap({"a": a, "b": b}, groups, [("a", "b")], reps=200, seed=1)
    assert r1 == r2
    lo, hi = r1["diff_ci"]["a - b"]
    assert lo == pytest.approx(-0.1) and hi == pytest.approx(-0.1)
    lo, hi = r1["mdape_ci"]["a"]
    assert lo < np.median(a) < hi


# ---------------------------------------------------------------- end to end


def test_run_end_to_end(tmp_path):
    processed, out, models = tmp_path / "p", tmp_path / "out", tmp_path / "models"
    processed.mkdir(); out.mkdir()
    (out / "protocol.md").write_text("protocol")
    expected = {}
    for i, p in enumerate(ALLOWED_PERIODS):
        expected[p] = write_quarter(processed, p, synthetic(p, level=1000 + 50 * i))
    r = run(processed, out, models, expected=expected, bootstrap_reps=50, run_date="2026-11-20")
    assert r["selection"]["decided_before_validation"]
    assert json.loads((out / "selection.json").read_text())["selected"] == r["selection"]["selected"]
    assert r["validation"]["train_periods"] == list(DEV_PERIODS)
    assert r["validation"]["metrics"]["national"]["primary"]["n"] == 25
    assert r["validation"]["twins"]["reference_id_overlap_with_training"] == 0
    manifest = json.loads((out / "manifest.json").read_text())
    assert set(manifest["inputs"]) == set(ALLOWED_PERIODS)
    assert manifest["protocol_sha256"] == hashlib.sha256(b"protocol").hexdigest()
    report = (out / "report.md").read_text(encoding="utf-8")
    assert "not an untouched holdout" in report and "2026-Q3" in report


def test_run_requires_protocol(tmp_path):
    with pytest.raises(ExperimentError, match="protocol"):
        run(tmp_path, tmp_path / "out", tmp_path / "m", expected={})
