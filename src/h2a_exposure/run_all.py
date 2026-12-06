"""Run the whole pipeline in order, from the raw files to the report (E10, Sprint 7).

Every stage is the module's own `main(argv)`, called in-process with the same `--config`, so
running this is the same as typing the stage commands one by one (README → Pipeline). A failing
stage stops the run; `data.verify` stops it if any raw file changed since staging.

Run:
    uv run python -m h2a_exposure.run_all                      # all stages
    uv run python -m h2a_exposure.run_all --from models.hurdle # resume from a stage
    uv run python -m h2a_exposure.run_all --only viz.figures report.build
    uv run python -m h2a_exposure.run_all --notebooks          # also re-execute notebooks 01-12
    uv run python -m h2a_exposure.run_all --list
"""

from __future__ import annotations

import argparse
import importlib
import logging
import subprocess
import sys
import time
from pathlib import Path

from .utils.logs import setup_logging

log = logging.getLogger(__name__)

# (module under h2a_exposure, what it produces)
STAGES: list[tuple[str, str]] = [
    ("data.verify", "raw files re-hashed against data/MANIFEST.csv"),
    ("harmonize.h2a", "Michigan certified H-2A cases, one row per case"),
    ("geo.geocode", "worksite county for every case"),
    ("harmonize.county_year", "certified workers per county x crop year (the target)"),
    ("harmonize.housing", "Addendum B Housing features"),
    ("features.fsa", "FSA planted acres per crop group"),
    ("features.nass", "NASS Census features mapped to crop years"),
    ("features.addenda", "Addendum A crop shares, Addendum B worksites"),
    ("features.fsa_timing", "early-August vs final FSA snapshot ratios"),
    ("panel.spine", "the county x crop-year panel (all joins)"),
    ("models.baselines", "persistence / mean3 / NNLS backtest"),
    ("models.hurdle", "hurdle models, classifier metrics, importance, forecast"),
    ("models.gap", "reliance gap ranking"),
    ("scenarios.rate_sources", "wage rates read from the official documents"),
    ("scenarios.exposure", "wage-bill scenarios A/B/C, rates checked against offers"),
    ("geo.boundaries", "county boundaries checked against the spine"),
    ("cluster.archetypes", "county archetypes"),
    ("viz.figures", "report figures and maps"),
    ("report.build", "reports/final/report.md"),
]
NOTEBOOKS = [f"{i:02d}" for i in range(1, 13)]


def select(start: str | None, only: list[str] | None) -> list[str]:
    names = [s for s, _ in STAGES]
    for n in [start, *(only or [])]:
        if n is not None and n not in names:
            raise SystemExit(f"unknown stage {n!r}; see --list")
    if only:
        return [n for n in names if n in only]
    return names[names.index(start) :] if start else names


def run_stage(name: str, config: Path | None) -> float:
    mod = importlib.import_module(f"h2a_exposure.{name}")
    argv = ["--config", str(config)] if config else []
    t0 = time.perf_counter()
    try:
        mod.main(argv)
    except SystemExit as e:  # data.verify exits 0 on success, 1 on a failed check
        if e.code not in (0, None):
            raise SystemExit(f"stage {name} failed (exit {e.code})") from e
    return time.perf_counter() - t0


def run_notebooks(root: Path) -> None:
    builder = root / "notebooks" / "build_notebooks.py"
    for nb in NOTEBOOKS:
        log.info("notebook %s", nb)
        subprocess.run([sys.executable, str(builder), nb], check=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the pipeline end to end")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--from", dest="start", default=None, help="first stage to run")
    parser.add_argument("--only", nargs="+", default=None, help="run only these stages")
    parser.add_argument("--notebooks", action="store_true", help="re-execute notebooks 01-12 after")
    parser.add_argument("--list", action="store_true", help="list the stages and exit")
    args = parser.parse_args(argv)
    setup_logging()
    if args.list:
        for i, (n, what) in enumerate(STAGES, 1):
            print(f"{i:2d}. {n:24s} {what}")
        return
    total = 0.0
    for name in select(args.start, args.only):
        log.info("=== stage %s", name)
        dt = run_stage(name, args.config)
        total += dt
        log.info("=== stage %s done in %.1fs", name, dt)
    if args.notebooks:
        run_notebooks(Path(__file__).resolve().parents[2])
    log.info("pipeline finished in %.1fs", total)


if __name__ == "__main__":
    main()
