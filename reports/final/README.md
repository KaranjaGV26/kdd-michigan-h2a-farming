# reports/final/

The deliverables, generated from the pipeline outputs:

- `report.md`: the project report (introduction, methodology, data analysis, results and
  interpretation), `uv run python -m h2a_exposure.report.build`.
- `slides/`: the presentation deck files, `uv run python -m h2a_exposure.report.slides`.

No number in either is typed: each is read from `reports/**.csv` or `data/processed` at build time.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`slides/`](slides/README.md)

| File | Description | Written by | Used by |
|---|---|---|---|
| `report.md` | Forecasting Michigan's H-2A Guest-Worker Demand, Reliance and Wage-Rule Exposure | `report.build` | `report.slides`, `run_all` |
<!-- END GENERATED -->
