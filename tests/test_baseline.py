import hashlib
import json
import math
from dataclasses import asdict
from types import SimpleNamespace

import pandas as pd
import pytest

from saudiestimate import config
from saudiestimate.baseline import (
    FINAL_TRAIN_PERIODS,
    FREEZE_JSON,
    BaselineRules,
    FreezeError,
    HoldoutError,
    build_freeze,
    code_sha256,
    error_metrics,
    evaluate,
    fit,
    load_period,
    load_periods,
    period_stem,
    predict,
    raw_name,
    run_explore,
    run_final_holdout,
    run_freeze,
    scope_rows,
    verify_freeze,
)
from saudiestimate.ingest import Thresholds

RULES = BaselineRules(min_sales=3)


def sales(region, city, district, ppms, *, area=100.0, date="2024-11-01", **extra):
    """One row per price per m² in ``ppms``, shaped like the processed parquet."""
    rows = []
    for p in ppms:
        row = {
            "region_key": region,
            "city_key": city,
            "district_key": district,
            "region_ar": region,
            "city_ar": city,
            "district_ar": district,
            "property_class": "residential",
            "property_count": 1,
            "area_m2": area,
            "price_sar": p * area,
            "price_per_m2": float(p),
            "transaction_date": pd.Timestamp(date),
            "is_training_eligible": True,
            "is_evaluation_eligible": True,
            "flag_district_unknown": district == "اخري",
        }
        row.update(extra)
        row.setdefault("training_exclusion_reasons", "" if row["is_training_eligible"] else "price_at_floor")
        rows.append(row)
    return rows


def frame(*groups):
    df = pd.DataFrame([r for g in groups for r in g])
    df["property_count"] = df["property_count"].astype("Int64")
    return df


@pytest.fixture
def train():
    return frame(
        sales("الرياض", "الرياض", "النرجس", [1000, 2000, 3000]),  # district median 2000
        sales("الرياض", "الرياض", "الملقا", [5000, 7000]),  # too few for district level
        sales("الرياض", "الدرعيه", "العب", [900]),  # tiny city -> region level
        sales("الشرقيه", "الدمام", "اخري", [400, 400, 400, 400]),  # "Other" district
        sales("القصيم", "بريده", "التيسير", [100, 200]),  # region too small -> national
    )


# ---------------------------------------------------------------- fitting


def test_fit_medians_and_min_sales(train):
    t = fit(train, RULES).set_index(["level", "city_key", "district_key"])
    assert t.loc[("district", "الرياض", "النرجس"), "median_ppm"] == 2000
    assert ("district", "الرياض", "الملقا") not in t.index  # 2 sales < 3
    # city median uses all 5 Riyadh-city sales: 1000, 2000, 3000, 5000, 7000
    city = fit(train, RULES).query("level == 'city' and city_key == 'الرياض'")
    assert city["median_ppm"].item() == 3000 and city["n_train"].item() == 5
    nat = fit(train, RULES).query("level == 'national'")
    assert nat["n_train"].item() == len(train)


def test_even_count_median_is_midpoint():
    t = fit(frame(sales("ر", "م", "ح", [100, 200, 300, 400])), RULES)
    assert t.query("level == 'district'")["median_ppm"].item() == 250


def test_fit_ignores_out_of_scope_rows(train):
    noisy = pd.concat(
        [
            train,
            frame(sales("الرياض", "الرياض", "النرجس", [99_999] * 5, is_training_eligible=False)),
            frame(sales("الرياض", "الرياض", "النرجس", [99_999] * 5, property_count=2)),
            frame(sales("الرياض", "الرياض", "النرجس", [99_999] * 5, property_class="commercial")),
        ],
        ignore_index=True,
    )
    noisy["property_count"] = noisy["property_count"].astype("Int64")
    pd.testing.assert_frame_equal(fit(noisy, RULES), fit(train, RULES))


def test_unknown_district_never_used_at_district_level(train):
    t = fit(train, RULES)
    assert not ((t["level"] == "district") & (t["district_key"] == "اخري")).any()
    row = frame(sales("الشرقيه", "الدمام", "اخري", [1]))
    assert predict(t, row, RULES)["level"].item() == "city"
    # ...but the rule can be switched off explicitly
    loose = BaselineRules(min_sales=3, skip_unknown_district=False)
    assert predict(fit(train, loose), row, loose)["level"].item() == "district"


