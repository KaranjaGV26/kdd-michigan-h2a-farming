"""Tabular ML stage: split → preprocessing + gradient boosting pipeline → held-out metrics.

Pure functions first (no file I/O, easy to test), then `make_sample` / `run` wrappers.
All randomness comes from `config.project.seed`.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .config import Config, TabularConfig
from .data_io import read_table, write_if_absent, write_table
from .provenance import build_metadata, write_metadata

log = logging.getLogger(__name__)

MODEL_FILE = "tabular_model.joblib"


def make_sample_frame(n_rows: int = 600, seed: int = 42) -> pd.DataFrame:
    """Synthetic binary-classification table with numeric, categorical and missing values."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "id": np.arange(n_rows),
            "age": rng.integers(18, 80, n_rows),
            "income": rng.lognormal(10, 0.5, n_rows).round(2),
            "tenure_months": rng.integers(0, 120, n_rows),
            "segment": rng.choice(["a", "b", "c"], n_rows),
        }
    )
    logit = (
        -1.0 + 0.04 * (df["age"] - 50) - 0.02 * df["tenure_months"] + 1.2 * (df["segment"] == "c")
    )
    df["target"] = (rng.random(n_rows) < 1 / (1 + np.exp(-logit))).astype(int)
    df.loc[rng.random(n_rows) < 0.05, "income"] = np.nan
    return df


def feature_columns(df: pd.DataFrame, cfg: TabularConfig) -> tuple[list[str], list[str]]:
    """Numeric and categorical feature names: every column except the target and IDs."""
    features = df.drop(columns=[cfg.target, *cfg.id_columns], errors="ignore")
    numeric = features.select_dtypes(include="number").columns.tolist()
    categorical = [c for c in features.columns if c not in numeric]
    return numeric, categorical


def build_model(
    numeric: list[str], categorical: list[str], cfg: TabularConfig, seed: int
) -> Pipeline:
    pre = ColumnTransformer(
        [
            ("num", "passthrough", numeric),  # HistGradientBoosting handles NaN natively
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical,
            ),
        ]
    )
    estimator_cls = (
        HistGradientBoostingClassifier
        if cfg.task == "classification"
        else HistGradientBoostingRegressor
    )
    estimator = estimator_cls(random_state=seed, **cfg.model)
    return Pipeline([("preprocess", pre), ("model", estimator)])


def split(
    df: pd.DataFrame, cfg: TabularConfig, seed: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    X = df.drop(columns=[cfg.target])
    y = df[cfg.target]
    stratify = y if cfg.task == "classification" else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=cfg.test_size, random_state=seed, stratify=stratify
    )
    return X_train, X_test, y_train, y_test


def evaluate(model: Pipeline, X: pd.DataFrame, y: pd.Series, task: str) -> dict[str, float]:
    pred = model.predict(X)
    if task == "regression":
        return {"mae": float(mean_absolute_error(y, pred)), "r2": float(r2_score(y, pred))}
    metrics = {
        "accuracy": float(accuracy_score(y, pred)),
        "f1_macro": float(f1_score(y, pred, average="macro")),
    }
    if y.nunique() == 2:
        metrics["roc_auc"] = float(roc_auc_score(y, model.predict_proba(X)[:, 1]))
    return metrics


def make_sample(config: Config) -> Path:
    path, written = write_if_absent(
        make_sample_frame(seed=config.project.seed),
        (config.paths.interim / "samples") / config.tabular.input,
    )
    log.info("%s %s", "wrote" if written else "kept existing", path)
    return path


def run(config: Config) -> dict[str, Any]:
    cfg, seed = config.tabular, config.project.seed
    src = (config.paths.interim / "samples") / cfg.input
    df = read_table(src)
    if cfg.target not in df.columns:
        raise ValueError(f"target column {cfg.target!r} not in {src.name}")

    X_train, X_test, y_train, y_test = split(df, cfg, seed)
    numeric, categorical = feature_columns(X_train, cfg)
    model = build_model(numeric, categorical, cfg, seed).fit(X_train, y_train)
    metrics = {
        "n_train": len(X_train),
        "n_test": len(X_test),
        **evaluate(model, X_test, y_test, cfg.task),
    }

    model_path = config.paths.models / MODEL_FILE
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    meta = build_metadata(
        config,
        stage="tabular",
        inputs=[src],
        extra={"features": {"numeric": numeric, "categorical": categorical}, "metrics": metrics},
    )
    write_metadata(model_path, meta)

    preds = X_test[cfg.id_columns].copy() if cfg.id_columns else pd.DataFrame(index=X_test.index)
    preds["y_true"] = y_test
    preds["y_pred"] = model.predict(X_test)
    out = write_table(
        preds.reset_index(drop=True), config.paths.processed / "tabular_test_predictions.parquet"
    )
    write_metadata(out, meta)
    log.info("tabular: %s", metrics)
    return metrics
