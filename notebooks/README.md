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
