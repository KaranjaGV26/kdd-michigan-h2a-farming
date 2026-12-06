# Kdd Michigan H2A Farming

County-level forecast of Michigan H-2A labor demand from crop acreage, reliance gap, archetypes and AEWR wage-bill exposure (CIS-635 KDD project)

Task type: **tabular, geospatial, forecasting** · Optional modules: **none**

---

## Quickstart

Requires [uv](https://docs.astral.sh/uv/); `make` is optional (Windows: `winget install ezwinports.make`).
Set `PYTHONUTF8=1` on Windows.

```bash
make setup          # uv sync --all-groups + hooks + print resolved paths   [uv sync --all-groups && uv run python -m h2a_exposure.config]
make stage-data     # register data/raw in place, write data/MANIFEST.csv, lock raw   [uv run python -m h2a_exposure.data.stage_raw]
make verify-data    # re-hash raw vs MANIFEST, check required inputs                 [uv run python -m h2a_exposure.data.verify]
make discovery      # Sprint 0 reports → reports/discovery/                          [uv run python -m h2a_exposure.discovery.<catalog|h2a_profile|anchors|fsa_profile|nass_profile|feasibility>]
make test           # all tests                                                       [uv run pytest]
make help           # every target
```

Project status, plan and decisions: `docs/agile/` (start with `sprint_0_report.md`).
Raw data is **not** in git: see [`data/README.md`](data/README.md).

## How the project is organised

```
configs/            YAML run configs: every parameter that changes results
data/               raw (immutable) → interim → processed; contents gitignored (see data/README.md)
docs/               data dictionary, model card
models/             trained models + provenance sidecars (gitignored)
notebooks/          exploration only; NN_<topic>.ipynb, outputs stripped on commit
reports/            figures and write-ups; metrics.json from the last run
scripts/            thin operational scripts
src/h2a_exposure/
  config.py         strict YAML schema (unknown keys are errors) + config hash
  settings.py       secrets / machine settings from the environment or .env
  provenance.py     .meta.json sidecar next to every output
  data_io.py        table I/O; raw files are never overwritten
  pipeline.py       stage order
  cli.py            `kdd-michigan-h2a-farming` command (validate | sample | run)
  tabular.py        split → preprocessing + gradient boosting → held-out metrics
  geospatial.py     explicit CRS handling, points-in-zones spatial join
  forecasting.py    rolling-origin backtest, seasonal-naive baseline vs ETS
tests/unit/         fast tests, no network or services
tests/integration/  end-to-end and service tests
```

**Configuration.** Two kinds, never mixed: parameters that change results go in
`configs/*.yaml` (validated, hashed, recorded with every output); secrets and
machine-specific values go in `.env` (never committed; `.env.example` lists them).
Make a new config file per experiment instead of editing code.

**Reproducibility.** Dependencies are locked in `uv.lock`. Randomness comes from
`project.seed`. Every output gets a `<file>.meta.json` with the config hash, package
version, git commit (and whether the tree was dirty), and inputs.

## Development

```bash
make check          # ruff lint + ruff format --check + mypy
make fmt            # format
make test           # all tests
make test-unit      # unit tests only
make test-cov       # coverage (threshold in pyproject.toml)
make lock           # after editing dependencies in pyproject.toml
```

Add a dependency with `uv add <pkg>` (or `uv add --group dev <pkg>`), which updates
`pyproject.toml` and `uv.lock` together. Commit both.

## Data

Sources, retrieval dates and licences: [`data/README.md`](data/README.md).
Column definitions: [`docs/data_dictionary.md`](docs/data_dictionary.md).
Model documentation: [`docs/model_card.md`](docs/model_card.md).

## Known issues and open work

Keep this table current: add a row when you find a problem or leave something
unfinished, remove it when fixed.

| Item | Detail | Where |
|---|---|---|
| FY2026 Q3 not staged | H-2A main + Addendum A FY2026 Q3 are on Drive only; 2 anchors PENDING, crop year 2025 truncated | BT-01 in `docs/handoffs/browser_tasks.md` |
| Record layouts, legacy notebook + outputs not staged | Notebook audit is PROVISIONAL; FSA consolidated-CSV stacking check not run | BT-02, BT-03; `docs/notebook_audit.md` |
| AEWR / OEWS table not collected | Needed for scenarios (Sprint 3); Skill I $13.77 vs $13.78 open | BT-04; `docs/agile/questions.md` Q3 |
| Template example stages still present | `tabular.py`, `geospatial.py`, `forecasting.py`, `pipeline.py` are scaffold demos on synthetic data (`data/interim/samples`) | replaced from Sprint 1 |
| FSA missing counties | Crawford (26039) never in FSA; Keweenaw (26083) absent 2019+ | Q4; `reports/discovery/fsa_mi_year_summary.csv` |
| Net cash farm income not in NASS pull | Exposure denominator uses labor expense | D20; optional BT-06 |
| Raw layout differs from kickoff §4.6 | Drive mirror registered in place (disk ~6 GB free) | D08 / Q8 |

## License

MIT, see [LICENSE](LICENSE).
