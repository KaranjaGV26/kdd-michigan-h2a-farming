# panel/

The join (`spine.py`): the 83 counties × crop years spine, and a validated one-to-one left join
of every source on `county_fips` + `crop_year`. Asserts: row count = spine, unique keys, FIPS
format, certified workers conserved.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | The county x crop-year panel (Sprint 2). | — |
| `spine.py` | S2-4 / S2-6: the county x crop-year panel (83 counties x crop years 2016-2025). | `uv run python -m h2a_exposure.panel.spine` → data/processed/panel.parquet (+ .meta.json), data/processed/panel.csv (the same table as text, for viewing; read it back with `read_panel_csv`), reports/panel/join_diagnostics.csv, reports/panel/panel_waterfall.csv, reports/panel/panel_columns.csv |
<!-- END GENERATED -->
