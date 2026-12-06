"""Write and execute the lifecycle notebooks (outputs are kept: they are the evidence).

Every number in these notebooks is computed in the notebook from the files in data/raw
(through the project package). Nothing is typed in by hand.

Run from the repository root:
    uv run python notebooks/build_notebooks.py            # write + execute all
    uv run python notebooks/build_notebooks.py 02         # only notebooks starting with 02
"""

from __future__ import annotations

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

HERE = Path(__file__).parent

SETUP = """# Setup: load the project config. Every path comes from configs/default.yaml; nothing is
# hard-coded and nothing is downloaded. data/raw is read-only.
import logging
import warnings

import numpy as np
import pandas as pd

from h2a_exposure.config import load_config

warnings.filterwarnings("ignore", category=FutureWarning)
logging.basicConfig(level=logging.WARNING)
pd.set_option("display.width", 160, "display.max_columns", 30, "display.max_colwidth", 60)

config = load_config("../configs/default.yaml")
ANCHORS = config.discovery.anchors  # row counts the team verified by hand in Sprint 0
print("fiscal years in scope:", config.h2a.fiscal_years)
print("crop years in panel:  ", config.fsa.crop_years)"""


def md(text: str) -> nbformat.NotebookNode:
    return nbformat.v4.new_markdown_cell(text.strip())


def code(text: str) -> nbformat.NotebookNode:
    return nbformat.v4.new_code_cell(text.strip())


# ── 01 ingestion ──────────────────────────────────────────────────────────────
NB01 = [
    md("""
# 01 · Data ingestion

**KDD step: selection.** This notebook loads the three attached datasets from `data/raw/` and
shows that what is loaded is exactly what was staged:

1. **US DOL OFLC H-2A disclosure files**, FY2016–FY2026 main file (FY2026 = Q4 release), and
   for FY2020–FY2025 Addendum A (crops and wages), Addendum B Employment (extra worksites) and
   Addendum B Housing (no FY2026 addenda were released with the file).
2. **USDA FSA crop acreage**, crop years 2016–2026 (one snapshot per year: the latest; for 2026
   that is the 2026-08-01 file, earlier in the season than the others).
3. **USDA NASS**: Census of Agriculture 2017/2022 county file, survey files and the
   Michigan county crosswalk (83 counties, FIPS codes).

Checks in this notebook:
- every file's SHA-256 matches `data/MANIFEST.csv`;
- the H-2A row counts match the counts the team verified by hand (anchors);
- the county dimension has 83 Michigan counties with valid 5-digit FIPS.
"""),
    code(SETUP),
    md("""
## 1. What is staged

`data/MANIFEST.csv` lists every raw file with its SHA-256 hash. Files are found through the
manifest, never by searching folders, so a stray file cannot slip into the analysis.
`selected = True` marks the file used for each year (for example the final FSA snapshot).
"""),
    code("""
from h2a_exposure.ingest import raw

manifest = raw.manifest(config)
staged = (
    manifest.assign(selected=manifest["selected"] == "True")
    .groupby("kind")
    .agg(files=("dest_path", "size"), selected=("selected", "sum"),
         years=("fiscal_or_crop_year", lambda s: f"{min(s)}–{max(s)}" if s.any() else ""))
)
staged
"""),
    md("""
## 2. Integrity check

Re-hash every raw file and compare with the manifest. Any `FAIL` stops the notebook.
"""),
    code("""
from h2a_exposure.data.verify import verify

checks = verify(config)
print(checks.groupby(["check", "result"]).size().to_string())
assert (checks["result"] == "PASS").all(), checks[checks["result"] != "PASS"]
"""),
    md("""
## 3. H-2A main files (one per fiscal year)

Excel is read once (all cells as text, so no ZIP code or case number is mangled) and cached
as parquet in `data/interim/raw_cache/`. The row counts are compared with the team's anchors.
"""),
    code("""
from h2a_exposure.ingest import h2a as ingest

mains = ingest.load_main(config)
main_rows = pd.DataFrame(
    {"rows": {fy: len(df) for fy, df in mains.items()},
     "columns": {fy: df.shape[1] for fy, df in mains.items()}}
)
main_rows["anchor_rows"] = pd.Series(ANCHORS["main_rows"])
main_rows["matches_anchor"] = np.where(
    main_rows["anchor_rows"].isna(), "no anchor", main_rows["rows"] == main_rows["anchor_rows"]
)
main_rows
"""),
    code("""
# every anchored year must match exactly
anchored = main_rows.dropna(subset=["anchor_rows"])
assert (anchored["rows"] == anchored["anchor_rows"]).all()
print(f"{len(anchored)} anchored years match; total main-file rows FY2016–2025: {main_rows['rows'].sum():,}")
"""),
    md("""
The column names change between eras (FY2016–18, FY2019, FY2020+), which is why
preprocessing (notebook 02) maps them to one canonical name through `configs/field_map.csv`.
"""),
    code("""
cols = {fy: set(df.columns) for fy, df in mains.items()}
era_cols = pd.DataFrame(
    {"n_columns": {fy: len(c) for fy, c in cols.items()},
     "new_vs_previous_year": {fy: len(cols[fy] - cols.get(fy - 1, cols[fy])) for fy in cols}}
)
era_cols.T
"""),
    md("""
## 4. Addenda (FY2020+ only)

Addendum A lists crop activities and wage offers per case; Addendum B lists extra worksites
(Employment) and housing sites (Housing). FY2025 Addendum A comes in an old and a new form;
both are stacked and kept apart by `SOURCE_FORM`.
"""),
    code("""
addenda = {k: ingest.load_addendum(config, k) for k in ["addendum_a", "addendum_b_employment", "addendum_b_housing"]}
add_rows = pd.DataFrame({k: {fy: len(df) for fy, df in v.items()} for k, v in addenda.items()})
add_rows
"""),
    code("""
# Addendum A anchors (FY2025 is checked per form)
a = addenda["addendum_a"]
observed = {str(fy): len(df) for fy, df in a.items() if fy != 2025}
observed.update({f"2025_{f}": int((a[2025]["SOURCE_FORM"] == f).sum()) for f in ["old", "new"]})
check = pd.DataFrame({"observed": observed, "anchor": ANCHORS["addendum_a_rows"]})
print(check.to_string())
assert (check["observed"] == check["anchor"]).all()
"""),
    md("""
## 5. FSA crop acreage (final snapshot per crop year)

FSA publishes several snapshots a year; each later snapshot contains the earlier ones, so only
the final one is used (stacking them would double count). Michigan = state code 26.
"""),
    code("""
from h2a_exposure.discovery.fsa_profile import NATIONAL, load_final

fsa = load_final(config)
fsa_rows = pd.DataFrame(
    {"file": {y: f for y, (f, _) in fsa.items()},
     "national_rows": {y: NATIONAL[y]["national_rows"] for y in fsa},
     "padding_rows_without_state": {y: NATIONAL[y]["padding_rows_no_state"] for y in fsa},
     "michigan_rows": {y: len(d) for y, (_, d) in fsa.items()},
     "michigan_counties": {y: d["COUNTY_CODE"].nunique() if "COUNTY_CODE" in d else np.nan for y, (_, d) in fsa.items()}}
)
fsa_rows
"""),
    md("""
## 6. NASS files and the county dimension

The NASS crosswalk gives the 83 Michigan counties and their 5-character FIPS codes; county
names never join, FIPS codes do.
"""),
    code("""
from pathlib import Path

from h2a_exposure.geo.geocode import county_dim

# the four NASS files every later stage needs (configs/default.yaml: data.required_nass_files)
nass = raw.selected(config, "nass")
nass_files = pd.DataFrame(
    [{"file": Path(r["dest_path"]).name,
      "rows": len(pd.read_csv(raw.raw_path(r), dtype=str, low_memory=False))}
     for _, r in nass.iterrows()
     if Path(r["dest_path"]).name in config.data.required_nass_files]
)
print(nass_files.to_string(index=False))

dim = county_dim(config)
assert len(dim) == 83 and dim["county_fips"].str.match(r"^26\\d{3}$").all()
print(f"\\ncounty dimension: {len(dim)} counties, FIPS {dim['county_fips'].min()}–{dim['county_fips'].max()}")
"""),
    md("""
## Summary

All raw files pass the hash check, every anchored row count is reproduced, and the county
dimension is complete. Next: **02 · H-2A preprocessing**.
"""),
]

