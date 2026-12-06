"""S1-2: master-row choice, Michigan/certified selection, derived columns, window flags."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd

from h2a_exposure.harmonize import h2a
from h2a_exposure.utils.waterfall import Waterfall

CFG = SimpleNamespace(
    h2a=SimpleNamespace(michigan_values=["MI", "MICHIGAN"], certified_substring="CERTIFICATION")
)


def test_master_rows_fy2019_prefers_primary_row() -> None:
    can = pd.DataFrame(
        {
            "case_number": ["A", "A", "B", "C"],
            "master_sub_indicator": ["SUB", "PRMARY", "PRIMARY", "SUB"],
        }
    )
    mask, info = h2a.master_rows(can, 2019)
    assert mask.tolist() == [False, True, True, True]  # C has no PRI row: first row kept, counted
    assert info["cases_without_primary_row"] == 1
    assert info["duplicate_case_rows"] == 1


def test_master_rows_fy2020_first_row() -> None:
    can = pd.DataFrame({"case_number": ["A", "A", "B"]})
    mask, _ = h2a.master_rows(can, 2020)
    assert mask.tolist() == [True, False, True]


def test_select_mi_certified_waterfall_conserves_rows() -> None:
    can = pd.DataFrame(
        {
            "case_number": ["A", "B", "C", "D"],
            "worksite_state": [" mi", "Michigan", "OH", "MI"],
            "case_status": [
                "Certification",
                "Partial Certification Expired",
                "Certification",
                "Denied",
            ],
        }
    )
    wf = Waterfall("t")
    out = h2a.select_mi_certified(can, 2022, CFG, wf)  # type: ignore[arg-type]
    assert out["case_number"].tolist() == ["A", "B"]
    f = wf.frame()
    assert (f["rows_in"] - f["removed"] == f["rows_out"]).all()
    assert f["rows_out"].tolist() == [4, 3, 2, 2]


def _raw(fy: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "case_number": ["A", "B"],
            "employment_start_date": ["2022-04-01", None],
            "employment_end_date": ["2022-06-10", None],
            "employment_begin_date": [None, "2021-12-20"],
            "employment_finish_date": [None, "2022-03-01"],
            "workers_certified": ["10", "3"],
            "workers_requested": ["10", "4"],
            "weekly_hours": ["40", None],
            "basic_wage_rate": ["17.34", "2500"],
            "basic_wage_unit": ["Hour", "Month"],
            "experience_months": ["0", "3"],
            "n_worksite_records": ["1", "2"],
            "labor_contractor_flag": ["Y", "n"],
        }
    )


def test_derive_dates_hours_wage_contractor() -> None:
    d = h2a.derive(_raw(2022), 2022, CFG)  # type: ignore[arg-type]
    assert d["crop_year"].tolist() == [2022, 2021]  # B falls back to the begin date
    assert d.loc[0, "worker_hours"] == 10 * 40 * 10  # 70 days = 10 weeks
    assert pd.isna(d.loc[1, "worker_hours"])  # weekly hours missing: not imputed
    assert d.loc[0, "wage_hourly"] == 17.34 and pd.isna(d.loc[1, "wage_hourly"])  # monthly wage
    assert d["labor_contractor"].tolist() == [1.0, 0.0]


def test_derive_pre2020_contractor_unobserved() -> None:
    raw = _raw(2018).drop(columns=["employment_begin_date", "employment_finish_date"])
    raw["employment_start_date"] = ["2018-04-01", "2018-05-01"]
    raw["employment_end_date"] = ["2018-06-10", "2018-07-01"]
    d = h2a.derive(raw, 2018, CFG)  # type: ignore[arg-type]
    assert d["labor_contractor"].isna().all()  # NaN, never 0, before FY2020


def test_window_flags() -> None:
    cases = pd.DataFrame({"crop_year": pd.array([2016, 2024, 2025, 2015, None], dtype="Int64")})
    out = h2a.add_window_flags(cases, list(range(2016, 2026)))
    assert out["h2a_year_truncated"].tolist() == [0, 0, 1, 1, 1]
    assert out["crop_year_outside_window"].tolist() == [0, 0, 0, 1, 1]
