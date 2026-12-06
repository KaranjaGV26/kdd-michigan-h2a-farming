"""S2-1 / S2-2: FSA crop-group acres per Michigan county x crop year.

Input: the final FSA snapshot of each crop year (MANIFEST `selected`; snapshots are
cumulative, so only the last one is used) and `configs/fsa_crop_group_map.csv`
(crop x crop type x intended use -> crop group).

Rules:
  * Michigan = STATE_CODE 26; the county key is STATE_COUNTY_CODE (5 characters), checked
    against the 83-county crosswalk.
  * Q9 (PROVISIONAL, `fsa.blank_use_policy`): fruit and vegetable rows with intended use
    "Blank" or empty go to FRUIT_UNSPECIFIED / VEG_UNSPECIFIED. They count in the
    fruit + vegetable total, in neither the fresh nor the processed split.
  * A combination missing from the map stops the run (no silent "other").
  * A county with no FSA rows in a year is unobserved: acres NaN and
    `fsa_missing_county = 1` (D17). A county with rows but none in a group has 0 acres
    in that group (a structural zero).

Outputs: data/interim/features/fsa_county_year.parquet (+ .meta.json),
         reports/features/fsa_county_year_waterfall.csv, fsa_group_totals.csv
Run:  uv run python -m h2a_exposure.features.fsa
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..discovery.fsa_profile import FRUIT, VEG, load_final, norm
from ..geo.county import FIPS_RE
from ..geo.geocode import county_dim
from ..ingest import raw
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall

log = logging.getLogger(__name__)

FRUIT_GROUPS = ["FRESH_FRUIT", "PROCESSED_FRUIT", "FRUIT_UNSPECIFIED"]
VEG_GROUPS = ["FRESH_VEG", "PROCESSED_VEG", "VEG_UNSPECIFIED"]
OTHER_GROUPS = ["NURSERY_HORT", "FIELD_CROP", "FORAGE_PASTURE", "OTHER"]
GROUPS = FRUIT_GROUPS + VEG_GROUPS + OTHER_GROUPS
BLANK_USES = {"BLANK", ""}


def key(crop: pd.Series, crop_type: pd.Series, use: pd.Series) -> pd.Series:
    return crop.map(norm) + "|" + crop_type.map(norm) + "|" + use.map(norm)


def load_group_map(path: Path, blank_use_policy: str = "unspecified") -> pd.DataFrame:
    """The crop-group map with the Q9 rule applied; one row per crop|type|use key."""
    m = pd.read_csv(path, dtype=str, keep_default_na=False)
    m["key"] = key(m["crop"], m["crop_type"], m["intended_use"])
    # raw spelling variants (extra spaces, case) collapse to one key; they must agree on the group
    conflicting = m.groupby("key")["crop_group"].nunique()
    assert (conflicting == 1).all(), (
        f"keys mapped to two groups: {list(conflicting[conflicting > 1].index)[:5]}"
    )
    m = m.drop_duplicates("key")
    if blank_use_policy == "unspecified":
        blank = m["intended_use"].map(norm).isin(BLANK_USES)
        crop = m["crop"].map(norm)
        fruit = blank & crop.isin(FRUIT) & m["crop_group"].isin(FRUIT_GROUPS)
        veg = blank & crop.isin(VEG) & m["crop_group"].isin(VEG_GROUPS)
        m.loc[fruit, "crop_group"] = "FRUIT_UNSPECIFIED"
        m.loc[veg, "crop_group"] = "VEG_UNSPECIFIED"
        m.loc[fruit | veg, "rule"] = "Q9: Blank/empty intended use (PROVISIONAL)"
    unknown = set(m["crop_group"]) - set(GROUPS)
    assert not unknown, f"unknown crop groups in the map: {unknown}"
    return m[["key", "crop_group", "rule"]]


def map_rows(mi: pd.DataFrame, gmap: pd.DataFrame, acre_column: str) -> pd.DataFrame:
    """Attach the crop group to every Michigan FSA row; stop if a combination is unmapped."""
    d = mi.copy()
    d["key"] = key(d["CROP"], d["CROP_TYPE"], d["INTENDED_USE"])
    d = d.merge(gmap, on="key", how="left", validate="many_to_one")
    missing = d.loc[d["crop_group"].isna(), "key"].unique()
    if len(missing):
        raise ValueError(
            f"{len(missing)} crop|type|use combinations not in the map, e.g. {missing[:5]}"
        )
    d["acres"] = pd.to_numeric(d[acre_column], errors="coerce")
    d["county_fips"] = d["STATE_COUNTY_CODE"].astype("string").str.strip()
    return d


def county_year(rows: pd.DataFrame, fips: list[str], crop_years: list[int]) -> pd.DataFrame:
    g = rows.pivot_table(
        index=["county_fips", "crop_year"], columns="crop_group", values="acres", aggfunc="sum"
    )
    g = g.reindex(columns=GROUPS).fillna(0.0)  # a county-year with rows: absent group = 0 acres
    g.columns = [f"fsa_{c.lower()}_acres" for c in g.columns]
    idx = pd.MultiIndex.from_product(
        [sorted(fips), sorted(crop_years)], names=["county_fips", "crop_year"]
    )
    out = g.reindex(idx)  # county-year without any FSA row: NaN (unobserved)
    out["fsa_missing_county"] = out.isna().all(axis=1).astype("int8")
    a = lambda groups: out[[f"fsa_{c.lower()}_acres" for c in groups]].sum(axis=1, min_count=1)  # noqa: E731
    out["fsa_fruit_acres"] = a(FRUIT_GROUPS)
    out["fsa_veg_acres"] = a(VEG_GROUPS)
    out["fsa_fruit_veg_acres"] = out["fsa_fruit_acres"] + out["fsa_veg_acres"]
    out["fsa_total_acres"] = a(GROUPS)
    out["fsa_fruit_veg_share"] = (out["fsa_fruit_veg_acres"] / out["fsa_total_acres"]).where(
        out["fsa_total_acres"] > 0
    )
    return out.reset_index()


def build(
    finals: dict[int, tuple[str, pd.DataFrame]],
    gmap: pd.DataFrame,
    fips: list[str],
    crop_years: list[int],
    acre_column: str,
) -> tuple[pd.DataFrame, pd.DataFrame, Waterfall]:
    wf = Waterfall("fsa_county_year")
    parts = []
    for y in sorted(crop_years):
        if y not in finals:
            raise FileNotFoundError(f"no selected FSA snapshot for crop year {y}")
        name, mi = finals[y]
        d = map_rows(mi, gmap, acre_column).assign(crop_year=y, source_file=name)
        wf.add(f"{y} Michigan rows", len(d), len(d), name, crop_year=y)
        ok = d["county_fips"].str.match(FIPS_RE).fillna(False) & d["county_fips"].isin(fips)
        wf.add(
            f"{y} county in crosswalk",
            len(d),
            int(ok.sum()),
            "county code not one of the 83",
            crop_year=y,
        )
        parts.append(d[ok])
    rows = pd.concat(parts, ignore_index=True)
    out = county_year(rows, fips, crop_years)
    check(out, rows, len(fips) * len(crop_years))
    return out, rows, wf


def check(out: pd.DataFrame, rows: pd.DataFrame, n_spine: int) -> None:
    assert len(out) == n_spine, "FSA table rows != spine"
    assert not out.duplicated(["county_fips", "crop_year"]).any()
    group_cols = [f"fsa_{c.lower()}_acres" for c in GROUPS]
    assert np.isclose(out[group_cols].sum().sum(), rows["acres"].sum()), "acres not conserved"


def run(config: Config) -> pd.DataFrame:
    dim = county_dim(config)
    gmap = load_group_map(config.fsa.crop_group_map, config.fsa.blank_use_policy)
    finals = load_final(config)
    out, rows, wf = build(
        finals, gmap, dim["county_fips"].tolist(), config.fsa.crop_years, config.fsa.acre_column
    )
    path = config.paths.interim / "features" / "fsa_county_year.parquet"
    write_table(out, path)
    sel = raw.selected(config, "fsa_snapshot")
    write_metadata(
        path,
        build_metadata(
            config,
            stage="features.fsa",
            inputs=[Path(p) for p in sel["dest_path"]] + [config.fsa.crop_group_map],
            extra={
                "blank_use_policy": config.fsa.blank_use_policy,
                "acre_column": config.fsa.acre_column,
            },
        ),
    )
    rep = config.paths.reports / "features"
    wf.save(rep / "fsa_county_year_waterfall.csv")
    totals = rows.pivot_table(
        index="crop_year", columns="crop_group", values="acres", aggfunc="sum"
    ).round(0)
    totals.to_csv(rep / "fsa_group_totals.csv")
    log.info(
        "FSA county-year: %d rows; missing county-years %d",
        len(out),
        int(out["fsa_missing_county"].sum()),
    )
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="FSA crop-group acres per county x crop year")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
