# data/interim/

Intermediate tables written by the pipeline (git-ignored, rebuilt by
`uv run python -m h2a_exposure.run_all`). Nothing here is edited by hand.

- `raw_cache/`: every Excel file read once (calamine, all cells as text) and cached as parquet
  (`ingest/excel.py`, `ingest/raw.py`).
- `h2a/`: harmonized Michigan certified cases (`h2a_mi_cases.parquet`), the same with the
  worksite county (`h2a_mi_cases_geo.parquet`), housing and addenda tables.
- `features/`, `fsa/`, `nass/`: county × crop-year feature tables before the panel join.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`features/`](features/README.md), [`h2a/`](h2a/README.md)
<!-- END GENERATED -->
