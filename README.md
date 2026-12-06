# Kdd Michigan H2A Farming

County-level forecast of Michigan H-2A labor demand from crop acreage, reliance gap, archetypes and AEWR wage-bill exposure (CIS-635 KDD project)

Task type: **tabular, geospatial, forecasting** · Optional modules: **none**

---

## Quickstart

Requires [uv](https://docs.astral.sh/uv/). On Windows set `PYTHONUTF8=1`. The Makefile mirrors these commands, but `make` is optional.

```bash
uv sync --all-groups                                   # environment
uv run python -m h2a_exposure.config                   # print resolved paths
uv run python -m h2a_exposure.data.stage_raw           # register data/raw in place, write data/MANIFEST.csv, lock raw
uv run python -m h2a_exposure.data.verify              # re-hash raw vs MANIFEST, check required inputs
uv run python -m h2a_exposure.discovery.anchors        # team anchor counts (expected / observed / pass)
uv run python -m h2a_exposure.discovery.<catalog|h2a_profile|fsa_profile|nass_profile|feasibility>
uv run pytest -q                                       # tests
```

Project status, plan and decisions: `docs/agile/` (start with `sprint_0_report.md`).
Raw data is **not** in git: see [`data/README.md`](data/README.md).

## How the project is organised

```
configs/            YAML run configs: every parameter that changes results
data/               raw (immutable) → interim → processed; contents gitignored (see data/README.md)
docs/               data dictionary, model card
models/             trained models + provenance sidecars (gitignored)
notebooks/          lifecycle notebooks run on the real data, outputs kept (see notebooks/README.md)
reports/            figures and write-ups; metrics.json from the last run
scripts/            thin operational scripts
src/h2a_exposure/
  config.py         strict YAML schema (unknown keys are errors) + config hash
  settings.py       secrets / machine settings from the environment or .env
  provenance.py     .meta.json sidecar next to every output
  data_io.py        table I/O; raw files are never overwritten
  pipeline.py       stage order
  cli.py            `kdd-michigan-h2a-farming validate` (config check)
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
uv run ruff check . && uv run ruff format --check . && uv run mypy src   # lint + format + types
uv run ruff format .                # format
uv run pytest -q                    # all tests
uv run pytest -q tests/unit         # unit tests only
uv lock                             # after editing dependencies in pyproject.toml
```

Git: one branch per sprint (`sprint-<n>-<slug>`) and one per task (`s<n>/<task-slug>`, merged into the sprint branch with `--no-ff`). `main` changes only through PRs. See `CLAUDE.md`.

Add a dependency with `uv add <pkg>` (or `uv add --group dev <pkg>`), which updates
`pyproject.toml` and `uv.lock` together. Commit both.

## Data

Sources, retrieval dates and licences: [`data/README.md`](data/README.md).
Column definitions: [`docs/data_dictionary.md`](docs/data_dictionary.md).
Model documentation: [`docs/model_card.md`](docs/model_card.md).

## Pipeline

One command runs every stage below in order, from the raw files to the report (a failing stage stops
the run; `data.verify` stops it if a raw file changed since staging):

```bash
uv run python -m h2a_exposure.run_all                  # all 19 stages (about 2 minutes)
uv run python -m h2a_exposure.run_all --list           # the stages, in order
uv run python -m h2a_exposure.run_all --from models.hurdle   # resume from a stage
uv run python -m h2a_exposure.run_all --notebooks      # also re-execute notebooks 01-12
```

The stages one by one:

```bash
uv run python -m h2a_exposure.harmonize.h2a           # Michigan certified cases, one row per case
uv run python -m h2a_exposure.geo.geocode             # worksite county (text -> ZIP -> city)
uv run python -m h2a_exposure.harmonize.county_year   # 83 counties x 2016-2026 target table
uv run python -m h2a_exposure.harmonize.housing       # Addendum B Housing features (FY2020+)
uv run python -m h2a_exposure.features.fsa            # FSA crop-group acres per county x crop year
uv run python -m h2a_exposure.features.nass           # NASS Census features, mapped to crop years
uv run python -m h2a_exposure.features.addenda        # Addendum A crop shares, Addendum B worksites (FY2020+)
uv run python -m h2a_exposure.panel.spine             # the 913-row panel -> data/processed/panel.parquet
uv run python -m h2a_exposure.models.baselines        # persistence / mean3 / NNLS rolling-origin backtest
uv run python -m h2a_exposure.models.hurdle           # hurdle models, any-use metrics, importance, 2026 forecast
uv run python -m h2a_exposure.models.gap              # reliance gap ranking (H2)
uv run python -m h2a_exposure.scenarios.rate_sources  # BT-04: rates read from the saved official documents
uv run python -m h2a_exposure.scenarios.exposure      # wage bill A/B/C, AEWR and OEWS rows checked against the data
uv run python -m h2a_exposure.geo.boundaries          # BT-05: county boundaries checked against the 83-county spine
uv run python -m h2a_exposure.cluster.archetypes      # county archetypes (k-means vs Ward, silhouette)
uv run python -m h2a_exposure.viz.figures             # figures and maps -> reports/figures/
uv run python notebooks/build_notebooks.py <NN>       # notebook NN (01-12), executed on the data
uv run python -m h2a_exposure.report.build            # reports/final/report.md, every number from the outputs
uv run python -m h2a_exposure.report.slides           # the slide deck (last; see reports/final/slides/README.md)
uv run python -m h2a_exposure.report.folder_docs      # regenerate the README in every folder
```

Every folder has a README describing its contents (generated part between `BEGIN GENERATED` and
`END GENERATED` markers, refreshed by `report.folder_docs`; `data/raw/` is never written).

Outputs go to `data/interim/` and `data/processed/` (git-ignored). Waterfalls and diagnostics go to `reports/harmonize/`, `reports/features/` and `reports/panel/`.

## Known issues and open work

Keep this table current: add a row when you find a problem or leave something
unfinished, remove it when fixed.

| Item | Detail | Where |
|---|---|---|
| BT-04 rates not hand-checked | `aewr_mi.csv` is extracted by code from 13 official documents; the AEWR and October 2025 OEWS rows match the data, the August 2026 OEWS and minimum-wage rows need a human look | Q13; D43; D48 |
| Scenario B/C use base OEWS rates | The housing-adjusted H-2A rates are in the file but not used | Q14 |
| Hand-typed rates in config | `h2a.wage_thresholds` (Sprint 0): all 8 values equal the official documents (D44); only notebook 02 uses one. Removal awaits Q15 | D44; Q15 |
| Hurdle models do not beat persistence | After the FY2026 rerun: validation 2024 best hurdle_gbm 31.1 vs persistence 28.5; test 2025 best hurdle_gbm 37.2 vs 27.1. The county forecast is persistence | D45; D47; notebook 10 |
| Slide figures are uploaded copies | The deck shows the figures as uploaded; `report.slides` stops if a figure changes until it is re-uploaded and `reports/final/slides/assets.json` updated | D54; `reports/final/slides/README.md` |
| Archetypes overlap | k = 5 by silhouette (0.339): real but overlapping groups; one archetype has only 2 counties (Oceana, Kalkaska); k-means and Ward agree on 78 of 81 counties | D50; notebook 12 |
| Reliance-gap sign test is optimistic | It treats the 10 complete years as independent; use `persistent_gap` as a screen. Headline model pending | D46; Q16; notebook 11 |
| NNLS acreage baseline | Worse than persistence (test 2025 MAE 112.7 vs 27.1) and under-predicts the total by 23%; it measures intensity (H1), not next year | notebook 08 |
| FY2026 partial inputs | FY2026 main file has no addenda (crop year 2026 addenda features are NaN); crop year 2026 is truncated (FY2027 not loaded); FSA 2026 is the 2026-08-01 snapshot, which understates fresh fruit/veg acres (August/final 0.785–0.993); FY2026 row anchor not hand-verified | D47; Q17; `reports/features/fsa_snapshot_timing.csv` |
| August 2026 OEWS rows untested against data | Only 10 (Skill I) and 2 (Skill II) MI cases filed after 2026-08-03 | D48; notebook 09 §3b |
| Record layouts, legacy notebook + outputs not staged | Notebook audit is PROVISIONAL; FSA consolidated-CSV stacking check not run | BT-02, BT-03; `docs/notebook_audit.md` |
| ZIP→county validation file not staged | 245 text-vs-ZIP conflicts can't be told apart from border ZIPs until it is; `geo.geocode` picks it up automatically | BT-07; D30 |
| Main-form housing site not in housing features | `harmonize.housing` counts Addendum B extra sites only | D32; Sprint 2 |
| Addendum A crop text | ~45% of activity rows name a task, not a crop (UNMATCHED); keyword list in config | D37; notebook 06 |
| Addendum B worksites without ZIP | 1,531–1,990 allocated workers a year (FY2020–24) sit at MI worksites with no ZIP or unique city: reported, not placed | D36; notebook 06 |
| FSA missing counties | Crawford (26039) never in FSA; Keweenaw (26083) absent 2019+: treated as unobserved (NaN + flag) | D17; `reports/discovery/fsa_mi_year_summary.csv` |
| FSA "Blank" intended use | Treatment undecided; provisional `_UNSPECIFIED` group | Q9; `docs/handoffs/ask_chat_01.md` |
| Net cash farm income not in NASS pull | Exposure denominator uses labor expense | D20; optional BT-06 |
| Raw layout differs from kickoff §4.6 | Drive mirror registered in place by decision, no duplicate copy | D08 |

## License

MIT, see [LICENSE](LICENSE).
