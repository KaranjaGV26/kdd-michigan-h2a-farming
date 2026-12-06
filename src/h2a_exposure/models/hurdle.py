"""S4-1 / S4-3: hurdle models for next season's certified H-2A workers, and permutation importance.

Same design as the baselines (D42): for each origin t in `models.backtest_origins`, fit on crop
years <= t and predict t + 1; scored on the same counties as the baselines (FSA acres present),
next to persistence. Validation 2023, test 2024; crop years after test_year are never scored.

Features of a row for crop year r (all known when forecasting r from origin r - 1):
  lag1, lag2           certified workers in r - 1, r - 2 (target of earlier years)
  lag1_any             1 if lag1 > 0
  mean3_lag            mean of r - 3 .. r - 1 (NaN until three years exist)
  plant_features       FSA acres of crop year r ("given what a county plants")
  census_features      NASS Census values mapped to r (GBM only: they contain NaN)
No value is imputed: the GBMs take NaN natively; the GLMs use only columns without NaN and
skip rows whose lag1 is unobserved (the first panel year).

Models (prediction = P(y > 0) x E[y | y > 0] for the hurdles)
  hurdle_glm    logistic regression  x  linear regression on log1p(y), Duan smearing
  hurdle_gbm    gradient-boosting classifier  x  gradient-boosting regressor (Poisson loss)
  tweedie_glm   one-part Tweedie GLM (log link, power `tweedie_power`) on all rows
  delta_gbm     persistence + a gradient-boosting correction: learns y - lag1 (squared error)
                from the same features; prediction = max(0, lag1 + correction). Trees cannot
                extrapolate a level beyond the training range; a change can be learned.

Permutation importance (S4-3): hurdle_gbm fitted on years <= test_year - 1, scored on the
test year; each feature is shuffled across counties `permutation_repeats` times; importance =
mean MAE increase.

Any-use stage (E7-2): ROC-AUC, PR-AUC, F1 of the two classifiers vs 'used H-2A last year'.

Outputs: reports/models/hurdle_backtest.csv, hurdle_importance.csv, hurdle_classifier.csv,
         data/processed/predictions_hurdle.parquet (includes the forecast_origin forecast)
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, TweedieRegressor
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from .baselines import metrics, persistence, split_label

log = logging.getLogger(__name__)
LAGS = ["lag1", "lag2", "mean3_lag", "lag1_any"]
MODELS = ["hurdle_glm", "hurdle_gbm", "tweedie_glm", "delta_gbm"]


def add_lags(panel: pd.DataFrame, target: str) -> pd.DataFrame:
    """Lagged target per county; a lag outside the panel is NaN (unobserved), never 0."""
    p = panel.sort_values(["county_fips", "crop_year"]).copy()
    y = p[target].astype(float)
    g = y.groupby(p["county_fips"])
    p["lag1"] = g.shift(1)
    p["lag2"] = g.shift(2)
    p["mean3_lag"] = g.transform(lambda s: s.shift(1).rolling(3, min_periods=3).mean())
    p["lag1_any"] = (p["lag1"] > 0).astype(float).where(p["lag1"].notna())
    years = p.groupby("county_fips")["crop_year"].diff()
    assert years.dropna().eq(1).all(), "panel years must be consecutive per county"
    return p


def glm_features(config: Config) -> list[str]:
    return ["lag1", "lag1_any", *config.models.hurdle.plant_features]


def gbm_features(config: Config) -> list[str]:
    h = config.models.hurdle
    return [*LAGS, *h.plant_features, *h.census_features]


def _glm_x(df: pd.DataFrame, cols: list[str]) -> np.ndarray:
    x = df[cols].astype(float)
    return np.log1p(x.clip(lower=0)).to_numpy()


class Hurdle:
    """P(y > 0) x E[y | y > 0]; `kind` = 'glm' or 'gbm'."""

    def __init__(self, kind: str, features: list[str], config: Config) -> None:
        self.kind, self.features = kind, features
        h = config.models.hurdle
        gp: dict[str, Any] = {**h.gbm.model_dump(), "random_state": h.random_state}
        if kind == "glm":
            self.clf: Any = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
            self.reg: Any = make_pipeline(StandardScaler(), LinearRegression())
        else:
            self.clf = HistGradientBoostingClassifier(**gp)
            self.reg = HistGradientBoostingRegressor(loss="poisson", **gp)
        self.smear = 1.0

    def _x(self, df: pd.DataFrame) -> Any:
        if self.kind == "glm":
            return _glm_x(df, self.features)
        return df[self.features].astype(float).to_numpy()

    def fit(self, df: pd.DataFrame, y: pd.Series) -> Hurdle:
        y = y.astype(float)
        pos = (y > 0).to_numpy()
        if (
            self.kind == "gbm"
        ):  # a column with no observed value yet (e.g. mean3_lag early) is left out
            self.features = [f for f in self.features if df.loc[pos, f].notna().any()]
        self.clf.fit(self._x(df), pos.astype(int))
        xp = self._x(df[pos])
        if self.kind == "glm":
            ly = np.log1p(y[pos].to_numpy())
            self.reg.fit(xp, ly)
            self.smear = float(np.mean(np.exp(ly - self.reg.predict(xp))))
        else:
            self.reg.fit(xp, y[pos].to_numpy())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        x = self._x(df)
        p = self.clf.predict_proba(x)[:, 1]
        if self.kind == "glm":
            mu = np.expm1(self.reg.predict(x)) * self.smear
        else:
            mu = self.reg.predict(x)
        return np.asarray(p * np.clip(mu, 0, None))


class TweedieGLM:
    def __init__(self, features: list[str], config: Config) -> None:
        self.features = features
        self.model = make_pipeline(
            StandardScaler(),
            TweedieRegressor(
                power=config.models.hurdle.tweedie_power, link="log", alpha=0.1, max_iter=5000
            ),
        )

    def fit(self, df: pd.DataFrame, y: pd.Series) -> TweedieGLM:
        self.model.fit(_glm_x(df, self.features), y.astype(float).to_numpy())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.model.predict(_glm_x(df, self.features)))


class DeltaGBM:
    def __init__(self, features: list[str], config: Config) -> None:
        h = config.models.hurdle
        self.features = features
        self.model = HistGradientBoostingRegressor(
            **h.gbm.model_dump(), random_state=h.random_state
        )

    def fit(self, df: pd.DataFrame, y: pd.Series) -> DeltaGBM:
        df = df[df["lag1"].notna()]
        y = y.loc[df.index].astype(float)
        self.features = [f for f in self.features if df[f].notna().any()]
        self.model.fit(df[self.features].astype(float).to_numpy(), (y - df["lag1"]).to_numpy())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        d = self.model.predict(df[self.features].astype(float).to_numpy())
        return np.asarray(np.clip(df["lag1"].to_numpy(dtype=float) + d, 0, None))


def model_rows(p: pd.DataFrame, config: Config, glm: bool) -> pd.Series:
    """Rows a model can use: FSA county; GLMs also need every GLM column observed."""
    ok = p["fsa_missing_county"] == 0
    if glm:
        ok &= p[glm_features(config)].notna().all(axis=1)
    return ok


def fit_models(train: pd.DataFrame, config: Config) -> dict[str, Any]:
    t = config.models.target
    g = train[model_rows(train, config, glm=True)]
    b = train[model_rows(train, config, glm=False)]
    return {
        "hurdle_glm": Hurdle("glm", glm_features(config), config).fit(g, g[t]),
        "hurdle_gbm": Hurdle("gbm", gbm_features(config), config).fit(b, b[t]),
        "tweedie_glm": TweedieGLM(glm_features(config), config).fit(g, g[t]),
        "delta_gbm": DeltaGBM(gbm_features(config), config).fit(b, b[t]),
    }


def predict_year(models: dict[str, Any], rows: pd.DataFrame, config: Config) -> pd.DataFrame:
    out = pd.DataFrame(index=rows["county_fips"])
    for name, m in models.items():
        ok = model_rows(rows, config, glm=name in ("hurdle_glm", "tweedie_glm")).to_numpy()
        pred = np.full(len(rows), np.nan)
        pred[ok] = m.predict(rows[ok])
        out[name] = pred
    return out


def backtest(panel: pd.DataFrame, config: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    m = config.models
    p = add_lags(panel, m.target)
    origins = list(m.backtest_origins)
    if m.hurdle.forecast_origin is not None and m.hurdle.forecast_origin not in origins:
        origins.append(m.hurdle.forecast_origin)
    scored, preds = [], []
    for origin in origins:
        year = origin + 1
        models = fit_models(p[p["crop_year"] <= origin], config)
        rows = p[p["crop_year"] == year]
        out = pd.concat(
            [
                rows.set_index("county_fips")[m.target].astype(float).rename("actual"),
                persistence(panel, m.target, origin).astype(float),
                predict_year(models, rows, config),
            ],
            axis=1,
        )
        split = split_label(year, config)
        if year > m.test_year:
            split = "forecast (truncated, not scored)"
        preds.append(out.assign(origin=origin, crop_year=year, split=split).reset_index())
        if year > m.test_year:
            continue
        common = out[MODELS].notna().all(axis=1)
        for name in ["persistence", *MODELS]:
            scored.append(
                {
                    "origin": origin,
                    "crop_year": year,
                    "split": split,
                    "model": name,
                    **metrics(out.loc[common, "actual"], out.loc[common, name]),
                }
            )
    return pd.DataFrame(scored), pd.concat(preds, ignore_index=True)


def classifier_scores(panel: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Any-use stage: ROC-AUC, PR-AUC and F1 (p >= 0.5) of the two hurdle classifiers per target
    year, next to the naive classifier 'used H-2A last year' (lag1_any)."""
    m = config.models
    p = add_lags(panel, m.target)
    rows = []
    for origin in m.backtest_origins:
        year = origin + 1
        models = fit_models(p[p["crop_year"] <= origin], config)
        te = p[(p["crop_year"] == year) & model_rows(p, config, glm=True)]
        y = (te[m.target].astype(float) > 0).astype(int).to_numpy()
        probs = {
            "hurdle_glm": models["hurdle_glm"].clf.predict_proba(_glm_x(te, glm_features(config)))[
                :, 1
            ],
            "hurdle_gbm": models["hurdle_gbm"].clf.predict_proba(
                te[models["hurdle_gbm"].features].astype(float).to_numpy()
            )[:, 1],
            "lag1_any": te["lag1_any"].to_numpy(dtype=float),
        }
        for name, pr in probs.items():
            rows.append(
                {
                    "crop_year": year,
                    "split": split_label(year, config),
                    "classifier": name,
                    "n": len(y),
                    "share_positive": float(y.mean()),
                    "roc_auc": float(roc_auc_score(y, pr)),
                    "pr_auc": float(average_precision_score(y, pr)),
                    "f1": float(f1_score(y, (pr >= 0.5).astype(int))),
                }
            )
    return pd.DataFrame(rows)


