# data/external/

Third-party reference files that are not part of the Drive mirror. Each one is read through a
path in `configs/default.yaml` and **checked against the project data in the same run** before
it is used (CLAUDE.md: any external lookup must be validated against the data).

| Folder | What | Used by | Check against the data |
|---|---|---|---|
| `aewr/` | Michigan wage rates: AEWR 2016–2025, OEWS Skill I/II 2025–26, MI minimum wage; `sources/` holds the official documents | `scenarios/rate_sources.py`, `scenarios/exposure.py` | each AEWR / OEWS row = the modal hourly offer of MI certified cases in force (D43, D48) |
| `boundaries/` | Census cartographic county boundaries 2023 | `geo/boundaries.py`, `viz/figures.py` | Michigan FIPS = the 83 spine counties (D51) |
| `zip_county/` | Census ZCTA → county relationship file (BT-07, optional) | `geo/geocode.py` | agreement with the county text in the cases |
| `qcew/` | reserved (not used) | — | — |

Contents are git-ignored; this README is tracked.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`aewr/`](aewr/README.md), [`boundaries/`](boundaries/README.md), [`qcew/`](qcew/README.md), [`zip_county/`](zip_county/README.md)
<!-- END GENERATED -->