# ---------------------------------------------------------------- fallback


@pytest.mark.parametrize(
    "region, city, district, level, ppm",
    [
        ("الرياض", "الرياض", "النرجس", "district", 2000),
        ("الرياض", "الرياض", "الملقا", "city", 3000),  # district too small
        ("الرياض", "الرياض", "حي جديد", "city", 3000),  # district unseen in training
        ("الرياض", "الدرعيه", "العب", "region", 2500),  # city too small; region: 6 sales, median (2000+3000)/2
        ("القصيم", "بريده", "التيسير", "national", 650),  # region too small; national: 12 sales, (400+900)/2
    ],
)
def test_fallback_order(train, region, city, district, level, ppm):
    out = predict(fit(train, RULES), frame(sales(region, city, district, [1], area=250)), RULES)
    assert out["level"].item() == level
    assert out["pred_ppm"].item() == ppm
    assert out["pred_price"].item() == ppm * 250


def test_no_match_anywhere_is_kept_unestimated(train):
    rules = BaselineRules(min_sales=3, levels=("district", "city"))
    rows = frame(sales("الرياض", "الرياض", "النرجس", [1]), sales("تبوك", "تبوك", "x", [1]))
    out = predict(fit(train, rules), rows, rules)
    assert len(out) == 2 and list(out.index) == list(rows.index)
    assert out["level"].tolist() == ["district", "none"]
    assert math.isnan(out["pred_ppm"].iloc[1])


def test_same_city_name_in_two_regions_not_merged():
    train = frame(
        sales("منطقه ا", "الخالديه", "ح", [100, 100, 100]),
        sales("منطقه ب", "الخالديه", "ح", [900, 900, 900]),
    )
    rows = frame(sales("منطقه ا", "الخالديه", "ح", [1]), sales("منطقه ب", "الخالديه", "ح", [1]))
    assert predict(fit(train, RULES), rows, RULES)["pred_ppm"].tolist() == [100, 900]


def test_predictions_do_not_depend_on_eval_prices(train):
    rows = frame(sales("الرياض", "الرياض", "النرجس", [10, 20, 30]), sales("الرياض", "الرياض", "الملقا", [40]))
    t = fit(train, RULES)
    a = predict(t, rows, RULES)
    rows["price_per_m2"] = rows["price_per_m2"][::-1].to_numpy() * 1000
    b = predict(t, rows, RULES)
    pd.testing.assert_series_equal(a["pred_ppm"], b["pred_ppm"])


# ---------------------------------------------------------------- metrics


def test_error_metrics_by_hand():
    actual = pd.Series([100.0, 100.0, 100.0, 100.0])
    pred = pd.Series([110.0, 80.0, 100.0, float("nan")])
    m = error_metrics(actual, pred)
    assert m["n"] == 4 and m["n_predicted"] == 3
    assert m["mdape"] == pytest.approx(0.10)  # |errors| = 0.10, 0.20, 0.00
    assert m["within_10pct"] == pytest.approx(2 / 3)
    assert m["within_20pct"] == pytest.approx(1.0)
    assert m["median_pct_error"] == pytest.approx(0.0)


def test_frozen_rule_values():
    r = BaselineRules()
    assert r.levels == ("district", "city", "region", "national")
    assert r.min_sales == 10
    assert r.skip_unknown_district is True
    assert r.classes == ("residential",)
    assert FINAL_TRAIN_PERIODS == ("2024-Q4", "2025-Q1")
    assert "2025-Q2" in config.HOLDOUT_PERIODS


# ---------------------------------------------------------------- cohorts


