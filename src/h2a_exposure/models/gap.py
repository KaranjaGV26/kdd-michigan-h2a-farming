"""S4-2: reliance gap: which counties use more H-2A labor than their crops explain (H2).

"What the crops explain" uses crop structure only: no lagged workers and no labor columns
(those would explain the reliance away). Complete crop years only (h2a_year_truncated == 0),
FSA counties only.

Two crop-only models (D46):
  nnls_loyo   NNLS workers ~ planted acres by crop group (`models.nnls_features`), leave one
              year out: fit on the other complete years, predict the held-out year. Seven
              non-negative slopes cannot memorise a county, so holding out a year is enough.
  gbm_loco    gradient boosting (Poisson loss) on acres + `models.gap.census_features` +
              crop_year, leave one county out (GroupKFold by county): a flexible model would
              recognise a county from its other years, so the county itself is held out.

H-2A grew several-fold over the window, so each year's predictions are scaled to that year's
state total (sum over counties of actual = sum of predicted). The gap is then the county's
departure from its crop-implied share of that year's H-2A workers, not the time trend.

Per county: residual = actual - predicted per year; mean residual (workers), gap ratio
(sum actual / sum predicted), years with a positive residual and a one-sided sign test.
`persistent_gap` = positive in >= `min_years_positive` years and sign-test p < alpha.

Outputs: reports/models/gap_residuals.csv (county x year), reliance_gap.csv (county ranking)
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

from ..config import Config, default_config_path, load_config
from ..utils.logs import setup_logging
from .baselines import fit_nnls, predict_nnls

log = logging.getLogger(__name__)


def complete_rows(panel: pd.DataFrame) -> pd.DataFrame:
    p = panel[(panel["h2a_year_truncated"] == 0) & (panel["fsa_missing_county"] == 0)]
    return p.dropna(subset=["fsa_total_acres"]).copy()


def nnls_loyo(p: pd.DataFrame, config: Config) -> pd.Series:
    m = config.models
    out = []
    for y in sorted(p["crop_year"].unique()):
        beta, _ = fit_nnls(p[p["crop_year"] != y], m.target, m.nnls_features, origin=9999)
        out.append(predict_nnls(p, beta, y).rename("pred").to_frame().assign(crop_year=y))
    pred = pd.concat(out).reset_index(names="county_fips")
    return p[["county_fips", "crop_year"]].merge(pred, how="left")["pred"].set_axis(p.index)


def gbm_loco(p: pd.DataFrame, config: Config) -> pd.Series:
    m = config.models
    feats = [*m.nnls_features, *m.gap.census_features, "crop_year"]
    x = p[feats].astype(float).to_numpy()
    y = p[m.target].astype(float).to_numpy()
    groups = p["county_fips"].to_numpy()
    pred = np.full(len(p), np.nan)
    params = {**m.hurdle.gbm.model_dump(), "random_state": m.hurdle.random_state}
    for tr, te in GroupKFold(n_splits=p["county_fips"].nunique()).split(x, y, groups):
        model = HistGradientBoostingRegressor(loss="poisson", **params).fit(x[tr], y[tr])
        pred[te] = model.predict(x[te])
    return pd.Series(pred, index=p.index)


def scale_to_year_total(p: pd.DataFrame, pred: pd.Series, target: str) -> pd.Series:
    actual = p[target].astype(float)
    k = actual.groupby(p["crop_year"]).transform("sum") / pred.groupby(p["crop_year"]).transform(
        "sum"
    )
    return pred * k


def county_gap(res: pd.DataFrame, config: Config) -> pd.DataFrame:
    g = config.models.gap
    rows = []
    for (c, model), d in res.groupby(["county_fips", "model"]):
        n, k = len(d), int((d["residual"] > 0).sum())
        rows.append(
            {
                "county_fips": c,
                "model": model,
                "years": n,
                "workers_total": d["actual"].sum(),
                "predicted_total": d["predicted"].sum(),
                "mean_residual": d["residual"].mean(),
                "gap_ratio": d["actual"].sum() / d["predicted"].sum()
                if d["predicted"].sum() > 0
                else np.nan,
                "years_positive": k,
                "sign_test_p": binomtest(k, n, 0.5, alternative="greater").pvalue,
            }
        )
    out = pd.DataFrame(rows)
    out["persistent_gap"] = (out["years_positive"] >= g.min_years_positive) & (
        out["sign_test_p"] < g.sign_test_alpha
    )
    out["rank"] = out.groupby("model")["mean_residual"].rank(ascending=False, method="first")
    return out.sort_values(["model", "rank"])


def run(config: Config) -> pd.DataFrame:
    path = config.paths.processed / "panel.parquet"
    panel = pd.read_parquet(path)
    p = complete_rows(panel)
    t = config.models.target
    res = []
    for name, pred in [("nnls_loyo", nnls_loyo(p, config)), ("gbm_loco", gbm_loco(p, config))]:
        assert pred.notna().all(), f"{name}: missing predictions"
        s = scale_to_year_total(p, pred, t)
        res.append(
            p[["county_fips", "county_key", "crop_year"]].assign(
                model=name,
                actual=p[t].astype(float),
                predicted_raw=pred,
                predicted=s,
                residual=p[t].astype(float) - s,
            )
        )
    resid = pd.concat(res, ignore_index=True)
    gap = county_gap(resid, config).merge(
        p[["county_fips", "county_key"]].drop_duplicates(), on="county_fips"
    )
    rep = config.paths.reports / "models"
    rep.mkdir(parents=True, exist_ok=True)
    resid.round(4).to_csv(rep / "gap_residuals.csv", index=False)
    gap.round(4).to_csv(rep / "reliance_gap.csv", index=False)
    log.info(
        "persistent gap counties: %s",
        gap[gap["persistent_gap"]].groupby("model")["county_key"].apply(list).to_dict(),
    )
    return gap


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Reliance gap: workers above what crops explain")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
