# Sprint 2 report: FSA + NASS features and the 830-row panel

**Sprint 2 done (2026-12-06). 4 sprints remain: Sprints 3–6.**
Branch `sprint-2-panel` (from `sprint-1-h2a-harmonize`); task branches merged with `--no-ff`.

## Delivered

| Task | Branch | What | Output |
|---|---|---|---|
| S2-1 | `s2/fsa-features` | Crop-group map loaded with the Q9 rule (`fsa.blank_use_policy`, PROVISIONAL); spelling variants collapsed; unmapped combinations stop the run | `features/fsa.py` |
| S2-2 | `s2/fsa-features` | FSA planted acres per county × crop year and crop group; Crawford and Keweenaw (2019+) = NaN + `fsa_missing_county` | `fsa_county_year.parquet`, `fsa_group_totals.csv` |
| S2-3 | `s2/nass-features` | 16 NASS Census features, re-parsed and checked against `value_num`; suppression flags; Census → crop-year mapping | `nass_county_year.parquet`, `nass_feature_coverage.csv` |
| S2-5 | `s2/addendum-features` | Addendum A crop shares (weights 1/n per case); Addendum B worksites (geocoded) and the PROVISIONAL worker allocation, conserved per case; NaN before 2020 | `addenda_county_year.parquet`, `addenda_*.csv` |
| S2-4 | `s2/panel-spine` | Spine + five one-to-one left joins + full outer diagnostics | `data/processed/panel.parquet` (830 × 82), `reports/panel/*` |
| S2-6 | `s2/panel-spine` | Invariants: spine rows, unique keys, FIPS, workers = case table, one FSA snapshot per year, NaN windows | unit + integration tests |
| E10-4 | `s2/notebooks` | Notebooks 05 (FSA + NASS), 06 (addenda), 07 (panel join, H1/H2 first look), executed on the data, outputs kept | `notebooks/05–07_*.ipynb` |

## Results (every number is printed in a notebook)

- **Panel (notebook 07):** 830 rows × 82 columns from three datasets (DOL, FSA, NASS). Each join matches the spine 830/830, with nothing dropped. Certified workers conserved: 110,670.
- **H1, descriptive (notebook 07):** 732 complete county-years (2016–2024).

  | Workers vs | Pearson | Spearman |
  |---|---|---|
  | Fruit + vegetable acres | 0.547 | 0.621 |
  | Field-crop acres | 0.070 | 0.322 |
  | Nursery acres | 0.052 | 0.394 |

- **H2, descriptive (notebook 07):** with the statewide ratio (88.3 workers per 1,000 fruit + vegetable acres, 2022–24), Kent, Ottawa, Missaukee, Van Buren and Monroe have the largest gaps. The 5 largest gaps hold 71% of all positive gap. Kent and Ottawa have high Census horticulture sales; Missaukee has 4,629 nursery acres.
- **Addendum B (notebook 06):** the workers listed per worksite exceed the workers requested in 84–88% of cases, so they are not head counts (D36). The allocation conserves workers. Of FY2020–24 workers, 1,531–1,990 a year sit at Michigan worksites with no ZIP or unique city.
- **Addendum A (notebook 06):** 41–50% of activity rows name a task, not a crop.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                   # 98 passed (unit + integration on the real panel)
uv run python notebooks/build_notebooks.py         # notebooks 01–07, 0 errors
```

A test failure was briefly committed in S2-3, because a pipe hid pytest's exit code. It was fixed in the next commit on the same task branch, and since then pytest's exit code is checked on its own.

## Decisions and questions

- D36 (Addendum B allocation, PROVISIONAL), D37 (Addendum A crop words), D38 (NASS parsing and periods), D39 (FSA map collapse, Q9 at load).
- Still open: Q1b (report date), Q5 (text vs ZIP), Q9 (FSA "Blank"; it now affects only 155–409 acres a year), BT-07 (Census ZCTA file).

## Next: Sprint 3 (`sprint-3-baselines-exposure`)

Persistence baseline and first models with time-based splits (train ≤ 2022, validate 2023, test 2024), revealed labor intensity per crop group, and the exposure table. Each step comes with its notebook.

## Push commands (not run)

```bash
git push -u origin sprint-0-discovery
git push -u origin sprint-1-h2a-harmonize
git push -u origin sprint-2-panel
```

PRs in order: `sprint-0-discovery` → `main`, then `sprint-1-h2a-harmonize`, then `sprint-2-panel`.
