"""Archetype helpers on small hand-made inputs (unit tests; no project data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from h2a_exposure.cluster import archetypes
from h2a_exposure.config import ClusterConfig, Config
from h2a_exposure.geo.boundaries import validate


def test_name_uses_strong_centroid_features_only() -> None:
    c = pd.Series({"share_fresh_fruit": 2.0, "log_h2a_workers": -1.0, "gap_asinh": 0.2})
    assert archetypes.name(c, 0.75) == "high fresh fruit, low H-2A workers"
    assert archetypes.name(c * 0.1, 0.75) == "near the state average"


def test_relabel_by_size_puts_most_workers_first() -> None:
    lab = np.array([0, 0, 1, 2])
    w = pd.Series([1.0, 1.0, 50.0, 5.0])
    assert archetypes.relabel_by_size(lab, w).tolist() == [3, 3, 1, 2]


def test_select_k_finds_separated_groups_and_respects_k_min() -> None:
    rng = np.random.default_rng(0)
    centers = np.array([[0, 0], [8, 0], [0, 8], [8, 8]])
    z = np.vstack([c + rng.normal(0, 0.3, (15, 2)) for c in centers])
    cfg = Config(cluster=ClusterConfig(k_min=3, k_max=6, n_init=5))
    sel, k = archetypes.select_k(z, cfg)
    assert k == 4
    assert not sel.loc[sel["k"] == 2, "eligible"].iloc[0]


def test_boundaries_validate_rejects_mismatch() -> None:
    import geopandas as gpd
    from shapely.geometry import Point

    g = gpd.GeoDataFrame({"county_fips": ["26001", "26003"]}, geometry=[Point(0, 0), Point(1, 1)])
    assert validate(g, {"26001", "26003"})["ok"].all()
    with pytest.raises(ValueError, match="disagree"):
        validate(g, {"26001", "26005"})
