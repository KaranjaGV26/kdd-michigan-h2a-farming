# NASS profile (S0-6)

## Files

| file                                       |   rows |   columns | years                                        | agg_levels   |   distinct_short_desc | extra_columns                                                              |
|:-------------------------------------------|-------:|----------:|:---------------------------------------------|:-------------|----------------------:|:---------------------------------------------------------------------------|
| mi_county_asd_crosswalk.csv                |     83 |         4 |                                              |              |                   nan | county_fips,county_key                                                     |
| nass_census_county_mi.csv                  |  77336 |        46 | 2017,2022                                    | COUNTY       |                  1115 | value_num,value_flag,county_fips,county_key,pull,is_spec_crop,crop_variant |
| nass_census_zip_mi.csv                     |  78490 |        46 | 2017,2022                                    | ZIP CODE     |                    75 | value_num,value_flag,county_fips,county_key,pull,is_spec_crop,crop_variant |
| nass_survey_county_mi.csv                  |   5339 |        46 | 2018,2019,2020,2021,2022,2023,2024,2025      | COUNTY       |                    27 | value_num,value_flag,county_fips,county_key,pull,is_spec_crop,crop_variant |
| nass_survey_state_mi.csv                   |   4282 |        46 | 2018,2019,2020,2021,2022,2023,2024,2025,2026 | STATE        |                   317 | value_num,value_flag,county_fips,county_key,pull,is_spec_crop,crop_variant |
| cache/census_county_crops_field.csv        |  13570 |        39 | 2017,2022                                    | COUNTY       |                   267 |                                                                            |
| cache/census_county_crops_fruit.csv        |  17002 |        39 | 2017,2022                                    | COUNTY       |                   296 |                                                                            |
| cache/census_county_crops_horticulture.csv |   8135 |        39 | 2017,2022                                    | COUNTY       |                   111 |                                                                            |
| cache/census_county_crops_vegetables.csv   |  24286 |        39 | 2017,2022                                    | COUNTY       |                   348 |                                                                            |
| cache/census_county_economics.csv          |   2574 |        39 | 2017,2022                                    | COUNTY       |                    17 |                                                                            |
| cache/census_county_farms_land.csv         |   9563 |        39 | 2017,2022                                    | COUNTY       |                    62 |                                                                            |
| cache/census_county_labor.csv              |   2206 |        39 | 2017,2022                                    | COUNTY       |                    14 |                                                                            |
| cache/census_zip.csv                       |  78490 |        39 | 2017,2022                                    | ZIP CODE     |                    75 |                                                                            |
| cache/survey_county_fieldcrops.csv         |   5339 |        39 | 2018,2019,2020,2021,2022,2023,2024,2025      | COUNTY       |                    27 |                                                                            |
| cache/survey_state_farm_counts.csv         |    168 |        39 | 2018,2019,2020,2021,2022,2023,2024,2025      | STATE        |                     3 |                                                                            |
| cache/survey_state_fieldcrops.csv          |   3499 |        39 | 2018,2019,2020,2021,2022,2023,2024,2025,2026 | STATE        |                   229 |                                                                            |
| cache/survey_state_specialty.csv           |    615 |        39 | 2018,2019,2020,2021,2022,2023,2024,2025,2026 | STATE        |                    85 |                                                                            |

Census county file: 77336 rows, years ['2017', '2022']; (D) suppressed 19.1%, (Z) 1.3% of rows. Notebook-added columns present: value_num, value_flag, county_fips, county_key, pull, is_spec_crop, crop_variant.

## Feature candidates (county, Census 2017 / 2022)

