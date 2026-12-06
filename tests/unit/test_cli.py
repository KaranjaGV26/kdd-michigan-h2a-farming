from pathlib import Path

from click.testing import CliRunner

from h2a_exposure.cli import main


def test_help() -> None:
    result = CliRunner().invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "validate" in result.output


def test_validate_prints_hash(config_file: Path) -> None:
    result = CliRunner().invoke(main, ["validate", "--config", str(config_file)])
    assert result.exit_code == 0, result.output
    assert "hash:" in result.output