# ── 02 preprocessing ──────────────────────────────────────────────────────────
NB02 = [
    md("""
# 02 · H-2A preprocessing: one row per certified Michigan case

**KDD step: preprocessing.** From the national H-2A main files to a clean Michigan case table:

1. map each era's raw columns to canonical names (`configs/field_map.csv`);
2. keep cases whose **worksite** state is Michigan;
3. keep **certified** cases (status contains `CERTIFICATION`: full, partial, expired);
4. keep **one master row per case** (FY2016–19 the primary row; FY2020+ the first row);
5. derive crop year, season length, offered worker-hours, hourly wage, contractor flag.

Every filter is logged in a row-count waterfall. Nothing is imputed: a missing value stays
missing. Code: `src/h2a_exposure/harmonize/h2a.py`.
"""),
    code(SETUP),
    md("""
## 1. Canonical field names per era

The same information has different column names in different years. The field map lists, per
canonical field, the raw column used in each era. Below: which raw column was used.
"""),
    code("""
from h2a_exposure.harmonize.fields import FieldMap, canonical
from h2a_exposure.ingest import h2a as ingest

mains = ingest.load_main(config)
fmap = FieldMap.load(config.h2a.field_map)
used = {fy: canonical(df, fmap, fy)[1] for fy, df in mains.items()}
show = ["case_status", "worksite_state", "worksite_county", "worksite_postal_code",
        "workers_certified", "employment_start_date", "basic_wage_rate", "weekly_hours"]
pd.DataFrame({fy: {f: " | ".join(u.get(f, [])) or "—" for f in show} for fy, u in used.items()})[[2016, 2019, 2020, 2025]]
"""),
    md("""
## 2. Filters and the waterfall

`build` applies the filters year by year and records rows in / rows out / reason for each step.
"""),
    code("""
from h2a_exposure.harmonize import h2a

cases, wf = h2a.build(config, mains)
waterfall = wf.frame()
pivot = waterfall[waterfall["step"] != "all FY stacked"].assign(
    step=lambda d: d["step"].str.replace(r"^FY\\d{4} ", "", regex=True)
).pivot_table(index="fiscal_year", columns="step", values="rows_out", sort=False)
pivot.index = pivot.index.astype(int)
pivot[["all rows", "MI worksite", "certified", "one row per case"]].astype(int)
"""),
    code("""
# checks against the hand-verified anchors
fy19 = waterfall[waterfall["fiscal_year"] == 2019].set_index("step")["rows_out"]
assert fy19["FY2019 MI worksite"] == ANCHORS["fy2019_mi_rows"]
assert fy19["FY2019 certified"] == ANCHORS["fy2019_mi_certified_rows"]
late = cases[cases["fiscal_year"].between(2020, 2025)]  # the anchors cover FY2020-25
assert len(late) == ANCHORS["fy2020_2025_mi_cases"]
assert late["workers_certified"].sum() == ANCHORS["fy2020_2025_mi_workers"]
print("anchors reproduced: FY2019 MI rows", fy19["FY2019 MI worksite"],
      "| FY2020–25 cases", len(late), "| FY2020–25 certified workers", int(late["workers_certified"].sum()))
"""),
    md("""
## 3. Status mix (why "certified" includes partial and expired)

FY2019 Michigan worksite rows by status, before the certified filter.
"""),
    code("""
can19, _ = canonical(mains[2019], fmap, 2019)
mi19 = can19[h2a.upper(can19["worksite_state"]).isin(config.h2a.michigan_values)]
status = h2a.upper(mi19["case_status"]).value_counts()
print(status.to_string())
# FY2019 statuses carry a "DETERMINATION ISSUED - " prefix; the anchor lists the part after it
short = status.rename(lambda s: s.removeprefix("DETERMINATION ISSUED - ")).to_dict()
assert short == ANCHORS["fy2019_mi_status"]
print("matches the FY2019 status anchor")
"""),
    md("""
## 4. The clean case table

One row per certified Michigan case. Identifiers and the employer name are left out of the
display; the table keeps them.
"""),
    code("""
print(f"{len(cases):,} cases, {cases['workers_certified'].sum():,.0f} certified workers, {cases.shape[1]} columns")
cases.groupby("fiscal_year").agg(
    cases=("case_number", "size"),
    workers_certified=("workers_certified", "sum"),
    median_workers=("workers_certified", "median"),
    median_season_weeks=("season_weeks", "median"),
    median_weekly_hours=("weekly_hours", "median"),
    median_hourly_wage=("wage_hourly", "median"),
    contractor_case_share=("labor_contractor", "mean"),
).round(2)
"""),
    md("""
**Contractor share is empty for FY2016–19**: the field does not exist before FY2020, so it is
unobserved (NaN), not zero.

## 5. Missing values per derived column

Shares of cases with a missing value. These stay missing; later stages decide how to treat them.
"""),
    code("""
derived = ["start_date", "end_date", "crop_year", "workers_certified", "weekly_hours",
           "season_weeks", "worker_hours", "wage_hourly", "labor_contractor", "n_worksite_records"]
cases.groupby("fiscal_year")[derived].agg(lambda s: s.isna().mean()).round(3)
"""),
    md("""
## 6. Crop year vs fiscal year

The time key is the calendar year the job starts (`crop_year`), not the DOL fiscal year
(October–September). The table shows how the two differ.
"""),
    code("""
pd.crosstab(cases["fiscal_year"], cases["crop_year"], values=cases["workers_certified"], aggfunc="sum").fillna(0).astype(int)
"""),
    code("""
# crop year y is complete only if FY y and FY y+1 are loaded: the last crop year is truncated
print(cases.groupby("crop_year")["h2a_year_truncated"].max().to_string())
"""),
    md("""
## 7. Wage offers in the data (check of the $18.15 config parameter)

The config holds wage-rate parameters for the scenarios. They are policy inputs, not part of
the datasets, so here they are checked against the offers in the data. If FY2025 offers
cluster at the configured 2025 rate, the parameter is consistent with the data.
"""),
    code("""
aewr = config.h2a.wage_thresholds["aewr_fls_2025"]
fy25 = cases[cases["fiscal_year"] == 2025]
at_rate = np.isclose(fy25["wage_hourly"], aewr, atol=0.005)
print(f"FY2025 hourly offers: median ${fy25['wage_hourly'].median():.2f}; "
      f"{at_rate.mean():.1%} of cases and {fy25.loc[at_rate, 'workers_certified'].sum() / fy25['workers_certified'].sum():.1%} "
      f"of certified workers offer exactly ${aewr:.2f}")
fy25["wage_hourly"].round(2).value_counts().head(8).rename("cases")
"""),
    md("""
The 2026 rates in the config (`skill_i_base_2026` and the others) are checked against the
FY2026 offers by filing date in notebook 09 (§3b); the scenarios read them from the BT-04 file.

## 8. Save the table

`run` repeats the steps above and writes the parquet table, its metadata sidecar and the
waterfall CSV.
"""),
    code("""
saved = h2a.run(config)
pd.testing.assert_frame_equal(saved.reset_index(drop=True), cases.reset_index(drop=True))
print("written:", (config.paths.interim / "h2a" / "h2a_mi_cases.parquet").relative_to(config.paths.interim.parent.parent))
print("waterfall:", (config.paths.reports / "harmonize" / "h2a_mi_cases_waterfall.csv").relative_to(config.paths.reports.parent))
"""),
    md("Next: **03 · Worksite geocoding**."),
]