| feature                       |   year |   counties_with_value |   suppressed_D |   suppression_rate |   duplicate_county_rows | short_desc                                                                                   |
|:------------------------------|-------:|----------------------:|---------------:|-------------------:|------------------------:|:---------------------------------------------------------------------------------------------|
| farm_operations               |   2017 |                    83 |              0 |              0     |                       0 | FARM OPERATIONS - NUMBER OF OPERATIONS                                                       |
| farm_operations               |   2022 |                    83 |              0 |              0     |                       0 | FARM OPERATIONS - NUMBER OF OPERATIONS                                                       |
| cropland_acres                |   2017 |                    83 |              0 |              0     |                       0 | AG LAND, CROPLAND - ACRES                                                                    |
| cropland_acres                |   2022 |                    83 |              0 |              0     |                       0 | AG LAND, CROPLAND - ACRES                                                                    |
| hired_workers                 |   2017 |                    79 |              3 |              0.037 |                       0 | LABOR, HIRED - NUMBER OF WORKERS                                                             |
| hired_workers                 |   2022 |                    82 |              0 |              0     |                       0 | LABOR, HIRED - NUMBER OF WORKERS                                                             |
| hired_workers_lt150d          |   2017 |                    73 |              9 |              0.11  |                       0 | LABOR, HIRED, LT 150 DAYS - NUMBER OF WORKERS                                                |
| hired_workers_lt150d          |   2022 |                    77 |              4 |              0.049 |                       0 | LABOR, HIRED, LT 150 DAYS - NUMBER OF WORKERS                                                |
| migrant_workers               |   2017 |                    36 |             18 |              0.333 |                       0 | LABOR, MIGRANT - NUMBER OF WORKERS                                                           |
| migrant_workers               |   2022 |                    49 |             19 |              0.279 |                       0 | LABOR, MIGRANT - NUMBER OF WORKERS                                                           |
| hired_labor_expense           |   2017 |                    80 |              2 |              0.024 |                       0 | LABOR, HIRED - EXPENSE, MEASURED IN $                                                        |
| hired_labor_expense           |   2022 |                    78 |              4 |              0.049 |                       0 | LABOR, HIRED - EXPENSE, MEASURED IN $                                                        |
| contract_labor_expense        |   2017 |                    72 |              8 |              0.1   |                       0 | LABOR, CONTRACT - EXPENSE, MEASURED IN $                                                     |
| contract_labor_expense        |   2022 |                    74 |              7 |              0.086 |                       0 | LABOR, CONTRACT - EXPENSE, MEASURED IN $                                                     |
| operating_expense             |   2017 |                    83 |              0 |              0     |                       0 | EXPENSE TOTALS, OPERATING - EXPENSE, MEASURED IN $                                           |
| operating_expense             |   2022 |                    83 |              0 |              0     |                       0 | EXPENSE TOTALS, OPERATING - EXPENSE, MEASURED IN $                                           |
| ag_sales_total                |   2017 |                    83 |              0 |              0     |                       0 | COMMODITY TOTALS - SALES, MEASURED IN $                                                      |
| ag_sales_total                |   2022 |                    81 |              2 |              0.024 |                       0 | COMMODITY TOTALS - SALES, MEASURED IN $                                                      |
| net_cash_farm_income          |    nan |                   nan |            nan |            nan     |                     nan | NOT FOUND (pattern ^INCOME, NET CASH FARM)                                                   |
| nursery_sales                 |   2017 |                    26 |             42 |              0.618 |                       0 | NURSERY TOTALS - SALES, MEASURED IN $                                                        |
| nursery_sales                 |   2022 |                    29 |             39 |              0.574 |                       0 | NURSERY TOTALS - SALES, MEASURED IN $                                                        |
| nursery_under_protection_sqft |   2017 |                     8 |             32 |              0.8   |                       0 | NURSERY TOTALS, UNDER PROTECTION - SQ FT IN PRODUCTION                                       |
| nursery_under_protection_sqft |   2022 |                    18 |             19 |              0.514 |                       0 | NURSERY TOTALS, UNDER PROTECTION - SQ FT IN PRODUCTION                                       |
| horticulture_sales            |   2017 |                    65 |             15 |              0.188 |                       0 | HORTICULTURE TOTALS, (EXCL CUT TREES & VEGETABLE SEEDS & TRANSPLANTS) - SALES, MEASURED IN $ |
| horticulture_sales            |   2022 |                    65 |             15 |              0.188 |                       0 | HORTICULTURE TOTALS, (EXCL CUT TREES & VEGETABLE SEEDS & TRANSPLANTS) - SALES, MEASURED IN $ |
| fruit_nut_sales               |   2017 |                    61 |             20 |              0.247 |                       0 | FRUIT & TREE NUT TOTALS - SALES, MEASURED IN $                                               |
| fruit_nut_sales               |   2022 |                    67 |             15 |              0.183 |                       0 | FRUIT & TREE NUT TOTALS - SALES, MEASURED IN $                                               |
| berry_sales                   |   2017 |                    54 |             25 |              0.316 |                       0 | BERRY TOTALS - SALES, MEASURED IN $                                                          |
| berry_sales                   |   2022 |                    54 |             21 |              0.28  |                       0 | BERRY TOTALS - SALES, MEASURED IN $                                                          |
| vegetable_sales               |   2017 |                    71 |             11 |              0.134 |                       0 | VEGETABLE TOTALS, INCL SEEDS & TRANSPLANTS, IN THE OPEN - SALES, MEASURED IN $               |
| vegetable_sales               |   2022 |                    62 |             19 |              0.235 |                       0 | VEGETABLE TOTALS, INCL SEEDS & TRANSPLANTS, IN THE OPEN - SALES, MEASURED IN $               |
| vegetable_acres_harvested     |   2017 |                    77 |              5 |              0.061 |                       0 | VEGETABLE TOTALS, IN THE OPEN - ACRES HARVESTED                                              |
| vegetable_acres_harvested     |   2022 |                    68 |             13 |              0.16  |                       0 | VEGETABLE TOTALS, IN THE OPEN - ACRES HARVESTED                                              |
| vegetable_fresh_acres         |   2017 |                    53 |             29 |              0.354 |                       0 | VEGETABLE TOTALS, IN THE OPEN, FRESH MARKET - ACRES HARVESTED                                |
| vegetable_fresh_acres         |   2022 |                    46 |             35 |              0.432 |                       0 | VEGETABLE TOTALS, IN THE OPEN, FRESH MARKET - ACRES HARVESTED                                |
| vegetable_processing_acres    |   2017 |                    46 |             28 |              0.373 |                       0 | VEGETABLE TOTALS, IN THE OPEN, PROCESSING - ACRES HARVESTED                                  |
| vegetable_processing_acres    |   2022 |                    30 |             35 |              0.538 |                       0 | VEGETABLE TOTALS, IN THE OPEN, PROCESSING - ACRES HARVESTED                                  |
| orchard_acres                 |    nan |                   nan |            nan |            nan     |                     nan | NOT FOUND (pattern ^AG LAND, ORCHARDS - ACRES$)                                              |
| apples_acres                  |   2017 |                    67 |             13 |              0.163 |                       0 | APPLES - ACRES BEARING & NON-BEARING                                                         |
| apples_acres                  |   2022 |                    72 |             10 |              0.122 |                       0 | APPLES - ACRES BEARING & NON-BEARING                                                         |
| tart_cherries_acres           |   2017 |                    22 |             32 |              0.593 |                       0 | CHERRIES, TART - ACRES BEARING & NON-BEARING                                                 |
| tart_cherries_acres           |   2022 |                    28 |             25 |              0.455 |                       0 | CHERRIES, TART - ACRES BEARING & NON-BEARING                                                 |
| blueberries_acres             |   2017 |                    34 |             29 |              0.46  |                       0 | BLUEBERRIES, TAME - ACRES GROWN                                                              |
| blueberries_acres             |   2022 |                    30 |             36 |              0.537 |                       0 | BLUEBERRIES, TAME - ACRES GROWN                                                              |
| cucumbers_acres               |   2017 |                    48 |             24 |              0.32  |                       0 | CUCUMBERS - ACRES HARVESTED                                                                  |
| cucumbers_acres               |   2022 |                    44 |             25 |              0.347 |                       0 | CUCUMBERS - ACRES HARVESTED                                                                  |
| cucumbers_pickles_acres       |   2017 |                     6 |             27 |              0.675 |                       0 | CUCUMBERS, PROCESSING, PICKLES - ACRES HARVESTED                                             |
| cucumbers_pickles_acres       |   2022 |                     7 |             29 |              0.806 |                       0 | CUCUMBERS, PROCESSING, PICKLES - ACRES HARVESTED                                             |
| squash_acres                  |   2017 |                    61 |             15 |              0.195 |                       0 | SQUASH - ACRES HARVESTED                                                                     |
| squash_acres                  |   2022 |                    54 |             14 |              0.2   |                       0 | SQUASH - ACRES HARVESTED                                                                     |
| asparagus_acres               |   2017 |                    32 |             28 |              0.444 |                       0 | ASPARAGUS - ACRES HARVESTED                                                                  |
| asparagus_acres               |   2022 |                    36 |             26 |              0.4   |                       0 | ASPARAGUS - ACRES HARVESTED                                                                  |
| tomatoes_sales                |   2017 |                    41 |             26 |              0.388 |                       0 | TOMATOES, UNDER PROTECTION - SALES, MEASURED IN $                                            |
| tomatoes_sales                |   2022 |                    30 |             36 |              0.545 |                       0 | TOMATOES, UNDER PROTECTION - SALES, MEASURED IN $                                            |

