# notebooks/

Notebooks are for exploration and communication. Code that a result depends on lives
in `src/h2a_exposure/` and is imported here.

## Naming

`NN_<topic>[_vK].ipynb`, for example `01_exploration.ipynb`, `02_feature_ideas.ipynb`,
`03_error_analysis_v2.ipynb`.

* `NN` gives reading order; leave gaps (10, 20, …) if you expect to insert notebooks.
* `_vK` only when an old version must be kept for reference; otherwise rely on git.
* Optionally add initials after the number on shared projects: `04_ab_baseline.ipynb`.

## Rules

1. Import from the package; do not copy functions into cells.
2. Load parameters with `load_config("../configs/default.yaml")`; no absolute paths
   or machine-specific folders in cells.
3. Outputs are stripped on commit (nbstripout pre-commit hook). Save figures you need
   to `reports/figures/`.
4. When a notebook's code becomes useful twice, move it into `src/` with a test.
5. Run top to bottom before committing (Kernel → Restart & Run All).
