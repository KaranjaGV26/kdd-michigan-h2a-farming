# reports/cluster/

County archetypes (Sprint 6, D50), written by `uv run python -m h2a_exposure.cluster.archetypes`
and shown in notebook 12 and report §4.6. 81 FSA counties; features are crop-group shares,
fruit & vegetable acres, certified workers and the reliance gap (means over the last complete
crop years); k-means vs Ward; k chosen by silhouette.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `archetype_centroids.csv` | 5 rows × 12 cols: `archetype`, `name`, `share_fresh_fruit`, `share_processed_fruit`, `share_fresh_veg`, `share_processed_veg`, `share_nursery_hort`, `share_field_crop`, `share_forage_pasture`, `log_fruit_veg_acres`, `log_h2a_workers`, `gap_asinh` | `cluster.archetypes` | `report.build` |
| `archetype_features.csv` | 81 rows × 28 cols: `county_fips`, `county_key`, `fsa_fresh_fruit_acres`, `fsa_processed_fruit_acres`, `fsa_fresh_veg_acres`, `fsa_processed_veg_acres`, `fsa_nursery_hort_acres`, `fsa_field_crop_acres`, `fsa_forage_pasture_acres`, `fsa_total_acres`, `fsa_fruit_veg_acres`, `workers_certified` … | `cluster.archetypes` | `report.build`, `viz.figures` |
| `archetype_profile.csv` | 5 rows × 15 cols: `archetype`, `name`, `counties`, `largest_counties`, `h2a_workers_mean`, `share_of_state_h2a`, `counties_using_h2a`, `fruit_veg_acres_mean`, `fruit_veg_share_of_acres`, `workers_per_1000_fruit_veg_acres`, `persistent_gap_counties`, `gap_mean_residual_sum` … | `cluster.archetypes` | `report.build`, `report.slides`, `viz.figures` |
| `archetypes.csv` | 81 rows × 6 cols: `county_fips`, `county_key`, `archetype`, `archetype_name`, `silhouette`, `ward_cluster` | `cluster.archetypes` | `viz.figures` |
| `k_selection.csv` | 7 rows × 7 cols: `k`, `silhouette_kmeans`, `silhouette_ward`, `ari_kmeans_vs_ward`, `smallest_cluster`, `eligible`, `chosen` | `cluster.archetypes` | `report.build`, `report.slides`, `viz.figures` |
<!-- END GENERATED -->