# ── 03 geocoding ──────────────────────────────────────────────────────────────
NB03 = [
    md("""
# 03 · Worksite geocoding: a county for every case

**KDD step: preprocessing (location).** Each case needs a 5-digit county FIPS code. Cascade:

1. the worksite **county text** in the H-2A file, matched to the 83 counties from the NASS crosswalk;
2. else the worksite **ZIP code** → county;
3. else the worksite **city** → county (only cities that lie in exactly one county).

Steps 2–3 use the offline `zipcodes` package, which is **not** one of the attached datasets.
It is therefore validated against the data: on cases that have county text, how often does
the ZIP (or city) lookup give the same county? When county text and ZIP disagree, the county
text wins (provisional decision, question Q5) and the case gets `geo_conflict = 1`. No case is
dropped. Code: `src/h2a_exposure/geo/geocode.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.geo import geocode

geo = geocode.run(config)
print(f"{len(geo):,} cases; resolved to a county: {geo['county_fips'].notna().sum():,}")
assert geo["county_fips"].notna().all()
assert geo["county_fips"].str.match(r"^26\\d{3}$").all()
"""),
    md("## 1. Which step placed each case"),
    code("""
pd.crosstab(geo["fiscal_year"], geo["geo_method"], margins=True)
"""),
    md("""
FY2016 files have no county column, so FY2016 cases are placed by ZIP (and one by city).

## 2. Validation of the external ZIP / city lookup against the data
"""),
    code("""
val = geocode.lookup_validation(geo)
val
"""),
    code("""
by_year = geo[geo["county_fips_text"].notna() & geo["county_fips_zip"].notna()].groupby("fiscal_year").apply(
    lambda d: pd.Series({"cases_with_text_and_zip": len(d),
                         "agree": int((d["county_fips_text"] == d["county_fips_zip"]).sum())}),
    include_groups=False,
)
by_year["agreement_rate"] = (by_year["agree"] / by_year["cases_with_text_and_zip"]).round(3)
by_year
"""),
    md("""
## 3. The disagreements

A disagreement is either a ZIP that crosses a county line (both are right) or a real error. The
Census ZIP-to-county relationship file (browser task BT-07) would separate the two; it is not
staged yet, so every disagreement counts as a conflict for now.
"""),
    code("""
zcta_file = config.paths.external / config.geo.zcta_county_file
print("Census ZCTA→county file staged:", zcta_file.exists())
conf = geo[geo["geo_conflict"] == 1]
print(f"conflicts: {len(conf)} cases, {conf['workers_certified'].sum():,.0f} workers "
      f"({conf['workers_certified'].sum() / geo['workers_certified'].sum():.1%} of all certified workers)")
dim = geocode.county_dim(config).set_index("county_fips")["county_key"]
pairs = (conf.assign(text_county=conf["county_fips_text"].map(dim), zip_county=conf["county_fips_zip"].map(dim))
         .groupby(["text_county", "zip_county"]).agg(cases=("case_number", "size"), workers=("workers_certified", "sum"))
         .sort_values("cases", ascending=False))
pairs.head(12)
"""),
    md("""
The table lists the county pairs behind the conflicts, as computed above. Whether a pair are
neighbouring counties is **not** checked here (no county-adjacency data is loaded), so this
notebook does not say whether a conflict is a border ZIP or an error. That is what the Census
file (BT-07) is for.

Next: **04 · County × crop-year target and joins**.
"""),
]

# ── 04 county-year + joins ────────────────────────────────────────────────────
NB04 = [
    md("""
# 04 · County × crop-year target table and the first joins

**KDD step: transformation and integration.** The model works on one row per county per
crop year: 83 counties × 11 crop years (2016–2026) = **913 rows** (the spine).

1. aggregate the geocoded cases to county × crop year (the target is **certified workers**);
2. left-join onto the full spine: a county with no certified case has 0 workers, a structural
   zero, because every certified Michigan case is in the data;
3. join the Addendum B Housing features (FY2020+; earlier years are unobserved, NaN);
4. checks: row count = spine, unique keys, valid FIPS, **workers conserved** through every step.

The FSA crop-acreage and NASS joins and the models follow in Sprints 2–4 (notebooks 05+).
Code: `src/h2a_exposure/harmonize/county_year.py`, `harmonize/housing.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.harmonize import county_year, housing

panel = county_year.run(config)
geo = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
print(f"panel rows: {len(panel)} (83 × {len(config.fsa.crop_years)} = {83 * len(config.fsa.crop_years)})")
assert len(panel) == 83 * len(config.fsa.crop_years)
assert not panel.duplicated(["county_fips", "crop_year"]).any()
assert panel["workers_certified"].sum() == geo.loc[geo["crop_year"].isin(config.fsa.crop_years), "workers_certified"].sum()
print("certified workers conserved:", f"{panel['workers_certified'].sum():,.0f}")
"""),
    md("## 1. Waterfall from cases to the panel"),
    code("""
pd.read_csv(config.paths.reports / "harmonize" / "h2a_county_year_waterfall.csv")[["step", "rows_in", "removed", "rows_out", "reason"]]
"""),
    md("## 2. Statewide view by crop year"),
    code("""
by_year = panel.groupby("crop_year").agg(
    counties_with_h2a=("h2a_any", "sum"),
    cases=("cases", "sum"),
    certified_workers=("workers_certified", "sum"),
    offered_worker_hours_millions=("worker_hours", lambda s: round(s.sum() / 1e6, 2)),
    truncated=("h2a_year_truncated", "max"),
)
by_year
"""),
    code("""
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(9, 4), facecolor="white")
ax.set_facecolor("white")
colors = ["#9BB8CC" if t else "#2E6F95" for t in by_year["truncated"]]
ax.bar(by_year.index.astype(str), by_year["certified_workers"], color=colors)
ax.set_title("Certified H-2A workers at Michigan worksites, by crop year")
ax.set_ylabel("certified workers")
ax.spines[["top", "right"]].set_visible(False)
ax.text(len(by_year) - 1, by_year["certified_workers"].iloc[-1], "partial\\n(FY2027 not loaded)", ha="center", va="bottom", fontsize=8)
plt.tight_layout()
plt.show()
"""),
    md("## 3. Where the workers are (top counties, last complete crop year)"),
    code("""
last_complete = int(panel.loc[panel["h2a_year_truncated"] == 0, "crop_year"].max())
names = county_year.county_dim(config).set_index("county_fips")["county_key"]
top = (panel[panel["crop_year"] == last_complete]
       .assign(county=lambda d: d["county_fips"].map(names))
       .nlargest(10, "workers_certified")[["county_fips", "county", "cases", "workers_certified", "wage_hourly_wmean", "contractor_worker_share"]])
print("crop year", last_complete)
top.round(2)
"""),
    code("""
share = top["workers_certified"].sum() / panel.loc[panel["crop_year"] == last_complete, "workers_certified"].sum()
print(f"top 10 counties hold {share:.1%} of certified workers in {last_complete}")
"""),
    md("""
## 4. Join: Addendum B Housing features

Housing sites listed in Addendum B are placed in the county of the **housing site** and joined
on `county_fips × crop_year`. `validate="one_to_one"` makes pandas stop if a key is duplicated.
"""),
    code("""
hous = housing.run(config)
joined = panel.merge(hous, on=["county_fips", "crop_year"], how="left", validate="one_to_one")
assert len(joined) == len(panel)
print(pd.read_csv(config.paths.reports / "harmonize" / "h2a_housing_waterfall.csv")[["step", "rows_in", "rows_out", "reason"]].to_string(index=False))
"""),
    code("""
# before FY2020 the addendum does not exist: unobserved (NaN), never 0
print(joined.groupby("crop_year")[["addb_housing_sites", "addb_housing_occupancy"]].agg(lambda s: s.isna().mean()).round(2).T.to_string())
"""),
    code("""
obs = joined[(joined["addb_observed"] == 1) & (joined["h2a_any"] == 1)]
r = obs[["workers_certified", "addb_housing_occupancy"]].corr(method="spearman").iloc[0, 1]
print(f"county-years with H-2A cases, crop years 2020+: {len(obs)}; "
      f"Spearman correlation of certified workers with extra-housing occupancy: {r:.2f}")
"""),
    md("""
## Summary

- 913-row spine (83 counties × 11 crop years) with no duplicates; certified workers conserved from the case table to the panel.
- The last crop year (2026) is flagged as truncated (FY2027 not loaded); historically 0.4–4.2%
  of a crop year arrives in the next fiscal year's file.
- Housing features join one-to-one and are NaN before FY2020.

Next (Sprint 2): **05 · FSA and NASS features** and **06 · the full panel join**; then the
models (Sprints 3–4). Slides come only after these notebooks are reviewed.
"""),
]