@pytest.fixture
def eval_rows():
    return frame(
        sales("الرياض", "الرياض", "النرجس", [2200], date="2025-01-05"),  # clean
        # price-floor sale: out of training, in the primary evaluation
        sales("الرياض", "الرياض", "النرجس", [20], date="2025-01-05", is_training_eligible=False),
        # bulk-cluster sale: same
        sales("الرياض", "الرياض", "الملقا", [1500], date="2025-01-06", is_training_eligible=False,
              training_exclusion_reasons="bulk_cluster"),
        # invalid / multi-property / commercial: out of both
        sales("الرياض", "الرياض", "النرجس", [2000], date="2025-01-07", is_training_eligible=False,
              is_evaluation_eligible=False, training_exclusion_reasons="invalid_area"),
        sales("الرياض", "الرياض", "النرجس", [2000], date="2025-01-07", property_count=2,
              is_evaluation_eligible=True),  # guard: never scored even if flagged eligible
        sales("الرياض", "الرياض", "النرجس", [2000], date="2025-01-07", property_class="commercial"),
    )


def test_primary_cohort_keeps_price_outliers_and_bulk_sales(train, eval_rows):
    t = fit(train, RULES)
    primary = evaluate(t, eval_rows, RULES, "primary")
    filtered = evaluate(t, eval_rows, RULES, "filtered")
    assert len(primary) == 3 and len(filtered) == 1
    assert set(filtered.index) < set(primary.index)
    assert primary["pred_ppm"].notna().all()  # outliers are estimated, not dropped
    assert (primary["property_count"] == 1).all() and (primary["property_class"] == "residential").all()


def test_cohort_metrics_differ_as_expected(train, eval_rows):
    t = fit(train, RULES)
    p = evaluate(t, eval_rows, RULES, "primary")
    f = evaluate(t, eval_rows, RULES, "filtered")
    mp, mf = error_metrics(p["price_per_m2"], p["pred_ppm"]), error_metrics(f["price_per_m2"], f["pred_ppm"])
    # filtered: one sale, 2000 vs 2200
    assert mf["mdape"] == pytest.approx(200 / 2200)
    # primary adds the 20/m² floor sale (error +9900%) and a bulk sale (3000 vs 1500, +100%)
    assert mp["n"] == 3 and mp["mdape"] == pytest.approx(1.0)
    assert mp["median_pct_error"] == pytest.approx(1.0)
    assert mp["within_20pct"] == pytest.approx(1 / 3)


def test_training_ignores_rows_that_are_only_evaluation_eligible(train, eval_rows):
    shifted = eval_rows.assign(transaction_date=pd.Timestamp("2024-11-02"))
    pooled = pd.concat([train, shifted[~shifted["is_training_eligible"]]], ignore_index=True)
    pd.testing.assert_frame_equal(fit(pooled, RULES), fit(train, RULES))


# ---------------------------------------------------------------- multi-quarter training


def test_multi_quarter_pools_sales_not_medians():
    q4 = frame(sales("ر", "م", "ح", [100, 100, 100], date="2024-11-01"))
    q1 = frame(sales("ر", "م", "ح", [900] * 5, date="2025-02-01"))
    t = fit([q4, q1], RULES).query("level == 'district'")
    assert t["n_train"].item() == 8
    assert t["median_ppm"].item() == 900  # pooled median, not the mean of medians (500)
    pd.testing.assert_frame_equal(fit([q4, q1], RULES), fit(pd.concat([q4, q1], ignore_index=True), RULES))


def test_district_reaches_min_sales_only_when_pooled():
    q4 = frame(sales("ر", "م", "ح", [1000, 1000], date="2024-11-01"), sales("ر", "م", "ب", [50] * 3, date="2024-11-01"))
    q1 = frame(sales("ر", "م", "ح", [3000], date="2025-02-01"))
    row = frame(sales("ر", "م", "ح", [1]))
    assert predict(fit(q4, RULES), row, RULES)["level"].item() == "city"
    both = predict(fit([q4, q1], RULES), row, RULES)
    assert both["level"].item() == "district" and both["pred_ppm"].item() == 1000


def test_load_periods_refuses_holdout_before_reading(tmp_path):
    # 2024-Q4 does not exist either: the holdout check must fire first
    with pytest.raises(HoldoutError):
        load_periods(["2024-Q4", "2025-Q2"], tmp_path)


# ---------------------------------------------------------------- guards and run


