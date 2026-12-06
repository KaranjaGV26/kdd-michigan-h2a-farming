"""Canonical H-2A field names from configs/field_map.csv (per era: FY2016-18, FY2019, FY2020+).

configs/field_map.csv lists, per canonical field, the raw column(s) for three eras
(FY2016-18, FY2019, FY2020+). Cells may list alternatives separated by '|' (coalesced
left to right) and carry notes in parentheses, which are ignored here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

UNAVAILABLE = {"NOT AVAILABLE", "DROPPED", "N/A", ""}
ERA_COLUMNS = {
    "fy16_18": "FY2016_2018_column",
    "fy19": "FY2019_column",
    "fy20plus": "FY2020plus_column",
}


def era(fiscal_year: int) -> str:
    if fiscal_year <= 2018:
        return "fy16_18"
    return "fy19" if fiscal_year == 2019 else "fy20plus"


def parse_cell(cell: object) -> list[str]:
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        return []
    text = re.sub(r"\(.*?\)", "", str(cell))
    names = [t.strip() for t in text.split("|")]
    return [n for n in names if n and n.upper() not in UNAVAILABLE]


@dataclass(frozen=True)
class FieldMap:
    table: pd.DataFrame

    @classmethod
    def load(cls, path: Path) -> FieldMap:
        return cls(pd.read_csv(path, dtype=str, keep_default_na=False))

    def fields(self, source: str = "Main") -> list[str]:
        t = self.table
        return list(t.loc[(t["source"] == source) & (t["status"] != "dropped"), "canonical_field"])

    def candidates(self, field: str, fiscal_year: int, source: str = "Main") -> list[str]:
        t = self.table
        row = t[(t["canonical_field"] == field) & (t["source"] == source)]
        if row.empty:
            raise KeyError(field)
        return parse_cell(row.iloc[0][ERA_COLUMNS[era(fiscal_year)]])


def coalesce(df: pd.DataFrame, candidates: list[str]) -> tuple[pd.Series, list[str]]:
    """First non-null value across the candidate columns that exist in df."""
    present = [c for c in candidates if c in df.columns]
    if not present:
        return pd.Series(pd.NA, index=df.index, dtype="string"), []
    out = df[present[0]].astype("string")
    for c in present[1:]:
        out = out.fillna(df[c].astype("string"))
    return out, present


def canonical(
    df: pd.DataFrame, fmap: FieldMap, fiscal_year: int, source: str = "Main"
) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    cols: dict[str, pd.Series] = {}
    used: dict[str, list[str]] = {}
    for f in fmap.fields(source):
        cols[f], used[f] = coalesce(df, fmap.candidates(f, fiscal_year, source))
    out = pd.DataFrame(cols, index=df.index)
    out.insert(0, "fiscal_year", fiscal_year)
    return out, used


def to_number(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype("string").str.replace(r"[$,\s]", "", regex=True), errors="coerce")


def to_date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s.astype("string"), errors="coerce", format="mixed")