# ── 05 FSA + NASS features ────────────────────────────────────────────────────
NB05 = [
    md("""
# 05 · Crop and farm features: USDA FSA acreage and NASS Census

**KDD step: transformation.** Two non-H-2A datasets, turned into county × crop-year features:

- **FSA crop acreage** (2016–2026): planted acres per county, grouped by crop and intended use
  (fresh / processed fruit, fresh / processed vegetables, nursery, field crops, forage, other);
- **NASS Census of Agriculture** (2017, 2022): farm labor, expenses and sales per county.

Rules shown and checked below:
- crop groups come from `configs/fsa_crop_group_map.csv`; a crop combination missing from the
  map stops the run;
- question Q9 (PROVISIONAL): fruit/veg rows with intended use "Blank" or empty go to
  `*_UNSPECIFIED`, counted in fruit + veg but in neither fresh nor processed;
- a county with no FSA rows is **unobserved** (NaN + `fsa_missing_county`), not zero;
- NASS suppressed cells, (D) and (Z), stay NaN with a flag; Census 2017 describes crop years
  2016–2021 and Census 2022 describes 2022–2026.

Code: `src/h2a_exposure/features/fsa.py`, `features/nass.py`.
"""),
    code(SETUP),
    md("## 1. FSA: crop-group map with the Q9 rule"),
    code("""
from h2a_exposure.features import fsa

gmap = fsa.load_group_map(config.fsa.crop_group_map, config.fsa.blank_use_policy)
print("blank-use policy:", config.fsa.blank_use_policy)
print(gmap["crop_group"].value_counts().to_string())
gmap[gmap["rule"].str.startswith("Q9")].head(10)
"""),
    md("## 2. FSA: county × crop-year acres"),
    code("""
fsa_cy = fsa.run(config)
wf = pd.read_csv(config.paths.reports / "features" / "fsa_county_year_waterfall.csv")
print(wf[["step", "rows_in", "removed", "rows_out", "reason"]].to_string(index=False))
assert len(fsa_cy) == 83 * len(config.fsa.crop_years)
"""),
    code("""
# statewide planted acres by crop group and year (sum of the county table)
group_cols = [c for c in fsa_cy.columns if c.startswith("fsa_") and c.endswith("_acres")
              and c not in ("fsa_fruit_acres", "fsa_veg_acres", "fsa_fruit_veg_acres", "fsa_total_acres")]
(fsa_cy.groupby("crop_year")[group_cols].sum() / 1000).round(1).rename(columns=lambda c: c[4:-6] + " (k ac)")
"""),
    code("""
# unobserved counties: NaN + flag, never 0
miss = fsa_cy[fsa_cy["fsa_missing_county"] == 1]
names = fsa.county_dim(config).set_index("county_fips")["county_key"]
print(miss.groupby("county_fips")["crop_year"].apply(list).rename(index=names).to_string())
assert miss["fsa_total_acres"].isna().all()
"""),
    code("""
# where fruit and vegetables are grown: top counties by fruit + veg acres, mean of crop years 2023-2025
fv = (fsa_cy[fsa_cy["crop_year"].between(2023, 2025)]
      .groupby("county_fips")[["fsa_fruit_acres", "fsa_veg_acres", "fsa_fruit_veg_acres", "fsa_total_acres"]].mean())
fv["fruit_veg_share_of_county_acres"] = fv["fsa_fruit_veg_acres"] / fv["fsa_total_acres"]
fv.rename(index=names).nlargest(10, "fsa_fruit_veg_acres").round(3)
"""),
    md("## 3. NASS Census features"),
    code("""
from h2a_exposure.features import nass

nass_cy = nass.run(config)
cov = pd.read_csv(config.paths.reports / "features" / "nass_feature_coverage.csv")
cov.pivot(index="feature", columns="census_year", values=["counties_with_value", "suppressed_D"])
"""),
    code("""
# check of the period mapping: which Census each crop year uses
print(nass_cy.groupby("crop_year")["nass_census_year"].unique().to_string())
assert len(nass_cy) == 83 * len(config.fsa.crop_years)
"""),
    md("""
## FSA snapshot timing: how early is the 2026 file? (D47)

Crop year 2026 exists only as the 2026-08-01 snapshot; every other year uses its final
(January) snapshot. For each earlier year with both an early-August and a final snapshot, the
table shows Michigan planted acres in August as a share of the final value, by crop group.
Nothing is adjusted: the ratios tell how far 2026 acres are likely to be understated.
"""),
    code("""
from h2a_exposure.features import fsa_timing

timing = fsa_timing.run(config)
ratio = timing.pivot_table(index="crop_group", columns="crop_year", values="august_over_final")
print("snapshot pairs (August vs final):")
print(timing.drop_duplicates("crop_year")[["crop_year", "august_snapshot", "final_snapshot"]].to_string(index=False))
ratio.round(3)
"""),
    md("""
Features with many suppressed counties (for example nursery sales) are kept with their flag; the
models decide whether to use them. Nothing is filled in.

Next: **06 · H-2A addenda features**.
"""),
]

# ── 06 addenda ────────────────────────────────────────────────────────────────
NB06 = [
    md("""
# 06 · H-2A addenda features (FY2020+)

**KDD step: transformation.** The addenda add detail the main H-2A file lacks:

- **Addendum A**: the crop activities of a case. Each row of a case weighs 1/n, so the weights of
  a case sum to 1. The activity text is matched to crop groups using the FSA crop names plus a
  short keyword list in `configs/default.yaml` (`addenda.extra_crop_keywords`); text that names
  no crop (e.g. "pruning") stays UNMATCHED.
- **Addendum B Employment**: the extra worksites of a case, with the workers listed per site.
  A **sensitivity** allocation (PROVISIONAL, D36) spreads each case's certified workers over its
  worksites; workers are conserved per case. The target stays on the primary worksite.

The addenda exist for FY2020–FY2025 only: earlier crop years and crop year 2026 (no FY2026
addenda) are NaN (unobserved), never 0.
Code: `src/h2a_exposure/features/addenda.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.features import addenda

add_cy = addenda.run(config)
wf = pd.read_csv(config.paths.reports / "features" / "addenda_waterfall.csv")
wf[["step", "rows_in", "removed", "rows_out", "reason"]]
"""),
    md("## 1. Addendum A: how much of the activity text names a crop"),
    code("""
pd.read_csv(config.paths.reports / "features" / "addenda_a_group_shares.csv", index_col=0)
"""),
    code("""
# the most frequent texts that name no crop: these are tasks, not crops
pd.read_csv(config.paths.reports / "features" / "addenda_a_unmatched_top50.csv").head(15)
"""),
    md("""
## 2. Addendum B: why listed workers are not added up

If the workers listed per worksite were distinct people, their sum would equal the workers
requested on the case. The check below compares them for Michigan cases.
"""),
    code("""
from h2a_exposure.ingest import h2a as ingest

cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
addb = ingest.load_addendum(config, "addendum_b_employment")
rows = []
for fy, d in addb.items():
    c = cases[cases["fiscal_year"] == fy].set_index("case_number")
    x = d[d["CASE_NUMBER"].isin(c.index)]
    listed = pd.to_numeric(x["TOTAL_WORKERS"], errors="coerce").groupby(x["CASE_NUMBER"]).sum()
    req = c.loc[listed.index, "workers_requested"]
    rows.append({"fiscal_year": fy, "cases_with_addendum_b": len(listed),
                 "listed_sum_equals_requested": round(float((listed == req).mean()), 3),
                 "listed_sum_above_requested": round(float((listed > req).mean()), 3),
                 "listed_sum_below_requested": round(float((listed < req).mean()), 3)})
pd.DataFrame(rows).set_index("fiscal_year")
"""),
    md("## 3. The allocation: where the certified workers end up (sensitivity)"),
    code("""
alloc = pd.read_csv(config.paths.reports / "features" / "addenda_b_allocation_summary.csv", index_col=0)
alloc["total"] = alloc.sum(axis=1)
alloc["case_table_workers"] = cases[cases["fiscal_year"].between(2020, 2025)].groupby("fiscal_year")["workers_certified"].sum()
# conserved per fiscal year; the CSV is rounded to 0.1, hence the 0.5-worker tolerance
# (exact per-case conservation is asserted inside addenda.allocate)
assert np.allclose(alloc["total"], alloc["case_table_workers"], rtol=0, atol=0.5)
alloc.round(1)
"""),
    md("""
"MI, county unresolved" = Michigan worksites whose Addendum B row has neither a ZIP code nor a
city that lies in a single county (FY2020–24 files have no county column). They are reported,
not guessed.

## 4. Validation of the ZIP / city lookup on Addendum B worksites (FY2025 has county text)
"""),
    code("""
pd.read_csv(config.paths.reports / "features" / "addenda_b_lookup_validation.csv")
"""),
    code("""
print(add_cy.groupby("crop_year")[["addb_extra_worksites", "workers_allocated", "adda_case_coverage"]]
      .agg(lambda s: s.sum(min_count=1) if s.name != "adda_case_coverage" else s.mean()).round(2).to_string())
"""),
    md("Next: **07 · The panel join and first look at H1 / H2**."),
]

