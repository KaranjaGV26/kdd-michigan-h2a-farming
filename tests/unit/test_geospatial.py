import geopandas as gpd
import pytest
from shapely.geometry import Point

from h2a_exposure.config import Config
from h2a_exposure.geospatial import compute_crs, make_sample_layers, require_crs, summarize_zones


def test_missing_crs_is_an_error() -> None:
    with pytest.raises(ValueError, match="no CRS"):
        require_crs(gpd.GeoDataFrame(geometry=[Point(0, 0)]), "pts")


def test_geographic_compute_crs_is_rejected() -> None:
    _, zones = make_sample_layers()
    with pytest.raises(ValueError, match="not projected"):
        compute_crs(zones, "EPSG:4326")


def test_utm_zone_is_estimated() -> None:
    _, zones = make_sample_layers(origin=(10.0, 50.0))
    assert compute_crs(zones, None).to_epsg() == 32632  # UTM 32N


def test_zone_summary(config: Config) -> None:
    points, zones = make_sample_layers(seed=0)
    out = summarize_zones(points, zones, config.geospatial)
    assert out.crs.to_string() == config.geospatial.storage_crs
    assert len(out) == len(zones)
    assert 0 < out["n_points"].sum() < len(points)  # some points fall outside every zone
    # ~0.01° cells at 50°N are roughly 0.7 km × 1.1 km
    assert out["area_km2"].between(0.6, 0.9).all()
