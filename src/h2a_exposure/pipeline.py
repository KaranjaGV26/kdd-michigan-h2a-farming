"""Pipeline orchestration: which stages run, in what order. No science lives here."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from . import forecasting, geospatial, tabular
from .config import Config
from .provenance import build_metadata, write_json

log = logging.getLogger(__name__)


def make_samples(config: Config) -> list[Path]:
    """Write small synthetic inputs so the pipeline runs before real data exists."""
    paths: list[Path] = []
    paths.append(tabular.make_sample(config))
    paths.extend(geospatial.make_sample(config))
    paths.append(forecasting.make_sample(config))
    return paths


def run(config: Config) -> dict[str, Any]:
    """Run every stage and write reports/metrics.json."""
    metrics: dict[str, Any] = {}
    metrics["tabular"] = tabular.run(config)
    metrics["geospatial"] = geospatial.run(config)
    metrics["forecasting"] = forecasting.run(config)
    report = config.paths.reports / "metrics.json"
    write_json(report, {"metrics": metrics, "provenance": build_metadata(config, stage="run")})
    log.info("wrote %s", report)
    return metrics
