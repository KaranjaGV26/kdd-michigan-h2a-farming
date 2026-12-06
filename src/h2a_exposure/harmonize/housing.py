"""S1-6: Addendum B Housing (FY2020+) for Michigan certified cases -> county x crop-year features.

Addendum B Housing lists the housing sites of a case beyond the one on the main form, with
total units and occupancy. Rows are joined to the harmonized case table on
(fiscal_year, case_number); the crop year is the case's. The site county comes from its own
county text (ZIP fallback), not from the worksite. Only Michigan sites are counted.

Features (county of the housing site x crop year): addb_housing_sites, addb_housing_units,
addb_housing_occupancy, addb_housing_cases. They exist for FY2020+ only: crop years before
2020 are NaN (unobserved), never 0 (D27). Sites outside Michigan are counted in the waterfall.

Output: data/interim/h2a/h2a_housing_county_year.parquet, reports/harmonize/
        h2a_housing_waterfall.csv, h2a_housing_profile.csv
Run:  uv run python -m h2a_exposure.harmonize.housing
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Collection
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..geo.county import clean_zip, name_to_fips, norm_county, zip_to_county_norm
from ..geo.geocode import county_dim
from ..ingest import h2a as ingest
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall
from .fields import to_number
from .h2a import upper

log = logging.getLogger(__name__)
FIRST_FY = 2020


def housing_rows(
    addb: dict[int, pd.DataFrame],
    cases: pd.DataFrame,
    lookup: dict[str, str],
    config: Config,
    wf: Waterfall,
) -> pd.DataFrame:
    parts = []
    keys = cases[["fiscal_year", "case_number", "crop_year"]]
    for fy, d in sorted(addb.items()):
        n0 = len(d)
        x = d.rename(columns={"CASE_NUMBER": "case_number"}).assign(fiscal_year=fy)
        x = x.merge(keys, on=["fiscal_year", "case_number"], how="inner", validate="many_to_one")
        wf.add(
            f"FY{fy} rows of MI certified cases",
            n0,
            len(x),
            "case not a MI certified case",
            fiscal_year=fy,
        )
        mi = upper(x["PHYSICAL_LOCATION_STATE"]).isin(config.h2a.michigan_values).fillna(False)
        wf.add(
            f"FY{fy} site in Michigan",
            len(x),
            int(mi.sum()),
            "housing site outside Michigan",
            fiscal_year=fy,
        )
        x = x[mi.to_numpy()].copy()
        text = x["PHYSICAL_LOCATION_COUNTY"].map(norm_county).map(lookup)
        zipc = x["PHYSICAL_LOCATION_POSTAL_CODE"].map(clean_zip).map(zip_to_county_norm).map(lookup)
        x["county_fips"] = text.fillna(zipc)
        x["site_geo_method"] = np.where(
            text.notna(), "county_text", np.where(zipc.notna(), "zip", "unresolved")
        )
        x["units"] = to_number(x["TOTAL_UNITS"])
        x["occupancy"] = to_number(x["TOTAL_OCCUPANCY"])
        x["housing_type"] = x["TYPE_OF_HOUSING"]
        parts.append(
            x[
                [
                    "fiscal_year",
                    "case_number",
                    "crop_year",
                    "county_fips",
                    "site_geo_method",
                    "units",
                    "occupancy",
                    "housing_type",
                ]
            ]
        )
    return pd.concat(parts, ignore_index=True)


def county_year(
    rows: pd.DataFrame,
    fips: list[str],
    crop_years: list[int],
    observed_fys: Collection[int] | None = None,
) -> pd.DataFrame:
    """observed_fys: fiscal years with Addendum B Housing loaded (default: crop years >= FIRST_FY)."""
    r = rows.dropna(subset=["county_fips", "crop_year"]).copy()
    r["crop_year"] = r["crop_year"].astype(int)
    g = r.groupby(["county_fips", "crop_year"]).agg(
        addb_housing_sites=("case_number", "size"),
        addb_housing_cases=("case_number", "nunique"),
        addb_housing_units=("units", lambda s: s.sum(min_count=1)),
        addb_housing_occupancy=("occupancy", lambda s: s.sum(min_count=1)),
    )
    idx = pd.MultiIndex.from_product(
        [sorted(fips), sorted(crop_years)], names=["county_fips", "crop_year"]
    )
    out = g.reindex(idx).reset_index()
    if observed_fys is None:
        observed = out["crop_year"] >= FIRST_FY
    else:  # D47: crop year y is observed only if FY y has the addendum (FY2026 has none)
        observed = out["crop_year"].isin(sorted(observed_fys))
    for c in ["addb_housing_sites", "addb_housing_cases"]:
        out[c] = out[c].where(~observed, out[c].fillna(0))  # FY2020+: no row = no extra site
    feats = [c for c in out.columns if c.startswith("addb_")]
    out.loc[~observed, feats] = np.nan  # before FY2020 the addendum does not exist
    out["addb_observed"] = observed.astype("int8")
    return out


def run(config: Config) -> pd.DataFrame:
    src = config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet"
    cases = pd.read_parquet(src)
    dim = county_dim(config)
    wf = Waterfall("h2a_housing")
    addb = ingest.load_addendum(config, "addendum_b_housing")
    rows = housing_rows(addb, cases, name_to_fips(dim), config, wf)
    wf.add(
        "site county resolved",
        len(rows),
        int(rows["county_fips"].notna().sum()),
        "no county text or ZIP",
    )
    fys = {
        int(y) for y in ingest.selected_rows(config, "addendum_b_housing")["fiscal_or_crop_year"]
    }
    panel = county_year(rows, dim["county_fips"].tolist(), config.fsa.crop_years, fys)
    out = config.paths.interim / "h2a" / "h2a_housing_county_year.parquet"
    write_table(panel, out)
    write_metadata(
        out,
        build_metadata(
            config, stage="harmonize.housing", inputs=[src], extra={"site_rows": len(rows)}
        ),
    )
    rep = config.paths.reports / "harmonize"
    wf.save(rep / "h2a_housing_waterfall.csv")
    prof = rows.groupby("fiscal_year").agg(
        sites=("case_number", "size"),
        cases=("case_number", "nunique"),
        occupancy=("occupancy", "sum"),
        median_occupancy=("occupancy", "median"),
        unresolved=("county_fips", lambda s: int(s.isna().sum())),
    )
    prof["mi_cases"] = cases.groupby("fiscal_year").size()
    prof["case_share_with_addb_housing"] = (prof["cases"] / prof["mi_cases"]).round(3)
    prof.to_csv(rep / "h2a_housing_profile.csv")
    log.info("housing profile\n%s", prof.to_string())
    return panel


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Addendum B Housing county x crop-year features")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
