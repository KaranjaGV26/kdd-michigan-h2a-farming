"""S2-3: NASS value parsing, suppression flags, period mapping, one definition per feature."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.features import nass


def test_parse_value_flags_and_commas() -> None:
    num, flag = nass.parse_value(pd.Series(["1,234", " (D)", "(Z)", "7"]))
    assert num.iloc[0] == 1234 and num.iloc[3] == 7
    assert np.isnan(num.iloc[1]) and np.isnan(num.iloc[2])  # suppressed: never 0
    assert flag.tolist() == ["", "D", "Z", ""]


def _census(rows: list[tuple[str, str, str, str]]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["county_fips", "year", "short_desc", "value"])
    df["domain_desc"] = "TOTAL"
    df["value_num"] = nass.parse_value(df["value"])[0]
    return df


HW = "LABOR, HIRED - NUMBER OF WORKERS"


def test_extract_wide_and_absent_flag() -> None:
    c = _census(
        [("26001", "2017", HW, "10"), ("26001", "2022", HW, "(D)"), ("26003", "2017", HW, "5")]
    )
    w = nass.wide(nass.extract(c, ["hired_workers"]), ["26001", "26003"], [2017, 2022]).set_index(
        ["county_fips", "census_year"]
    )
    assert w.loc[("26001", 2017), "nass_hired_workers"] == 10
    assert w.loc[("26001", 2022), "nass_hired_workers_flag"] == "D"
    assert w.loc[("26003", 2022), "nass_hired_workers_flag"] == "absent"


def test_extract_rejects_value_num_mismatch() -> None:
    c = _census([("26001", "2017", HW, "10")])
    c["value_num"] = 11.0
    with pytest.raises(AssertionError, match="differs"):
        nass.extract(c, ["hired_workers"])


def test_to_crop_years_period_map() -> None:
    per = pd.DataFrame(
        {"county_fips": ["26001", "26001"], "census_year": [2017, 2022], "nass_x": [1.0, 2.0]}
    )
    out = nass.to_crop_years(per, {2017: [2016, 2021], 2022: [2022, 2025]}, [2020, 2021, 2022])
    assert out.set_index("crop_year")["nass_x"].to_dict() == {2020: 1.0, 2021: 1.0, 2022: 2.0}
    with pytest.raises(AssertionError):
        nass.to_crop_years(per, {2017: [2016, 2020]}, [2020, 2021])
