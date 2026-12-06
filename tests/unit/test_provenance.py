import json
from pathlib import Path

from h2a_exposure.config import Config
from h2a_exposure.provenance import build_metadata, sidecar_path, write_json, write_metadata


def test_metadata_sidecar_records_config_and_inputs(config: Config, tmp_path: Path) -> None:
    output = tmp_path / "out.parquet"
    meta = build_metadata(config, stage="unit", inputs=[tmp_path / "in.csv"], extra={"k": 1})
    path = write_metadata(output, meta)

    assert path == sidecar_path(output) == tmp_path / "out.parquet.meta.json"
    saved = json.loads(path.read_text())
    assert saved["config_hash"] == config.config_hash()
    assert saved["seed"] == config.project.seed
    assert saved["inputs"] == [str(tmp_path / "in.csv")]
    assert saved["k"] == 1


def test_write_json_leaves_no_temp_files(tmp_path: Path) -> None:
    write_json(tmp_path / "x.json", {"a": 1})
    assert [p.name for p in tmp_path.iterdir()] == ["x.json"]
