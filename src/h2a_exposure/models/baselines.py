"""S3-1 / S3-2: naive baselines, NNLS revealed labor intensity and the rolling-origin backtest.

Target: certified H-2A workers per county x crop year (`models.target`), from the panel.
Every model is fitted on crop years <= origin t and predicts crop year t + 1 (time-based only;
no random split). Crop years after `models.test_year` are truncated and never scored.

Models
  persistence     y_hat(c, t+1) = y(c, t)                       (the required naive baseline)
  mean3           y_hat(c, t+1) = mean of y(c, t-2..t)           (a smoother naive baseline)
  nnls            y_hat(c, t+1) = sum_g beta_g * acres_g(c, t+1) / 1000, beta >= 0, no intercept
                  beta_g = certified workers per 1,000 planted acres of crop group g, fitted by
                  non-negative least squares on all county-years <= t (H1: "revealed intensity").
  nnls_recent     the same, fitted on crop year t only (do old, lower years drag the level down?)
                  The acres of t+1 are the input because the business question is "given what a
                  county plants"; FSA-missing counties get no NNLS prediction.

Scores: every model is scored on the same rows (counties with an NNLS prediction), so the
comparison is like for like; persistence is also scored on all 83 counties.
Split labels: target year <= train_end + ... are "backtest", val_year = "validation",
test_year = "test".

Outputs: reports/models/backtest.csv, nnls_beta.csv, data/processed/predictions_baselines.parquet
Run:  uv run python -m h2a_exposure.models.baselines
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)
KEY = ["county_fips", "crop_year"]


def split_label(target_year: int, config: Config) -> str:
    m = config.models
    if target_year == m.test_year:
        return "test"
    if target_year == m.val_year:
        return "validation"
    if target_year <= m.train_end:
        return "backtest"
    return "truncated (not scored)"


def persistence(panel: pd.DataFrame, target: str, origin: int) -> pd.Series:
    prev = panel[panel["crop_year"] == origin].set_index("county_fips")[target]
    return prev.rename("persistence")


def mean3(panel: pd.DataFrame, target: str, origin: int) -> pd.Series:
    w = panel[panel["crop_year"].between(origin - 2, origin)]
    return w.groupby("county_fips")[target].mean().rename("mean3")


def fit_nnls(
    panel: pd.DataFrame,
    target: str,
    features: list[str],
    origin: int,
    first_year: int | None = None,
) -> tuple[pd.Series, int]:
    """beta per crop group in workers per 1,000 acres, fitted on crop years first_year..origin."""
    lo = int(panel["crop_year"].min()) if first_year is None else first_year
    tr = panel[panel["crop_year"].between(lo, origin) & (panel["fsa_missing_county"] == 0)].dropna(
        subset=[*features, target]
    )
    x = tr[features].to_numpy(dtype=float) / 1000.0
    y = tr[target].to_numpy(dtype=float)
    beta, _ = nnls(x, y)
    return pd.Series(beta, index=features, name="beta_per_1000_acres"), len(tr)


def predict_nnls(panel: pd.DataFrame, beta: pd.Series, year: int) -> pd.Series:
    rows = panel[(panel["crop_year"] == year) & (panel["fsa_missing_county"] == 0)].set_index(
        "county_fips"
    )
    x = rows[list(beta.index)].astype(float) / 1000.0
    return pd.Series(x.to_numpy() @ beta.to_numpy(), index=x.index)


def metrics(actual: pd.Series, pred: pd.Series) -> dict[str, float]:
    ok = actual.notna() & pred.notna()
    a, p = actual[ok].astype(float), pred[ok].astype(float)
    err = p - a
    active = a > 0
    return {
        "n": int(ok.sum()),
        "mae": float(err.abs().mean()),
        "rmse": float(np.sqrt((err**2).mean())),
        "mae_active_counties": float(err[active].abs().mean()) if active.any() else np.nan,
        "total_actual": float(a.sum()),
        "total_error_pct": float(err.sum() / a.sum() * 100) if a.sum() else np.nan,
        "spearman": float(a.corr(p, method="spearman")),
    }


def backtest(
    panel: pd.DataFrame, config: Config
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    m = config.models
    scored, betas, preds = [], [], []
    for origin in m.backtest_origins:
        year = origin + 1
        actual = panel[panel["crop_year"] == year].set_index("county_fips")[m.target]
        beta, n_train = fit_nnls(panel, m.target, m.nnls_features, origin)
        beta_r, n_r = fit_nnls(panel, m.target, m.nnls_features, origin, first_year=origin)
        for b, fit, n in [
            (beta, "all years <= origin", n_train),
            (beta_r, "origin year only", n_r),
        ]:
            betas.append(
                b.to_frame()
                .assign(origin=origin, fit=fit, n_train_rows=n)
                .reset_index(names="feature")
            )
        p = pd.concat(
            [
                actual.rename("actual"),
                persistence(panel, m.target, origin),
                mean3(panel, m.target, origin),
                predict_nnls(panel, beta, year).rename("nnls"),
                predict_nnls(panel, beta_r, year).rename("nnls_recent"),
            ],
            axis=1,
        )
        p = p.assign(origin=origin, crop_year=year, split=split_label(year, config)).reset_index(
            names="county_fips"
        )
        preds.append(p)
        common = p["nnls"].notna()
        for model in ["persistence", "mean3", "nnls", "nnls_recent"]:
            scored.append(
                {
                    "origin": origin,
                    "crop_year": year,
                    "split": p["split"].iloc[0],
                    "model": model,
                    "rows": "common",
                    **metrics(p.loc[common, "actual"], p.loc[common, model]),
                }
            )
        scored.append(
            {
                "origin": origin,
                "crop_year": year,
                "split": p["split"].iloc[0],
                "model": "persistence",
                "rows": "all 83",
                **metrics(p["actual"], p["persistence"]),
            }
        )
    return (
        pd.DataFrame(scored),
        pd.concat(betas, ignore_index=True),
        pd.concat(preds, ignore_index=True),
    )


def run(config: Config) -> pd.DataFrame:
    path = config.paths.processed / "panel.parquet"
    panel = pd.read_parquet(path)
    last_complete = int(panel.loc[panel["h2a_year_truncated"] == 0, "crop_year"].max())
    assert max(config.models.backtest_origins) + 1 <= last_complete, "a backtest year is truncated"
    assert config.models.test_year <= last_complete, "test year is truncated"
    scores, betas, preds = backtest(panel, config)
    rep = config.paths.reports / "models"
    rep.mkdir(parents=True, exist_ok=True)
    scores.round(4).to_csv(rep / "backtest.csv", index=False)
    betas.round(4).to_csv(rep / "nnls_beta.csv", index=False)
    out = config.paths.processed / "predictions_baselines.parquet"
    write_table(preds, out)
    write_metadata(
        out,
        build_metadata(
            config,
            stage="models.baselines",
            inputs=[path],
            extra={"origins": config.models.backtest_origins},
        ),
    )
    view = scores[scores["rows"] == "common"].pivot_table(
        index=["crop_year", "split"], columns="model", values="mae"
    )
    log.info("MAE by target year (common rows)\n%s", view.round(1).to_string())
    return scores


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Naive and NNLS baselines with a rolling-origin backtest"
    )
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
