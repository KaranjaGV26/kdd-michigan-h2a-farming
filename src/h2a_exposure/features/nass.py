"""S2-3: NASS Census of Agriculture county features, mapped to crop years.

Input: data/raw/NASS_MI/nass_census_county_mi.csv (county level, Census 2017 and 2022).
Each feature is one `short_desc` in the TOTAL domain (patterns in
`discovery.nass_profile.CANDIDATES`; names chosen in `nass.features`).

Rules:
  * the numeric value is parsed here from the raw `value` text (commas removed) and must
    equal the file's pre-parsed `value_num`, else the run stops;
  * suppressed cells, (D) withheld and (Z) less than half a unit, stay NaN, with a flag
    column `nass_<feature>_flag` ("D", "Z", "absent" or "");
  * Census 2017 describes crop years 2016-2021 and Census 2022 crop years 2022-2025
    (`nass.census_for_crop_years`): the value is carried to those years, flagged by
    `nass_census_year`. That is a period mapping, not an interpolation.

Outputs: data/interim/features/nass_county_period.parquet (county x Census year),
         data/interim/features/nass_county_year.parquet (county x crop year),
         reports/features/nass_feature_coverage.csv
Run:  uv run python -m h2a_exposure.features.nass
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..discovery.nass_profile import CANDIDATES
from ..geo.geocode import county_dim
from ..ingest import raw
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)
CENSUS_FILE = "nass_census_county_mi.csv"


def census_path(config: Config) -> Path:
    sel = raw.selected(config, "nass")
    hit = sel[sel["dest_path"].str.endswith(CENSUS_FILE)]
    if hit.empty:
        raise FileNotFoundError(f"{CENSUS_FILE} is not in MANIFEST")
    return raw.raw_path(hit.iloc[0])


def parse_value(value: pd.Series) -> tuple[pd.Series, pd.Series]:
    """(number, flag) from the raw NASS `value` text."""
    v = value.astype("string").str.strip()
    flag = v.str.extract(r"^\((\w)\)$", expand=False).fillna("")
    num = pd.to_numeric(v.str.replace(",", "", regex=False).where(flag == ""), errors="coerce")
    num = num.astype("float64")  # plain NaN, not pd.NA
    return num, flag


def extract(census: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Long table: county_fips, census_year, feature, value, flag (one row per key)."""
    pats = dict(CANDIDATES)
    unknown = set(features) - set(pats)
    if unknown:
        raise KeyError(f"unknown NASS features {sorted(unknown)}; see nass_profile.CANDIDATES")
    c = census[census["domain_desc"] == "TOTAL"]
    parts = []
    for f in features:
        hits = c[c["short_desc"].str.contains(pats[f], regex=True)]
        per_year = hits.groupby("year")["short_desc"].nunique()
        if hits.empty or (per_year > 1).any():
            raise ValueError(
                f"{f}: expected exactly one short_desc per year, got {per_year.to_dict()}"
            )
        num, flag = parse_value(hits["value"])
        pre = pd.to_numeric(hits["value_num"], errors="coerce")
        same = (num.isna() & pre.isna()) | np.isclose(num.fillna(-1), pre.fillna(-1))
        assert same.all(), f"{f}: parsed value differs from value_num in {int((~same).sum())} rows"
        parts.append(
            pd.DataFrame(
                {
                    "county_fips": hits["county_fips"].str.zfill(5),
                    "census_year": hits["year"].astype(int),
                    "feature": f,
                    "short_desc": hits["short_desc"],
                    "value": num,
                    "flag": flag,
                }
            )
        )
    long = pd.concat(parts, ignore_index=True)
    dup = long.duplicated(["county_fips", "census_year", "feature"]).sum()
    assert dup == 0, f"{dup} duplicate county x year x feature rows"
    return long


def wide(long: pd.DataFrame, fips: list[str], census_years: list[int]) -> pd.DataFrame:
    idx = pd.MultiIndex.from_product(
        [sorted(fips), sorted(census_years)], names=["county_fips", "census_year"]
    )
    val = long.pivot(
        index=["county_fips", "census_year"], columns="feature", values="value"
    ).reindex(idx)
    flg = long.pivot(
        index=["county_fips", "census_year"], columns="feature", values="flag"
    ).reindex(idx)
    flg = flg.fillna("absent")  # no row at all for this county and Census
    val.columns = [f"nass_{c}" for c in val.columns]
    flg.columns = [f"nass_{c}_flag" for c in flg.columns]
    return pd.concat([val, flg], axis=1).reset_index()


def to_crop_years(
    per_census: pd.DataFrame, mapping: dict[int, list[int]], crop_years: list[int]
) -> pd.DataFrame:
    rows = [(cy, ce) for ce, (lo, hi) in mapping.items() for cy in crop_years if lo <= cy <= hi]
    cmap = pd.DataFrame(rows, columns=["crop_year", "nass_census_year"])
    missing = sorted(set(crop_years) - set(cmap["crop_year"]))
    assert not missing and cmap["crop_year"].is_unique, (
        f"crop years without exactly one Census: {missing}"
    )
    out = cmap.merge(
        per_census.rename(columns={"census_year": "nass_census_year"}), on="nass_census_year"
    )
    return out[
        [
            "county_fips",
            "crop_year",
            "nass_census_year",
            *[c for c in per_census if c.startswith("nass_")],
        ]
    ]


def coverage(long: pd.DataFrame) -> pd.DataFrame:
    g = long.groupby(["feature", "census_year"])
    out = g.agg(short_desc=("short_desc", "first"), counties_with_row=("county_fips", "nunique"))
    out["counties_with_value"] = g["value"].apply(lambda s: int(s.notna().sum()))
    out["suppressed_D"] = g["flag"].apply(lambda s: int((s == "D").sum()))
    out["less_than_half_Z"] = g["flag"].apply(lambda s: int((s == "Z").sum()))
    return out.reset_index()


def run(config: Config) -> pd.DataFrame:
    path = census_path(config)
    census = pd.read_csv(path, dtype=str, low_memory=False)
    fips = county_dim(config)["county_fips"].tolist()
    long = extract(census, config.nass.features)
    per_census = wide(long, fips, config.nass.census_years)
    per_year = to_crop_years(per_census, config.nass.census_for_crop_years, config.fsa.crop_years)
    assert len(per_year) == len(fips) * len(config.fsa.crop_years)
    out_dir = config.paths.interim / "features"
    write_table(per_census, out_dir / "nass_county_period.parquet")
    p = write_table(per_year, out_dir / "nass_county_year.parquet")
    write_metadata(
        p,
        build_metadata(
            config, stage="features.nass", inputs=[path], extra={"features": config.nass.features}
        ),
    )
    cov = coverage(long)
    rep = config.paths.reports / "features"
    rep.mkdir(parents=True, exist_ok=True)
    cov.to_csv(rep / "nass_feature_coverage.csv", index=False)
    log.info(
        "NASS: %d features x %d Census years; coverage\n%s",
        len(config.nass.features),
        len(config.nass.census_years),
        cov.to_string(index=False),
    )
    return per_year


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="NASS Census features per county x crop year")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
