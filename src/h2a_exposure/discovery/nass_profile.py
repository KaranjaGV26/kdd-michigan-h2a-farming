"""S0-6: NASS inventory and feature candidates (exact short_desc, coverage, suppression).

Outputs (reports/discovery/):
  nass_file_inventory.csv      rows, columns, years, levels per NASS file
  nass_feature_candidates.csv  candidate short_desc x census year: coverage, (D)/(Z) rates
  nass_state_series.csv        annual state series for the spec crops (unit, years)
  nass_fsa_acres_compare.csv   Census county-sum acres vs FSA planted acres (2017, 2022)
  nass_profile.md
Run:  uv run python -m h2a_exposure.discovery.nass_profile
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..ingest import raw
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)

# (feature, regex on short_desc) - regexes anchored to the exact strings found in S0-6
CANDIDATES: list[tuple[str, str]] = [
    ("farm_operations", r"^FARM OPERATIONS - NUMBER OF OPERATIONS$"),
    ("cropland_acres", r"^AG LAND, CROPLAND - ACRES$"),
    ("hired_workers", r"^LABOR, HIRED - NUMBER OF WORKERS$"),
    ("hired_workers_lt150d", r"^LABOR, HIRED, LT 150 DAYS - NUMBER OF WORKERS$"),
    ("migrant_workers", r"^LABOR, MIGRANT - NUMBER OF WORKERS$"),
    ("hired_labor_expense", r"^LABOR, HIRED - EXPENSE, MEASURED IN \$$"),
    ("contract_labor_expense", r"^LABOR, CONTRACT - EXPENSE, MEASURED IN \$$"),
    ("operating_expense", r"^EXPENSE TOTALS, OPERATING - EXPENSE, MEASURED IN \$$"),
    ("ag_sales_total", r"^COMMODITY TOTALS - SALES, MEASURED IN \$$"),
    ("net_cash_farm_income", r"^INCOME, NET CASH FARM"),
    ("nursery_sales", r"^NURSERY TOTALS - SALES, MEASURED IN \$$"),
    ("nursery_under_protection_sqft", r"^NURSERY TOTALS, UNDER PROTECTION - SQ FT IN PRODUCTION$"),
    (
        "horticulture_sales",
        r"^HORTICULTURE TOTALS, \(EXCL CUT TREES & VEGETABLE SEEDS & TRANSPLANTS\) - SALES, MEASURED IN \$$",
    ),
    ("fruit_nut_sales", r"^FRUIT & TREE NUT TOTALS - SALES, MEASURED IN \$$"),
    ("berry_sales", r"^BERRY TOTALS.* - SALES, MEASURED IN \$$"),
    (
        "vegetable_sales",
        r"^VEGETABLE TOTALS, INCL SEEDS & TRANSPLANTS, IN THE OPEN - SALES, MEASURED IN \$$",
    ),
    ("vegetable_acres_harvested", r"^VEGETABLE TOTALS, IN THE OPEN - ACRES HARVESTED$"),
    ("vegetable_fresh_acres", r"^VEGETABLE TOTALS, IN THE OPEN, FRESH MARKET - ACRES HARVESTED$"),
    (
        "vegetable_processing_acres",
        r"^VEGETABLE TOTALS, IN THE OPEN, PROCESSING - ACRES HARVESTED$",
    ),
    ("orchard_acres", r"^AG LAND, ORCHARDS - ACRES$"),
    ("apples_acres", r"^APPLES - ACRES BEARING & NON-BEARING$"),
    ("tart_cherries_acres", r"^CHERRIES, TART - ACRES BEARING & NON-BEARING$"),
    ("blueberries_acres", r"^BLUEBERRIES, TAME - ACRES GROWN$"),
    ("cucumbers_acres", r"^CUCUMBERS - ACRES HARVESTED$"),
    ("cucumbers_pickles_acres", r"^CUCUMBERS, PROCESSING, PICKLES - ACRES HARVESTED$"),
    ("squash_acres", r"^SQUASH - ACRES HARVESTED$"),
    ("asparagus_acres", r"^ASPARAGUS - ACRES HARVESTED$"),
    ("tomatoes_sales", r"^TOMATOES.* - SALES, MEASURED IN \$$"),
]
FSA_MATCH = {
    "apples_acres": "APPLES",
    "blueberries_acres": "BLUEBERRIES",
    "cucumbers_acres": "CUCUMBERS",
    "squash_acres": "SQUASH",
    "asparagus_acres": "ASPARAGUS",
    "tart_cherries_acres": "CHERRIES",
}


def _nass_files(config: Config) -> pd.DataFrame:
    m = raw.manifest(config)
    return m[m["kind"].isin(["nass", "nass_cache"]) & (m["selected"] == "True")]


def inventory(config: Config) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    rows, frames = [], {}
    for _, r in _nass_files(config).iterrows():
        path = raw.raw_path(r)
        df = pd.read_csv(path, dtype=str, low_memory=False)
        frames[path.name if r["kind"] == "nass" else f"cache/{path.name}"] = df
        rows.append(
            {
                "file": path.name if r["kind"] == "nass" else f"cache/{path.name}",
                "rows": len(df),
                "columns": df.shape[1],
                "years": ",".join(sorted(df["year"].dropna().unique())) if "year" in df else "",
                "agg_levels": ",".join(sorted(df["agg_level_desc"].dropna().unique()))
                if "agg_level_desc" in df
                else "",
                "domains": ",".join(sorted(df["domain_desc"].dropna().unique()))[:200]
                if "domain_desc" in df
                else "",
                "distinct_short_desc": df["short_desc"].nunique() if "short_desc" in df else None,
                "extra_columns": ",".join(
                    c
                    for c in df.columns
                    if c
                    in {
                        "value_num",
                        "value_flag",
                        "county_fips",
                        "county_key",
                        "pull",
                        "is_spec_crop",
                        "crop_variant",
                    }
                ),
                "column_list": " ".join(df.columns),
            }
        )
    return pd.DataFrame(rows), frames


def flag_of(v: pd.Series) -> pd.Series:
    s = v.astype("string").str.strip()
    return s.where(s.str.match(r"^\(.*\)$"), "")


def candidates(census: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    c = census[census["domain_desc"] == "TOTAL"]
    for feature, pat in CANDIDATES:
        hits = c[c["short_desc"].str.contains(pat, regex=True)]
        if hits.empty:
            rows.append(
                {
                    "feature": feature,
                    "short_desc": f"NOT FOUND (pattern {pat})",
                    "status": "collect",
                }
            )
            continue
        for (sd, year), g in hits.groupby(["short_desc", "year"]):
            flags = flag_of(g["value"])
            dup = int(g.duplicated(subset=["county_fips"]).sum())
            rows.append(
                {
                    "feature": feature,
                    "short_desc": sd,
                    "unit_desc": ",".join(g["unit_desc"].unique()),
                    "year": year,
                    "rows": len(g),
                    "counties_with_row": g["county_fips"].nunique(),
                    "counties_with_value": int((flags == "").sum()),
                    "coverage_of_83": round((flags == "").sum() / 83, 3),
                    "suppressed_D": int((flags == "(D)").sum()),
                    "less_than_half_Z": int((flags == "(Z)").sum()),
                    "suppression_rate": round((flags == "(D)").sum() / len(g), 3),
                    "duplicate_county_rows": dup,
                    "class_desc": ",".join(g["class_desc"].unique()),
                    "prodn_practice_desc": ",".join(g["prodn_practice_desc"].unique()),
                    "util_practice_desc": ",".join(g["util_practice_desc"].unique()),
                    "status": "available" if (flags == "").sum() else "suppressed",
                }
            )
    return pd.DataFrame(rows)


def state_series(state: pd.DataFrame, crops: list[str]) -> pd.DataFrame:
    s = state[state["commodity_desc"].isin(crops)]
    return (
        s.groupby(["commodity_desc", "short_desc", "unit_desc", "statisticcat_desc"])
        .agg(
            first_year=("year", "min"),
            last_year=("year", "max"),
            n_rows=("year", "size"),
            n_years=("year", "nunique"),
            revisions=("load_time", "nunique"),
        )
        .reset_index()
        .sort_values(["commodity_desc", "statisticcat_desc", "short_desc"])
    )


def fsa_compare(census: pd.DataFrame, config: Config) -> pd.DataFrame:
    rows = []
    fsa_year = {}
    for _, r in raw.selected(config, "fsa_snapshot").iterrows():
        y = int(r["fiscal_or_crop_year"])
        if y in config.nass.census_years:
            df, _ = raw.load(config, r, sheet=config.fsa.sheet, markers=("STATE CODE",))
            mi = df[df["STATE_CODE"].str.lstrip("0") == config.fsa.michigan_state_code]
            fsa_year[y] = mi.assign(
                PLANTED_ACRES=pd.to_numeric(mi["PLANTED_ACRES"], errors="coerce")
            )
    for feature, crop in FSA_MATCH.items():
        pat = dict(CANDIDATES)[feature]
        for y in config.nass.census_years:
            g = census[
                (census["domain_desc"] == "TOTAL")
                & census["short_desc"].str.contains(pat, regex=True)
                & (census["year"] == str(y))
            ]
            ok = flag_of(g["value"]) == ""
            census_acres = pd.to_numeric(
                g.loc[ok, "value"].str.replace(",", ""), errors="coerce"
            ).sum()
            fsa = fsa_year.get(y)
            fsa_acres = (
                float(fsa.loc[fsa["CROP"] == crop, "PLANTED_ACRES"].sum())
                if fsa is not None
                else float("nan")
            )
            rows.append(
                {
                    "crop": crop,
                    "year": y,
                    "census_short_desc": g["short_desc"].iloc[0] if len(g) else "",
                    "census_acres_unsuppressed_counties": round(census_acres, 0),
                    "census_counties_suppressed": int((~ok).sum()),
                    "fsa_planted_acres": round(fsa_acres, 0),
                    "fsa_over_census": round(fsa_acres / census_acres, 2) if census_acres else None,
                }
            )
    return pd.DataFrame(rows)


def run(config: Config) -> dict[str, pd.DataFrame]:
    inv, frames = inventory(config)
    census = frames["nass_census_county_mi.csv"]
    census["county_fips"] = census["county_fips"].astype("string").str.zfill(5)
    cands = candidates(census)
    state = state_series(frames["nass_survey_state_mi.csv"], config.nass.state_series_crops)
    comp = fsa_compare(census, config)
    out = {
        "nass_file_inventory": inv,
        "nass_feature_candidates": cands,
        "nass_state_series": state,
        "nass_fsa_acres_compare": comp,
    }
    d = config.paths.reports / "discovery"
    for k, v in out.items():
        v.to_csv(d / f"{k}.csv", index=False)
    (d / "nass_profile.md").write_text(render_md(out, census), encoding="utf-8")
    return out


def render_md(o: dict[str, pd.DataFrame], census: pd.DataFrame) -> str:
    flags = flag_of(census["value"])
    c = o["nass_feature_candidates"]
    cols = [
        "feature",
        "year",
        "counties_with_value",
        "suppressed_D",
        "suppression_rate",
        "duplicate_county_rows",
        "short_desc",
    ]
    st = o["nass_state_series"]
    core = st[
        st["statisticcat_desc"].isin(
            [
                "YIELD",
                "PRICE RECEIVED",
                "AREA HARVESTED",
                "AREA BEARING",
                "AREA PLANTED",
                "PRODUCTION",
            ]
        )
    ]
    lines = [
        "# NASS profile (S0-6)",
        "",
        "## Files",
        "",
        o["nass_file_inventory"].drop(columns=["column_list", "domains"]).to_markdown(index=False),
        "",
        f"Census county file: {len(census)} rows, years {sorted(census['year'].unique())}; "
        f"(D) suppressed {(flags == '(D)').mean():.1%}, (Z) {(flags == '(Z)').mean():.1%} of rows. "
        "Notebook-added columns present: value_num, value_flag, county_fips, county_key, pull, is_spec_crop, crop_variant.",
        "",
        "## Feature candidates (county, Census 2017 / 2022)",
        "",
        c[cols].to_markdown(index=False)
        if set(cols) <= set(c.columns)
        else c.to_markdown(index=False),
        "",
        "## FSA planted acres vs Census acres (county sums, unsuppressed counties only)",
        "",
        o["nass_fsa_acres_compare"].to_markdown(index=False),
        "",
        "## State annual series for the spec crops (yield / price / area / production)",
        "",
        core.to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="S0-6 NASS profile")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
