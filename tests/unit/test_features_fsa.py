"""S2-1/S2-2: crop-group map (Q9 rule, duplicates), unmapped rows, NaN vs 0 acres."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.features import fsa

MAP = """crop,crop_type,intended_use,crop_group,rule,mi_planted_acres_per_year,status
BLUEBERRIES,HIGHBUSH,Fresh,FRESH_FRUIT,r,1,proposed
BLUEBERRIES,HIGHBUSH,Blank,FRESH_FRUIT,r,1,proposed
CUCUMBERS,PICKLES,,FRESH_VEG,r,1,proposed
CUCUMBERS,PICKLES,Processed,PROCESSED_VEG,r,1,proposed
CORN,YELLOW,Grain,FIELD_CROP,r,1,proposed
CORN,YELLOW ,Grain,FIELD_CROP,r,0,proposed
"""


@pytest.fixture
def map_path(tmp_path: Path) -> Path:
    p = tmp_path / "map.csv"
    p.write_text(MAP, encoding="utf-8")
    return p


def test_q9_blank_goes_to_unspecified(map_path: Path) -> None:
    g = fsa.load_group_map(map_path).set_index("key")["crop_group"]
    assert g["BLUEBERRIES|HIGHBUSH|BLANK"] == "FRUIT_UNSPECIFIED"
    assert g["CUCUMBERS|PICKLES|"] == "VEG_UNSPECIFIED"
    assert g["BLUEBERRIES|HIGHBUSH|FRESH"] == "FRESH_FRUIT"
    assert len(g) == 5  # the two CORN spellings collapse to one key


def test_as_mapped_policy_keeps_map(map_path: Path) -> None:
    g = fsa.load_group_map(map_path, "as_mapped").set_index("key")["crop_group"]
    assert g["BLUEBERRIES|HIGHBUSH|BLANK"] == "FRESH_FRUIT"


def test_conflicting_spellings_stop(tmp_path: Path) -> None:
    p = tmp_path / "m.csv"
    p.write_text(
        MAP.replace("CORN,YELLOW ,Grain,FIELD_CROP", "CORN,YELLOW ,Grain,OTHER"), encoding="utf-8"
    )
    with pytest.raises(AssertionError, match="two groups"):
        fsa.load_group_map(p)


def _mi(crops: list[tuple[str, str, str, str, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        crops, columns=["STATE_COUNTY_CODE", "CROP", "CROP_TYPE", "INTENDED_USE", "PLANTED_ACRES"]
    )


def test_unmapped_combination_stops(map_path: Path) -> None:
    with pytest.raises(ValueError, match="not in the map"):
        fsa.map_rows(
            _mi([("26001", "KALE", "", "Fresh", 1.0)]),
            fsa.load_group_map(map_path),
            "PLANTED_ACRES",
        )


def test_build_nan_vs_zero_and_conservation(map_path: Path) -> None:
    gm = fsa.load_group_map(map_path)
    mi = _mi(
        [
            ("26001", "BLUEBERRIES", "HIGHBUSH", "Fresh", 10.0),
            ("26001", "CORN", "YELLOW", "Grain", 90.0),
        ]
    )
    out, _rows, _ = fsa.build(
        {2024: ("f.xlsx", mi)}, gm, ["26001", "26003"], [2024], "PLANTED_ACRES"
    )
    o = out.set_index("county_fips")
    assert o.loc["26001", "fsa_fresh_fruit_acres"] == 10
    assert o.loc["26001", "fsa_fresh_veg_acres"] == 0  # observed county, no veg: zero
    assert o.loc["26001", "fsa_fruit_veg_share"] == pytest.approx(0.1)
    assert o.loc["26003", "fsa_missing_county"] == 1
    assert np.isnan(o.loc["26003", "fsa_total_acres"])  # no FSA rows: unobserved
