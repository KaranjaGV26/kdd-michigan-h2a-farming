# discovery/

Sprint 0 profiling of the raw files (no modelling): catalog, H-2A column profiles per era,
FSA and NASS profiles (including the proposed FSA crop-group map), anchor counts and the
feasibility matrix. Outputs go to `reports/discovery/`.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Sprint 0 discovery: catalog, schema/profile reports and anchor checks (read-only). | — |
| `anchors.py` | S0-4/S0-5 anchors: reproduce the team-verified counts (expected / observed / pass). | `uv run python -m h2a_exposure.discovery.anchors` |
| `catalog.py` | S0-3: file catalog. One row per raw file plus one row per required input that is missing. | `uv run python -m h2a_exposure.discovery.catalog` |
| `feasibility.py` | S0-8 evidence: panel window sizes, active counties, worker-hours unit check, job titles. | `uv run python -m h2a_exposure.discovery.feasibility` |
| `fsa_profile.py` | S0-5: FSA crop acreage profile for Michigan, snapshot proof, proposed crop-group map. | `uv run python -m h2a_exposure.discovery.fsa_profile` → reports/discovery/fsa_snapshot_cumulative_2019.csv MI rows/acres per staged 2019 snapshot reports/discovery/fsa_mi_year_summary.csv rows, FIPS validity, acres per final file reports/discovery/fsa_mi_crop_values.csv crop x type x use x irrigation with acres reports/discovery/fsa_mi_grazing_double_use.csv scale of the grazing dual-use double count reports/discovery/fsa_mi_profile.md narrative configs/fsa_crop_group_map.csv PROPOSED map (status=proposed; review it) |
| `h2a_profile.py` | S0-4: H-2A schema presence and Michigan profile (read-only discovery; no modelling). | `uv run python -m h2a_exposure.discovery.h2a_profile` |
| `nass_profile.py` | S0-6: NASS inventory and feature candidates (exact short_desc, coverage, suppression). | `uv run python -m h2a_exposure.discovery.nass_profile` |
<!-- END GENERATED -->
