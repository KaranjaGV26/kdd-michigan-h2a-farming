# notebooks/

The lifecycle notebooks are the evidence for every number in the project. They run on the
attached data in `data/raw/` through the project package and **keep their outputs in git**
(notebook metadata `keep_output: true`, which the nbstripout hook respects).

| Notebook | KDD step | What it shows |
|---|---|---|
| `01_data_ingestion.ipynb` | selection | manifest, SHA-256 check, H-2A / FSA / NASS row counts vs anchors, county dimension |
| `02_h2a_preprocessing.ipynb` | preprocessing | field map per era, MI → certified → one row per case waterfall, derived columns, missing values, crop vs fiscal year, wage check |
| `03_worksite_geocoding.ipynb` | preprocessing | county text → ZIP → city cascade, validation of the external ZIP/city lookup, conflicts |
| `04_county_year_target_and_joins.ipynb` | transformation / integration | 830-row spine, worker conservation, statewide trend, top counties, Addendum B Housing join |
| `05_crop_and_farm_features.ipynb` | transformation | FSA crop-group acres (Q9 rule, missing counties), NASS Census features and suppression |
| `06_h2a_addenda_features.ipynb` | transformation | Addendum A crop shares and match rate, Addendum B listed workers vs requested, allocation conservation |
| `07_panel_join_and_hypotheses.ipynb` | integration, EDA | 830-row panel from DOL + FSA + NASS, join diagnostics, H1 correlations and scatter, H2 descriptive gap |
| `08_baselines_backtest.ipynb` | mining | persistence / mean3 / NNLS rolling-origin backtest, revealed intensity β per crop group, largest NNLS misses |
| `09_wage_bill_exposure.ipynb` | scenarios | base-year hours by county and skill level, modal wage offers per year, A/B/C wage bill once BT-04 is staged |
| 10+ (Sprint 4) | mining | hurdle model, reliance gap (planned) |
| `13_join_walkthrough.ipynb` | selection → integration | companion to 07: each source table at its native grain → county × crop year, EDA profile per table, feature roles, key checks, the left joins one step at a time, then the loaded panel (dimensions, features per source, missing values, feature correlations) |

## Run

```bash
uv run python notebooks/build_notebooks.py        # write and execute all, top to bottom
uv run python notebooks/build_notebooks.py 03     # only notebooks whose name starts with 03
uv run jupyter lab --notebook-dir=notebooks       # open them interactively
```

The notebooks are generated from `build_notebooks.py`, so edit the cells there and rebuild.
Each notebook asserts its anchors and invariants and stops on the first failure.

## Rules

1. Import from the package; do not copy functions into cells.
2. Parameters come from `configs/default.yaml`; no absolute paths in cells.
3. No hand-typed results, web-sourced figures or synthetic data. A claim in a markdown cell must
   be backed by an output in the same notebook.
4. Do not display street addresses or other personal fields; show aggregates.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`eda/`](eda/README.md), [`legacy/`](legacy/README.md)

| Module | What it does | Run / outputs |
|---|---|---|
| `build_notebooks.py` | Write and execute the lifecycle notebooks (outputs are kept: they are the evidence). | — |

| File | Description | Written by | Used by |
|---|---|---|---|
| `01_data_ingestion.ipynb` | 01 · Data ingestion | `notebooks/build_notebooks.py` | — |
| `02_h2a_preprocessing.ipynb` | 02 · H-2A preprocessing: one row per certified Michigan case | `notebooks/build_notebooks.py` | — |
| `03_worksite_geocoding.ipynb` | 03 · Worksite geocoding: a county for every case | `notebooks/build_notebooks.py` | — |
| `04_county_year_target_and_joins.ipynb` | 04 · County × crop-year target table and the first joins | `notebooks/build_notebooks.py` | — |
| `05_crop_and_farm_features.ipynb` | 05 · Crop and farm features: USDA FSA acreage and NASS Census | `notebooks/build_notebooks.py` | — |
| `06_h2a_addenda_features.ipynb` | 06 · H-2A addenda features (FY2020+) | `notebooks/build_notebooks.py` | — |
| `07_panel_join_and_hypotheses.ipynb` | 07 · The panel: three datasets joined, and a first look at H1 and H2 | `notebooks/build_notebooks.py` | — |
| `08_baselines_backtest.ipynb` | 08 · Baselines: how well can next year's H-2A workers be predicted? | `notebooks/build_notebooks.py` | — |
| `09_wage_bill_exposure.ipynb` | 09 · Wage-bill exposure: hours from the data, rates from official documents | `notebooks/build_notebooks.py` | — |
| `10_hurdle_forecast.ipynb` | 10 · Hurdle models: can next season be forecast better than persistence? | `notebooks/build_notebooks.py` | — |
| `11_reliance_gap.ipynb` | 11 · Reliance gap: counties that use more H-2A labor than their crops explain (H2) | `notebooks/build_notebooks.py` | — |
| `12_archetypes_and_maps.ipynb` | 12 · County archetypes, maps and figures (E8-1, E6-1) | `notebooks/build_notebooks.py` | — |
| `13_join_walkthrough.ipynb` | 13 · The join, cell by cell: how each table was considered and joined | `notebooks/build_notebooks.py` | — |
<!-- END GENERATED -->
