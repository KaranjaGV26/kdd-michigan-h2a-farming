"""S1-5: invariants and Sprint 0 anchors on the real harmonized tables.

Skipped when the interim tables are not built; build them with
  uv run python -m h2a_exposure.harmonize.h2a
  uv run python -m h2a_exposure.geo.geocode
  uv run python -m h2a_exposure.harmonize.county_year
"""

from __future__ import annotations

import pandas as pd
import pytest

from h2a_exposure.config import default_config_path, load_config

CFG = load_config(default_config_path())
H2A = CFG.paths.interim / "h2a"
pytestmark = pytest.mark.skipif(
    not (H2A / "h2a_county_year.parquet").exists(), reason="harmonized tables not built"
)
A = CFG.discovery.anchors


@pytest.fixture(scope="module")
def cases() -> pd.DataFrame:
    return pd.read_parquet(H2A / "h2a_mi_cases_geo.parquet")


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return pd.read_parquet(H2A / "h2a_county_year.parquet")


def test_unique_case_per_fiscal_year(cases: pd.DataFrame) -> None:
    assert not cases.duplicated(["fiscal_year", "case_number"]).any()


def test_fy2020_2025_anchors(cases: pd.DataFrame) -> None:
    c = cases[cases["fiscal_year"].between(2020, 2025)]
    assert len(c) == A["fy2020_2025_mi_cases"]
    assert c["workers_certified"].sum() == A["fy2020_2025_mi_workers"]


def test_fy2019_certified_cases(cases: pd.DataFrame) -> None:
    # 262 certified MI rows in FY2019, two of them sub rows of a case -> 260 cases
    assert (cases["fiscal_year"] == 2019).sum() == 260


def test_all_cases_located_in_michigan(cases: pd.DataFrame) -> None:
    assert cases["county_fips"].dropna().str.match(r"^26\d{3}$").all()
    assert cases["county_fips"].notna().all()


def test_panel_spine_and_conservation(panel: pd.DataFrame, cases: pd.DataFrame) -> None:
    assert len(panel) == 83 * len(CFG.fsa.crop_years)
    assert not panel.duplicated(["county_fips", "crop_year"]).any()
    in_window = cases["crop_year"].isin(CFG.fsa.crop_years)
    assert panel["workers_certified"].sum() == cases.loc[in_window, "workers_certified"].sum()


def test_truncation_flag(panel: pd.DataFrame) -> None:
    last = max(CFG.h2a.fiscal_years)
    t = panel.groupby("crop_year")["h2a_year_truncated"].max()
    assert t[last] == 1 and (t.drop(last) == 0).all()
