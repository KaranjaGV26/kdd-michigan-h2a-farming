"""S1-4: H-2A county x crop-year table on the full spine (83 counties x crop years).

Target and H-2A features per Michigan county and crop year, from the geocoded case table:
  cases, workers_certified (the target), workers_requested, worker_hours (offered),
  wage_hourly_wmean (worker-weighted), contractor_worker_share (FY2020+ flag only),
  conflict / border-ZIP case counts, h2a_year_truncated.

A county with no certified case in a crop year has cases = workers = 0: a structural zero,
because every certified Michigan case is in the data. Quantities that need a field
(hours, wage, contractor) are NaN when no case of that county-year reports the field.

Output: data/interim/h2a/h2a_county_year.parquet (+ .meta.json),
        reports/harmonize/h2a_county_year_summary.csv
Run:  uv run python -m h2a_exposure.harmonize.county_year
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..geo.geocode import county_dim
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall

log = logging.getLogger(__name__)


def spine(fips: list[str], crop_years: list[int]) -> pd.DataFrame:
    idx = pd.MultiIndex.from_product(
        [sorted(fips), sorted(crop_years)], names=["county_fips", "crop_year"]
    )
    return idx.to_frame(index=False)


def _wmean(v: pd.Series, w: pd.Series) -> float:
    ok = v.notna() & w.notna() & (w > 0)
    return float(np.average(v[ok], weights=w[ok])) if ok.any() else np.nan


def aggregate(geo: pd.DataFrame) -> pd.DataFrame:
    d = geo.dropna(subset=["county_fips", "crop_year"]).copy()
    d["crop_year"] = d["crop_year"].astype(int)
    d["contractor_workers"] = d["workers_certified"].where(d["labor_contractor"] == 1, 0.0)
    d["flag_workers"] = d["workers_certified"].where(d["labor_contractor"].notna())
    g = d.groupby(["county_fips", "crop_year"])
    out = g.agg(
        cases=("case_number", "size"),
        workers_certified=("workers_certified", "sum"),
        workers_requested=("workers_requested", "sum"),
        worker_hours=("worker_hours", lambda s: s.sum(min_count=1)),
        worker_hours_missing_cases=("worker_hours", lambda s: int(s.isna().sum())),
        contractor_workers=("contractor_workers", "sum"),
        flag_workers=("flag_workers", lambda s: s.sum(min_count=1)),
        geo_conflict_cases=("geo_conflict", "sum"),
        geo_border_zip_cases=("geo_border_zip", "sum"),
        multi_worksite_cases=("n_worksite_records", lambda s: int((s > 1).sum())),
    )
    out["wage_hourly_wmean"] = g.apply(
        lambda x: _wmean(x["wage_hourly"], x["workers_certified"]), include_groups=False
    )
    out["contractor_worker_share"] = (out["contractor_workers"] / out["flag_workers"]).where(
        out["flag_workers"] > 0
    )
    return out.drop(columns=["contractor_workers"]).reset_index()


def build(
    geo: pd.DataFrame, fips: list[str], crop_years: list[int], fiscal_years: list[int]
) -> tuple[pd.DataFrame, Waterfall]:
    wf = Waterfall("h2a_county_year")
    in_window = geo["crop_year"].isin(crop_years)
    wf.add("geocoded cases", len(geo), int(geo["county_fips"].notna().sum()), "no county")
    wf.add(
        "crop year in panel window",
        int(geo["county_fips"].notna().sum()),
        int((geo["county_fips"].notna() & in_window).sum()),
        "crop year outside the panel",
    )
    agg = aggregate(geo[in_window])
    sp = spine(fips, crop_years)
    panel = sp.merge(agg, on=["county_fips", "crop_year"], how="left", validate="one_to_one")
    wf.add("spine x aggregates", len(sp), len(panel), "left join on the spine", allow_growth=False)
    zero_cols = [
        "cases",
        "workers_certified",
        "workers_requested",
        "geo_conflict_cases",
        "geo_border_zip_cases",
        "multi_worksite_cases",
        "worker_hours_missing_cases",
    ]
    panel[zero_cols] = panel[zero_cols].fillna(0)  # structural zeros: no certified case
    panel["h2a_any"] = (panel["cases"] > 0).astype("int8")
    loaded = set(fiscal_years)
    panel["h2a_year_truncated"] = (
        panel["crop_year"].map(lambda y: int(not ({y, y + 1} <= loaded))).astype("int8")
    )
    check(panel, geo[in_window], len(fips) * len(crop_years))
    return panel, wf


def check(panel: pd.DataFrame, cases: pd.DataFrame, n_spine: int) -> None:
    assert len(panel) == n_spine, f"panel rows {len(panel)} != spine {n_spine}"
    assert not panel.duplicated(["county_fips", "crop_year"]).any(), "duplicate county-years"
    assert panel["county_fips"].str.match(r"^26\d{3}$").all(), "bad county_fips"
    w_cases = cases.loc[cases["county_fips"].notna(), "workers_certified"].sum()
    assert np.isclose(panel["workers_certified"].sum(), w_cases), "workers not conserved"


def run(config: Config) -> pd.DataFrame:
    src = config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet"
    if not src.exists():
        raise FileNotFoundError(f"{src} missing: run `uv run python -m h2a_exposure.geo.geocode`")
    geo = pd.read_parquet(src)
    fips = county_dim(config)["county_fips"].tolist()
    panel, wf = build(geo, fips, config.fsa.crop_years, config.h2a.fiscal_years)
    out = config.paths.interim / "h2a" / "h2a_county_year.parquet"
    write_table(panel, out)
    write_metadata(
        out,
        build_metadata(
            config, stage="harmonize.county_year", inputs=[src], extra={"rows": len(panel)}
        ),
    )
    rep = config.paths.reports / "harmonize"
    wf.save(rep / "h2a_county_year_waterfall.csv")
    s = panel.groupby("crop_year").agg(
        active_counties=("h2a_any", "sum"),
        cases=("cases", "sum"),
        workers_certified=("workers_certified", "sum"),
        worker_hours_m=("worker_hours", lambda x: round(x.sum() / 1e6, 2)),
        truncated=("h2a_year_truncated", "max"),
    )
    s.to_csv(rep / "h2a_county_year_summary.csv")
    log.info("wrote %s: %d county-years\n%s", out, len(panel), s.to_string())
    return panel


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="H-2A county x crop-year table")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
