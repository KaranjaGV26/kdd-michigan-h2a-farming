"""Read an Excel sheet once with dtype=str and cache it to parquet (data/interim/raw_cache).

* Sheet: the named sheet, else the first sheet that has data (FY2016 also has an empty
  'Pivot Table 1' sheet).
* Header row: the first of the top 30 rows that contains one of `header_markers`.
* Column names are cleaned the way the legacy cache did it: strip, upper-case,
  whitespace -> '_' (so 'State County Code' -> 'STATE_COUNTY_CODE'). The raw names are kept
  in the sidecar so reports can show both.
* Fully empty rows are dropped and counted (never silently).
* The cache is reused while the source SHA-256 (from the manifest) is unchanged; `force`
  re-reads.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

log = logging.getLogger(__name__)

DEFAULT_MARKERS = ("CASE_NUMBER", "CASE_NO", "STATE CODE")
READER_VERSION = 1


@dataclass
class SheetMeta:
    source: str
    sha256: str
    sheet: str
    sheet_names: list[str]
    header_row: int
    engine: str
    raw_columns: list[str]
    columns: list[str]
    n_rows: int
    n_empty_rows_dropped: int
    reader_version: int = READER_VERSION

    def to_json(self) -> dict[str, Any]:
        return self.__dict__.copy()


def clean_name(name: object) -> str:
    return re.sub(r"\s+", "_", str(name).strip().upper())


def dedupe(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for n in names:
        seen[n] = seen.get(n, 0) + 1
        out.append(n if seen[n] == 1 else f"{n}__{seen[n]}")
    return out


def _sheet_names(path: Path) -> tuple[list[str], dict[str, int]]:
    try:
        from python_calamine import CalamineWorkbook

        wb = CalamineWorkbook.from_path(str(path))
        return list(wb.sheet_names), {s: wb.get_sheet_by_name(s).height for s in wb.sheet_names}
    except Exception:  # pragma: no cover - fallback path
        from openpyxl import load_workbook

        wb2 = load_workbook(path, read_only=True)
        return list(wb2.sheetnames), {s: wb2[s].max_row or 0 for s in wb2.sheetnames}


def _top_rows(path: Path, sheet: str, engine: str, n: int = 30) -> list[list[object]]:
    if engine == "calamine":
        from python_calamine import CalamineWorkbook

        rows = (
            CalamineWorkbook.from_path(str(path))
            .get_sheet_by_name(sheet)
            .to_python(skip_empty_area=False, nrows=n)
        )
        return [list(r) for r in rows]
    top = pd.read_excel(path, sheet_name=sheet, header=None, nrows=n, dtype=str, engine=engine)
    return [list(r) for r in top.itertuples(index=False)]


def _detect_header(path: Path, sheet: str, engine: str, markers: tuple[str, ...]) -> int:
    wanted = {m.upper() for m in markers}
    for i, row in enumerate(_top_rows(path, sheet, engine)):
        cells = {str(v).strip().upper() for v in row if v is not None and str(v) != ""}
        if cells & wanted:
            return i
    return 0


def read_sheet(
    path: Path,
    *,
    sha256: str,
    cache_dir: Path,
    sheet: str | None = None,
    header_markers: tuple[str, ...] = DEFAULT_MARKERS,
    force: bool = False,
) -> tuple[pd.DataFrame, SheetMeta]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{path.stem}__{sheet}" if sheet else path.stem
    pq, meta_path = cache_dir / f"{stem}.parquet", cache_dir / f"{stem}.meta.json"
    if not force and pq.exists() and meta_path.exists():
        meta_d = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta_d.get("sha256") == sha256 and meta_d.get("reader_version") == READER_VERSION:
            return pd.read_parquet(pq), SheetMeta(**meta_d)

    names, heights = _sheet_names(path)
    if sheet is None:
        sheet = next((s for s in names if heights.get(s, 0) > 0), names[0])
    elif sheet not in names:
        raise KeyError(f"{path.name}: no sheet {sheet!r} (has {names})")

    df: pd.DataFrame | None = None
    engine = "calamine"
    for engine in ("calamine", "openpyxl"):
        try:
            header = _detect_header(path, sheet, engine, header_markers)
            df = pd.read_excel(path, sheet_name=sheet, header=header, dtype=str, engine=engine)
            break
        except Exception as exc:  # pragma: no cover - fallback path
            log.warning("%s: %s failed (%s); trying next engine", path.name, engine, exc)
    if df is None:  # pragma: no cover
        raise RuntimeError(f"could not read {path}")

    raw_columns = [str(c) for c in df.columns]
    df.columns = dedupe([clean_name(c) for c in raw_columns])
    empty = df.isna().all(axis=1)
    n_empty = int(empty.sum())
    df = df.loc[~empty].reset_index(drop=True)
    for c in df.columns:  # strip stray whitespace; keep NaN as missing
        df[c] = df[c].str.strip()

    meta = SheetMeta(
        source=path.name,
        sha256=sha256,
        sheet=sheet,
        sheet_names=names,
        header_row=header,
        engine=engine,
        raw_columns=raw_columns,
        columns=list(df.columns),
        n_rows=len(df),
        n_empty_rows_dropped=n_empty,
    )
    df.to_parquet(pq, index=False)
    meta_path.write_text(json.dumps(meta.to_json(), indent=2), encoding="utf-8")
    log.info("cached %s [%s] rows=%d cols=%d (%s)", path.name, sheet, len(df), df.shape[1], engine)
    return df, meta
