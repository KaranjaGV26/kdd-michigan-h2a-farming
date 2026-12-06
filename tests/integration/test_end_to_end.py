"""The whole pipeline on synthetic inputs: sample → run → metrics + provenance on disk."""

import json
from pathlib import Path

from click.testing import CliRunner

from h2a_exposure.cli import main
from h2a_exposure.config import load_config


def test_sample_then_run(config_file: Path) -> None:
    runner = CliRunner()
    for command in ("sample", "run"):
        result = runner.invoke(main, [command, "--config", str(config_file)])
        assert result.exit_code == 0, result.output

    config = load_config(config_file)
    report = json.loads((config.paths.reports / "metrics.json").read_text())
    assert report["metrics"]
    assert report["provenance"]["config_hash"] == config.config_hash()
    sidecars = list(config.paths.processed.glob("*.meta.json"))
    sidecars += list(config.paths.models.glob("*.meta.json"))
    assert sidecars, "every output should have a provenance sidecar"


def test_sample_never_overwrites_raw(config_file: Path) -> None:
    runner = CliRunner()
    runner.invoke(main, ["sample", "--config", str(config_file)])
    raw = load_config(config_file).paths.interim / "samples"
    before = {p: p.stat().st_mtime_ns for p in raw.iterdir()}
    runner.invoke(main, ["sample", "--config", str(config_file)])
    assert {p: p.stat().st_mtime_ns for p in raw.iterdir()} == before