def test_holdout_quarter_is_refused(tmp_path):
    with pytest.raises(HoldoutError):
        load_period("2025-Q2", tmp_path)
    with pytest.raises(FileNotFoundError):  # explicitly allowed: gets as far as reading
        load_period("2025-Q2", tmp_path, allow_holdout=True)


def write_period(processed, period, df):
    df.to_parquet(processed / f"{period_stem(period)}.parquet")


def test_run_explore_multi_quarter_and_chronology(tmp_path, train):
    processed = tmp_path / "processed"
    processed.mkdir()
    write_period(processed, "2024-Q3", train.assign(transaction_date=pd.Timestamp("2024-08-01")))
    write_period(processed, "2024-Q4", train)
    ev = frame(sales("الرياض", "الرياض", "النرجس", [2000, 2500], date="2025-02-01"),
               sales("الرياض", "الرياض", "النرجس", [20], date="2025-02-01", is_training_eligible=False))
    write_period(processed, "2025-Q1", ev)

    out = run_explore(["2024-Q3", "2024-Q4"], "2025-Q1", RULES, processed, tmp_path / "reports", tmp_path / "models")
    assert out["primary"]["n"] == 3 and out["filtered"]["n"] == 2
    assert out["filtered"]["mdape"] == pytest.approx(0.1)  # errors 0% and 20%
    name = "baseline-2024-q3+2024-q4-to-2025-q1"
    report = (tmp_path / "reports" / f"{name}.md").read_text(encoding="utf-8")
    assert "Exploratory, not a final result" in report and "**Primary**" in report and "Filtered (secondary)" in report
    assert "`price_at_floor`" in report  # outlier impact is shown separately
    for f in ("city_metrics_primary", "city_metrics_filtered", "district_metrics_primary", "district_metrics_filtered"):
        assert (tmp_path / "reports" / name / f"{f}.csv").exists()
    assert (tmp_path / "models" / "baseline_ppm_medians_2024_q3_2024_q4.csv").exists()

    with pytest.raises(ValueError, match="must end before"):
        run_explore(["2025-Q1"], "2024-Q4", RULES, processed, tmp_path / "reports", tmp_path / "models")
    with pytest.raises(HoldoutError):
        run_explore(["2024-Q4"], "2025-Q2", RULES, processed, tmp_path / "reports", tmp_path / "models")


# ---------------------------------------------------------------- freeze and holdout


@pytest.fixture
def frozen(tmp_path, monkeypatch, train):
    """A complete synthetic freeze over 2024-Q4 + 2025-Q1, mirroring the real layout."""
    env = SimpleNamespace(raw=tmp_path / "raw", processed=tmp_path / "processed",
                          reports=tmp_path / "reports", models=tmp_path / "models")
    env.raw.mkdir()
    env.processed.mkdir()
    q1 = frame(sales("الرياض", "الرياض", "النرجس", [2100] * 10, date="2025-02-01"))
    for period, df in (("2024-Q4", train), ("2025-Q1", q1)):
        content = f"raw bytes for {period}".encode()
        (env.raw / raw_name(period)).write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        monkeypatch.setitem(config.RAW_SHA256, raw_name(period), sha)
        write_period(env.processed, period, df)
        (env.processed / f"{period_stem(period)}.summary.json").write_text(json.dumps({"source_sha256": sha}))
    env.freeze = run_freeze(FINAL_TRAIN_PERIODS, env.processed, env.raw, env.reports, env.models, "2026-11-19")
    env.freeze_path = env.reports / "baseline-freeze.json"
    return env


def test_freeze_records_rules_inputs_and_code(frozen):
    f = json.loads(frozen.freeze_path.read_text(encoding="utf-8"))
    assert f["train_periods"] == ["2024-Q4", "2025-Q1"]
    assert f["rules"]["min_sales"] == 10 and f["rules"]["skip_unknown_district"] is True
    assert f["rules"]["levels"] == ["district", "city", "region", "national"]
    assert [i["raw_sha256"] for i in f["inputs"]] == [config.RAW_SHA256[raw_name(p)] for p in FINAL_TRAIN_PERIODS]
    assert all(len(i["processed_sha256"]) == 64 for i in f["inputs"])
    assert f["code_sha256"] == code_sha256()
    assert f["headline_cohort"] == "primary"
    assert set(f["headline_metrics"]) == {"coverage", "mdape", "within_20pct", "median_pct_error"}
    assert (frozen.reports / "baseline-freeze.md").exists()
    assert (frozen.models / "baseline_ppm_medians_2024_q4_2025_q1.csv").exists()
    verify_freeze(f, frozen.processed, frozen.raw)  # does not raise


