"""BT-04 on the real saved documents (skipped until they are in data/external/aewr/sources)."""

from __future__ import annotations

import pandas as pd
import pytest

from h2a_exposure.config import default_config_path, load_config
from h2a_exposure.scenarios import inputs, rate_sources

CFG = load_config(default_config_path())
SRC = CFG.paths.external / CFG.scenarios.rate_sources.dir
pytestmark = pytest.mark.skipif(
    not all((SRC / d.file).exists() for d in CFG.scenarios.rate_sources.documents),
    reason="BT-04 source documents not saved",
)


@pytest.fixture(scope="module")
def rates() -> pd.DataFrame:
    return rate_sources.build(CFG)


def test_one_row_per_document_series_and_no_overlap(rates: pd.DataFrame) -> None:
    assert set(rates["rate_type"]) == {"AEWR", "OEWS", "MI_MIN_WAGE"}
    for _, g in rates.groupby(["rate_type", "skill_level"]):
        g = g.sort_values("effective_date")
        ends = g["end_date"].iloc[:-1].tolist()
        assert all(e is not None for e in ends)
        assert all(e < s for e, s in zip(ends, g["effective_date"].iloc[1:], strict=True))


def test_scenario_refs_resolve_to_exactly_one_rate(tmp_path, rates: pd.DataFrame) -> None:  # type: ignore[no-untyped-def]
    p = tmp_path / "r.csv"
    rates.to_csv(p, index=False)
    floors = inputs.scenario_rates(inputs.load_rates(p), CFG)
    assert len(floors) == 2 * len(CFG.scenarios.definitions)


def test_workbook_agrees_with_federal_register() -> None:
    assert rate_sources.cross_check(CFG, SRC)["match"].all()


def test_aewr_rows_agree_with_wage_offers_in_the_data(tmp_path, rates: pd.DataFrame) -> None:  # type: ignore[no-untyped-def]
    cases_path = CFG.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet"
    if not cases_path.exists():
        pytest.skip("case table not built")
    p = tmp_path / "r.csv"
    rates.to_csv(p, index=False)
    chk = inputs.check_aewr(inputs.load_rates(p), pd.read_parquet(cases_path))
    assert chk["tested"].all() and chk["match"].all()
