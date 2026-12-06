"""S1-6: housing features are NaN before FY2020 and 0 only where the addendum exists."""

from __future__ import annotations

import numpy as np
import pandas as pd

from h2a_exposure.harmonize import housing


def test_county_year_observed_window() -> None:
    rows = pd.DataFrame(
        {
            "case_number": ["A", "A", "B"],
            "county_fips": ["26081", "26081", "26139"],
            "crop_year": [2021, 2021, 2019],
            "units": [2.0, np.nan, 1.0],
            "occupancy": [10.0, 6.0, 4.0],
        }
    )
    out = housing.county_year(rows, ["26081", "26139"], [2019, 2021]).set_index(
        ["county_fips", "crop_year"]
    )
    assert out.loc[("26081", 2021), "addb_housing_sites"] == 2
    assert out.loc[("26081", 2021), "addb_housing_cases"] == 1
    assert out.loc[("26081", 2021), "addb_housing_occupancy"] == 16
    assert out.loc[("26139", 2021), "addb_housing_sites"] == 0  # observed year, no site
    assert np.isnan(out.loc[("26139", 2021), "addb_housing_occupancy"])  # no value to sum
    assert out.xs(2019, level="crop_year")["addb_housing_sites"].isna().all()  # pre-FY2020
    assert out["addb_observed"].tolist() == [0, 1, 0, 1]