# ── 07 panel ──────────────────────────────────────────────────────────────────
NB07 = [
    md("""
# 07 · The panel: three datasets joined, and a first look at H1 and H2

**KDD step: integration, then exploratory data mining.** All feature tables are left-joined on
`county_fips × crop_year` onto the 83 × 11 = 913-row spine:

| table | dataset |
|---|---|
| H-2A target, housing, addenda | US DOL OFLC H-2A disclosure |
| crop-group acres | USDA FSA crop acreage |
| farm labor, expenses, sales | USDA NASS Census of Agriculture |

Every join is `validate="one_to_one"` and must keep 913 rows; a full outer join per table shows
any key that would fall off. Then a **descriptive** first look at the two hypotheses:

- **H1**: fruit and vegetable acres drive H-2A demand (field crops do not);
- **H2**: some counties use more H-2A labor than their acres explain (the reliance gap).

This is not the model (Sprints 3–4); it only checks whether the joined data point the way the
hypotheses expect. Code: `src/h2a_exposure/panel/spine.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.panel import spine

panel = spine.run(config)
print(f"panel: {panel.shape[0]} rows × {panel.shape[1]} columns")
pd.read_csv(config.paths.reports / "panel" / "join_diagnostics.csv")
"""),
    code("""
# invariants
cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
assert len(panel) == 83 * len(config.fsa.crop_years) and not panel.duplicated(["county_fips", "crop_year"]).any()
assert panel["workers_certified"].sum() == cases["workers_certified"].sum()
print(len(panel), "rows, unique keys, certified workers conserved:", f"{panel['workers_certified'].sum():,.0f}")
"""),
    code("""
# missing values by source (share of the panel rows), from reports/panel/panel_columns.csv
cols = pd.read_csv(config.paths.reports / "panel" / "panel_columns.csv")
cols.groupby("source")["missing_share"].describe()[["count", "min", "50%", "max"]].round(2)
"""),
    md("""
## H1: do fruit and vegetable acres go with H-2A workers?

County-years with FSA data, complete crop years only (the last crop year is truncated).
Correlation of certified workers with fruit + vegetable acres and with field-crop acres.
"""),
    code("""
h = panel[(panel["h2a_year_truncated"] == 0) & (panel["fsa_missing_county"] == 0)]
rows = []
for col, label in [("fsa_fruit_veg_acres", "fruit + vegetable acres"), ("fsa_field_crop_acres", "field-crop acres"),
                   ("fsa_nursery_hort_acres", "nursery / horticulture acres")]:
    rows.append({"feature": label,
                 "pearson_r": h["workers_certified"].corr(h[col]),
                 "spearman_rho": h["workers_certified"].corr(h[col], method="spearman")})
h1 = pd.DataFrame(rows).set_index("feature").round(3)
print(f"n = {len(h)} county-years, crop years {h['crop_year'].min()}–{h['crop_year'].max()}")
h1
"""),
    code("""
supported = h1.loc["fruit + vegetable acres", "spearman_rho"] > h1.loc["field-crop acres", "spearman_rho"]
print("H1, descriptive check: fruit+veg acres correlate more strongly with H-2A workers than field crops:", supported)
"""),
    code("""
import matplotlib.pyplot as plt

last = int(h["crop_year"].max())
m = (h[h["crop_year"].between(last - 2, last)]
     .groupby(["county_fips", "county_key"])[["workers_certified", "fsa_fruit_veg_acres", "fsa_field_crop_acres"]]
     .mean().reset_index())
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), facecolor="white", sharey=True)
for ax, col, title in [(axes[0], "fsa_fruit_veg_acres", "fruit + vegetable acres"), (axes[1], "fsa_field_crop_acres", "field-crop acres")]:
    ax.set_facecolor("white")
    ax.scatter(m[col], m["workers_certified"], s=18, color="#2E6F95")
    ax.set_xlabel(f"FSA {title} (county mean, {last - 2}–{last})")
    ax.spines[["top", "right"]].set_visible(False)
for _, r in m.nlargest(5, "workers_certified").iterrows():
    axes[0].annotate(r["county_key"].title(), (r["fsa_fruit_veg_acres"], r["workers_certified"]), fontsize=8, xytext=(4, 2), textcoords="offset points")
axes[0].set_ylabel("certified H-2A workers (county mean)")
fig.suptitle("Certified H-2A workers vs planted acres, Michigan counties")
plt.tight_layout()
plt.show()
"""),
    md("""
## H2: counties with more H-2A workers than their acres explain

A simple descriptive yardstick (not the model): the statewide ratio of certified workers to fruit +
vegetable acres over the same three crop years, applied to each county. "Gap" = observed − expected.
"""),
    code("""
ratio = m["workers_certified"].sum() / m["fsa_fruit_veg_acres"].sum()
m["expected_from_fruit_veg"] = ratio * m["fsa_fruit_veg_acres"]
m["gap"] = m["workers_certified"] - m["expected_from_fruit_veg"]
print(f"statewide ratio: {ratio * 1000:.1f} certified workers per 1,000 fruit + vegetable acres ({last - 2}–{last})")
nur = (h[h["crop_year"].between(last - 2, last)].groupby("county_fips")[["fsa_nursery_hort_acres", "nass_horticulture_sales"]].mean())
m.set_index("county_fips").join(nur).nlargest(10, "gap")[
    ["county_key", "workers_certified", "fsa_fruit_veg_acres", "expected_from_fruit_veg", "gap", "fsa_nursery_hort_acres", "nass_horticulture_sales"]
].round(0)
"""),
    code("""
share_pos = (m["gap"] > 0).mean()
top5 = m.nlargest(5, "gap")["gap"].sum() / m.loc[m["gap"] > 0, "gap"].sum()
print(f"counties above the yardstick: {share_pos:.0%}; the 5 largest gaps hold {top5:.0%} of all positive gap")
"""),
    md("""
Read the table above for the counties with the largest gaps and their nursery acres and Census
horticulture sales: those columns are candidate explanations the model will test (Sprint 4). This
notebook makes no claim beyond the numbers printed.

## Summary

- 913-row panel from three datasets (DOL, FSA, NASS), every join one-to-one, workers conserved.
- H1 and H2 are checked descriptively above; the models in Sprints 3–4 test them properly against
  a persistence baseline with time-based splits.
"""),
]

# ── 08 baselines ──────────────────────────────────────────────────────────────
NB08 = [
    md("""
# 08 · Baselines: how well can next year's H-2A workers be predicted?

**KDD step: data mining (first models).** Target: certified H-2A workers per county × crop year.
Every model is trained only on crop years up to an origin year *t* and predicts *t + 1*
(rolling origin, time-based; no random split):

| model | prediction for county *c* in year *t + 1* |
|---|---|
| persistence | workers in *t* (the naive baseline every model must beat) |
| mean3 | mean of workers in *t − 2 … t* |
| nnls | Σ β<sub>g</sub> × acres<sub>g</sub>(*t + 1*) / 1,000, β ≥ 0, fitted on all years ≤ *t* |
| nnls_recent | the same, fitted on year *t* only |

β<sub>g</sub> is the **revealed labor intensity** of crop group *g*: certified workers per 1,000
planted acres (H1). Target years 2019–2023 are backtest, 2024 is validation, 2025 is test; crop
year 2026 is truncated (FY2027 not loaded) and never scored.
Code: `src/h2a_exposure/models/baselines.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.models import baselines

scores = baselines.run(config)
print("splits:", config.models.train_end, "train end |", config.models.val_year, "validation |", config.models.test_year, "test")
common = scores[scores["rows"] == "common"]
common.pivot_table(index=["crop_year", "split"], columns="model", values="mae").round(1)
"""),
    md("""
MAE = mean absolute error in workers per county. All models are scored on the same counties
(those with FSA acres); persistence on all 83 counties is in `reports/models/backtest.csv`.
"""),
    code("""
cols = ["model", "n", "mae", "rmse", "mae_active_counties", "total_error_pct", "spearman"]
for y in (config.models.val_year, config.models.test_year):
    print(f"--- crop year {y} ({baselines.split_label(y, config)})")
    print(common[common["crop_year"] == y][cols].round(2).to_string(index=False))
"""),
    code("""
test = common[common["crop_year"] == config.models.test_year].set_index("model")
best = test["mae"].idxmin()
print(f"lowest test MAE: {best} ({test.loc[best, 'mae']:.1f}); persistence {test.loc['persistence', 'mae']:.1f}")
print("NNLS beats persistence on the test year:", bool(test.loc["nnls", "mae"] < test.loc["persistence", "mae"]))
"""),
    code("""
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(8, 3.8), facecolor="white")
ax.set_facecolor("white")
mae = common.pivot_table(index="crop_year", columns="model", values="mae")
colors = {"persistence": "#2E6F95", "mean3": "#8FB8D4", "nnls": "#C8553D", "nnls_recent": "#E8A87C"}
for m in mae.columns:
    ax.plot(mae.index, mae[m], marker="o", lw=2, color=colors[m], label=m)
ax.axvspan(config.models.val_year - 0.5, config.models.test_year + 0.5, color="#F2F2F2", zorder=0)
ax.set_xlabel(f"target crop year ({config.models.val_year} validation, {config.models.test_year} test shaded)")
ax.set_ylabel("MAE, workers per county")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, ncol=4, loc="upper left")
plt.tight_layout()
plt.show()
"""),
    md("""
## Revealed labor intensity (H1)

β per crop group, in certified workers per 1,000 planted acres, for each origin year.
"""),
    code("""
beta = pd.read_csv(config.paths.reports / "models" / "nnls_beta.csv")
beta[beta["fit"] == "all years <= origin"].pivot(index="feature", columns="origin", values="beta_per_1000_acres").round(1)
"""),
    code("""
b = beta[(beta["fit"] == "all years <= origin") & (beta["origin"] == max(config.models.backtest_origins))].set_index("feature")["beta_per_1000_acres"]
fv = [f for f in b.index if any(k in f for k in ("fruit", "veg"))]
print("fruit/veg groups with beta > 0:", [f for f in fv if b[f] > 0])
print("field crops and forage beta:", b[["fsa_field_crop_acres", "fsa_forage_pasture_acres"]].to_dict())
"""),
    md("""
## Where the acreage model misses most (test year)

The counties whose workers the acres explain worst are the candidates for the reliance gap (H2),
which Sprint 4 measures properly with leave-one-year-out residuals.
"""),
    code("""
pred = pd.read_parquet(config.paths.processed / "predictions_baselines.parquet")
t = pred[pred["crop_year"] == config.models.test_year].copy()
names = pd.read_parquet(config.paths.processed / "panel.parquet")[["county_fips", "county_key"]].drop_duplicates()
t = t.merge(names, on="county_fips")
t["nnls_residual"] = t["actual"] - t["nnls"]
t.nlargest(10, "nnls_residual")[["county_key", "actual", "persistence", "nnls", "nnls_residual"]].round(0)
"""),
    md("""
## Reading the results

The printed tables above are the result; the summary in `docs/agile/sprint_3_report.md` quotes
them. The acreage-only NNLS is a structural baseline, not the forecaster: it explains *why*
counties hire (H1), while persistence sets the bar for *how many next year*. Sprint 4 combines
both (hurdle model with lagged workers and acres) and must beat persistence on the test year.

Next: **09 · Wage-bill exposure inputs**.
"""),
]

