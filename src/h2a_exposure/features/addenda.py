"""S2-5: FY2020+ addendum features per county x crop year (D27, D36).

Addendum B Employment lists a case's worksites beyond the primary one, with the workers
listed for each. Addendum A lists the crop activities of a case (no worker count per row).
Both exist only from FY2020: features for crop years before 2020 are NaN (unobserved),
with `addenda_observed = 0`. They are joined to the harmonized Michigan cases on
(fiscal_year, case_number).

Addendum B Employment
  * Worksites are geocoded with the Sprint 1 cascade (county text where the file has it,
    FY2025 only; ZIP; unique city). Only Michigan worksites count in Michigan counties.
  * Features by worksite county: `addb_extra_worksites`, `addb_cases_with_extra_worksite`.
  * Sensitivity target `workers_allocated` (PROVISIONAL, D36): each case's certified
    workers are spread over its primary worksite and its Addendum B worksites. Weights:
    listed workers per site (primary = workers requested) or equal (`addenda.allocation`).
    Listed workers are NOT added up as head counts: the same crew is listed at several
    sites (the sum exceeds the workers requested in most cases, see the notebook).
    Workers are conserved per case; workers allocated outside Michigan or to an
    unresolved site are counted in the waterfall.

Addendum A
  * Each activity row of a case weighs 1/n (n = rows of the case): weights sum to 1.
  * The activity text is matched to crop groups by crop words: the FSA crop names (plural
    and singular) plus `addenda.extra_crop_keywords`. Priority NURSERY_HORT > FRUIT > VEG
    > FIELD; no crop word -> UNMATCHED (e.g. "general farm labor", "pruning").
  * County-year features: worker-weighted shares `adda_<group>_share` over cases with
    Addendum A, and `adda_case_coverage` = share of cases that have Addendum A rows.

Outputs: data/interim/features/addenda_county_year.parquet, reports/features/
         addenda_*.csv (waterfalls, keyword match rate, unmatched texts)
Run:  uv run python -m h2a_exposure.features.addenda
"""

from __future__ import annotations

import argparse
import logging
import re
from collections.abc import Collection
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..discovery.fsa_profile import DUAL_VEG_FIELD, FIELD, FRUIT, NURSERY, VEG
from ..geo import geocode
from ..geo.county import name_to_fips
from ..ingest import h2a as ingest
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall

log = logging.getLogger(__name__)
FIRST_FY = 2020


def addenda_years(cases: pd.DataFrame, observed_fys: Collection[int] | None) -> set[int]:
    """Fiscal years whose addenda are loaded (default: every FY >= FIRST_FY in the cases).

    Crop year y is observed only if FY y has addenda (D47): FY2026 has a main file but no
    addenda, so its features are NaN (unobserved), never 0."""
    if observed_fys is not None:
        return set(observed_fys)
    return {int(y) for y in cases["fiscal_year"].unique() if y >= FIRST_FY}


GROUP_ORDER = ["NURSERY_HORT", "FRUIT", "VEG", "FIELD"]


# ── Addendum A: crop words ────────────────────────────────────────────────────


def word_forms(name: str) -> set[str]:
    """CHERRIES -> {CHERRIES, CHERRY}; TOMATOES -> {TOMATOES, TOMATO}; APPLES -> {APPLES, APPLE}."""
    n = name.upper().strip()
    forms = {n}
    if n.endswith("IES"):
        forms.add(n[:-3] + "Y")
    elif n.endswith("OES"):
        forms.add(n[:-2])
    elif n.endswith("S") and not n.endswith("SS"):
        forms.add(n[:-1])
    else:  # singular keyword: add the plural (VEGETABLE -> VEGETABLES, BERRY -> BERRIES)
        forms.add(n[:-1] + "IES" if n.endswith("Y") else n + ("ES" if n.endswith("O") else "S"))
    return forms


