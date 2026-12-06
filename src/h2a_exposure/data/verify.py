"""S0-2: verify data/raw against data/MANIFEST.csv and check every required input exists.

Re-hashes every live raw file (no shortcuts) and checks the required inputs listed in
`data.required` / `data.required_nass_files`. Writes reports/discovery/verify_data.csv.
Exit status 1 if any check fails.  Run:  uv run python -m h2a_exposure.data.verify
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging
from .stage_raw import LIVE_STATUSES, repo_root

log = logging.getLogger(__name__)


def verify(config: Config) -> pd.DataFrame:
    if not config.paths.manifest.exists():
        raise SystemExit("no data/MANIFEST.csv: run stage_raw first")
    m = pd.read_csv(config.paths.manifest, dtype=str, keep_default_na=False)
    live = m[m["status"].isin(LIVE_STATUSES)]
    checks: list[dict[str, str]] = []

    for r in live.itertuples():
        path = repo_root() / r.dest_path
        if not path.exists():
            checks.append(
                {"check": "hash", "item": r.dest_path, "result": "FAIL", "detail": "file missing"}
            )
            continue
        size_ok = str(path.stat().st_size) == r.size_bytes
        sha_ok = size_ok and sha256_file(path) == r.sha256
        checks.append(
            {
                "check": "hash",
                "item": r.dest_path,
                "result": "PASS" if sha_ok else "FAIL",
                "detail": "" if sha_ok else ("size differs" if not size_ok else "sha256 differs"),
            }
        )

    # every file under data/raw must be in the manifest
    listed = set(live["dest_path"])
    for p in sorted(config.paths.raw.rglob("*")):
        if p.is_file() and p.name != ".gitkeep":
            key = p.resolve().relative_to(repo_root()).as_posix()
            if key not in listed:
                checks.append(
                    {
                        "check": "unlisted",
                        "item": key,
                        "result": "FAIL",
                        "detail": "not in manifest",
                    }
                )

    sel = live[live["selected"] == "True"]
    for kind, years in config.data.required.items():
        for year in years:
            hit = sel[(sel["kind"] == kind) & (sel["fiscal_or_crop_year"] == str(year))]
            expected = 2 if (kind == "h2a_addendum_a" and year == 2025) else 1
            ok = len(hit) == expected
            detail = "; ".join(hit["dest_path"]) if len(hit) else "MISSING"
            if not ok and len(hit):
                detail = f"expected {expected} selected file(s), found {len(hit)}: {detail}"
            checks.append(
                {
                    "check": f"required:{kind}",
                    "item": str(year),
                    "result": "PASS" if ok else "FAIL",
                    "detail": detail,
                }
            )
    for name in config.data.required_nass_files:
        hit = sel[(sel["kind"] == "nass") & sel["dest_path"].str.endswith("/" + name)]
        checks.append(
            {
                "check": "required:nass",
                "item": name,
                "result": "PASS" if len(hit) == 1 else "FAIL",
                "detail": "; ".join(hit["dest_path"]) or "MISSING",
            }
        )

    out = pd.DataFrame(checks)
    path = config.paths.reports / "discovery" / "verify_data.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    summary = out.groupby(["check", "result"]).size().unstack(fill_value=0)
    log.info("verify-data summary:\n%s", summary.to_string())
    for r in out[out["result"] == "FAIL"].itertuples():
        log.error("FAIL %s %s: %s", r.check, r.item, r.detail)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="verify raw data against the manifest")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--log-level", default=None)
    args = parser.parse_args(argv)
    setup_logging(args.log_level)
    out = verify(load_config(args.config or default_config_path()))
    n_fail = int((out["result"] == "FAIL").sum())
    log.info("%d checks, %d FAIL", len(out), n_fail)
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
