# cluster/

Unsupervised county archetypes (E8-1, D50): features from the panel and the reliance gap,
z-scored; k-means and Ward for k = 2..k_max; k by silhouette; names generated from centroid
z-scores; a profile per archetype including wage-bill exposure (described, not clustered).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | County archetypes (E8). | — |
| `archetypes.py` | S6-1 (E8-1, D50): county archetypes from crop mix, H-2A use and the reliance gap. | `uv run python -m h2a_exposure.cluster.archetypes` → reports/cluster/{archetype_features,k_selection,archetypes,archetype_profile, archetype_centroids}.csv |
<!-- END GENERATED -->
