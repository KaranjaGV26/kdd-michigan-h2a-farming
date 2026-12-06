"""S2-6: invariants on the real panel (skipped until `panel.spine` has run)."""

from __future__ import annotations

import pandas as pd
import pytest

from h2a_exposure.config import default_config_path, load_config

CFG = load_config(default_config_path())
PANEL = CFG.paths.processed / "panel.parquet"
pytestmark = pytest.mark.skipif(not PANEL.exists(), reason="panel not built")


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return pd.read_parquet(PANEL)


def test_spine(panel: pd.DataFrame) -> None:
    assert len(panel) == 83 * len(CFG.fsa.crop_years)
    assert not panel.duplicated(["county_fips", "crop_year"]).any()
    assert panel["county_fips"].str.match(r"^26\d{3}$").all()


def test_workers_match_case_table(panel: pd.DataFrame) -> None:
    cases = pd.read_parquet(CFG.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
    assert panel["workers_certified"].sum() == cases["workers_certified"].sum()


def test_missing_fsa_counties_are_nan(panel: pd.DataFrame) -> None:
    miss = panel[panel["fsa_missing_county"] == 1]
    assert set(miss["county_fips"]) == {"26039", "26083"}  # Crawford; Keweenaw 2019+ (D17)
    assert miss["fsa_total_acres"].isna().all()


def test_addenda_unobserved_before_2020(panel: pd.DataFrame) -> None:
    early = panel[panel["crop_year"] < 2020]
    for c in [
        "workers_allocated",
        "addb_extra_worksites",
        "addb_housing_sites",
        "adda_fruit_share",
    ]:
        assert early[c].isna().all(), c
    late = panel[panel["crop_year"].between(2020, 2025)]
    assert late["workers_allocated"].notna().all()
    # D47: FY2026 has a main file but no addenda -> crop year 2026 is unobserved, never 0
    y26 = panel[panel["crop_year"] == 2026]
    if len(y26):
        assert (y26["addenda_observed"] == 0).all() and (y26["addb_observed"] == 0).all()
        assert (
            y26[["workers_allocated", "addb_housing_sites", "adda_fruit_share"]].isna().all().all()
        )


def test_nass_period_mapping(panel: pd.DataFrame) -> None:
    m = panel.groupby("crop_year")["nass_census_year"].unique().map(list).to_dict()
    assert all(m[y] == [2017] for y in range(2016, 2022)) and all(
        m[y] == [2022] for y in range(2022, 2026)
    )
