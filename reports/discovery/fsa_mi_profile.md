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

## Intended use (acres per year, mean over the final files)

| INTENDED_USE   |   acres_per_year |
|:---------------|-----------------:|
| Grain          |      4.57126e+06 |
| Forage         | 631366           |
| Processed      | 346264           |
| Dry Edible     | 211624           |
| Cover Only     | 181335           |
| Seed           | 117891           |
| Blank          |  98527.4         |
| Grazing        |  67953.1         |
| Fresh          |  65860.8         |
| Silage         |  58497.1         |
| Left Standing  |  36303           |
| nan            |  32480.9         |
|                |  22534.9         |
| Table          |   5754.4         |
| Green Manure   |   3568.6         |
| Sod            |   2463.5         |
| Nontable       |   1525.6         |
| Oil            |    402.9         |
| Rootstock      |    150.4         |
| Cannabidiol    |    142.3         |
| CBD            |    124.5         |
| Grain/Graze    |     35.5         |
| Fiber          |     26.5         |
| Sets           |      7           |
| Edible         |      5.4         |
| Root           |      1.8         |
| Leaves         |      0           |

## Proposed crop groups (configs/fsa_crop_group_map.csv, status=proposed)

| crop_group      |   acres_per_year |
|:----------------|-----------------:|
| FIELD_CROP      |      4.92086e+06 |
| FORAGE_PASTURE  | 496896           |
| OTHER           | 293906           |
| PROCESSED_VEG   |  72172.4         |
| PROCESSED_FRUIT |  44068.8         |
| FRESH_VEG       |  30609           |
| FRESH_FRUIT     |  21226.8         |
| NURSERY_HORT    |  12968.1         |

## Nursery, greenhouse, Christmas trees

FSA lists these Michigan crops (acres per year):

| CROP            |   acres_per_year |
|:----------------|-----------------:|
| CHRISTMAS TREES |           8014   |
| NURSERY         |           1574.2 |
| FLOWERS         |           1223.8 |
| HEMP            |            576.6 |
| HOPS            |            126.5 |
| SHRUBS/FORBS    |             14.3 |
| GINSENG         |              2.5 |

Sod (intended use SOD): 2,463.5 acres per year. No greenhouse crop or use exists in FSA; greenhouse/nursery labour must come from NASS Census horticulture sales instead.

## Top 40 crops by acres per year

| CROP                    |   acres_per_year |
|:------------------------|-----------------:|
| CORN                    |      2.19452e+06 |
| SOYBEANS                |      2.07828e+06 |
| WHEAT                   | 470164           |
| ALFALFA                 | 326625           |
| MIXED FORAGE            | 280730           |
| BEANS                   | 220966           |
| COVER CROP              | 180425           |
| SUGAR BEETS             | 144372           |
| CRP                     | 119975           |
| GRASS                   |  78659.6         |
| MAPLE SAP               |  61983.4         |
| POTATOES                |  43286.2         |
| OATS                    |  33641           |
| CHERRIES                |  29746.2         |
| CUCUMBERS               |  20972.4         |
| APPLES                  |  20753.1         |
| RYE                     |  17688           |
| FALLOW                  |  11822.9         |
| IDLE                    |   9299.4         |
| GRAPES                  |   8028           |
| CHRISTMAS TREES         |   8014           |
| HONEY                   |   7433.4         |
| ASPARAGUS               |   7226.1         |
| SORGHUM FORAGE          |   6158.7         |
| CLOVER                  |   5335.7         |
| TRITICALE               |   4587.5         |
| BARLEY                  |   4521.6         |
| WETLAND RESERVE PROGRAM |   4485.4         |
| SQUASH                  |   4235.7         |
| BLUEBERRIES             |   4104           |
| CABBAGE                 |   3308.1         |
| PEAS                    |   3134.2         |
| PUMPKINS                |   2968.6         |
| TOMATOES                |   2944.8         |
| WILDLIFE FOOD PLOT      |   2931.9         |
| SORGHUM                 |   2761.8         |
| CARROTS                 |   2307.9         |
| HERBS                   |   2159.6         |
| BIRDSFOOT/TREFOIL       |   1941.3         |
| PEACHES                 |   1733.4         |

## Legacy consolidated file

Not checked: `FSA_MI_2016_2025_Consolidated.csv` is not staged (data/legacy is empty; the legacy outputs are on Drive only). Browser task BT-03 stages it; the check then compares its rows per year with the final-snapshot counts above (stacking shows as multiples).
