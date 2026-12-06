"""Find raw inputs through data/MANIFEST.csv (never by globbing Drive paths) and load them."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import Config
from ..data.stage_raw import LIVE_STATUSES, repo_root
from .excel import SheetMeta, read_sheet


def manifest(config: Config) -> pd.DataFrame:
    m = pd.read_csv(config.paths.manifest, dtype=str, keep_default_na=False)
    return m[m["status"].isin(LIVE_STATUSES)].copy()


def selected(config: Config, kind: str, year: int | None = None) -> pd.DataFrame:
    m = manifest(config)
    m = m[(m["kind"] == kind) & (m["selected"] == "True")]
    if year is not None:
        m = m[m["fiscal_or_crop_year"] == str(year)]
    return m


def raw_path(row: pd.Series) -> Path:
    path = repo_root() / str(row["dest_path"])
    return path


def load(
    config: Config,
    row: pd.Series,
    *,
    sheet: str | None = None,
    markers: tuple[str, ...] | None = None,
    force: bool = False,
) -> tuple[pd.DataFrame, SheetMeta]:
    kwargs = {"header_markers": markers} if markers else {}
    return read_sheet(
        raw_path(row),
        sha256=str(row["sha256"]),
        cache_dir=config.paths.raw_cache / str(row["kind"]),
        sheet=sheet,
        force=force,
        **kwargs,
    )
