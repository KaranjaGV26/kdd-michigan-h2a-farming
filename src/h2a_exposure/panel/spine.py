"""S2-4 / S2-6: the county x crop-year panel (83 counties x crop years 2016-2025).

The spine comes from the NASS county crosswalk (83 Michigan counties) and the configured
crop years. Every feature table is LEFT-joined on (county_fips, crop_year) with
`validate="one_to_one"`; each join must keep the row count. A full outer join of each
table against the spine is also run as a diagnostic and saved, so any key that would fall
off the panel shows up.

Joined tables (all built earlier in this sprint or in Sprint 1):
  H-2A target (DOL)          data/interim/h2a/h2a_county_year.parquet
  Addendum B Housing (DOL)   data/interim/h2a/h2a_housing_county_year.parquet
  Addenda A / B (DOL)        data/interim/features/addenda_county_year.parquet
  FSA acres (USDA FSA)       data/interim/features/fsa_county_year.parquet
  Census features (NASS)     data/interim/features/nass_county_year.parquet

Invariants (asserted here and tested): rows = spine, unique keys, FIPS format, certified
workers equal the harmonized case table, one FSA snapshot per crop year (no stacking).

Outputs: data/processed/panel.parquet (+ .meta.json), data/processed/panel.csv (the same
         table as text, for viewing; read it back with `read_panel_csv`),
         reports/panel/join_diagnostics.csv,
         reports/panel/panel_waterfall.csv, reports/panel/panel_columns.csv
Run:  uv run python -m h2a_exposure.panel.spine
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..geo.county import FIPS_RE
from ..geo.geocode import county_dim
from ..ingest import raw
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall

log = logging.getLogger(__name__)
KEY = ["county_fips", "crop_year"]


def sources(config: Config) -> dict[str, tuple[str, Path]]:
    i = config.paths.interim
    return {
        "h2a": ("US DOL OFLC H-2A (main file)", i / "h2a" / "h2a_county_year.parquet"),
        "housing": (
            "US DOL OFLC H-2A Addendum B Housing",
            i / "h2a" / "h2a_housing_county_year.parquet",
        ),
        "addenda": (
            "US DOL OFLC H-2A Addenda A and B Employment",
            i / "features" / "addenda_county_year.parquet",
        ),
        "fsa": ("USDA FSA crop acreage", i / "features" / "fsa_county_year.parquet"),
        "nass": ("USDA NASS Census of Agriculture", i / "features" / "nass_county_year.parquet"),
    }


def spine(dim: pd.DataFrame, crop_years: list[int]) -> pd.DataFrame:
    s = dim[["county_fips", "county_key", "asd_code", "asd_desc"]].merge(
        pd.DataFrame({"crop_year": sorted(crop_years)}), how="cross"
    )
    return s.sort_values(KEY).reset_index(drop=True)


def join_all(
    sp: pd.DataFrame, tables: dict[str, pd.DataFrame]
) -> tuple[pd.DataFrame, pd.DataFrame, Waterfall]:
    wf = Waterfall("panel")
    panel = sp.copy()
    wf.add("spine", len(sp), len(sp), "83 counties x crop years")
    diag = []
    for name, t in tables.items():
        t = t.copy()
        t["crop_year"] = t["crop_year"].astype(int)
        assert not t.duplicated(KEY).any(), f"{name}: duplicate county x crop-year keys"
        clash = (set(t.columns) - set(KEY)) & set(panel.columns)
        assert not clash, f"{name}: columns already in the panel: {sorted(clash)}"
        outer = sp[KEY].merge(t[KEY], on=KEY, how="outer", indicator=True)
        counts = outer["_merge"].value_counts()
        diag.append(
            {
                "table": name,
                "rows": len(t),
                "both": int(counts.get("both", 0)),
                "spine_only": int(counts.get("left_only", 0)),
                "table_only_dropped": int(counts.get("right_only", 0)),
            }
        )
        n = len(panel)
        panel = panel.merge(t, on=KEY, how="left", validate="one_to_one")
        wf.add(f"left join {name}", n, len(panel), "a left join never removes rows")
    return panel, pd.DataFrame(diag), wf


def check(
    panel: pd.DataFrame,
    n_counties: int,
    crop_years: list[int],
    case_workers: float,
    fsa_files_per_year: pd.Series,
) -> None:
    assert len(panel) == n_counties * len(crop_years), "panel rows != spine"
    assert not panel.duplicated(KEY).any(), "duplicate county x crop-year rows"
    assert panel["county_fips"].str.match(FIPS_RE).all(), "bad county_fips"
    assert np.isclose(panel["workers_certified"].sum(), case_workers), (
        "certified workers not conserved"
    )
    assert (fsa_files_per_year == 1).all(), (
        f"FSA snapshots stacked: {fsa_files_per_year[fsa_files_per_year != 1].to_dict()}"
    )


def column_table(panel: pd.DataFrame, origin: dict[str, str]) -> pd.DataFrame:
    rows = []
    for c in panel.columns:
        rows.append(
            {
                "column": c,
                "dtype": str(panel[c].dtype),
                "source": origin.get(
                    c,
                    "spine (NASS county crosswalk)"
                    if c in ("county_key", "asd_code", "asd_desc")
                    else "key",
                ),
                "missing_share": round(float(panel[c].isna().mean()), 3),
                "zero_share": round(float((panel[c] == 0).mean()), 3)
                if pd.api.types.is_numeric_dtype(panel[c])
                else np.nan,
            }
        )
    return pd.DataFrame(rows)


def read_panel_csv(path: Path, dtypes: dict[str, str]) -> pd.DataFrame:
    """Read panel.csv back with the panel's dtypes (the `dtype` column of panel_columns.csv).

    A CSV has no types, so they are given here. An empty field means NaN in a numeric column,
    but stays "" in a text column: a NASS flag "" means "reported", which is not missing.
    """
    text = {c for c, t in dtypes.items() if t in ("str", "string", "object")}
    return pd.read_csv(
        path,
        dtype=dtypes,
        keep_default_na=False,
        na_values={c: [""] for c in dtypes if c not in text},
    )


def run(config: Config) -> pd.DataFrame:
    src = sources(config)
    missing = [str(p) for _, p in src.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(f"build these first: {missing}")
    tables = {k: pd.read_parquet(p) for k, (_, p) in src.items()}
    dim = county_dim(config)
    sp = spine(dim, config.fsa.crop_years)
    panel, diag, wf = join_all(sp, tables)
    cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
    case_workers = float(
        cases.loc[cases["crop_year"].isin(config.fsa.crop_years), "workers_certified"].sum()
    )
    fsa_sel = raw.selected(config, "fsa_snapshot")
    per_year = fsa_sel.groupby("fiscal_or_crop_year").size()
    check(panel, len(dim), config.fsa.crop_years, case_workers, per_year)
    out = config.paths.processed / "panel.parquet"
    write_table(panel, out)
    write_table(panel, out.with_suffix(".csv"))
    write_metadata(
        out,
        build_metadata(
            config,
            stage="panel.spine",
            inputs=[p for _, p in src.values()],
            extra={"rows": len(panel), "columns": panel.shape[1]},
        ),
    )
    rep = config.paths.reports / "panel"
    rep.mkdir(parents=True, exist_ok=True)
    diag.to_csv(rep / "join_diagnostics.csv", index=False)
    wf.save(rep / "panel_waterfall.csv")
    origin = {c: src[k][0] for k, t in tables.items() for c in t.columns if c not in KEY}
    column_table(panel, origin).to_csv(rep / "panel_columns.csv", index=False)
    log.info(
        "panel: %d rows x %d columns\n%s", len(panel), panel.shape[1], diag.to_string(index=False)
    )
    return panel


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="County x crop-year panel")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
