"""Reading and writing tables. Format is chosen by file suffix."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def read_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    raise ValueError(f"unsupported table format: {path.name} (use .csv or .parquet)")


def write_table(df: pd.DataFrame, path: Path) -> Path:
    """Write via a temp file in the same folder, then rename (atomic on one filesystem)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df.to_csv(tmp, index=False)
    elif suffix == ".parquet":
        df.to_parquet(tmp, index=False)
    else:
        raise ValueError(f"unsupported table format: {path.name} (use .csv or .parquet)")
    tmp.replace(path)
    return path


def write_if_absent(df: pd.DataFrame, path: Path) -> tuple[Path, bool]:
    """Raw data is immutable: never overwrite an existing raw file. Returns (path, written)."""
    if path.exists():
        return path, False
    return write_table(df, path), True
