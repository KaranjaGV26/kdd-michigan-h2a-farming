from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from h2a_exposure.config import Config, load_config


def test_default_config_loads(config: Config, tmp_path: Path) -> None:
    assert config.project.seed == 42
    assert config.paths.raw == (tmp_path / "data" / "raw").resolve()


def test_unknown_key_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump({"project": {"seed": 1, "sed": 2}}))
    with pytest.raises(ValidationError):
        load_config(bad)


def test_paths_resolve_against_config_folder(tmp_path: Path) -> None:
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    cfg_file = nested / "run.yaml"
    cfg_file.write_text(yaml.safe_dump({"paths": {"raw": "../raw"}}))
    assert load_config(cfg_file).paths.raw == (tmp_path / "a" / "raw").resolve()


def test_hash_ignores_paths_but_tracks_parameters(config: Config) -> None:
    moved = config.model_copy(update={"paths": config.paths.resolved(Path("/elsewhere"))})
    assert moved.config_hash() == config.config_hash()
    reseeded = config.model_copy(update={"project": config.project.model_copy(update={"seed": 7})})
    assert reseeded.config_hash() != config.config_hash()
