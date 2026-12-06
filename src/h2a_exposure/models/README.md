# models/

Supervised models, time-based splits only: persistence / mean3 / NNLS baselines
(`baselines.py`), hurdle and Tweedie models with classifier metrics and permutation importance
(`hurdle.py`), and the crop-only reliance-gap models (`gap.py`). Every model is compared with
persistence on the same counties.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Baselines and models (Sprints 3-4). | — |
| `baselines.py` | S3-1 / S3-2: naive baselines, NNLS revealed labor intensity and the rolling-origin backtest. | `uv run python -m h2a_exposure.models.baselines` → reports/models/backtest.csv, nnls_beta.csv, data/processed/predictions_baselines.parquet |
| `gap.py` | S4-2: reliance gap: which counties use more H-2A labor than their crops explain (H2). | `uv run python -m h2a_exposure.models.gap` → reports/models/gap_residuals.csv (county x year), reliance_gap.csv (county ranking) |
| `hurdle.py` | S4-1 / S4-3: hurdle models for next season's certified H-2A workers, and permutation importance. | `uv run python -m h2a_exposure.models.hurdle` → reports/models/hurdle_backtest.csv, hurdle_importance.csv, hurdle_classifier.csv, data/processed/predictions_hurdle.parquet (includes the forecast_origin forecast) |
<!-- END GENERATED -->
