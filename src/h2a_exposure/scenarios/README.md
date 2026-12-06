# scenarios/

Wage-bill exposure: wage rates read from the saved official documents (`rate_sources.py`),
inputs and the checks of every rate against the wage offers in the data (`inputs.py`), and the
scenario A/B/C wage bills per county (`exposure.py`).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Wage-bill exposure scenarios (Sprint 3). | — |
| `exposure.py` | S3-4: county H-2A wage bill under scenarios A / B / C, and the exposure ranking. | `uv run python -m h2a_exposure.scenarios.exposure` |
| `inputs.py` | S3-3: wage-rate inputs for the exposure scenarios, read from the staged BT-04 file and checked. | → reports/scenarios/rate_inputs.csv, reports/scenarios/aewr_vs_wage_offers.csv |
| `rate_sources.py` | BT-04 (D43): build `aewr_mi.csv` by reading every rate out of the saved official documents. | `uv run python -m h2a_exposure.scenarios.rate_sources` → <paths.external>/<scenarios.aewr_file>, reports/scenarios/rate_sources.csv |
<!-- END GENERATED -->
