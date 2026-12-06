import numpy as np
import pandas as pd
import pytest

from h2a_exposure.config import Config
from h2a_exposure.forecasting import (
    backtest,
    make_sample_series,
    rolling_origin_cutoffs,
    seasonal_naive,
    smape,
    to_regular_series,
)


def test_cutoffs_never_look_ahead() -> None:
    cutoffs = rolling_origin_cutoffs(n_obs=100, horizon=10, n_folds=3, min_train=20)
    assert cutoffs == [70, 80, 90]
    assert cutoffs[-1] + 10 == 100


def test_too_short_series_fails() -> None:
    with pytest.raises(ValueError, match="too short"):
        rolling_origin_cutoffs(n_obs=30, horizon=10, n_folds=3, min_train=14)


def test_seasonal_naive_repeats_last_season() -> None:
    train = np.arange(14, dtype=float)
    expected = [7, 8, 9, 10, 11, 12, 13, 7, 8]
    assert seasonal_naive(train, horizon=9, season_length=7).tolist() == expected


def test_smape_bounds() -> None:
    y = np.array([1.0, 2.0])
    assert smape(y, y) == 0
    assert smape(y, -y) == pytest.approx(200)


def test_gaps_become_regular(config: Config) -> None:
    df = make_sample_series(n_days=30).drop(index=[5, 6])
    s = to_regular_series(df, config.forecasting)
    assert len(s) == 30
    assert not s.isna().any()


def test_backtest_scores_every_model_and_fold(config: Config) -> None:
    series = to_regular_series(make_sample_series(n_days=200), config.forecasting)
    scores = backtest(series, config.forecasting)
    assert set(scores["model"]) == {"seasonal_naive", "ets"}
    assert scores["fold"].nunique() == config.forecasting.n_folds
    assert isinstance(scores["cutoff"].iloc[0], pd.Timestamp)
