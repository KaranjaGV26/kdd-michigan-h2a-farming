"""S1-4: spine, structural zeros, NaN for unreported fields, conservation, truncation."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.harmonize import county_year as cy


def _geo() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "case_number": list("ABCD"),
            "county_fips": ["26081", "26081", "26139", None],
            "crop_year": pd.array([2024, 2024, 2025, 2024], dtype="Int64"),
            "workers_certified": [10.0, 30.0, 5.0, 7.0],
            "workers_requested": [10.0, 30.0, 6.0, 7.0],
            "worker_hours": [4000.0, np.nan, 1000.0, 10.0],
            "wage_hourly": [18.0, 14.0, np.nan, 18.0],
            "labor_contractor": pd.array([1.0, 0.0, None, 1.0], dtype="Float64"),
            "geo_conflict": [0, 1, 0, 0],
            "geo_border_zip": [0, 0, 0, 0],
            "n_worksite_records": [1.0, 3.0, 1.0, 1.0],
        }
    )


def test_build_spine_zeros_and_nans() -> None:
    panel, wf = cy.build(_geo(), ["26005", "26081", "26139"], [2024, 2025], list(range(2016, 2026)))
    assert len(panel) == 6
    p = panel.set_index(["county_fips", "crop_year"])
    assert p.loc[("26081", 2024), "workers_certified"] == 40
    assert p.loc[("26081", 2024), "wage_hourly_wmean"] == pytest.approx(15.0)  # (10*18+30*14)/40
    assert p.loc[("26081", 2024), "contractor_worker_share"] == pytest.approx(0.25)
    assert p.loc[("26081", 2024), "worker_hours"] == 4000  # partial sum, missing case counted
    assert p.loc[("26081", 2024), "worker_hours_missing_cases"] == 1
    assert p.loc[("26005", 2024), "workers_certified"] == 0  # structural zero
    assert np.isnan(p.loc[("26005", 2024), "wage_hourly_wmean"])  # unobserved, not 0
    assert np.isnan(p.loc[("26139", 2025), "contractor_worker_share"])  # flag missing
    assert p["h2a_year_truncated"].xs(2025, level="crop_year").eq(1).all()
    assert p["h2a_year_truncated"].xs(2024, level="crop_year").eq(0).all()
    assert panel["workers_certified"].sum() == 45  # D has no county: excluded, logged
    assert wf.frame()["rows_out"].tolist()[0] == 3


def test_check_rejects_lost_workers() -> None:
    panel, _ = cy.build(_geo(), ["26081", "26139"], [2024, 2025], list(range(2016, 2026)))
    panel.loc[0, "workers_certified"] += 1
    with pytest.raises(AssertionError, match="conserved"):
        cy.check(panel, _geo(), 4)
