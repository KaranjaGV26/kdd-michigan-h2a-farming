"""Geospatial stage: explicit CRS handling and a points-in-zones spatial join.

Conventions encoded here:
* Every layer must carry a CRS; a missing CRS is an error, never a guess.
* Storage CRS (config.geospatial.storage_crs, usually EPSG:4326) is for files and maps.
  Areas and distances are computed in a projected CRS (compute_crs, or the local UTM
  zone estimated from the data). Reprojection is always explicit.
* If the project has a spatial database, do joins there instead (e.g. PostGIS
  ST_Intersects) and keep this module for file-based work.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import CRS
from shapely.geometry import Point, box

from .config import Config, GeospatialConfig
from .provenance import build_metadata, write_metadata

log = logging.getLogger(__name__)

OUTPUT_FILE = "zone_summary.parquet"


def require_crs(gdf: gpd.GeoDataFrame, name: str) -> gpd.GeoDataFrame:
    if gdf.crs is None:
        raise ValueError(f"layer {name!r} has no CRS; set it explicitly with .set_crs(...)")
    return gdf


def compute_crs(gdf: gpd.GeoDataFrame, configured: str | None) -> CRS:
    """The projected CRS used for area/distance: configured, or the local UTM zone."""
    if configured:
        crs = CRS.from_user_input(configured)
        if not crs.is_projected:
            raise ValueError(f"compute_crs {configured!r} is not projected (units must be meters)")
        return crs
    estimated = gdf.estimate_utm_crs()
    if estimated is None:
        raise ValueError("could not estimate a UTM zone; set geospatial.compute_crs")
    return estimated


def make_sample_layers(
    seed: int = 42, origin: tuple[float, float] = (10.0, 50.0), cell_deg: float = 0.01
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """A 3×3 grid of square zones and random points with a value column (EPSG:4326)."""
    rng = np.random.default_rng(seed)
    lon0, lat0 = origin
    zones = gpd.GeoDataFrame(
        {
            "zone_id": [f"z{r}{c}" for r in range(3) for c in range(3)],
            "geometry": [
                box(
                    lon0 + c * cell_deg,
                    lat0 + r * cell_deg,
                    lon0 + (c + 1) * cell_deg,
                    lat0 + (r + 1) * cell_deg,
                )
                for r in range(3)
                for c in range(3)
            ],
        },
        crs="EPSG:4326",
    )
    n = 300
    lons = rng.uniform(lon0 - cell_deg, lon0 + 4 * cell_deg, n)  # some fall outside every zone
    lats = rng.uniform(lat0, lat0 + 3 * cell_deg, n)
    points = gpd.GeoDataFrame(
        {
            "point_id": np.arange(n),
            "value": rng.normal(20, 5, n).round(2),
            "geometry": [Point(x, y) for x, y in zip(lons, lats, strict=True)],
        },
        crs="EPSG:4326",
    )
    return points, zones


def summarize_zones(
    points: gpd.GeoDataFrame, zones: gpd.GeoDataFrame, cfg: GeospatialConfig
) -> gpd.GeoDataFrame:
    """Per zone: point count, mean value, area (km²) and point density, in storage CRS."""
    require_crs(points, "points")
    require_crs(zones, "zones")
    crs = compute_crs(zones, cfg.compute_crs)
    zones_p = zones.to_crs(crs)
    points_p = points.to_crs(crs)

    joined = gpd.sjoin(
        points_p, zones_p[[cfg.zone_id, "geometry"]], predicate="within", how="inner"
    )
    stats = joined.groupby(cfg.zone_id)[cfg.value_column].agg(n_points="size", mean_value="mean")

    out = zones_p.merge(stats, left_on=cfg.zone_id, right_index=True, how="left")
    out["n_points"] = out["n_points"].fillna(0).astype(int)
    out["area_km2"] = out.geometry.area / 1e6
    out["points_per_km2"] = out["n_points"] / out["area_km2"]
    return out.to_crs(cfg.storage_crs)


def make_sample(config: Config) -> list[Path]:
    cfg = config.geospatial
    points, zones = make_sample_layers(seed=config.project.seed)
    paths = []
    for gdf, name in ((points, cfg.points), (zones, cfg.zones)):
        path = (config.paths.interim / "samples") / name
        if path.exists():
            log.info("kept existing %s", path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            gdf.to_file(path, driver="GeoJSON")
            log.info("wrote %s", path)
        paths.append(path)
    return paths


def run(config: Config) -> dict[str, Any]:
    cfg = config.geospatial
    points_src, zones_src = (
        (config.paths.interim / "samples") / cfg.points,
        (config.paths.interim / "samples") / cfg.zones,
    )
    points = gpd.read_file(points_src)
    zones = gpd.read_file(zones_src)

    summary = summarize_zones(points, zones, cfg)
    out = config.paths.processed / OUTPUT_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    summary.to_parquet(out)  # GeoParquet: keeps geometry and CRS

    matched = int(summary["n_points"].sum())
    metrics = {
        "n_zones": len(summary),
        "n_points": len(points),
        "n_points_in_zones": matched,
        "n_points_outside": len(points) - matched,
        "mean_points_per_km2": float(pd.to_numeric(summary["points_per_km2"]).mean()),
    }
    write_metadata(
        out,
        build_metadata(
            config,
            stage="geospatial",
            inputs=[points_src, zones_src],
            extra={
                "compute_crs": compute_crs(zones, cfg.compute_crs).to_string(),
                "metrics": metrics,
            },
        ),
    )
    log.info("geospatial: %s", metrics)
    return metrics
