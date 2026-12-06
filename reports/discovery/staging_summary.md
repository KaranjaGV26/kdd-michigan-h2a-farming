# Staging summary (S0-2)

Generated 2026-12-06T21:47:38+00:00 by `h2a_exposure.data.stage_raw`.

* Raw root: `data/raw` (registered in place; Drive mirror layout kept).
* Source root for copies: `none (in-place only)`
* Live files: 110, total 1.91 GB.
* Free disk after staging: 5.1 GB.

## Size by folder

| folder                               |   files |    MB |
|:-------------------------------------|--------:|------:|
| data/raw/H-2A DATA                   |       1 |   0   |
| data/raw/H-2A DATA/2016              |       1 |   3.9 |
| data/raw/H-2A DATA/2017              |       1 |   3.9 |
| data/raw/H-2A DATA/2018              |       1 |   4.5 |
| data/raw/H-2A DATA/2019              |       1 |   4.1 |
| data/raw/H-2A DATA/2020              |       4 |  20.3 |
| data/raw/H-2A DATA/2021              |       4 |  26.2 |
| data/raw/H-2A DATA/2022              |       4 |  31.3 |
| data/raw/H-2A DATA/2023              |       4 |  97.9 |
| data/raw/H-2A DATA/2024              |       4 |  40.3 |
| data/raw/H-2A DATA/2025              |       5 | 103.1 |
| data/raw/H-2A DATA/2026              |       1 |  83.8 |
| data/raw/NASS_MI                     |       5 |  64.8 |
| data/raw/NASS_MI/cache               |      14 |  58.2 |
| data/raw/USDA Crop Acreage Data      |       1 |   0   |
| data/raw/USDA Crop Acreage Data/2016 |       6 | 137.2 |
| data/raw/USDA Crop Acreage Data/2017 |       6 | 177.1 |
| data/raw/USDA Crop Acreage Data/2018 |       6 | 129.6 |
| data/raw/USDA Crop Acreage Data/2019 |       7 | 162.8 |
| data/raw/USDA Crop Acreage Data/2020 |       6 | 138.2 |
| data/raw/USDA Crop Acreage Data/2021 |       5 | 113.5 |
| data/raw/USDA Crop Acreage Data/2022 |       6 | 131.7 |
| data/raw/USDA Crop Acreage Data/2023 |       6 | 132.2 |
| data/raw/USDA Crop Acreage Data/2024 |       6 | 131.1 |
| data/raw/USDA Crop Acreage Data/2025 |       4 |  89.6 |
| data/raw/USDA Crop Acreage Data/2026 |       1 |  23.8 |

## Files by kind and status

| kind                      | status       |   files |
|:--------------------------|:-------------|--------:|
| api_cache_json            | skipped_same |       2 |
| fsa_doc                   | skipped_same |       1 |
| fsa_snapshot              | in_place     |       1 |
| fsa_snapshot              | skipped_same |      58 |
| h2a_addendum_a            | skipped_same |       7 |
| h2a_addendum_b_employment | skipped_same |       6 |
| h2a_addendum_b_housing    | skipped_same |       6 |
| h2a_doc                   | skipped_same |       1 |
| h2a_main                  | in_place     |       1 |
| h2a_main                  | skipped_same |      10 |
| nass                      | skipped_same |       5 |
| nass_cache                | skipped_same |      12 |

## Excluded or flagged files

| source_path                              | kind           | status       | flag                                                                     |
|:-----------------------------------------|:---------------|:-------------|:-------------------------------------------------------------------------|
| data/raw/NASS_MI/cache/counts.json       | api_cache_json | skipped_same | in data/raw but NASS API JSON caches are not needed (CSV pulls are kept) |
| data/raw/NASS_MI/cache/param_values.json | api_cache_json | skipped_same | in data/raw but NASS API JSON caches are not needed (CSV pulls are kept) |

## Failures

None.
