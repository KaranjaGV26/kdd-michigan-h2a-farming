"""Command line entry point: `kdd-michigan-h2a-farming --help`."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import click

from . import __version__, pipeline
from .config import load_config
from .settings import get_settings

config_option = click.option(
    "-c",
    "--config",
    "config_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="YAML run config (default: $CONFIG_PATH or configs/default.yaml).",
)


def _config_path(given: Path | None) -> Path:
    return given or get_settings().config_path


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="kdd-michigan-h2a-farming")
@click.option("--log-level", default=None, help="DEBUG, INFO, WARNING or ERROR.")
def main(log_level: str | None) -> None:
    """County-level forecast of Michigan H-2A labor demand from crop acreage, reliance gap, archetypes and AEWR wage-bill exposure (CIS-635 KDD project)"""
    logging.basicConfig(
        level=(log_level or get_settings().log_level).upper(),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )


@main.command()
@config_option
def validate(config_path: Path | None) -> None:
    """Check a config file and print its hash and resolved paths."""
    config = load_config(_config_path(config_path))
    click.echo(f"config: {config.source}")
    click.echo(f"hash:   {config.config_hash()}")
    for name, value in config.paths:
        click.echo(f"  {name:<10} {value}")


@main.command()
@config_option
def sample(config_path: Path | None) -> None:
    """Write small synthetic inputs into data/interim/samples (never data/raw)."""
    config = load_config(_config_path(config_path))
    for path in pipeline.make_samples(config):
        click.echo(path)


@main.command()
@config_option
def run(config_path: Path | None) -> None:
    """Run the pipeline and write reports/metrics.json."""
    config = load_config(_config_path(config_path))
    metrics = pipeline.run(config)
    click.echo(json.dumps(metrics, indent=2, default=str))


if __name__ == "__main__":
    main()
