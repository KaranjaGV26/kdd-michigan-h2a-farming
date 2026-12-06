# geo/

Geography: county name/FIPS crosswalk (`county.py`), the worksite geocoding cascade county
text → ZIP → unique city (`geocode.py`), and the county boundaries for maps, validated against
the spine (`boundaries.py`). County names never join: everything joins on `county_fips`.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Geography: Michigan county dimension and FIPS lookups. | — |
| `boundaries.py` | BT-05: Michigan county boundaries, validated against the panel spine. | `uv run python -m h2a_exposure.geo.boundaries` → reports/geo/boundaries_check.csv |
| `county.py` | Michigan county dimension and name/ZIP -> FIPS lookups (county names are never join keys). | — |
| `geocode.py` | S1-3: worksite county for each Michigan H-2A case (text -> ZIP -> city cascade). | `uv run python -m h2a_exposure.geo.geocode` → data/interim/h2a/h2a_mi_cases_geo.parquet (+ .meta.json) reports/harmonize/geo_method_counts.csv, geo_conflicts.csv, geo_conflicts_for_geocoder.csv (BT-08 batch input: FY2020+ cases with a street address) |
<!-- END GENERATED -->
