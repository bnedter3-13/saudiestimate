"""The added lookup must never change the original fallback behaviour."""
import pandas as pd

from saudiestimate.area_baseline import area_band, fit_area_model, predict_area_model
from saudiestimate.baseline import BaselineRules, predict

RULES = BaselineRules(min_sales=2)


def sale(district: str, area: float, ppm: float, *, unknown: bool = False, eligible: bool = True) -> dict:
    return {
        "property_class": "residential",
        "region_key": "الرياض",
        "city_key": "الرياض",
        "district_key": district,
        "area_m2": area,
        "price_per_m2": ppm,
        "property_count": 1,
        "is_training_eligible": eligible,
        "flag_district_unknown": unknown,
    }


def training_rows() -> pd.DataFrame:
    return pd.DataFrame([
        sale("النرجس", 99, 100), sale("النرجس", 90, 300),
        sale("النرجس", 100, 900), sale("النرجس", 150, 1100),
        sale("الملقا", 200, 500),  # one sale: no area lookup
        sale("أخرى", 150, 700, unknown=True), sale("أخرى", 150, 900, unknown=True),
        sale("النرجس", 150, 99999, eligible=False),
    ])


def test_band_boundaries_are_left_closed():
    values = pd.Series([0, 99.99, 100, 199.99, 200, 400, 800, 1600, 100000])
    assert area_band(values).tolist() == [0, 0, 1, 1, 2, 3, 4, 5, 5]


def test_area_lookup_uses_training_only_and_minimum_sales():
    model = fit_area_model(training_rows(), RULES)
    assert len(model.area_table) == 2
    assert model.area_table["median_ppm"].tolist() == [200, 1000]
    assert set(model.area_table["district_key"]) == {"النرجس"}
    assert model.area_table["n_train"].tolist() == [2, 2]


def test_area_prediction_and_exact_fallback():
    model = fit_area_model(training_rows(), RULES)
    rows = pd.DataFrame([
        sale("النرجس", 99, 1),
        sale("النرجس", 100, 1),
        sale("النرجس", 250, 1),  # no supported area band -> district
        sale("الملقا", 200, 1),  # district below minimum -> city
        sale("أخرى", 150, 1, unknown=True),  # never an area lookup
    ], index=[10, 11, 12, 13, 14])
    output = predict_area_model(model, rows)
    original = predict(model.base_table, rows, RULES)
    assert output.index.tolist() == rows.index.tolist()
    assert output.loc[[10, 11], "pred_ppm"].tolist() == [200, 1000]
    assert output.loc[[10, 11], "pred_price"].tolist() == [19800, 100000]
    assert output.loc[[10, 11], "level"].tolist() == ["district_area", "district_area"]
    pd.testing.assert_frame_equal(output.loc[[12, 13, 14]], original.loc[[12, 13, 14]])


def test_estimate_does_not_use_evaluation_price():
    model = fit_area_model(training_rows(), RULES)
    rows = pd.DataFrame([sale("النرجس", 100, 1), sale("النرجس", 250, 2)])
    before = predict_area_model(model, rows)
    rows["price_per_m2"] = [1_000_000, 0.01]
    after = predict_area_model(model, rows)
    pd.testing.assert_frame_equal(before, after)