def crop_patterns(extra: dict[str, list[str]]) -> dict[str, re.Pattern[str]]:
    base = {
        "NURSERY_HORT": set(NURSERY),
        "FRUIT": set(FRUIT),
        "VEG": set(VEG),
        "FIELD": set(FIELD) - set(DUAL_VEG_FIELD),  # corn/beans/peas are ambiguous alone
    }
    for g, words in extra.items():
        if g not in base:
            raise KeyError(f"unknown crop group {g!r} in addenda.extra_crop_keywords")
        base[g] |= set(words)
    out = {}
    for g in GROUP_ORDER:
        forms = sorted({f for w in base[g] for f in word_forms(w)}, key=len, reverse=True)
        out[g] = re.compile(r"\b(?:" + "|".join(re.escape(f) for f in forms) + r")\b")
    return out


def classify(text: pd.Series, patterns: dict[str, re.Pattern[str]]) -> pd.Series:
    t = text.astype("string").str.upper().fillna("")
    group = pd.Series("UNMATCHED", index=text.index, dtype="object")
    for g in reversed(GROUP_ORDER):  # later assignment wins: NURSERY_HORT has top priority
        hit = t.map(lambda s, p=patterns[g]: bool(p.search(s)))
        group[hit.to_numpy()] = g
    return group


def adda_rows(
    adda: dict[int, pd.DataFrame],
    cases: pd.DataFrame,
    patterns: dict[str, re.Pattern[str]],
    wf: Waterfall,
) -> pd.DataFrame:
    keys = cases[["fiscal_year", "case_number"]]
    parts = []
    for fy, d in sorted(adda.items()):
        x = d.rename(columns={"CASE_NUMBER": "case_number"}).assign(fiscal_year=fy)
        x = x.merge(keys, on=["fiscal_year", "case_number"], how="inner", validate="many_to_one")
        wf.add(
            f"A FY{fy} rows of MI certified cases",
            len(d),
            len(x),
            "case not a MI certified case",
            fiscal_year=fy,
        )
        parts.append(x[["fiscal_year", "case_number", "CROP_AGRICULTURAL_ACTIVITY"]])
    rows = pd.concat(parts, ignore_index=True)
    rows["group"] = classify(rows["CROP_AGRICULTURAL_ACTIVITY"], patterns)
    rows["weight"] = 1.0 / rows.groupby(["fiscal_year", "case_number"])["group"].transform("size")
    return rows


def adda_case_shares(rows: pd.DataFrame) -> pd.DataFrame:
    s = rows.pivot_table(
        index=["fiscal_year", "case_number"],
        columns="group",
        values="weight",
        aggfunc="sum",
        fill_value=0.0,
    )
    s = s.reindex(columns=[*GROUP_ORDER, "UNMATCHED"], fill_value=0.0)
    assert np.allclose(s.sum(axis=1), 1.0), "Addendum A weights do not sum to 1 per case"
    s.columns = [f"adda_{c.lower()}_share" for c in s.columns]
    return s.reset_index()


# ── Addendum B Employment: worksites and allocation ───────────────────────────


def addb_sites(
    addb: dict[int, pd.DataFrame],
    cases: pd.DataFrame,
    lookup: dict[str, str],
    config: Config,
    wf: Waterfall,
) -> pd.DataFrame:
    keys = cases[["fiscal_year", "case_number"]]
    parts = []
    for fy, d in sorted(addb.items()):
        x = d.rename(columns={"CASE_NUMBER": "case_number"}).assign(fiscal_year=fy)
        x = x.merge(keys, on=["fiscal_year", "case_number"], how="inner", validate="many_to_one")
        wf.add(
            f"B FY{fy} rows of MI certified cases",
            len(d),
            len(x),
            "case not a MI certified case",
            fiscal_year=fy,
        )
        site = pd.DataFrame(
            {
                "fiscal_year": fy,
                "case_number": x["case_number"],
                "worksite_state": x["PLACE_OF_EMPLOYMENT_STATE"],
                "worksite_county": x.get("PLACE_OF_EMPLOYMENT_COUNTY", pd.NA),
                "worksite_postal_code": x["PLACE_OF_EMPLOYMENT_POSTAL_CODE"],
                "worksite_city": x["PLACE_OF_EMPLOYMENT_CITY"],
                "worksite_address": pd.NA,  # never carried forward
                "workers_listed": pd.to_numeric(x["TOTAL_WORKERS"], errors="coerce"),
                "workers_certified": np.nan,
            }
        )
        parts.append(site)
    sites = pd.concat(parts, ignore_index=True)
    in_mi = (
        sites["worksite_state"]
        .astype("string")
        .str.strip()
        .str.upper()
        .isin(config.h2a.michigan_values)
        .fillna(False)
    )
    sites["in_michigan"] = in_mi.astype(bool)
    geo = geocode.geocode(sites, lookup, None, config.geo.precedence)
    geo.loc[~geo["in_michigan"], "county_fips"] = pd.NA  # a site outside Michigan has no MI county
    return geo


