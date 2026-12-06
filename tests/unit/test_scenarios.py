"""S3-3/S3-4: rate-file validation, AEWR check against wage offers, scenario floors, wage bill.

The rates below are round test values (10, 12, 20 ...), not real rates: real rates only come
from the staged BT-04 file.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from h2a_exposure.config import RateRef, ScenarioDef
from h2a_exposure.scenarios import exposure as ex
from h2a_exposure.scenarios import inputs

HEADER = "effective_date,end_date,rate_type,skill_level,wage_usd,aca_adjustment_usd,source_url,checked_by\n"
ROWS = (
    "2024-01-01,2024-12-31,AEWR,,10.00,,u,t\n"
    "2025-01-01,2025-12-31,AEWR,,12.00,,u,t\n"
    "2026-01-01,,OEWS,I,9.00,,u,t\n"
    "2026-01-01,,OEWS,II,13.00,,u,t\n"
    "2027-01-01,,MI_MIN_WAGE,,11.00,,u,t\n"
)


def _rates(tmp_path: Path, body: str = ROWS) -> pd.DataFrame:
    p = tmp_path / "aewr_mi.csv"
    p.write_text(HEADER + body, encoding="utf-8")
    return inputs.load_rates(p)


def test_missing_file_points_to_bt04(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="BT-04"):
        inputs.load_rates(tmp_path / "nope.csv")


def test_rows_need_checked_by_and_oews_skill(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="checked_by"):
        _rates(tmp_path, "2024-01-01,,AEWR,,10.00,,u,\n")
    with pytest.raises(ValueError, match="skill_level"):
        _rates(tmp_path, "2026-01-01,,OEWS,,9.00,,u,t\n")


def test_in_force_picks_one_rate(tmp_path: Path) -> None:
    r = _rates(tmp_path)
    assert inputs.in_force(r, RateRef(rate_type="AEWR", in_force_on=date(2025, 7, 1))) == 12.0
    with pytest.raises(ValueError, match="0 rates"):
        inputs.in_force(r, RateRef(rate_type="AEWR", in_force_on=date(2023, 7, 1)))


def test_check_aewr_against_offers(tmp_path: Path) -> None:
    r = _rates(tmp_path)
    cases = pd.DataFrame(
        {
            "start_date": ["2024-04-01"] * 25 + ["2025-04-01"] * 25,
            "wage_hourly": [10.0] * 25 + [12.0] * 25,
        }
    )
    out = inputs.check_aewr(r, cases)
    assert out["match"].tolist() == [True, True]
    cases.loc[25:, "wage_hourly"] = 12.5  # the file would disagree with the data
    with pytest.raises(ValueError, match="disagrees"):
        inputs.check_aewr(r, cases)


def test_floor_is_highest_listed_rate_and_bill(tmp_path: Path) -> None:
    r = _rates(tmp_path)
    a = [RateRef(rate_type="AEWR", in_force_on=date(2025, 7, 1))]
    cfg = SimpleNamespace(
        scenarios=SimpleNamespace(
            definitions={
                "A": ScenarioDef(description="a", skill_i=a, skill_ii=a),
                "C": ScenarioDef(
                    description="c",
                    skill_i=[
                        RateRef(rate_type="OEWS", skill_level="I", in_force_on=date(2026, 8, 3)),
                        RateRef(rate_type="MI_MIN_WAGE", in_force_on=date(2027, 1, 1)),
                    ],
                    skill_ii=[
                        RateRef(rate_type="OEWS", skill_level="II", in_force_on=date(2026, 8, 3))
                    ],
                ),
            }
        )
    )
    floors = inputs.scenario_rates(r, cfg)  # type: ignore[arg-type]
    f = floors.set_index(["scenario", "skill_level"])["floor_usd"]
    assert f[("C", "I")] == 11.0 and f[("C", "II")] == 13.0 and f[("A", "I")] == 12.0
    hours = pd.DataFrame(
        {
            "county_fips": ["26001"],
            "hours_skill_i": [100.0],
            "hours_skill_ii": [10.0],
            "hours_skill_unknown": [0.0],
        }
    )
    out = ex.exposure(hours, floors, pd.Series({"26001": 1000.0})).iloc[0]
    assert out["bill_A"] == 1320 and out["bill_C"] == 1230
    assert out["change_C_vs_A"] == -90 and out[
        "change_C_vs_A_share_of_labor_expense"
    ] == pytest.approx(-0.09)


def test_hours_by_county_splits_skill_and_conserves_hours() -> None:
    cases = pd.DataFrame(
        {
            "crop_year": [2024, 2024, 2023],
            "county_fips": ["26001", "26001", "26001"],
            "experience_months": [0, 3, 0],
            "worker_hours": [100.0, 50.0, 7.0],
            "wage_hourly": [10.0, None, 10.0],
            "workers_certified": [2, 1, 1],
        }
    )
    h = ex.hours_by_county(cases, 2024, 3).iloc[0]
    assert (h["hours_skill_i"], h["hours_skill_ii"], h["workers_certified"]) == (100.0, 50.0, 3)
    assert h["cases_wage_missing"] == 1


def test_check_oews_matches_by_filing_date_and_skill() -> None:
    rates = pd.DataFrame(
        {
            "rate_type": ["OEWS", "OEWS"],
            "skill_level": ["I", "II"],
            "effective_date": [date(2030, 1, 1)] * 2,
            "end_date": [None, None],
            "wage_usd": [9.0, 13.0],
            "aca_adjustment_usd": [-1.0, -1.0],
        }
    )
    n = 25
    cases = pd.DataFrame(
        {
            "received_date": [pd.Timestamp("2030-02-01")] * (2 * n) + [pd.Timestamp("2029-06-01")],
            "experience_months": [0] * n + [6] * n + [0],
            "wage_hourly": [9.0] * n + [13.0] * n + [50.0],
        }
    )
    out = inputs.check_oews(rates, cases, 3).set_index("skill_level")
    assert out.loc["I", "cases_filed"] == n and out.loc["I", "match"]
    assert out.loc["II", "cases_at_aca_adjusted_share"] == 0.0
    bad = cases.assign(wage_hourly=8.0)
    with pytest.raises(ValueError, match="OEWS"):
        inputs.check_oews(rates, bad, 3)
