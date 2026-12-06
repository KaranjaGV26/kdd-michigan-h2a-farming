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

1. **US DOL OFLC H-2A disclosure files**, FY2016–FY2025: main file, Addendum A (crops and
   wages, FY2020+), Addendum B Employment (extra worksites) and Addendum B Housing.
2. **USDA FSA crop acreage**, crop years 2016–2025 (one final snapshot per year).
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
late = cases[cases["fiscal_year"] >= 2020]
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
The 2026 rates in the config (`skill_i_base_2026` and the others) **cannot** be checked
with these data: FY2026 is not loaded (deferred). They are not used anywhere yet.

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
crop year: 83 counties × 10 crop years (2016–2025) = **830 rows** (the spine).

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
ax.text(len(by_year) - 1, by_year["certified_workers"].iloc[-1], "partial\\n(FY2026 not loaded)", ha="center", va="bottom", fontsize=8)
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

- 830-row spine with no duplicates; certified workers conserved from the case table to the panel.
- The last crop year (2025) is flagged as truncated and must not be read as a decline.
- Housing features join one-to-one and are NaN before FY2020.

Next (Sprint 2): **05 · FSA and NASS features** and **06 · the full panel join**; then the
models (Sprints 3–4). Slides come only after these notebooks are reviewed.
"""),
]

NOTEBOOKS = {
    "01_data_ingestion.ipynb": NB01,
    "02_h2a_preprocessing.ipynb": NB02,
    "03_worksite_geocoding.ipynb": NB03,
    "04_county_year_target_and_joins.ipynb": NB04,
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
