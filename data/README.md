# data/

Folders are tracked; their contents are not (`.gitignore` keeps only this file, `MANIFEST.csv` and `.gitkeep`).

| Folder | Holds | Rules |
|---|---|---|
| `raw/` | Source files exactly as received (Drive mirror, original names) | **Read-only after staging.** Never edit, rename or write here by hand. |
| `MANIFEST.csv` | One row per raw file: path, kind, year, form, size, SHA-256, status, selected + reason | Written by `stage_raw`; checked by `verify` |
| `legacy/` | Old notebook outputs (`raw_cache/`, `preprocessed_*`, `final_merged/`, `h2a_workers_per_crop/`) | Reference only; never a pipeline input (BT-03) |
| `external/` | Collected later: `aewr/`, `zip_county/`, `qcew/`, `boundaries/` | Treat like `raw/`; a hand-checked CSV + source PDF per topic |
| `interim/` | `raw_cache/<kind>/*.parquet` (+ `.meta.json`) and stage outputs | Disposable; rebuilt by the pipeline |
| `processed/` | Model-ready panel and final tables | Written only by the pipeline, each with a `.meta.json` |

## Raw layout (in place, decision D08)

```
raw/H-2A DATA/<FY>/                  main, Addendum A (FY2025 old + new form), Addendum B Employment/Housing, Addendum C (excluded)
raw/USDA Crop Acreage Data/<year>/   FSA snapshots (the final one per year is selected in MANIFEST; all 2019 kept)
raw/NASS_MI/  raw/NASS_MI/cache/     NASS Quick Stats CSVs + mi_county_asd_crosswalk.csv
raw/h2a/..., raw/fsa/...             files added later with --source (FY2026 Q3, record layouts) land in the kickoff layout
```

## Re-stage / verify

```bash
uv run python -m h2a_exposure.data.stage_raw                      # register in place; a 2nd run hashes nothing new
uv run python -m h2a_exposure.data.stage_raw --source DOWNLOAD_DIR  # copy new files (copy2, never moves) then lock
uv run python -m h2a_exposure.data.verify                         # re-hash vs MANIFEST + required inputs → reports/discovery/verify_data.csv
```

## Undo the read-only lock (only to repair staging)

```bash
attrib -R /S /D "data\raw\*"      # Windows cmd / PowerShell
chmod -R u+w data/raw             # Git Bash / Linux / macOS
```

Re-run `stage_raw` afterwards; it locks the files again.

## Sources

| Data | Source | Retrieved | Terms | Notes |
|---|---|---|---|---|
| H-2A disclosure FY2016–FY2025 (FY2026 Q3 pending) | US DOL OFLC Performance Data, via team Drive | 2026 (Drive mirror) | US public domain | FY2016–18 differ in names (`field_map.csv`) |
| FSA crop acreage 2016–2025 | USDA FSA crop acreage data (FOIA), via team Drive | 2026 | US public domain | Snapshots are cumulative; `Data_Source.txt` alongside |
| NASS Census 2017/2022, surveys 2018–2026 | USDA NASS Quick Stats (pulled by the notebook) | 2026 | US public domain | `(D)` suppressed, `(Z)` < half unit |
| MI county → ASD crosswalk | NASS (`mi_county_asd_crosswalk.csv`) | 2026 | public | 83 counties: the county dimension |
| ZIP → county | `zipcodes` Python package (offline) | pinned in `uv.lock` | MIT | HUD crosswalk is the fallback (BT, later) |

Column-level definitions: [`docs/data_dictionary.md`](../docs/data_dictionary.md).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`external/`](external/README.md), [`interim/`](interim/README.md), [`legacy/`](legacy/README.md), [`processed/`](processed/README.md)

| File | Description | Written by | Used by |
|---|---|---|---|
| `MANIFEST.csv` | 110 rows × 14 cols: `source_path`, `dest_path`, `kind`, `fiscal_or_crop_year`, `quarter`, `form`, `size_bytes`, `sha256`, `source_mtime`, `staged_at`, `selected`, `selected_reason` … | — | `config`, `data.stage_raw`, `data.verify`, `ingest.h2a`, `ingest.raw`, `report.build`, `run_all` |
<!-- END GENERATED -->
