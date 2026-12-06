"""S4-1 / S4-2: lag features, hurdle and delta models, year scaling and the county gap table.

The frames are small hand-made test inputs (not project data) that pin down the logic.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd

from h2a_exposure.config import GapConfig, GBMParams, HurdleConfig
from h2a_exposure.models import gap, hurdle


def _cfg() -> SimpleNamespace:
    models = SimpleNamespace(
        target="y",
        hurdle=HurdleConfig(
            plant_features=["acres"],
            census_features=[],
            gbm=GBMParams(max_iter=20, min_samples_leaf=2),
        ),
        gap=GapConfig(min_years_positive=3),
    )
    return SimpleNamespace(models=models)


def _panel() -> pd.DataFrame:
    rows = []
    for c, base in [("26001", 0), ("26003", 10), ("26005", 50), ("26007", 0)]:
        for i, yr in enumerate(range(2016, 2022)):
            y = 0 if base == 0 else base + i
            rows.append({"county_fips": c, "crop_year": yr, "y": y, "acres": 100.0 + base,
                         "fsa_missing_county": 0})  # fmt: skip
    return pd.DataFrame(rows)


def test_lags_are_nan_before_the_panel_and_never_zero_filled() -> None:
    p = hurdle.add_lags(_panel(), "y").set_index(["county_fips", "crop_year"])
    assert np.isnan(p.loc[("26003", 2016), "lag1"])
    assert p.loc[("26003", 2017), "lag1"] == 10
    assert np.isnan(p.loc[("26003", 2018), "mean3_lag"])
    assert p.loc[("26003", 2019), "mean3_lag"] == 11  # mean of 10, 11, 12
    assert p.loc[("26001", 2017), "lag1_any"] == 0


def test_models_predict_non_negative_and_zero_counties_stay_near_zero() -> None:
    cfg = _cfg()
    p = hurdle.add_lags(_panel(), "y")
    models = hurdle.fit_models(p[p["crop_year"] <= 2020], cfg)  # type: ignore[arg-type]
    out = hurdle.predict_year(models, p[p["crop_year"] == 2021], cfg)  # type: ignore[arg-type]
    assert (out.fillna(0) >= 0).all().all()
    assert out.loc["26001", "hurdle_glm"] < 1
    assert abs(out.loc["26005", "delta_gbm"] - 55) < 5


def test_scale_to_year_total_matches_actual_totals() -> None:
    p = pd.DataFrame({"crop_year": [1, 1, 2, 2], "y": [10, 30, 5, 5]})
    s = gap.scale_to_year_total(p, pd.Series([1.0, 1.0, 2.0, 8.0]), "y")
    assert s.tolist() == [20.0, 20.0, 2.0, 8.0]


def test_county_gap_flags_persistent_positive_residuals() -> None:
    res = pd.DataFrame(
        {
            "county_fips": ["a"] * 4 + ["b"] * 4,
            "model": "m",
            "actual": [10, 10, 10, 10, 0, 5, 0, 5],
            "predicted": [5, 5, 5, 5, 2, 3, 2, 3],
        }
    ).assign(residual=lambda d: d["actual"] - d["predicted"])
    out = gap.county_gap(res, _cfg()).set_index("county_fips")  # type: ignore[arg-type]
    assert out.loc["a", "years_positive"] == 4 and out.loc["a", "gap_ratio"] == 2.0
    assert out.loc["a", "rank"] == 1
    assert not out.loc["b", "persistent_gap"]