# ── 09 exposure ───────────────────────────────────────────────────────────────
NB09 = [
    md("""
# 09 · Wage-bill exposure: hours from the data, rates from official documents

**KDD step: transformation → deployment (scenarios).** The question: how much would a county's
H-2A wage bill change under (A) the AEWR, (B) the 2026 OEWS Skill I / II rule, (C) B with
Michigan's minimum wage from 2027?

- **From the H-2A data (this notebook):** certified worker-hours per county in the base crop
  year, split by skill level (Skill I = fewer than 3 months of required experience), and the
  wage actually offered.
- **From official documents saved in `data/external/aewr/sources/` (BT-04, D43):** the rates.
  `scenarios.rate_sources` reads each rate out of the Federal Register notices, the DOL FLAG
  workbook and the Michigan statute (section 0) and writes `data/external/aewr/aewr_mi.csv`.
  No rate is typed into code or config. The AEWR rows are then checked against the wage offers
  in the data; the run stops if they disagree.

Wage bill under a scenario = Skill I hours × its floor + Skill II hours × its floor (D40,
PROVISIONAL). Code: `src/h2a_exposure/scenarios/`.
"""),
    code(SETUP),
    md("""
## 0. Where the rates come from

Every row below is read by code from the saved source file in `source_file` (SHA-256 kept).
The FLAG workbook for the October 2025 rule is cross-checked against the Federal Register table.
"""),
    code("""
from h2a_exposure.scenarios import exposure, inputs, rate_sources

src = rate_sources.run(config)
print(src[["effective_date", "end_date", "rate_type", "skill_level", "wage_usd", "aca_adjustment_usd", "source_file", "citation"]].to_string(index=False))
print()
print(pd.read_csv(config.paths.reports / "scenarios" / "rate_cross_checks.csv").to_string(index=False))
"""),
    code("""
rate_file = inputs.rate_path(config)
print("rate file:", rate_file, "| staged:", rate_file.exists())
try:
    exp = exposure.run(config)
except FileNotFoundError as e:
    exp = None
    print("STOPPED (expected until BT-04 is staged):", str(e).split(" It is")[0])
hours = pd.read_csv(config.paths.reports / "scenarios" / "exposure_hours.csv", dtype={"county_fips": str})
"""),
    md("## 1. Base-year hours by skill level"),
    code("""
yr = int(hours["crop_year"].iloc[0])
tot = hours[["hours_skill_i", "hours_skill_ii", "hours_skill_unknown"]].sum()
print(f"base crop year {yr}: {len(hours)} counties, {hours['workers_certified'].sum():,} certified workers, {tot.sum():,.0f} worker-hours")
print((tot / tot.sum()).round(3).rename("share of hours").to_string())
cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
assert hours["workers_certified"].sum() == cases.loc[cases["crop_year"] == yr, "workers_certified"].sum()
"""),
    code("""
names = pd.read_parquet(config.paths.processed / "panel.parquet")[["county_fips", "county_key"]].drop_duplicates()
h = hours.merge(names, on="county_fips")
h["skill_i_share"] = h["hours_skill_i"] / (h["hours_skill_i"] + h["hours_skill_ii"])
h["offered_wage_per_hour"] = h["bill_offered"] / (h["hours_skill_i"] + h["hours_skill_ii"])
h.nlargest(15, "workers_certified")[["county_key", "workers_certified", "hours_skill_i", "hours_skill_ii", "skill_i_share", "offered_wage_per_hour"]].round(2)
"""),
    md("""
## 2. The wage offers the AEWR check will use

Most frequent hourly wage offered by Michigan certified cases, by fiscal year. When the BT-04
file is staged, each AEWR row must equal the mode of the cases that start while it is in force.
"""),
    code("""
w = cases.dropna(subset=["wage_hourly"]).assign(w=lambda d: d["wage_hourly"].astype(float).round(2))
mode = w.groupby("fiscal_year").agg(cases=("w", "size"), modal_offer=("w", lambda s: s.mode().iloc[0]))
mode["cases_at_mode_share"] = w.groupby("fiscal_year").apply(lambda d: (d["w"] == d["w"].mode().iloc[0]).mean()).round(3)
mode
"""),
    md("""
## 3. AEWR check against the data

Each AEWR row of the rates file vs the wage offers of Michigan certified cases that start while
it is in force. `match` must be True for every tested period, or the run stops.
"""),
    code("""
assert exp is not None, "rates file not staged (BT-04)"
chk = pd.read_csv(config.paths.reports / "scenarios" / "aewr_vs_wage_offers.csv")
assert chk.loc[chk["tested"], "match"].all()
chk
"""),
    md("""
## 3b. OEWS rates against offers filed under the new rule (FY2026)

The wage offer is fixed when the job order is filed, so each OEWS row is compared with the
offers of Michigan certified cases **filed** (`received_date`) while it is in force, by skill
level. `cases_at_aca_adjusted_share` is the share offering the rate minus the H-2A housing
adjustment (Q14). Periods with fewer than 20 filed cases are shown but not tested.
"""),
    code("""
oews = pd.read_csv(config.paths.reports / "scenarios" / "oews_vs_wage_offers.csv")
assert oews.loc[oews["tested"], "match"].all()
oews
"""),
    md("## 4. Scenario floors and wage bills (base crop year)"),
    code("""
print(pd.read_csv(config.paths.reports / "scenarios" / "scenario_rates.csv")[["scenario", "skill_level", "floor_usd", "from"]].to_string(index=False))
e = exp.merge(names, on="county_fips")
tot = e[["bill_offered", "bill_A", "bill_B", "bill_C"]].sum()
print()
print("state total, $M:", (tot / 1e6).round(2).to_dict())
print(f"B vs A: {tot['bill_B'] - tot['bill_A']:,.0f} $ ({(tot['bill_B'] / tot['bill_A'] - 1):.1%}); "
      f"C vs A: {tot['bill_C'] - tot['bill_A']:,.0f} $ ({(tot['bill_C'] / tot['bill_A'] - 1):.1%})")
"""),
    md("""
## 5. Exposure ranking

Counties ranked by the change in their H-2A wage bill under C vs A, as a share of their NASS
hired-labor expense (the Census-year value mapped to the base crop year). The dollar change and
the percent change are shown too; counties without NASS hired-labor expense have NaN share.
"""),
    code("""
cols = ["county_key", "workers_certified", "bill_A", "bill_B", "bill_C", "change_B_vs_A_pct", "change_C_vs_A", "change_C_vs_A_pct", "change_C_vs_A_share_of_labor_expense"]
rank = e.sort_values("change_C_vs_A_share_of_labor_expense")[cols]
print("counties:", len(rank), "| with NASS labor expense:", rank["change_C_vs_A_share_of_labor_expense"].notna().sum())
rank.head(15).round(3)
"""),
]

