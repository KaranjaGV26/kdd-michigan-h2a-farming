# data/processed/

Final modelling tables (git-ignored, rebuilt by the pipeline):

- `panel.parquet`: one row per county × crop year (83 × crop years), every source joined
  one-to-one on `county_fips` + `crop_year` (`panel/spine.py`); column sources and missing
  shares in `reports/panel/panel_columns.csv`.
- `panel.csv`: the same table as text, for viewing. Read it back with
  `panel.spine.read_panel_csv` (dtypes from `panel_columns.csv`); notebook 07 does this.
- `predictions*.parquet`: backtest and forecast predictions of the baselines and hurdle models.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `panel.csv` | 913 rows × 82 cols: `county_fips`, `county_key`, `asd_code`, `asd_desc`, `crop_year`, `cases`, `workers_certified`, `workers_requested`, `worker_hours`, `worker_hours_missing_cases`, `flag_workers`, `geo_conflict_cases` … | — | — |
| `panel.parquet` | 172.9 kB | — | `cluster.archetypes`, `geo.boundaries`, `models.baselines`, `models.gap`, `models.hurdle`, `report.build`, `report.slides`, `scenarios.exposure`, `viz.figures` |
| `panel.parquet.meta.json` | 0.9 kB | — | — |
| `predictions_baselines.parquet` | 21.0 kB | — | — |
| `predictions_baselines.parquet.meta.json` | 0.6 kB | — | — |
| `predictions_hurdle.parquet` | 33.7 kB | — | `report.build`, `report.slides` |
| `predictions_hurdle.parquet.meta.json` | 0.5 kB | — | — |
<!-- END GENERATED -->