def allocate(
    cases: pd.DataFrame,
    sites: pd.DataFrame,
    method: str,
    observed_fys: Collection[int] | None = None,
) -> pd.DataFrame:
    """One row per (case, site): the primary worksite plus Addendum B sites, with weights summing to 1."""
    c = cases[cases["fiscal_year"].isin(addenda_years(cases, observed_fys))]
    primary = pd.DataFrame(
        {
            "fiscal_year": c["fiscal_year"],
            "case_number": c["case_number"],
            "crop_year": c["crop_year"],
            "county_fips": c["county_fips"],
            "site": "primary",
            "in_michigan": True,
            "workers_listed": c["workers_requested"],
            "case_workers": c["workers_certified"],
        }
    )
    extra = (
        sites.drop(columns=["workers_certified"])
        .merge(
            c[["fiscal_year", "case_number", "crop_year", "workers_certified"]],
            on=["fiscal_year", "case_number"],
            validate="many_to_one",
        )
        .rename(columns={"workers_certified": "case_workers"})
    )
    extra = extra.assign(site="addendum_b")[primary.columns]
    a = pd.concat([primary, extra], ignore_index=True)
    if method == "equal":
        raw_w = pd.Series(1.0, index=a.index)
    else:
        raw_w = a["workers_listed"].clip(lower=0)
        # a case whose listed workers are all missing or zero falls back to equal weights
        none = raw_w.fillna(0).groupby([a["fiscal_year"], a["case_number"]]).transform("sum") == 0
        raw_w = raw_w.fillna(0).where(~none, 1.0)
    a["weight"] = raw_w / raw_w.groupby([a["fiscal_year"], a["case_number"]]).transform("sum")
    a["workers_allocated"] = a["case_workers"] * a["weight"]
    per_case = a.groupby(["fiscal_year", "case_number"]).agg(
        w=("weight", "sum"), alloc=("workers_allocated", "sum"), total=("case_workers", "first")
    )
    assert np.allclose(per_case["w"], 1.0), "allocation weights do not sum to 1 per case"
    assert np.allclose(per_case["alloc"], per_case["total"].fillna(0)), (
        "workers not conserved per case"
    )
    return a


# ── county x crop year ────────────────────────────────────────────────────────


def county_year(
    cases: pd.DataFrame,
    sites: pd.DataFrame,
    alloc: pd.DataFrame,
    shares: pd.DataFrame,
    fips: list[str],
    crop_years: list[int],
    observed_fys: Collection[int] | None = None,
) -> pd.DataFrame:
    fys = addenda_years(cases, observed_fys)
    idx = pd.MultiIndex.from_product(
        [sorted(fips), sorted(crop_years)], names=["county_fips", "crop_year"]
    )
    s = sites.merge(
        cases[["fiscal_year", "case_number", "crop_year"]], on=["fiscal_year", "case_number"]
    )
    s = s.dropna(subset=["county_fips", "crop_year"]).astype({"crop_year": int})
    b = s.groupby(["county_fips", "crop_year"]).agg(
        addb_extra_worksites=("case_number", "size"),
        addb_cases_with_extra_worksite=("case_number", "nunique"),
    )
    al = alloc.dropna(subset=["county_fips", "crop_year"]).astype({"crop_year": int})
    al = (
        al[al["in_michigan"]]
        .groupby(["county_fips", "crop_year"])["workers_allocated"]
        .sum()
        .to_frame()
    )
    cs = cases[cases["fiscal_year"].isin(fys)].merge(
        shares, on=["fiscal_year", "case_number"], how="left"
    )
    cs = cs.dropna(subset=["county_fips", "crop_year"]).astype({"crop_year": int})
    share_cols = [c for c in shares.columns if c.endswith("_share")]
    has_a = cs[share_cols[0]].notna()
    w = cs["workers_certified"].where(has_a)
    num = (
        cs[share_cols].mul(w, axis=0).groupby([cs["county_fips"], cs["crop_year"]]).sum(min_count=1)
    )
    den = w.groupby([cs["county_fips"], cs["crop_year"]]).sum(min_count=1)
    a_shares = num.div(den.where(den > 0), axis=0)
    cov = has_a.groupby([cs["county_fips"], cs["crop_year"]]).mean().rename("adda_case_coverage")
    out = pd.concat([b, al, a_shares, cov], axis=1).reindex(idx)
    observed = out.index.get_level_values("crop_year").isin(sorted(fys))
    for c in ["addb_extra_worksites", "addb_cases_with_extra_worksite", "workers_allocated"]:
        out[c] = out[c].where(~observed, out[c].fillna(0))  # addenda loaded: nothing listed = 0
    out.loc[~observed, :] = np.nan  # no addenda for that fiscal year (before FY2020, FY2026)
    out["addenda_observed"] = observed.astype("int8")
    return out.reset_index()


