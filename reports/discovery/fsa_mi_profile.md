# FSA crop acreage profile, Michigan (S0-5)

## Snapshots are cumulative (all staged 2019 files)

| file                           | snapshot_date   |   mi_rows |   mi_planted_acres |   mi_failed_acres |   mi_prevented_acres |   national_rows | selected_final   | rows_non_decreasing   | planted_non_decreasing   |
|:-------------------------------|:----------------|----------:|-------------------:|------------------:|---------------------:|----------------:|:-----------------|:----------------------|:-------------------------|
| 2019_fsa_acres_080119.xlsx     | 2019-08-01      |      5996 |        5.54852e+06 |           48437.3 |               883699 |          179700 | False            | True                  | True                     |
| 2019_fsa_acres_082219.xlsx     | 2019-08-22      |      6144 |        5.81992e+06 |           49578.4 |               916034 |          182018 | False            | True                  | True                     |
| 2019_fsa_acres_web_090419.xlsx | 2019-09-04      |      6162 |        5.84461e+06 |           49655.6 |               918424 |          182486 | False            | True                  | True                     |
| 2019_fsa_acres_web_100119.xlsx | 2019-10-01      |      6172 |        5.86256e+06 |           50050.7 |               918524 |          183380 | False            | True                  | True                     |
| 2019_fsa_acres_web_110119.xlsx | 2019-11-01      |      6176 |        5.88027e+06 |           50050.6 |               920441 |          184099 | False            | True                  | True                     |
| 2019_fsa_acres_web_120219.xlsx | 2019-12-02      |      6201 |        5.89134e+06 |           50295.8 |               922434 |          184605 | False            | True                  | True                     |
| 2019_fsa_acres_web_010220.xlsx | 2020-01-02      |      6206 |        5.90315e+06 |           50295.8 |               923179 |          185028 | True             | True                  | True                     |

## Final snapshot per crop year

|   crop_year | file                           |   mi_rows |   distinct_fips | fips_format_ok   | fips_not_in_crosswalk   | crosswalk_counties_missing   | state_name_spellings   |   county_name_spellings |   duplicate_cell_keys |   planted_acres |   failed_acres |   prevented_acres |   distinct_crops |   national_rows |   padding_rows_no_state |
|------------:|:-------------------------------|----------:|----------------:|:-----------------|:------------------------|:-----------------------------|:-----------------------|------------------------:|----------------------:|----------------:|---------------:|------------------:|-----------------:|----------------:|------------------------:|
|        2016 | 2016_fsa_acres_010417.xlsx     |      6326 |              82 | True             |                         | 26039                        | MICHIGAN               |                      82 |                    14 |     6.48152e+06 |         3635.9 |            2977.7 |              116 |          185445 |                       0 |
|        2017 | 2017_fsa_acres_010418.xlsx     |      5762 |              82 | True             |                         | 26039                        | Michigan               |                      82 |                     0 |     6.38668e+06 |         9589.4 |           52218.8 |              113 |          183960 |                   15160 |
|        2018 | 2018_fsa_acres_012819.xlsx     |      5716 |              82 | True             |                         | 26039                        | Michigan               |                      82 |                     0 |     6.44093e+06 |         3116.7 |           57010.4 |              111 |          168302 |                       0 |
|        2019 | 2019_fsa_acres_web_010220.xlsx |      6206 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     5.90315e+06 |        50295.8 |          923179   |              117 |          185028 |                       0 |
|        2020 | 2020_fsa_acres_web_010521.xlsx |      6292 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.52191e+06 |        19052.6 |           76750   |              125 |          185797 |                       0 |
|        2021 | 2021_fsa_acres_web_010322.xlsx |      6318 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.92459e+06 |         5604.8 |            6816   |              126 |          185978 |                    1977 |
|        2022 | 2022_fsa_acres_web_010323.xlsx |      5929 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.66573e+06 |        15095.3 |          110494   |              122 |          180690 |                       0 |
|        2023 | 2023_fsa_acres_web_010224.xlsx |      5869 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.55249e+06 |         5595.3 |            3987.5 |              119 |          181150 |                       0 |
|        2024 | 2024_fsa_acres_010225.xlsx     |      5796 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.2712e+06  |        13471.3 |          110151   |              125 |          185978 |                    7027 |
|        2025 | 2025_fsa_acres_web_010526.xlsx |      6107 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     0 |     6.41285e+06 |         4630   |           24458.3 |              119 |          185978 |                    1772 |
|        2026 | 2026_fsa_acres_web_080126.xlsx |      6320 |              81 | True             |                         | 26039,26083                  | Michigan               |                      81 |                     7 |     6.09841e+06 |         6674.1 |            6132   |              119 |          194756 |                       0 |

## Grazing dual use (same acres reported for GRAZING and another use)

