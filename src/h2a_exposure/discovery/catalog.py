"""S0-3: file catalog. One row per raw file plus one row per required input that is missing.

Writes reports/discovery/file_catalog.csv and asserts that every required input maps to
exactly one selected file (FY2025 Addendum A: two, by design).
Run:  uv run python -m h2a_exposure.discovery.catalog
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)


def build_catalog(config: Config) -> pd.DataFrame:
    m = pd.read_csv(config.paths.manifest, dtype=str, keep_default_na=False)
    cat = pd.DataFrame(
        {
            "kind": m["kind"],
            "year": m["fiscal_or_crop_year"],
            "quarter": m["quarter"],
            "form": m["form"],
            "size_mb": (m["size_bytes"].astype(int) / 1e6).round(2),
            "path": m["dest_path"].where(m["dest_path"] != "", m["source_path"]),
            "status": m["status"],
            "selected": m["selected"],
            "selected_reason": m["selected_reason"],
            "flag": m["flag"],
        }
    )
    cat["required"] = False
    missing = []
    for kind, years in config.data.required.items():
        for y in years:
            mask = (cat["kind"] == kind) & (cat["year"] == str(y))
            cat.loc[mask & (cat["selected"] == "True"), "required"] = True
            if not (mask & (cat["selected"] == "True")).any():
                missing.append(
                    {
                        "kind": kind,
                        "year": str(y),
                        "status": "MISSING",
                        "selected": "False",
                        "required": True,
                        "selected_reason": "required input not on disk: see docs/handoffs/browser_tasks.md",
                    }
                )
    for name in config.data.required_nass_files:
        cat.loc[(cat["kind"] == "nass") & cat["path"].str.endswith("/" + name), "required"] = True
    out = pd.concat([cat, pd.DataFrame(missing)], ignore_index=True)
    return out.sort_values(["kind", "year", "form", "path"], na_position="last").reset_index(
        drop=True
    )


def check_mapping(cat: pd.DataFrame, config: Config) -> pd.DataFrame:
    rows = []
    for kind, years in config.data.required.items():
        for y in years:
            sel = cat[(cat["kind"] == kind) & (cat["year"] == str(y)) & (cat["selected"] == "True")]
            expected = 2 if (kind == "h2a_addendum_a" and y == 2025) else 1
            rows.append(
                {
                    "kind": kind,
                    "year": y,
                    "expected_files": expected,
                    "selected_files": len(sel),
                    "pass": len(sel) == expected,
                    "files": "; ".join(Path(p).name for p in sel["path"]),
                }
            )
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="S0-3 file catalog")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    config = load_config(args.config or default_config_path())
    cat = build_catalog(config)
    out = config.paths.reports / "discovery"
    out.mkdir(parents=True, exist_ok=True)
    cat.to_csv(out / "file_catalog.csv", index=False)
    mapping = check_mapping(cat, config)
    mapping.to_csv(out / "file_catalog_required_mapping.csv", index=False)
    bad = mapping[~mapping["pass"]]
    log.info(
        "catalog: %d rows; required inputs mapped: %d/%d",
        len(cat),
        mapping["pass"].sum(),
        len(mapping),
    )
    for r in bad.itertuples():
        log.warning(
            "required %s %s: %d selected (expected %d)",
            r.kind,
            r.year,
            r.selected_files,
            r.expected_files,
        )


if __name__ == "__main__":
    main()
