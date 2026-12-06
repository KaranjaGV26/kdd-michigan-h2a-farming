"""S3-1/S3-2: time-only training windows, naive baselines, NNLS non-negativity, metrics."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.models import baselines as bl


def _panel() -> pd.DataFrame:
    rows = []
    for y in range(2018, 2023):
        for c, fruit, field in [
            ("26001", 1000.0, 5000.0),
            ("26003", 3000.0, 100.0),
            ("26005", 0.0, 9000.0),
        ]:
            rows.append(
                {
                    "county_fips": c,
                    "crop_year": y,
                    "fsa_fresh_fruit_acres": fruit,
                    "fsa_field_crop_acres": field,
                    "fsa_missing_county": 0,
                    "workers_certified": 0.2 * fruit + (y - 2018),
                }
            )
    return pd.DataFrame(rows)


def test_persistence_and_mean3_use_only_past_years() -> None:
    p = _panel()
    assert bl.persistence(p, "workers_certified", 2020)["26003"] == 0.2 * 3000 + 2
    assert bl.mean3(p, "workers_certified", 2020)["26003"] == pytest.approx(600 + 1)


def test_nnls_fit_ignores_future_and_is_nonnegative() -> None:
    p = _panel()
    beta, n = bl.fit_nnls(
        p, "workers_certified", ["fsa_fresh_fruit_acres", "fsa_field_crop_acres"], 2019
    )
    assert n == 6  # crop years 2018-2019 only
    assert (beta >= 0).all()
    assert beta["fsa_fresh_fruit_acres"] == pytest.approx(
        200, rel=0.01
    )  # 0.2 workers/acre = 200 per 1,000
    p.loc[p["crop_year"] == 2022, "workers_certified"] = 1e9  # a future shock must not move the fit
    beta2, _ = bl.fit_nnls(
        p, "workers_certified", ["fsa_fresh_fruit_acres", "fsa_field_crop_acres"], 2019
    )
    assert np.allclose(beta, beta2)
    _, n_recent = bl.fit_nnls(
        p, "workers_certified", ["fsa_fresh_fruit_acres"], 2019, first_year=2019
    )
    assert n_recent == 3


def test_metrics() -> None:
    m = bl.metrics(pd.Series([0.0, 10.0, 20.0]), pd.Series([2.0, 10.0, 14.0]))
    assert m["mae"] == pytest.approx(8 / 3)
    assert m["mae_active_counties"] == pytest.approx(3.0)
    assert m["total_error_pct"] == pytest.approx(-4 / 30 * 100)


def test_split_labels() -> None:
    cfg = SimpleNamespace(models=SimpleNamespace(train_end=2022, val_year=2023, test_year=2024))
    assert [bl.split_label(y, cfg) for y in (2021, 2023, 2024, 2025)] == [
        "backtest",
        "validation",
        "test",
        "truncated (not scored)",
    ]  # type: ignore[arg-type]