def loaded_years(config: Config, kind: str) -> set[int]:
    return {int(y) for y in ingest.selected_rows(config, kind)["fiscal_or_crop_year"]}


def run(config: Config) -> pd.DataFrame:
    src = config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet"
    cases = pd.read_parquet(src)
    dim = geocode.county_dim(config)
    wf = Waterfall("h2a_addenda")
    patterns = crop_patterns(config.addenda.extra_crop_keywords)
    arows = adda_rows(ingest.load_addendum(config, "addendum_a"), cases, patterns, wf)
    shares = adda_case_shares(arows)
    sites = addb_sites(
        ingest.load_addendum(config, "addendum_b_employment"), cases, name_to_fips(dim), config, wf
    )
    wf.add(
        "B sites in Michigan",
        len(sites),
        int(sites["in_michigan"].sum()),
        "worksite state not Michigan",
    )
    wf.add(
        "B MI sites with a county",
        int(sites["in_michigan"].sum()),
        int(sites["county_fips"].notna().sum()),
        "no county text, ZIP or unique city",
    )
    fys = loaded_years(config, "addendum_a") & loaded_years(config, "addendum_b_employment")
    alloc = allocate(cases, sites, config.addenda.allocation, fys)
    out = county_year(
        cases, sites, alloc, shares, dim["county_fips"].tolist(), config.fsa.crop_years, fys
    )
    path = config.paths.interim / "features" / "addenda_county_year.parquet"
    write_table(out, path)
    write_metadata(
        path,
        build_metadata(
            config,
            stage="features.addenda",
            inputs=[src],
            extra={"allocation": config.addenda.allocation},
        ),
    )
    rep = config.paths.reports / "features"
    wf.save(rep / "addenda_waterfall.csv")
    match = (
        arows.groupby("fiscal_year")["group"]
        .value_counts(normalize=True)
        .unstack(fill_value=0)
        .round(3)
    )
    match.to_csv(rep / "addenda_a_group_shares.csv")
    um = (
        arows[arows["group"] == "UNMATCHED"]["CROP_AGRICULTURAL_ACTIVITY"]
        .astype("string")
        .str.upper()
        .str.strip()
    )
    um.value_counts().head(50).rename_axis("activity_text").rename("rows").to_csv(
        rep / "addenda_a_unmatched_top50.csv"
    )
    alloc_sum = (
        alloc.assign(
            place=np.where(
                ~alloc["in_michigan"],
                "outside Michigan",
                np.where(alloc["county_fips"].isna(), "MI, county unresolved", "MI county"),
            )
        )
        .groupby(["fiscal_year", "place"])["workers_allocated"]
        .sum()
        .unstack(fill_value=0)
        .round(1)
    )
    alloc_sum.to_csv(rep / "addenda_b_allocation_summary.csv")
    val = geocode.lookup_validation(sites[sites["in_michigan"]].assign(workers_certified=0.0))
    val.to_csv(rep / "addenda_b_lookup_validation.csv", index=False)
    log.info(
        "Addendum A group shares by FY\n%s\nAllocation\n%s",
        match.to_string(),
        alloc_sum.to_string(),
    )
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="FY2020+ addendum features per county x crop year")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
