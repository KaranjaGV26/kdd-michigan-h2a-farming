# CLAUDE.md

Guidance for Claude Code in this repository. The full brief is
[`docs/context/kickoff_prompt_sprint0.md`](docs/context/kickoff_prompt_sprint0.md); the team's
design docs are in `docs/context/`.

## Business question (agreed; do not reopen)

Given what a Michigan county plants:
- how much H-2A guest-worker labor will it need next season?
- which counties use more H-2A labor than their crops explain (the **reliance gap**)?
- how much would their H-2A wage bill change under (A) the old FLS-based AEWR ($18.15), (B) the 2026 OEWS Skill I/II rule, or (C) Michigan's $15.00 minimum wage from Jan 2027?

Deliverables:
- a county forecast;
- the reliance-gap ranking;
- county archetypes;
- an exposure ranking and map.

Hypotheses: H1 fruit/veg acres drive demand; H2 a residual reliance gap exists; H3 (descriptive only) FY2026 is above forecast.
CIS-635 rubric: at least two datasets genuinely joined; KDD process; runnable code linked from the report.

## Decisions (fixed; flag conflicts, never change silently)

- **Time key:** `crop_year` = calendar year of the employment start date (FY2019 `REQUESTED_START_DATE_OF_NEED`; FY2020+ `REQUESTED_BEGIN_DATE` → `EMPLOYMENT_BEGIN_DATE`). Never the DOL fiscal year. Crop year y is complete only if FY y and FY y+1 are loaded (`h2a_year_truncated`).
- **Geography key:** 5-character string `county_fips` `^26\d{3}$`. County names never join.
- **Michigan:** filter on the worksite state only.
- **Certified:** status contains `CERTIFICATION` after upper-casing.
- **Master row:** one row per `CASE_NUMBER` (FY2016–19 `PRIMARY`/`PRMARY` row; FY2020+ the first row).
- **Addendum A:** never sum workers across Addendum A rows; crop weights sum to 1 per case.
- **No imputation:** a structural 0 ≠ unobserved NaN, with flags.
- **FY2026:** partial (Q3) and the only year under the new rule.
- Targets/scope **PROVISIONAL**: see `docs/agile/decisions_log.md` and `docs/agile/questions.md`.

## Rules

- **Numbers come only from the attached data, computed in code and shown in a runnable notebook** (`notebooks/NN_*.ipynb`, outputs kept, built by `notebooks/build_notebooks.py`). No web-sourced figures, no hand-typed results, no synthetic or emulated data. Any external lookup must be validated against the data in the same run.
- **Slides are the last deliverable**, built only from reviewed notebook outputs, on a **white background** (backlog E10-3).
- Inspect before coding; never invent a column or category value (see `configs/field_map.csv` and `reports/discovery/`).
- Inputs come only from `data/raw/` (and `data/external/`) via `configs/default.yaml`. `data/raw/` is read-only. Never write into it; only `data/stage_raw.py` may add files there, via `--source`. Only `stage_raw`/`config` know `source_data_root`.
- Excel is read once (calamine, all cells as strings) and cached to `data/interim/raw_cache/` (`ingest/excel.py`, `ingest/raw.py`).
- Every filter, dedupe and join writes a row-count waterfall CSV (`utils/waterfall.py`).
- Each stage = pure functions + a thin `run(config)`/`main()`. Logging, not print, in `src/`. All params in `configs/*.yaml` (strict schema in `config.py`).
- Invariants as asserts + pytest:
  - unique keys;
  - FIPS format;
  - worker conservation;
  - panel rows = spine;
  - no snapshot stacking;
  - MANIFEST hashes.
- Time-based splits only; always report a persistence (naive) baseline.
- Never commit data, `*.parquet`, `*.xlsx`, `.env` or keys. **Never `git push`**: commit locally and print the push commands.
- **No AI co-author / attribution trailers** (no `Co-Authored-By: Claude …`) in commit messages or PR text.
- Web downloads → task cards in `docs/handoffs/browser_tasks.md`; domain questions → `docs/handoffs/ask_chat_<NN>.md`.
- Keep README → "Known issues and open work" current.

## Commands (use `uv run`; the user prefers it to `make`)

Always run Python through uv and set `PYTHONUTF8=1` (the cp1252 console breaks otherwise). The Makefile mirrors these commands but is optional.

```bash
uv sync --all-groups                                   # environment
uv run python -m h2a_exposure.config                   # print resolved paths
uv run python -m h2a_exposure.data.stage_raw [--source DIR]   # register raw files in place / copy new ones
uv run python -m h2a_exposure.data.verify              # re-hash vs MANIFEST + required inputs
uv run python -m h2a_exposure.discovery.<catalog|h2a_profile|anchors|fsa_profile|nass_profile|feasibility>
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q
```

In docs and stop reports, write the `uv run` form first. Add dependencies with `uv add`.

## Git workflow (branch per unit of work)

- `main` only changes through reviewed PRs, opened by the human.
- One branch per sprint: `sprint-<n>-<slug>` (e.g. `sprint-1-h2a-harmonize`). Branch it from `main`, or from the previous sprint branch if that is not merged yet.
- One branch per task: `s<n>/<task-slug>` (e.g. `s1/geocode-cascade`), cut from the sprint branch. Commit there, then `git merge --no-ff` it back into the sprint branch.
- Conventional commit messages (`feat(sprint-1): …`, `fix: …`, `docs: …`), with no co-author trailers.
- Never push. The stop report lists the push commands for the sprint branch (and its task branches if wanted) and the PR to open.

## Data window and scope (current)

- FY2016–FY2025 (10 crop years, 2016–2025). FY2026 is deferred (`configs/default.yaml`).
- Target: certified workers per county × crop year (primary worksite).
- The addenda (A, B Employment, B Housing; FY2020+) are additional H-2A information: enrichment features and the worksite sensitivity. FY2016–19 values are unobserved (NaN), never 0.
- Missing FSA counties are unobserved (NaN + flag).

## Layout

- `src/h2a_exposure/`:
  - `data/` (catalog, stage_raw, verify);
  - `ingest/` (excel, raw);
  - `geo/` (county);
  - `discovery/` (Sprint 0 profiles);
  - `utils/` (logs, hashing, waterfall);
  - planned: `harmonize/ features/ panel/ models/ cluster/ scenarios/ viz/`.
- `data/raw/` holds the Drive mirror **in place**: `H-2A DATA/<FY>/`, `USDA Crop Acreage Data/<yr>/`, `NASS_MI/`. Every file is in `data/MANIFEST.csv` with SHA-256.
- `data/interim/`, `data/processed/`, `data/legacy/` (reference only) and `data/external/{aewr,zip_county,qcew,boundaries}/` hold the rest.

## Agile workflow

Sprints are units of work (3–6 small tasks), each ending tested and committed with a stop report `docs/agile/sprint_<n>_report.md`.
Plan: `docs/agile/sprint_plan.md`. Backlog: `backlog.md`. Decisions: `decisions_log.md`. Risks: `risks.md`. Questions: `questions.md`.
Record a human decision as a question with a recommended default, continue with it marked PROVISIONAL, and batch it in the stop report.
