# Sprint 6 report: county archetypes, figures and maps

**Sprint 6 is closed (2026-12-06).** The county boundaries (BT-05) are staged and checked against
the spine. The archetypes are built, the seven report figures are drawn, notebook 12 runs on the
data, and the report has the new section 4.6 with the figures embedded. Sprint 7 (delivery)
remains.

Branch `sprint-6-archetypes` (from `sprint-5-fy2026-report`); task branches `s6/boundaries`,
`s6/archetypes`, `s6/figures-report`, merged with `--no-ff`.

## Delivered

| Task | What | Output |
|---|---|---|
| S6-0 (BT-05) | Census cartographic counties 2023 downloaded from the URL in config; Michigan features checked against the spine (83 = 83, none missing or extra), SHA-256 recorded | D51; `geo/boundaries.py`; `reports/geo/boundaries_check.csv` |
| S6-1 (E8-1) | Archetypes: k-means vs Ward, k chosen by silhouette, names generated from centroids, profile with exposure | D50; `cluster/archetypes.py`; `reports/cluster/*.csv` |
| S6-2 (E6-1) | 7 figures: trend, acres vs workers, maps of workers, reliance gap, exposure, archetypes (small multiples), k selection | D51; `viz/figures.py`; `reports/figures/fig1–7` |
| E10-4 | Notebook 12, executed on the data | `notebooks/12_archetypes_and_maps.ipynb` |
| E10 | Report §2.6 (method), §4.6 (archetypes), figures in §3.2 and §4.2–4.6, limitations | `report/build.py`; `reports/final/report.md` |

## Results (notebook 12, report §4.6)

- **k = 5**, k-means silhouette 0.339, ARI with Ward 0.872 (78 of 81 counties grouped the same). The archetypes are real but overlapping.
- **Archetype 1, high field crops:** 42 counties, 44.8% of H-2A workers. Largest users: Ottawa, St Joseph, Monroe, Allegan, Lenawee. It holds 5 of the 8 persistent-gap counties. C vs A −7.5%.
- **Archetype 2, high fresh and processed fruit, high H-2A:** 8 counties, 37.6% of workers (Kent, Berrien, Van Buren, Grand Traverse, Leelanau). C vs A −7.4%.
- **Archetype 3, high fresh and processed vegetables, high H-2A:** 2 counties (Oceana, Kalkaska), 12.0% of workers. C vs A −5.0%.
- **Archetype 4, high nursery, high processed vegetables:** 4 counties (Missaukee, Manistee, Luce, Wexford), 3.7% of workers. Skill I share 0.6%; C vs A −2.9%.
- **Archetype 5, forage/pasture, few fruit and vegetable acres:** 25 counties, 1.9% of workers, but the most workers per fruit and vegetable acre (212 per 1,000). It includes the gap counties Emmet and Charlevoix.
- **Exposure:** across archetypes, the Skill I share of hours and the percent change rank identically (Spearman −1.00). This is mechanical, because A is a single rate.
- **Boundary counties:** Berrien, Grand Traverse and Kent have the lowest silhouettes and sit between archetypes.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                    # 132 passed
uv run python -m h2a_exposure.geo.boundaries
uv run python -m h2a_exposure.cluster.archetypes
uv run python -m h2a_exposure.viz.figures
uv run python notebooks/build_notebooks.py 12       # 0 errors
uv run python -m h2a_exposure.report.build
```

Every figure was rendered and inspected; the label collision in figure 2 was fixed.

## Decisions and questions

- **New:** D50 (archetype design, PROVISIONAL) and D51 (BT-05, figure rules).
- **Still open:** Q1b, Q5, Q9, Q11–Q17.

## Next: Sprint 7 (delivery)

1. Review of the report and notebooks.
2. Optional run-all command.
3. README appendix.
4. Slides last, on a white background, every number traced to a notebook cell or the report.
