"""H-2A loaders (Sprint 1, S1-1): main file, Addendum A, Addendum B Employment and Housing.

Every file is found through data/MANIFEST.csv (selected rows only) and read through the
parquet raw cache (`ingest.raw.load`), so nothing here touches a source folder or writes
to data/raw. Years come from `h2a.fiscal_years` in the config (FY2016-FY2025 for now).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

from ..config import Config
from . import raw
from .excel import SheetMeta

log = logging.getLogger(__name__)

KINDS = {
    "main": "h2a_main",
    "addendum_a": "h2a_addendum_a",
    "addendum_b_employment": "h2a_addendum_b_employment",
    "addendum_b_housing": "h2a_addendum_b_housing",
}


@dataclass(frozen=True)
class H2AFile:
    kind: str  # one of KINDS keys
    fiscal_year: int
    form: str  # "" or old/new (FY2025 Addendum A), updated/eoy (main)
    df: pd.DataFrame
    meta: SheetMeta


def selected_rows(config: Config, kind: str, years: list[int] | None = None) -> pd.DataFrame:
    """MANIFEST rows (selected) of one H-2A kind within the configured fiscal years."""
    if kind not in KINDS:
        raise KeyError(f"unknown H-2A kind {kind!r}; expected one of {sorted(KINDS)}")
    years = config.h2a.fiscal_years if years is None else years
    sel = raw.selected(config, KINDS[kind])
    sel = sel[sel["fiscal_or_crop_year"].astype(int).isin(years)]
    return sel.sort_values(["fiscal_or_crop_year", "form"])


def load_kind(config: Config, kind: str, years: list[int] | None = None) -> list[H2AFile]:
    out = []
    for _, row in selected_rows(config, kind, years).iterrows():
        df, meta = raw.load(config, row)
        out.append(H2AFile(kind, int(row["fiscal_or_crop_year"]), str(row["form"] or ""), df, meta))
        log.info(
            "%s FY%s %s: %d rows", kind, row["fiscal_or_crop_year"], row["form"] or "", len(df)
        )
    missing = sorted(
        set(config.h2a.fiscal_years if years is None else years) - {f.fiscal_year for f in out}
    )
    if missing and kind == "main":
        raise FileNotFoundError(f"H-2A main file missing for FY {missing}: stage it first")
    return out


def load_main(config: Config, years: list[int] | None = None) -> dict[int, pd.DataFrame]:
    """One national main file per fiscal year."""
    files = load_kind(config, "main", years)
    dup = [f.fiscal_year for f in files if sum(g.fiscal_year == f.fiscal_year for g in files) > 1]
    if dup:
        raise ValueError(f"more than one selected main file for FY {sorted(set(dup))}")
    return {f.fiscal_year: f.df for f in files}


def stack_by_year(files: list[H2AFile]) -> dict[int, pd.DataFrame]:
    """Stack the files of each fiscal year (FY2025 Addendum A: old + new form), keeping `form`.

    Columns that exist in only one form are kept (NaN in the other): never renamed here; the
    field map maps them to canonical names.
    """
    by_year: dict[int, list[pd.DataFrame]] = {}
    for f in files:
        by_year.setdefault(f.fiscal_year, []).append(f.df.assign(SOURCE_FORM=f.form or "only"))
    return {fy: pd.concat(parts, ignore_index=True) for fy, parts in sorted(by_year.items())}


def load_addendum(
    config: Config, kind: str, years: list[int] | None = None
) -> dict[int, pd.DataFrame]:
    """Addendum A / B Employment / B Housing per fiscal year (FY2020+ only exist)."""
    if kind == "main":
        raise ValueError("use load_main for the main file")
    return stack_by_year(load_kind(config, kind, years))