# ── 11 reliance gap ───────────────────────────────────────────────────────────
NB11 = [
    md("""
# 11 · Reliance gap: counties that use more H-2A labor than their crops explain (H2)

**KDD step: data mining → interpretation.** What the crops explain is estimated from crop
structure only: no lagged workers, no labor columns. Complete crop years only (2016–2025), FSA counties.

- **nnls_loyo:** workers ~ planted acres by crop group, non-negative slopes, leave one year out.
- **gbm_loco:** gradient boosting on acres + NASS crop-sales Census values + crop year,
  leave one county out (a flexible model would recognise a county from its own other years).

Each year's predictions are scaled to that year's state total, so the residual is the county's
departure from its crop-implied share, not the statewide growth. A county has a **persistent
gap** if its residual is positive in at least 7 of the complete years and a one-sided sign test gives
p < 0.05. The sign test treats years as independent, which they are not, so its p-values are
optimistic: use it as a screen. Code: `src/h2a_exposure/models/gap.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.models import gap

g = gap.run(config)
print(g.groupby("model").agg(counties=("county_fips", "size"), persistent_gap=("persistent_gap", "sum")))
"""),
    md("## 1. Ranking by mean residual (workers per year above the crop-implied share)"),
    code("""
cols = ["rank", "county_key", "workers_total", "predicted_total", "mean_residual", "gap_ratio", "years_positive", "sign_test_p", "persistent_gap"]
for m in ["nnls_loyo", "gbm_loco"]:
    print(f"--- {m}")
    print(g[g["model"] == m].head(15)[cols].round(3).to_string(index=False))
"""),
    md("## 2. Do the two models agree?"),
    code("""
w = g.pivot(index="county_key", columns="model", values="mean_residual")
print("Spearman rank correlation of mean residual:", round(w.corr(method="spearman").iloc[0, 1], 3))
p = g[g["persistent_gap"]].groupby("model")["county_key"].apply(set)
both = sorted(p["nnls_loyo"] & p["gbm_loco"])
print("persistent gap in both models:", both)
print("only nnls_loyo:", sorted(p["nnls_loyo"] - p["gbm_loco"]))
print("only gbm_loco:", sorted(p["gbm_loco"] - p["nnls_loyo"]))
"""),
    code("""
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(6.5, 5), facecolor="white")
ax.set_facecolor("white")
pg = g.pivot(index="county_key", columns="model", values="persistent_gap")
col = ["#C8553D" if a and b else ("#E8A87C" if a or b else "#B8C4CC") for a, b in zip(pg["nnls_loyo"], pg["gbm_loco"])]
ax.scatter(w["nnls_loyo"], w["gbm_loco"], c=col, s=30)
for k in w.index[(w.abs() > 100).any(axis=1)]:
    ax.annotate(k.title(), (w.loc[k, "nnls_loyo"], w.loc[k, "gbm_loco"]), fontsize=7, xytext=(3, 3), textcoords="offset points")
ax.axhline(0, color="#999", lw=0.8)
ax.axvline(0, color="#999", lw=0.8)
ax.set_xlabel("mean residual, nnls_loyo (workers/year)")
ax.set_ylabel("mean residual, gbm_loco (workers/year)")
ax.set_title("Reliance gap: dark = persistent in both models", fontsize=10, loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
"""),
    md("## 3. Residuals by year for the counties with a persistent gap in both models"),
    code("""
r = pd.read_csv(config.paths.reports / "models" / "gap_residuals.csv", dtype={"county_fips": str})
r[r["county_key"].isin(both) & (r["model"] == "nnls_loyo")].pivot(index="county_key", columns="crop_year", values="residual").round(0)
"""),
]

# ── 10 hurdle ─────────────────────────────────────────────────────────────────
NB10 = [
    md("""
# 10 · Hurdle models: can next season be forecast better than persistence?

**KDD step: data mining → evaluation.** Same design as notebook 08: fit on crop years ≤ *t*,
predict *t + 1*; validation 2024, test 2025; every model scored on the same 81 FSA counties.

| model | prediction |
|---|---|
| persistence | workers in *t* (the bar to beat) |
| hurdle_glm | P(workers > 0) from a logistic regression × E[workers \\| > 0] from a log-linear regression |
| hurdle_gbm | the same two parts with gradient boosting (Poisson loss for the amount) |
| tweedie_glm | one-part Tweedie GLM with log link |
| delta_gbm | persistence + a gradient-boosting correction learned on the change from last year |

Features: lagged workers (from the target of earlier years), FSA planted acres of the target
year ("given what a county plants") and, for the GBMs, NASS Census values. Nothing is imputed:
the GBMs take NaN as is, the GLMs use only fully observed columns.
Code: `src/h2a_exposure/models/hurdle.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.models import hurdle

scores = hurdle.run(config)
scores.pivot_table(index=["crop_year", "split"], columns="model", values="mae").round(1)
"""),
    md("""
## 1. Validation and test

Model choice is made on the validation year only; the test year is reported once.
"""),
    code("""
cols = ["model", "n", "mae", "rmse", "mae_active_counties", "total_error_pct", "spearman"]
for y in (config.models.val_year, config.models.test_year):
    print(f"--- crop year {y}")
    print(scores[scores["crop_year"] == y][cols].round(2).to_string(index=False))
val = scores[scores["crop_year"] == config.models.val_year].set_index("model")["mae"]
chosen = val.drop("persistence").idxmin()
test = scores[scores["crop_year"] == config.models.test_year].set_index("model")["mae"]
print()
print(f"best model on validation (excluding persistence): {chosen} ({val[chosen]:.1f} vs persistence {val['persistence']:.1f})")
print(f"its test MAE: {test[chosen]:.1f} vs persistence {test['persistence']:.1f}")
print("beats persistence on validation:", bool(val[chosen] < val["persistence"]), "| on test:", bool(test[chosen] < test["persistence"]))
"""),
    md("""
## 2. Where the models help: backtest years where some model beats persistence
"""),
    code("""
mae = scores.pivot_table(index="crop_year", columns="model", values="mae")
better = mae[hurdle.MODELS].lt(mae["persistence"], axis=0)
print(better.to_string())
tot = scores.pivot_table(index="crop_year", columns="model", values="total_actual").iloc[:, 0]
print()
print("state total of certified workers in the scored counties:")
print(tot.astype(int).to_string())
"""),
    code("""
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(8, 3.8), facecolor="white")
ax.set_facecolor("white")
colors = {"persistence": "#2E6F95", "hurdle_glm": "#8FB8D4", "hurdle_gbm": "#C8553D", "tweedie_glm": "#E8A87C", "delta_gbm": "#6A994E"}
for m in mae.columns:
    ax.plot(mae.index, mae[m], marker="o", lw=2.5 if m == "persistence" else 1.5, color=colors[m], label=m)
ax.axvspan(config.models.val_year - 0.5, config.models.test_year + 0.5, color="#F2F2F2", zorder=0)
ax.set_xlabel(f"target crop year ({config.models.val_year} validation, {config.models.test_year} test shaded)")
ax.set_ylabel("MAE, workers per county")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=8)
plt.tight_layout()
"""),
    md("""
## 2b. The any-use stage: does a county use H-2A at all next season?

ROC-AUC, PR-AUC and F1 (probability ≥ 0.5) of the two hurdle classifiers, next to the naive
classifier "used H-2A last year".
"""),
    code("""
clf = pd.read_csv(config.paths.reports / "models" / "hurdle_classifier.csv")
clf[clf["crop_year"] >= config.models.val_year].round(3)
"""),
    code("""
clf.pivot_table(index="crop_year", columns="classifier", values="f1").round(3)
"""),
    md("""
## 3. Permutation importance (hurdle_gbm, test year)

hurdle_gbm fitted on crop years ≤ 2024 and scored on 2025; each feature is shuffled across
counties and the rise in MAE is recorded (mean and SD over repeats).
"""),
    code("""
imp = pd.read_csv(config.paths.reports / "models" / "hurdle_importance.csv")
print("base MAE:", imp["base_mae"].iloc[0], "| counties:", imp["n"].iloc[0], "| repeats:", config.models.hurdle.permutation_repeats)
imp[["feature", "mae_increase_mean", "mae_increase_sd"]].round(2)
"""),
    md("""
## 4. County forecast for crop year 2026 (origin 2025) and the H3 check

Crop year 2026 is truncated (FY2027 not loaded; historically 0.4–4.2% of a crop year arrives in
the next fiscal year), and its FSA acres come from the 2026-08-01 snapshot, which understates
final fruit and vegetable acres (`reports/features/fsa_snapshot_timing.csv`). So 2026 is not a
test year. Persistence is the recommended forecast (section 1); the models are shown next to it,
and the observed (partial) 2026 count is shown for the descriptive H3 check: is crop year 2026,
the first season under the new wage rule, above the forecast?
"""),
    code("""
pred = pd.read_parquet(config.paths.processed / "predictions_hurdle.parquet")
fc = pred[pred["origin"] == config.models.hurdle.forecast_origin]
names = pd.read_parquet(config.paths.processed / "panel.parquet")[["county_fips", "county_key"]].drop_duplicates()
fc = fc.merge(names, on="county_fips")
print("split label:", fc["split"].iloc[0])
print("state totals:", fc[["persistence", *hurdle.MODELS]].sum().round(0).to_dict())
fc.nlargest(15, "persistence")[["county_key", "persistence", *hurdle.MODELS, "actual"]].round(0)
"""),
    md("""
### H3 (descriptive): crop year 2026 against the forecast

The observed 2026 count is a lower bound (FY2027 not loaded). The upper bound adds the largest
share of a crop year that ever arrived in the next fiscal year's file (computed below from the
case table). H3 is supported if even the lower bound is above the forecast.
"""),
    code("""
cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
t = cases.groupby(["crop_year", "fiscal_year"])["workers_certified"].sum().unstack(fill_value=0)
late = pd.Series({y: t.loc[y, y + 1] / t.loc[y].sum() for y in t.index if y + 1 in t.columns and y < 2026}, name="share_in_next_fy")
print("share of a crop year's workers found in the next fiscal year's file:")
print(late.round(3).to_string())
fcc = fc.dropna(subset=hurdle.MODELS)  # same counties for every model (FSA acres present)
print("counties compared:", len(fcc), "of", len(fc), "| their share of observed 2026 workers:", round(fcc["actual"].sum() / fc["actual"].sum(), 4))
obs = fcc["actual"].sum()
hi = obs / (1 - late.max())
print()
print(f"crop year 2026 observed (FY2026 file): {obs:,.0f}; with the largest historical late share: {hi:,.0f}")
for m in ["persistence", *hurdle.MODELS]:
    f = fcc[m].sum()
    print(f"{m:12s} forecast {f:8,.0f}  observed/forecast {obs / f:5.3f}  (upper {hi / f:5.3f})")
"""),
]