|   crop_year |   grazing_rows |   grazing_acres |   dual_use_cells |   dual_use_grazing_acres |   acres_gross |   acres_net |   double_count_share |
|------------:|---------------:|----------------:|-----------------:|-------------------------:|--------------:|------------:|---------------------:|
|        2016 |            294 |         71117.5 |              233 |                  60967.7 |   6.48152e+06 | 6.42056e+06 |               0.0094 |
|        2017 |            318 |         69066.7 |              256 |                  59633   |   6.38668e+06 | 6.32704e+06 |               0.0093 |
|        2018 |            315 |         72865.8 |              251 |                  59073.4 |   6.44093e+06 | 6.38186e+06 |               0.0092 |
|        2019 |            316 |         70673.7 |              254 |                  48532.6 |   5.90315e+06 | 5.85462e+06 |               0.0082 |
|        2020 |            301 |         69939.1 |              250 |                  50107.7 |   6.52191e+06 | 6.47181e+06 |               0.0077 |
|        2021 |            300 |         63885   |              249 |                  46745.4 |   6.92459e+06 | 6.87784e+06 |               0.0068 |
|        2022 |            302 |         68049.2 |              252 |                  49914.7 |   6.66573e+06 | 6.61582e+06 |               0.0075 |
|        2023 |            298 |         65929.6 |              251 |                  57141.1 |   6.55249e+06 | 6.49534e+06 |               0.0087 |
|        2024 |            294 |         64901.2 |              243 |                  47648.4 |   6.2712e+06  | 6.22355e+06 |               0.0076 |
|        2025 |            322 |         63104.7 |              262 |                  43755.4 |   6.41285e+06 | 6.36909e+06 |               0.0068 |
|        2026 |            316 |         38397.7 |              252 |                  21242.6 |   6.09841e+06 | 6.07716e+06 |               0.0035 |

## Intended use (acres per year, mean over the final files)

| INTENDED_USE   |   acres_per_year |
|:---------------|-----------------:|
| Grain          |      4.57514e+06 |
| Forage         | 620401           |
| Processed      | 339450           |
| Dry Edible     | 212230           |
| Cover Only     | 178200           |
| Seed           | 118744           |
| Blank          |  89739.7         |
| Fresh          |  66479.3         |
| Grazing        |  65266.4         |
| Silage         |  60791.7         |
| Left Standing  |  33887.4         |
| nan            |  29527.9         |
|                |  20486.4         |
| Table          |   5231.3         |
| Green Manure   |   3355.2         |
| Sod            |   2435.8         |
| Nontable       |   1386.9         |
| Oil            |    377.6         |
| Rootstock      |    145.7         |
| Cannabidiol    |    130.3         |
| CBD            |    113.2         |
| Grain/Graze    |     32.2         |
| Fiber          |     24.2         |
| Sets           |      6.4         |
| Edible         |      4.9         |
| Root           |      1.8         |
| Leaves         |      0           |

## Proposed crop groups (configs/fsa_crop_group_map.csv, status=proposed)

| crop_group      |   acres_per_year |
|:----------------|-----------------:|
| FIELD_CROP      |      4.92443e+06 |
| FORAGE_PASTURE  | 483929           |
| OTHER           | 280552           |
| PROCESSED_VEG   |  71774.2         |
| PROCESSED_FRUIT |  44028.8         |
| FRESH_VEG       |  30767.7         |
| FRESH_FRUIT     |  21735           |
| NURSERY_HORT    |  12881.3         |

## Nursery, greenhouse, Christmas trees

FSA lists these Michigan crops (acres per year):

| CROP            |   acres_per_year |
|:----------------|-----------------:|
| CHRISTMAS TREES |           8014.7 |
| NURSERY         |           1536.9 |
| FLOWERS         |           1173.2 |
| HEMP            |            527.1 |
| HOPS            |            119.9 |
| SHRUBS/FORBS    |             13.2 |
| GINSENG         |              2.3 |

Sod (intended use SOD): 2,435.8 acres per year. No greenhouse crop or use exists in FSA; greenhouse/nursery labour must come from NASS Census horticulture sales instead.

## Top 40 crops by acres per year

| CROP                    |   acres_per_year |
|:------------------------|-----------------:|
| CORN                    |      2.19704e+06 |
| SOYBEANS                |      2.08326e+06 |
| WHEAT                   | 467082           |
| ALFALFA                 | 322247           |
| MIXED FORAGE            | 278501           |
| BEANS                   | 221457           |
| COVER CROP              | 177373           |
| SUGAR BEETS             | 143737           |
| CRP                     | 109068           |
| GRASS                   |  71984.3         |
| MAPLE SAP               |  56348.6         |
| POTATOES                |  43475.4         |
| OATS                    |  33123.4         |
| CHERRIES                |  29495.9         |
| APPLES                  |  20998.8         |
| CUCUMBERS               |  20762.1         |
| RYE                     |  17413.4         |
| FALLOW                  |  10748           |
| IDLE                    |   8454.3         |
| GRAPES                  |   8077.8         |
| CHRISTMAS TREES         |   8014.7         |
| ASPARAGUS               |   7240.7         |
| HONEY                   |   6757.7         |
| SORGHUM FORAGE          |   6030           |
| CLOVER                  |   5216.9         |
| TRITICALE               |   4973.9         |
| BLUEBERRIES             |   4549.8         |
| BARLEY                  |   4389.3         |
| SQUASH                  |   4187.5         |
| WETLAND RESERVE PROGRAM |   4077.5         |
| CABBAGE                 |   3416.7         |
| PEAS                    |   3007.2         |
| PUMPKINS                |   2992.8         |
| TOMATOES                |   2912.7         |
| WILDLIFE FOOD PLOT      |   2666.9         |
| SORGHUM                 |   2604.1         |
| CARROTS                 |   2276.4         |
| HERBS                   |   2218           |
| BIRDSFOOT/TREFOIL       |   1933.3         |
| PEACHES                 |   1721.1         |

## Legacy consolidated file

Not checked: `FSA_MI_2016_2025_Consolidated.csv` is not staged (data/legacy is empty; the legacy outputs are on Drive only). Browser task BT-03 stages it; the check then compares its rows per year with the final-snapshot counts above (stacking shows as multiples).
