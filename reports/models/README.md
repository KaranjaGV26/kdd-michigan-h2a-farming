# reports/models/

Model evaluation (Sprints 3–4): rolling-origin backtest of the baselines and hurdle models,
any-use classifier metrics, permutation importance, NNLS intensities (H1) and the reliance
gap (H2). Written by `h2a_exposure.models.*`; shown in notebooks 08, 10, 11.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `backtest.csv` | 35 rows × 12 cols: `origin`, `crop_year`, `split`, `model`, `rows`, `n`, `mae`, `rmse`, `mae_active_counties`, `total_actual`, `total_error_pct`, `spearman` | `models.baselines`, `models.hurdle` | `report.build`, `report.slides`, `viz.figures` |
| `gap_residuals.csv` | 1,626 rows × 8 cols: `county_fips`, `county_key`, `crop_year`, `model`, `actual`, `predicted_raw`, `predicted`, `residual` | `models.gap` | — |
| `hurdle_backtest.csv` | 35 rows × 11 cols: `origin`, `crop_year`, `split`, `model`, `n`, `mae`, `rmse`, `mae_active_counties`, `total_actual`, `total_error_pct`, `spearman` | `models.hurdle` | `report.build`, `report.slides`, `viz.figures` |
| `hurdle_classifier.csv` | 21 rows × 8 cols: `crop_year`, `split`, `classifier`, `n`, `share_positive`, `roc_auc`, `pr_auc`, `f1` | `models.hurdle` | `report.build`, `report.slides` |
| `hurdle_importance.csv` | 22 rows × 6 cols: `feature`, `mae_increase_mean`, `mae_increase_sd`, `base_mae`, `test_year`, `n` | `models.hurdle` | `report.build`, `report.slides` |
| `nnls_beta.csv` | 98 rows × 5 cols: `feature`, `beta_per_1000_acres`, `origin`, `fit`, `n_train_rows` | `models.baselines` | `report.build`, `report.slides`, `viz.figures` |
| `reliance_gap.csv` | 164 rows × 12 cols: `county_fips`, `model`, `years`, `workers_total`, `predicted_total`, `mean_residual`, `gap_ratio`, `years_positive`, `sign_test_p`, `persistent_gap`, `rank`, `county_key` | `models.gap` | `cluster.archetypes`, `report.build`, `report.slides`, `viz.figures` |
<!-- END GENERATED -->
