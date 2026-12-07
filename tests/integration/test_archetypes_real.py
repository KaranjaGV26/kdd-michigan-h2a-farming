"""Archetypes, boundaries and figures on the real outputs (skipped until they exist)."""

from __future__ import annotations

import pandas as pd
import pytest

from h2a_exposure.config import default_config_path, load_config

CFG = load_config(default_config_path())
REP = CFG.paths.reports
ARCH = REP / "cluster" / "archetypes.csv"
pytestmark = pytest.mark.skipif(not ARCH.exists(), reason="archetypes not built")


def test_every_fsa_county_has_one_archetype() -> None:
    a = pd.read_csv(ARCH, dtype={"county_fips": str})
    panel = pd.read_parquet(CFG.paths.processed / "panel.parquet")
    last = panel[panel["crop_year"] == CFG.models.test_year]
    fsa = set(last.loc[last["fsa_missing_county"] == 0, "county_fips"])
    assert set(a["county_fips"]) == fsa
    assert a["county_fips"].is_unique
    sel = pd.read_csv(REP / "cluster" / "k_selection.csv")
    k = int(sel.loc[sel["chosen"], "k"].iloc[0])
    assert CFG.cluster.k_min <= k <= CFG.cluster.k_max
    assert sorted(a["archetype"].unique()) == list(range(1, k + 1))


def test_profile_conserves_counties_and_workers() -> None:
    prof = pd.read_csv(REP / "cluster" / "archetype_profile.csv")
    feat = pd.read_csv(REP / "cluster" / "archetype_features.csv")
    assert prof["counties"].sum() == len(feat)
    assert prof["h2a_workers_mean"].sum() == pytest.approx(feat["workers_certified"].sum())


def test_boundaries_match_spine_and_figures_exist() -> None:
    chk = pd.read_csv(REP / "geo" / "boundaries_check.csv")
    assert chk["ok"].all()
    figs = sorted(p.name for p in (REP / "figures").glob("fig*.png"))
    assert len(figs) == 12  # fig1-fig12 (fig11-12: latest crop year, for the slides)
