"""BT-05: Michigan county boundaries, validated against the panel spine.

Reads the Census cartographic county file (zip of the shapefile, under paths.external) and keeps
the Michigan features. The external file is checked against the data in the same run: its
Michigan county FIPS codes must be exactly the 83 counties of the panel spine, with unique keys.
Nothing from the file except the geometry is used.

Output: reports/geo/boundaries_check.csv
Run:    uv run python -m h2a_exposure.geo.boundaries
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)

MI_STATEFP = "26"
# Michigan GeoRef (EPSG:3078): an equal-area-ish projection for the state, for drawing only
CRS = "EPSG:3078"


def path(config: Config) -> Path:
    return config.paths.external / config.geo.boundaries_file


def read(file: Path) -> gpd.GeoDataFrame:
    g = gpd.read_file(f"zip://{file.as_posix()}")
    g = g[g["STATEFP"] == MI_STATEFP].copy()
    g["county_fips"] = g["GEOID"].astype(str)
    return g[["county_fips", "NAME", "geometry"]].rename(columns={"NAME": "boundary_name"})


def validate(g: gpd.GeoDataFrame, spine_fips: set[str]) -> pd.DataFrame:
    """Raise if the boundary counties are not exactly the spine counties."""
    have = set(g["county_fips"])
    checks = pd.DataFrame(
        [
            {"check": "michigan features", "value": len(g), "expected": len(spine_fips)},
            {
                "check": "unique county_fips",
                "value": g["county_fips"].nunique(),
                "expected": len(g),
            },
            {
                "check": "fips format ^26\\d{3}$",
                "value": int(g["county_fips"].str.match(r"^26\d{3}$").sum()),
                "expected": len(g),
            },
            {
                "check": "spine counties without a boundary",
                "value": len(spine_fips - have),
                "expected": 0,
            },
            {
                "check": "boundaries not on the spine",
                "value": len(have - spine_fips),
                "expected": 0,
            },
        ]
    )
    checks["ok"] = checks["value"] == checks["expected"]
    if not checks["ok"].all():
        raise ValueError(f"county boundaries disagree with the spine:\n{checks}")
    return checks


def load(config: Config, spine_fips: set[str] | None = None) -> gpd.GeoDataFrame:
    """Validated Michigan counties, projected for maps."""
    if spine_fips is None:
        panel = pd.read_parquet(config.paths.processed / "panel.parquet", columns=["county_fips"])
        spine_fips = set(panel["county_fips"])
    g = read(path(config))
    validate(g, spine_fips)
    return g.to_crs(CRS)


def run(config: Config) -> pd.DataFrame:
    f = path(config)
    if not f.exists():
        raise FileNotFoundError(f"{f} missing: download {config.geo.boundaries_url} (BT-05)")
    panel = pd.read_parquet(config.paths.processed / "panel.parquet", columns=["county_fips"])
    checks = validate(read(f), set(panel["county_fips"]))
    checks["file"] = config.geo.boundaries_file
    checks["sha256"] = sha256_file(f)
    rep = config.paths.reports / "geo"
    rep.mkdir(parents=True, exist_ok=True)
    checks.to_csv(rep / "boundaries_check.csv", index=False)
    log.info("boundaries: %d Michigan counties = spine", int(checks.loc[0, "value"]))
    return checks


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Validate Michigan county boundaries (BT-05)")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
