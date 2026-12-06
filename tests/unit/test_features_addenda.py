"""S2-5: crop words, Addendum A weights, Addendum B allocation conservation, FY2020+ window."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.features import addenda


def test_word_forms() -> None:
    assert addenda.word_forms("CHERRIES") == {"CHERRIES", "CHERRY"}
    assert addenda.word_forms("TOMATOES") == {"TOMATOES", "TOMATO"}
    assert addenda.word_forms("VEGETABLE") == {"VEGETABLE", "VEGETABLES"}
    assert addenda.word_forms("BERRY") == {"BERRY", "BERRIES"}


def test_classify_priority_and_unmatched() -> None:
    pats = addenda.crop_patterns({"VEG": ["PICKLE"], "NURSERY_HORT": ["GREENHOUSE"]})
    text = pd.Series(
        ["Apple harvest", "PICKLE HARVEST", "greenhouse tomatoes", "Pruning", None, "wheat"]
    )
    assert addenda.classify(text, pats).tolist() == [
        "FRUIT",
        "VEG",
        "NURSERY_HORT",
        "UNMATCHED",
        "UNMATCHED",
        "FIELD",
    ]


def test_unknown_keyword_group() -> None:
    with pytest.raises(KeyError):
        addenda.crop_patterns({"FLOWERS": ["ROSE"]})


def test_case_shares_sum_to_one() -> None:
    rows = pd.DataFrame(
        {
            "fiscal_year": [2022] * 3,
            "case_number": ["A", "A", "B"],
            "group": ["FRUIT", "UNMATCHED", "VEG"],
        }
    )
    rows["weight"] = 1.0 / rows.groupby(["fiscal_year", "case_number"])["group"].transform("size")
    s = addenda.adda_case_shares(rows).set_index("case_number")
    assert s.loc["A", "adda_fruit_share"] == 0.5 and s.loc["A", "adda_unmatched_share"] == 0.5
    assert s.loc["B", "adda_veg_share"] == 1.0


def _cases() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fiscal_year": [2022, 2022, 2019],
            "case_number": ["A", "B", "C"],
            "crop_year": pd.array([2022, 2022, 2019], dtype="Int64"),
            "county_fips": ["26081", "26139", "26005"],
            "workers_requested": [10.0, 4.0, 3.0],
            "workers_certified": [8.0, 4.0, 3.0],
        }
    )


def _sites() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fiscal_year": [2022, 2022],
            "case_number": ["A", "A"],
            "workers_listed": [10.0, 20.0],
            "in_michigan": [True, False],
            "county_fips": ["26139", pd.NA],
            "workers_certified": [np.nan, np.nan],
        }
    )


def test_allocate_conserves_workers() -> None:
    a = addenda.allocate(_cases(), _sites(), "listed_workers")
    case_a = a[a["case_number"] == "A"]
    assert case_a["weight"].tolist() == pytest.approx([10 / 40, 10 / 40, 20 / 40])
    assert case_a["workers_allocated"].sum() == pytest.approx(8.0)
    assert "C" not in set(a["case_number"])  # FY2019: no addenda
    eq = addenda.allocate(_cases(), _sites(), "equal")
    assert eq[eq["case_number"] == "A"]["weight"].tolist() == pytest.approx([1 / 3] * 3)


def test_county_year_window_and_outside_mi() -> None:
    cases, sites = _cases(), _sites()
    alloc = addenda.allocate(cases, sites, "listed_workers")
    shares = pd.DataFrame(
        {
            "fiscal_year": [2022],
            "case_number": ["A"],
            "adda_fruit_share": [1.0],
            "adda_unmatched_share": [0.0],
        }
    )
    out = addenda.county_year(
        cases, sites, alloc, shares, ["26005", "26081", "26139"], [2019, 2022]
    ).set_index(["county_fips", "crop_year"])
    assert out.loc[("26139", 2022), "workers_allocated"] == pytest.approx(
        2.0 + 4.0
    )  # A's site + all of B
    assert out.loc[("26081", 2022), "workers_allocated"] == pytest.approx(2.0)
    assert out["workers_allocated"].sum() == pytest.approx(
        12.0 - 4.0
    )  # 4 workers allocated outside MI
    assert out.loc[("26139", 2022), "addb_extra_worksites"] == 1
    assert out.loc[("26081", 2022), "adda_fruit_share"] == 1.0
    assert out.loc[("26139", 2022), "adda_case_coverage"] == 0.0  # B has no Addendum A rows
    assert out.xs(2019, level="crop_year")["workers_allocated"].isna().all()


def test_addenda_years_default_and_explicit() -> None:
    import pandas as pd

    cases = pd.DataFrame({"fiscal_year": [2019, 2020, 2026]})
    assert addenda.addenda_years(cases, None) == {2020, 2026}
    assert addenda.addenda_years(cases, [2020, 2021]) == {2020, 2021}
