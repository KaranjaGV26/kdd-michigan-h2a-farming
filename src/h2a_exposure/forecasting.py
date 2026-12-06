"""Forecasting stage: rolling-origin backtest of a seasonal-naive baseline against ETS.

Conventions encoded here:
* Time order is sacred: no shuffling, no random splits. Each backtest fold trains on
  everything before its cutoff and is scored on the next `horizon` steps only.
* Every model is compared with a naive baseline; report skill relative to it.
* The series is put on a regular frequency first (config.forecasting.freq), so gaps
  are explicit NaNs rather than silently missing rows.
"""

from __future__ import annotations

import logging
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from .config import Config, ForecastingConfig
from .data_io import read_table, write_if_absent, write_table
from .provenance import build_metadata, write_metadata

log = logging.getLogger(__name__)


def make_sample_series(n_days: int = 730, seed: int = 42) -> pd.DataFrame:
    """Daily series with trend, weekly and yearly seasonality, and noise."""
    rng = np.random.default_rng(seed)
    t = np.arange(n_days)
    y = (
        100
        + 0.05 * t
        + 8 * np.sin(2 * np.pi * t / 7)
        + 15 * np.sin(2 * np.pi * t / 365.25)
        + rng.normal(0, 3, n_days)
    )
    return pd.DataFrame(
        {"date": pd.date_range("2022-01-01", periods=n_days, freq="D"), "y": y.round(3)}
    )


def to_regular_series(df: pd.DataFrame, cfg: ForecastingConfig) -> pd.Series:
    """Index by time, sort, and put on a regular frequency; interpolate short gaps."""
    s = (
        df.assign(**{cfg.time_column: pd.to_datetime(df[cfg.time_column])})
        .set_index(cfg.time_column)[cfg.target]
        .sort_index()
    )
    if s.index.has_duplicates:
        raise ValueError("duplicate timestamps; aggregate them before forecasting")
    s = s.asfreq(cfg.freq)
    return s.interpolate(limit=3, limit_direction="both")


def rolling_origin_cutoffs(n_obs: int, horizon: int, n_folds: int, min_train: int) -> list[int]:
    """Train-end indices for each fold, oldest first; the last fold ends at the series end."""
    cutoffs = [n_obs - horizon * (n_folds - i) for i in range(n_folds)]
    if cutoffs[0] < min_train:
        raise ValueError(
            f"series too short: {n_obs} points for {n_folds} folds of horizon {horizon} "
            f"with at least {min_train} training points"
        )
    return cutoffs


def seasonal_naive(train: np.ndarray, horizon: int, season_length: int) -> np.ndarray:
    last_season = train[-season_length:]
    reps = int(np.ceil(horizon / season_length))
    return np.tile(last_season, reps)[:horizon]


def ets_forecast(train: np.ndarray, horizon: int, season_length: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # statsmodels convergence chatter
        fit = ExponentialSmoothing(
            train, trend="add", seasonal="add", seasonal_periods=season_length
        ).fit()
    return np.asarray(fit.forecast(horizon))


def mae(y: np.ndarray, yhat: np.ndarray) -> float:
    return float(np.mean(np.abs(y - yhat)))


def smape(y: np.ndarray, yhat: np.ndarray) -> float:
    denom = np.abs(y) + np.abs(yhat)
    return float(np.mean(np.where(denom == 0, 0.0, 2 * np.abs(y - yhat) / denom)) * 100)


MODELS = {"seasonal_naive": seasonal_naive, "ets": ets_forecast}


def backtest(series: pd.Series, cfg: ForecastingConfig) -> pd.DataFrame:
    values = series.to_numpy(dtype=float)
    if np.isnan(values).any():
        raise ValueError("series still has gaps after interpolation; clean it first")
    rows = []
    cutoffs = rolling_origin_cutoffs(len(values), cfg.horizon, cfg.n_folds, 2 * cfg.season_length)
    for fold, cut in enumerate(cutoffs):
        train, test = values[:cut], values[cut : cut + cfg.horizon]
        for name, fn in MODELS.items():
            pred = fn(train, cfg.horizon, cfg.season_length)
            rows.append(
                {
                    "fold": fold,
                    "cutoff": series.index[cut - 1],
                    "model": name,
                    "mae": mae(test, pred),
                    "smape": smape(test, pred),
                }
            )
    return pd.DataFrame(rows)


def make_sample(config: Config) -> Path:
    path, written = write_if_absent(
        make_sample_series(seed=config.project.seed),
        (config.paths.interim / "samples") / config.forecasting.input,
    )
    log.info("%s %s", "wrote" if written else "kept existing", path)
    return path


def run(config: Config) -> dict[str, Any]:
    cfg = config.forecasting
    src = (config.paths.interim / "samples") / cfg.input
    series = to_regular_series(read_table(src), cfg)

    scores = backtest(series, cfg)
    summary = scores.groupby("model")[["mae", "smape"]].mean()
    baseline = summary.loc["seasonal_naive", "mae"]
    metrics: dict[str, Any] = {
        "n_obs": len(series),
        "folds": cfg.n_folds,
        "horizon": cfg.horizon,
        **{f"{m}_mae": float(summary.loc[m, "mae"]) for m in summary.index},
        **{f"{m}_smape": float(summary.loc[m, "smape"]) for m in summary.index},
        # > 0 means ETS beats the baseline (1 − MAE_ets / MAE_naive)
        "ets_skill_vs_naive": float(1 - summary.loc["ets", "mae"] / baseline) if baseline else None,
    }

    future_index = pd.date_range(series.index[-1], periods=cfg.horizon + 1, freq=cfg.freq)[1:]
    forecast = pd.DataFrame(
        {
            cfg.time_column: future_index,
            "forecast": ets_forecast(series.to_numpy(dtype=float), cfg.horizon, cfg.season_length),
        }
    )
    meta = build_metadata(config, stage="forecasting", inputs=[src], extra={"metrics": metrics})
    for df, name in ((scores, "forecast_backtest.csv"), (forecast, "forecast.csv")):
        write_metadata(write_table(df, config.paths.processed / name), meta)
    log.info("forecasting: %s", metrics)
    return metrics