# ── 12 archetypes and maps ────────────────────────────────────────────────────
NB12 = [
    md("""
# 12 · County archetypes, maps and figures (E8-1, E6-1)

**KDD step: data mining (unsupervised) → interpretation.** Which kinds of Michigan county are
there, in terms of what they plant, how much H-2A labor they use and how far that use exceeds
what their crops explain? And where are the workers, the reliance gaps and the wage-bill
changes on the map?

- **Unit:** the 81 counties with FSA acres (Crawford and Keweenaw are not clustered: their crop
  mix is unobserved, and nothing is imputed).
- **Features** (means over the last three complete crop years): share of planted acres in each
  crop group, log(1 + fruit & vegetable acres), log(1 + certified H-2A workers), and
  asinh(reliance gap) from notebook 11. All standardised.
- **Methods:** k-means (50 starts) and Ward hierarchical clustering for k = 2..8. k is the best
  mean silhouette for k ≥ 3 (k = 2 only splits H-2A from non-H-2A counties); k-means and Ward are
  compared with the adjusted Rand index (ARI). Archetype names are generated from the centroid
  z-scores, not typed after looking at the result.
- **Exposure is described, not clustered:** a county with no H-2A hours has no percent change.
- **Boundaries:** Census cartographic county file 2023 (BT-05), checked in code against the
  83-county spine.

Code: `src/h2a_exposure/geo/boundaries.py`, `cluster/archetypes.py`, `viz/figures.py`.
"""),
    code(SETUP),
    code("""
from h2a_exposure.geo import boundaries

boundaries.run(config)[["check", "value", "expected", "ok"]]
"""),
    md("## 1. Choosing k"),
    code("""
from h2a_exposure.cluster import archetypes

res = archetypes.run(config)
sel = res["k_selection"]
print("window:", archetypes.window(config), "| counties clustered:", len(res["features"]))
sel.round(3)
"""),
    md("""
The silhouette measures how much closer each county is to its own archetype than to the next
one (1 = perfectly separated, 0 = on the boundary). Values around 0.3 mean the archetypes are
real but overlapping: counties lie on a continuum, and the archetypes summarise it. The ARI
shows whether k-means and Ward find the same grouping (1 = identical).
"""),
    md("## 2. Archetype centroids (z-scores) and profile"),
    code("""
res["centroids"].set_index(["archetype", "name"]).round(2)
"""),
    code("""
prof = res["profile"]
show = ["archetype", "name", "counties", "largest_counties", "share_of_state_h2a", "counties_using_h2a",
        "fruit_veg_share_of_acres", "workers_per_1000_fruit_veg_acres", "persistent_gap_counties",
        "bill_change_C_vs_A_musd", "bill_change_C_vs_A_pct", "skill_i_share_of_hours"]
prof[show].round(3)
"""),
    code("""
f = res["features"]
low = f.sort_values("silhouette").head(8)[["county_key", "archetype", "archetype_name", "silhouette", "ward_cluster"]]
print("counties that fit their archetype least (lowest silhouette):")
print(low.round(3).to_string(index=False))
ct = pd.crosstab(f["archetype"], f["ward_cluster"], rownames=["k-means archetype"], colnames=["Ward cluster"])
ct
"""),
    md("## 3. Figures (white background, from the pipeline outputs)"),
    code("""
from IPython.display import Image, display
from h2a_exposure.viz import figures

for path in figures.run(config):
    print(path.name)
    display(Image(filename=str(path), width=760))
"""),
    md("""
**Reading the figures.**
- Figure 1: the trend; the last crop year is partial (the next fiscal year's file is not out).
- Figure 2: acres and workers rise together (H1), but counties at the same acreage differ by an
  order of magnitude in H-2A use; the red points are the persistent reliance-gap counties (H2).
- Figures 3–5: the workers, the reliance gap and the wage-bill change on the map.
- Figure 6: one panel per archetype (small multiples), because a five-colour map cannot be read
  by colour-vision-deficient readers.

Next: the report (`uv run python -m h2a_exposure.report.build`).
"""),
]


NOTEBOOKS = {
    "01_data_ingestion.ipynb": NB01,
    "02_h2a_preprocessing.ipynb": NB02,
    "03_worksite_geocoding.ipynb": NB03,
    "04_county_year_target_and_joins.ipynb": NB04,
    "05_crop_and_farm_features.ipynb": NB05,
    "06_h2a_addenda_features.ipynb": NB06,
    "07_panel_join_and_hypotheses.ipynb": NB07,
    "08_baselines_backtest.ipynb": NB08,
    "09_wage_bill_exposure.ipynb": NB09,
    "10_hurdle_forecast.ipynb": NB10,
    "11_reliance_gap.ipynb": NB11,
    "12_archetypes_and_maps.ipynb": NB12,
}


def build(name: str, cells: list[nbformat.NotebookNode]) -> Path:
    nb = nbformat.v4.new_notebook()
    nb.cells = cells
    nb.metadata["kernelspec"] = {
        "name": "python3",
        "display_name": "Python 3",
        "language": "python",
    }
    nb.metadata["keep_output"] = True  # nbstripout leaves outputs in place: they are the evidence
    NotebookClient(
        nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}
    ).execute()
    path = HERE / name
    nbformat.write(nb, path)
    return path


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    for name, cells in NOTEBOOKS.items():
        if name.startswith(only):
            print("executed", build(name, cells))
