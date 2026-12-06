"""Shared fixtures.

Tests never touch the real data/ folder: the `config` fixture copies the project's
default config into a temporary directory, so every resolved path lands there.
"""

import shutil
from pathlib import Path

import pytest

from h2a_exposure.config import Config, load_config

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "default.yaml"


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    target = tmp_path / "configs" / "default.yaml"
    target.parent.mkdir()
    shutil.copy(DEFAULT_CONFIG, target)
    return target


@pytest.fixture
def config(config_file: Path) -> Config:
    """The default config with every path inside tmp_path."""
    return load_config(config_file)
