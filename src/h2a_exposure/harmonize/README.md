# harmonize/

Pre-processing of the H-2A disclosures: the field map across eras (`fields.py`), the Michigan
worksite + certified filter and one master row per case (`h2a.py`), the county × crop-year
target on the spine (`county_year.py`) and Addendum B Housing features (`housing.py`).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Harmonized, Michigan-only H-2A tables (Sprint 1). | — |
| `county_year.py` | S1-4: H-2A county x crop-year table on the full spine (83 counties x crop years). | `uv run python -m h2a_exposure.harmonize.county_year` → data/interim/h2a/h2a_county_year.parquet (+ .meta.json), reports/harmonize/h2a_county_year_summary.csv |
| `fields.py` | Canonical H-2A field names from configs/field_map.csv (per era: FY2016-18, FY2019, FY2020+). | — |
| `h2a.py` | S1-2: harmonized Michigan H-2A case table, one row per certified case (FY2016-FY2025). | `uv run python -m h2a_exposure.harmonize.h2a` → data/interim/h2a/h2a_mi_cases.parquet (+ .meta.json sidecar) reports/harmonize/h2a_mi_cases_waterfall.csv |
| `housing.py` | S1-6: Addendum B Housing (FY2020+) for Michigan certified cases -> county x crop-year features. | `uv run python -m h2a_exposure.harmonize.housing` → data/interim/h2a/h2a_housing_county_year.parquet, reports/harmonize/ h2a_housing_waterfall.csv, h2a_housing_profile.csv |
<!-- END GENERATED -->