## FSA planted acres vs Census acres (county sums, unsuppressed counties only)

| crop        |   year | census_short_desc                            |   census_acres_unsuppressed_counties |   census_counties_suppressed |   fsa_planted_acres |   fsa_over_census |
|:------------|-------:|:---------------------------------------------|-------------------------------------:|-----------------------------:|--------------------:|------------------:|
| APPLES      |   2017 | APPLES - ACRES BEARING & NON-BEARING         |                                38397 |                           13 |               20598 |              0.54 |
| APPLES      |   2022 | APPLES - ACRES BEARING & NON-BEARING         |                                44874 |                           10 |               19630 |              0.44 |
| BLUEBERRIES |   2017 | BLUEBERRIES, TAME - ACRES GROWN              |                                22654 |                           29 |                2665 |              0.12 |
| BLUEBERRIES |   2022 | BLUEBERRIES, TAME - ACRES GROWN              |                                21391 |                           37 |                4741 |              0.22 |
| CUCUMBERS   |   2017 | CUCUMBERS - ACRES HARVESTED                  |                                18425 |                           27 |               20899 |              1.13 |
| CUCUMBERS   |   2022 | CUCUMBERS - ACRES HARVESTED                  |                                17715 |                           28 |               19912 |              1.12 |
| SQUASH      |   2017 | SQUASH - ACRES HARVESTED                     |                                 8883 |                           16 |                5095 |              0.57 |
| SQUASH      |   2022 | SQUASH - ACRES HARVESTED                     |                                 6632 |                           16 |                3695 |              0.56 |
| ASPARAGUS   |   2017 | ASPARAGUS - ACRES HARVESTED                  |                                11360 |                           31 |                7447 |              0.66 |
| ASPARAGUS   |   2022 | ASPARAGUS - ACRES HARVESTED                  |                                 8760 |                           29 |                7225 |              0.82 |
| CHERRIES    |   2017 | CHERRIES, TART - ACRES BEARING & NON-BEARING |                                32619 |                           32 |               33554 |              1.03 |
| CHERRIES    |   2022 | CHERRIES, TART - ACRES BEARING & NON-BEARING |                                32122 |                           27 |               28534 |              0.89 |