@pytest.mark.parametrize(
    "tamper, match",
    [
        (lambda f, env: f["rules"].update(min_sales=5), "BaselineRules"),
        (lambda f, env: f["ingestion_thresholds"].update(price_floor=1), "Thresholds"),
        (lambda f, env: f["code_sha256"].update({"src/saudiestimate/baseline.py": "0" * 64}), "baseline.py changed"),
        (lambda f, env: (env.processed / "moj_sales_2025_q1.parquet").write_bytes(b"x"), "moj_sales_2025_q1.parquet"),
        (lambda f, env: (env.raw / "MOJ-Sales-2024-Q4.csv").write_bytes(b"x"), "MOJ-Sales-2024-Q4.csv"),
        (lambda f, env: f["lookup_table"].update(sha256="0" * 64), "lookup table"),
    ],
)
def test_any_change_breaks_the_freeze(frozen, tamper, match):
    f = json.loads(frozen.freeze_path.read_text(encoding="utf-8"))
    tamper(f, frozen)
    with pytest.raises(FreezeError, match=match):
        verify_freeze(f, frozen.processed, frozen.raw)


def test_freeze_refuses_unaudited_raw_or_holdout(frozen, monkeypatch):
    monkeypatch.setitem(config.RAW_SHA256, "MOJ-Sales-2025-Q1.csv", "0" * 64)
    with pytest.raises(FreezeError, match="not the audited value"):
        build_freeze(FINAL_TRAIN_PERIODS, BaselineRules(), frozen.processed, frozen.raw)
    with pytest.raises(HoldoutError):
        build_freeze(["2024-Q4", "2025-Q2"], BaselineRules(), frozen.processed, frozen.raw)


def test_final_holdout_runs_once_after_verification(frozen):
    q2 = frame(sales("الرياض", "الرياض", "النرجس", [2000, 4000], date="2025-05-01"),
               sales("الرياض", "الرياض", "النرجس", [20], date="2025-05-01", is_training_eligible=False))
    write_period(frozen.processed, "2025-Q2", q2)
    out = run_final_holdout("2025-Q2", frozen.freeze_path, frozen.processed, frozen.raw, frozen.reports)
    assert out["primary"]["n"] == 3 and out["filtered"]["n"] == 2
    report = (frozen.reports / "baseline-final-holdout-2025-q2.md").read_text(encoding="utf-8")
    assert "Final holdout evaluation" in report and "trained on 2024-Q4 + 2025-Q1" in report
    with pytest.raises(FileExistsError):
        run_final_holdout("2025-Q2", frozen.freeze_path, frozen.processed, frozen.raw, frozen.reports)


def test_final_holdout_checks_freeze_before_reading_holdout(frozen):
    # No 2025-Q2 file exists: a broken freeze must be reported, not a missing file.
    (frozen.processed / "moj_sales_2024_q4.parquet").write_bytes(b"tampered")
    with pytest.raises(FreezeError):
        run_final_holdout("2025-Q2", frozen.freeze_path, frozen.processed, frozen.raw, frozen.reports)
    with pytest.raises(HoldoutError):
        run_final_holdout("2025-Q1", frozen.freeze_path, frozen.processed, frozen.raw, frozen.reports)


def test_repository_freeze_record_matches_current_code():
    """Tripwire: editing frozen code or rules without re-freezing fails here."""
    if not FREEZE_JSON.exists():
        pytest.skip("no freeze record yet")
    f = json.loads(FREEZE_JSON.read_text(encoding="utf-8"))
    assert f["code_sha256"] == code_sha256(), "frozen code changed: re-freeze (before the holdout) or revert"
    assert f["rules"] == BaselineRules().as_json()
    assert f["ingestion_thresholds"] == asdict(Thresholds())