def permutation_importance(panel: pd.DataFrame, config: Config) -> pd.DataFrame:
    m = config.models
    p = add_lags(panel, m.target)
    model = fit_models(p[p["crop_year"] <= m.test_year - 1], config)["hurdle_gbm"]
    rows = p[(p["crop_year"] == m.test_year) & model_rows(p, config, glm=False)].reset_index(
        drop=True
    )
    y = rows[m.target].astype(float).to_numpy()
    base = float(np.mean(np.abs(model.predict(rows) - y)))
    rng = np.random.default_rng(m.hurdle.random_state)
    out = []
    for f in model.features:
        incs = []
        for _ in range(m.hurdle.permutation_repeats):
            shuffled = rows.copy()
            shuffled[f] = rng.permutation(shuffled[f].to_numpy())
            incs.append(float(np.mean(np.abs(model.predict(shuffled) - y))) - base)
        out.append(
            {"feature": f, "mae_increase_mean": np.mean(incs), "mae_increase_sd": np.std(incs)}
        )
    imp = pd.DataFrame(out).sort_values("mae_increase_mean", ascending=False)
    return imp.assign(base_mae=base, test_year=m.test_year, n=len(rows))


def run(config: Config) -> pd.DataFrame:
    path = config.paths.processed / "panel.parquet"
    panel = pd.read_parquet(path)
    last_complete = int(panel.loc[panel["h2a_year_truncated"] == 0, "crop_year"].max())
    assert config.models.test_year <= last_complete, "test year is truncated"
    scores, preds = backtest(panel, config)
    imp = permutation_importance(panel, config)
    clf = classifier_scores(panel, config)
    rep = config.paths.reports / "models"
    rep.mkdir(parents=True, exist_ok=True)
    scores.round(4).to_csv(rep / "hurdle_backtest.csv", index=False)
    imp.round(4).to_csv(rep / "hurdle_importance.csv", index=False)
    clf.round(4).to_csv(rep / "hurdle_classifier.csv", index=False)
    out = config.paths.processed / "predictions_hurdle.parquet"
    write_table(preds, out)
    write_metadata(out, build_metadata(config, stage="models.hurdle", inputs=[path]))
    view = scores.pivot_table(index=["crop_year", "split"], columns="model", values="mae")
    log.info("MAE by target year\n%s", view.round(1).to_string())
    return scores


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Hurdle models vs persistence, rolling origin")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