## State annual series for the spec crops (yield / price / area / production)

| commodity_desc   | short_desc                                                           | unit_desc   | statisticcat_desc   |   first_year |   last_year |   n_rows |   n_years |   revisions |
|:-----------------|:---------------------------------------------------------------------|:------------|:--------------------|-------------:|------------:|---------:|----------:|------------:|
| APPLES           | APPLES - ACRES BEARING                                               | ACRES       | AREA BEARING        |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES - PRICE RECEIVED, MEASURED IN $ / LB                          | $ / LB      | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, FRESH MARKET - PRICE RECEIVED, MEASURED IN $ / LB            | $ / LB      | PRICE RECEIVED      |         2018 |        2025 |       38 |         8 |           4 |
| APPLES           | APPLES, PROCESSING - PRICE RECEIVED, MEASURED IN $ / TON             | $ / TON     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES - PRODUCTION, MEASURED IN LB                                  | LB          | PRODUCTION          |         2018 |        2026 |       18 |         9 |          12 |
| APPLES           | APPLES, FRESH MARKET - PRODUCTION, MEASURED IN $                     | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, FRESH MARKET - PRODUCTION, MEASURED IN LB                    | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, NOT SOLD - PRODUCTION, MEASURED IN LB                        | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, PROCESSING - PRODUCTION, MEASURED IN $                       | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, PROCESSING - PRODUCTION, MEASURED IN LB                      | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, UTILIZED - PRODUCTION, MEASURED IN $                         | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES, UTILIZED - PRODUCTION, MEASURED IN LB                        | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| APPLES           | APPLES - YIELD, MEASURED IN LB / ACRE                                | LB / ACRE   | YIELD               |         2018 |        2025 |        8 |         8 |           3 |
| ASPARAGUS        | ASPARAGUS - ACRES HARVESTED                                          | ACRES       | AREA HARVESTED      |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS - ACRES PLANTED                                            | ACRES       | AREA PLANTED        |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS - PRICE RECEIVED, MEASURED IN $ / CWT                      | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| ASPARAGUS        | ASPARAGUS, FRESH MARKET - PRICE RECEIVED, MEASURED IN $ / CWT        | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| ASPARAGUS        | ASPARAGUS, PROCESSING - PRICE RECEIVED, MEASURED IN $ / TON          | $ / TON     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| ASPARAGUS        | ASPARAGUS - PRODUCTION, MEASURED IN $                                | $           | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS - PRODUCTION, MEASURED IN CWT                              | CWT         | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, FRESH MARKET - PRODUCTION, MEASURED IN $                  | $           | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, FRESH MARKET, UTILIZED - PRODUCTION, MEASURED IN CWT      | CWT         | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, NOT SOLD - PRODUCTION, MEASURED IN CWT                    | CWT         | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, PROCESSING - PRODUCTION, MEASURED IN $                    | $           | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, PROCESSING, UTILIZED - PRODUCTION, MEASURED IN TONS       | TONS        | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS, UTILIZED - PRODUCTION, MEASURED IN CWT                    | CWT         | PRODUCTION          |         2018 |        2025 |        9 |         8 |           4 |
| ASPARAGUS        | ASPARAGUS - YIELD, MEASURED IN CWT / ACRE                            | CWT / ACRE  | YIELD               |         2018 |        2025 |        9 |         8 |           4 |
| BLUEBERRIES      | BLUEBERRIES, TAME - ACRES HARVESTED                                  | ACRES       | AREA HARVESTED      |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME - PRICE RECEIVED, MEASURED IN $ / LB               | $ / LB      | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, FRESH MARKET - PRICE RECEIVED, MEASURED IN $ / LB | $ / LB      | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, PROCESSING - PRICE RECEIVED, MEASURED IN $ / LB   | $ / LB      | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME - PRODUCTION, MEASURED IN LB                       | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME - PRODUCTION, MEASURED IN TONS                     | TONS        | PRODUCTION          |         2021 |        2023 |        2 |         2 |           2 |
| BLUEBERRIES      | BLUEBERRIES, TAME, FRESH MARKET - PRODUCTION, MEASURED IN $          | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, FRESH MARKET - PRODUCTION, MEASURED IN LB         | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, NOT SOLD - PRODUCTION, MEASURED IN LB             | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, PROCESSING - PRODUCTION, MEASURED IN $            | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, PROCESSING - PRODUCTION, MEASURED IN LB           | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, UTILIZED - PRODUCTION, MEASURED IN $              | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, UTILIZED - PRODUCTION, MEASURED IN LB             | LB          | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME, UTILIZED - PRODUCTION, MEASURED IN TONS           | TONS        | PRODUCTION          |         2021 |        2023 |        2 |         2 |           2 |
| BLUEBERRIES      | BLUEBERRIES, TAME - YIELD, MEASURED IN LB / ACRE                     | LB / ACRE   | YIELD               |         2018 |        2025 |        8 |         8 |           3 |
| BLUEBERRIES      | BLUEBERRIES, TAME - YIELD, MEASURED IN TONS / ACRE                   | TONS / ACRE | YIELD               |         2021 |        2023 |        2 |         2 |           2 |
| CUCUMBERS        | CUCUMBERS - ACRES HARVESTED                                          | ACRES       | AREA HARVESTED      |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS - ACRES PLANTED                                            | ACRES       | AREA PLANTED        |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS - PRICE RECEIVED, MEASURED IN $ / CWT                      | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, FRESH MARKET - PRICE RECEIVED, MEASURED IN $ / CWT        | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, PROCESSING - PRICE RECEIVED, MEASURED IN $ / TON          | $ / TON     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS - PRODUCTION, MEASURED IN $                                | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS - PRODUCTION, MEASURED IN CWT                              | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, FRESH MARKET - PRODUCTION, MEASURED IN $                  | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, FRESH MARKET, UTILIZED - PRODUCTION, MEASURED IN CWT      | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, NOT SOLD - PRODUCTION, MEASURED IN CWT                    | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, PROCESSING - PRODUCTION, MEASURED IN $                    | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, PROCESSING, UTILIZED - PRODUCTION, MEASURED IN TONS       | TONS        | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS, UTILIZED - PRODUCTION, MEASURED IN CWT                    | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| CUCUMBERS        | CUCUMBERS - YIELD, MEASURED IN CWT / ACRE                            | CWT / ACRE  | YIELD               |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - ACRES HARVESTED                                             | ACRES       | AREA HARVESTED      |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - ACRES PLANTED                                               | ACRES       | AREA PLANTED        |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - PRICE RECEIVED, MEASURED IN $ / CWT                         | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, FRESH MARKET - PRICE RECEIVED, MEASURED IN $ / CWT           | $ / CWT     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, PROCESSING - PRICE RECEIVED, MEASURED IN $ / TON             | $ / TON     | PRICE RECEIVED      |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - PRODUCTION, MEASURED IN $                                   | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - PRODUCTION, MEASURED IN CWT                                 | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, FRESH MARKET - PRODUCTION, MEASURED IN $                     | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, FRESH MARKET, UTILIZED - PRODUCTION, MEASURED IN CWT         | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, NOT SOLD - PRODUCTION, MEASURED IN CWT                       | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, PROCESSING - PRODUCTION, MEASURED IN $                       | $           | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, PROCESSING, UTILIZED - PRODUCTION, MEASURED IN TONS          | TONS        | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH, UTILIZED - PRODUCTION, MEASURED IN CWT                       | CWT         | PRODUCTION          |         2018 |        2025 |        8 |         8 |           3 |
| SQUASH           | SQUASH - YIELD, MEASURED IN CWT / ACRE                               | CWT / ACRE  | YIELD               |         2018 |        2025 |        8 |         8 |           3 |
