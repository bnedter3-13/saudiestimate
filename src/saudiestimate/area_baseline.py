"""Area-aware median lookup layered over the original frozen baseline.

This module does not alter the original baseline or its freeze. It adds one
district-and-area lookup, then uses the original prediction for every row
without a sufficiently supported match.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from saudiestimate.baseline import BaselineRules, fit, predict, scope_rows

AREA_BINS = (0, 100, 200, 400, 800, 1600, np.inf)
AREA_KEYS = ("property_class", "region_key", "city_key", "district_key", "area_band")


@dataclass(frozen=True)
class AreaModel:
    base_table: pd.DataFrame
    area_table: pd.DataFrame
    rules: BaselineRules


def area_band(area_m2: pd.Series) -> pd.Series:
    """Return left-closed band numbers; 100 m² belongs to the second band."""
    return pd.cut(area_m2, bins=AREA_BINS, right=False, labels=False).astype("Int64")


def fit_area_model(train: pd.DataFrame, rules: BaselineRules = BaselineRules()) -> AreaModel:
    """Fit both lookups from training-eligible sales only."""
    base_table = fit(train, rules)
    rows = scope_rows(train, rules, "training").copy()
    rows = rows.loc[~rows["flag_district_unknown"]].copy()
    rows["area_band"] = area_band(rows["area_m2"])
    area_table = (
        rows.groupby(list(AREA_KEYS), sort=True, observed=True)["price_per_m2"]
        .agg(n_train="size", median_ppm="median")
        .reset_index()
    )
    area_table = area_table.loc[area_table["n_train"] >= rules.min_sales].reset_index(drop=True)
    return AreaModel(base_table=base_table, area_table=area_table, rules=rules)


def predict_area_model(model: AreaModel, rows: pd.DataFrame) -> pd.DataFrame:
    """Use area median when available, otherwise return the exact base estimate."""
    out = predict(model.base_table, rows, model.rules)
    if model.area_table.empty or rows.empty:
        return out

    lookup_rows = rows[list(AREA_KEYS[:-1])].copy()
    lookup_rows["area_band"] = area_band(rows["area_m2"])
    candidate = lookup_rows.merge(
        model.area_table[list(AREA_KEYS) + ["n_train", "median_ppm"]],
        on=list(AREA_KEYS),
        how="left",
        validate="many_to_one",
        sort=False,
    )
    candidate.index = rows.index
    take = candidate["median_ppm"].notna() & ~rows["flag_district_unknown"].fillna(True)
    out.loc[take, "pred_ppm"] = candidate.loc[take, "median_ppm"].to_numpy()
    out.loc[take, "n_train"] = candidate.loc[take, "n_train"].astype("int64").to_numpy()
    out.loc[take, "level"] = "district_area"
    out.loc[take, "pred_price"] = out.loc[take, "pred_ppm"] * rows.loc[take, "area_m2"]
    return out
