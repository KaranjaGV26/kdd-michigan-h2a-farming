"""Run configuration: one strict, validated YAML file per run.

* Every parameter that changes results lives in the YAML file, not in code.
* Unknown keys are errors, so a typo fails loudly instead of being ignored.
* Relative paths are resolved against the config file's folder, so a config behaves
  the same whichever directory a command is started from.
* `config_hash()` fingerprints the parameters (not the paths) and is recorded next to
  every output, so any result can be traced back to the exact settings that made it.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ProjectConfig(StrictModel):
    name: str = "kdd-michigan-h2a-farming"
    seed: int = 42


class PathsConfig(StrictModel):
    raw: Path = Path("../data/raw")
    interim: Path = Path("../data/interim")
    processed: Path = Path("../data/processed")
    external: Path = Path("../data/external")
    models: Path = Path("../models")
    reports: Path = Path("../reports")
    legacy: Path = Path("../data/legacy")
    manifest: Path = Path("../data/MANIFEST.csv")
    raw_cache: Path = Path("../data/interim/raw_cache")
    docs: Path = Path("../docs")

    def resolved(self, base: Path) -> PathsConfig:
        return self.model_copy(
            update={
                name: value if value.is_absolute() else (base / value).resolve()
                for name, value in self
            }
        )


class DataConfig(StrictModel):
    """Raw-data staging (S0-2). Only `stage_raw` ever looks at `source_data_root`."""

    # Folder to copy new raw files FROM (e.g. a Drive download folder). None = data/raw is
    # already populated (in-place staging: register, hash and lock what is there).
    source_data_root: Path | None = None
    # Sub-folders under paths.raw (and paths.legacy) for files copied from source_data_root.
    layout: dict[str, str] = Field(default_factory=dict)
    all_fsa_snapshots: bool = False
    min_free_gb: float = Field(2.0, ge=0)
    make_read_only: bool = True
    # Inputs every later stage needs: kind -> list of years (verify.py checks each).
    required: dict[str, list[int]] = Field(default_factory=dict)
    required_nass_files: list[str] = Field(default_factory=list)


class H2AConfig(StrictModel):
    fiscal_years: list[int] = Field(default_factory=lambda: list(range(2016, 2027)))
    michigan_values: list[str] = Field(default_factory=lambda: ["MI", "MICHIGAN"])
    certified_substring: str = "CERTIFICATION"
    field_map: Path = Path("field_map.csv")  # relative to the configs/ folder
    # FY2026 wage-tier thresholds ($/hr), used for the S0-4 profile and later scenarios.
    wage_thresholds: dict[str, float] = Field(default_factory=dict)
    skill_ii_min_experience_months: int = 3


class GeoConfig(StrictModel):
    """S1-3 worksite geocoding (D30; precedence is PROVISIONAL, Q5)."""

    # Which source wins when county text and ZIP disagree: county_text (default) or zip.
    precedence: Literal["county_text", "zip"] = "county_text"
    # Census 2020 ZCTA5 -> county relationship file, relative to paths.external (BT-07).
    # Missing file = the ZIP check is skipped and every disagreement counts as a conflict.
    zcta_county_file: str = "zip_county/tab20_zcta520_county20_natl.txt"
    # BT-05: Census cartographic county boundaries (zip of the shapefile), under paths.external.
    # Validated in code: the Michigan features must be exactly the 83 spine counties.
    boundaries_file: str = "boundaries/cb_2023_us_county_500k.zip"
    boundaries_url: str = (
        "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip"
    )


class AddendaConfig(StrictModel):
    """S2-5 FY2020+ addendum features (D27, D36)."""

    # Addendum B worksite allocation (sensitivity only; the target stays on the primary
    # worksite): weights proportional to the workers listed per worksite, or equal.
    allocation: Literal["listed_workers", "equal"] = "listed_workers"
    # Crop words in Addendum A activity text beyond the FSA crop names (vocabulary choice,
    # reported with its match rate). Keys: FRUIT, VEG, NURSERY_HORT, FIELD.
    extra_crop_keywords: dict[str, list[str]] = Field(default_factory=dict)


class FSAConfig(StrictModel):
    crop_years: list[int] = Field(default_factory=lambda: list(range(2016, 2026)))
    sheet: str = "county_data"
    michigan_state_code: str = "26"
    snapshot_check_year: int = 2019
    crop_group_map: Path = Path("fsa_crop_group_map.csv")  # relative to the configs/ folder
    acre_column: str = "PLANTED_ACRES"
    # Q9 (PROVISIONAL): fruit/veg rows whose INTENDED_USE is "Blank" or empty go to
    # FRUIT_UNSPECIFIED / VEG_UNSPECIFIED ("unspecified") or stay as mapped ("as_mapped").
    blank_use_policy: Literal["unspecified", "as_mapped"] = "unspecified"


class NASSConfig(StrictModel):
    census_years: list[int] = Field(default_factory=lambda: [2017, 2022])
    state_series_crops: list[str] = Field(default_factory=list)
    # Census features (names from discovery.nass_profile.CANDIDATES) used in the panel.
    features: list[str] = Field(default_factory=list)
    # Census year -> [first, last] crop year it describes (E4-1).
    census_for_crop_years: dict[int, list[int]] = Field(default_factory=dict)


class GBMParams(StrictModel):
    max_iter: int = 200
    learning_rate: float = 0.05
    max_leaf_nodes: int = 8
    min_samples_leaf: int = 20
    l2_regularization: float = 1.0


class HurdleConfig(StrictModel):
    """S4-1: P(workers > 0) x E[workers | > 0]; lag features are built from the panel target."""

    # panel columns of the target year t + 1 ("given what a county plants"); lags are added in code
    plant_features: list[str] = Field(default_factory=list)
    census_features: list[str] = Field(default_factory=list)  # GBM only (they have NaN)
    gbm: GBMParams = GBMParams()
    tweedie_power: float = 1.5
    forecast_origin: int | None = None  # fit <= origin, predict origin + 1 (may be truncated)
    permutation_repeats: int = 20
    random_state: int = 0


class GapConfig(StrictModel):
    """S4-2: reliance gap = actual - what the county's crops predict (no lagged workers)."""

    census_features: list[str] = Field(default_factory=list)  # crop structure, no labor columns
    min_years_positive: int = 7  # of the complete crop years, for the 'persistent' flag
    sign_test_alpha: float = 0.05


class ClusterConfig(StrictModel):
    """S6-1 (E8-1, D50): county archetypes on crop mix, H-2A use and the reliance gap."""

    window_years: int = 3  # the last complete crop years, ending at models.test_year
    share_groups: list[str] = Field(default_factory=list)  # FSA groups; share of planted acres
    gap_model: str = "nnls_loyo"
    k_min: int = 3  # k = 2 only splits H-2A vs no H-2A: reported, not chosen
    k_max: int = 8
    method: Literal["kmeans", "ward"] = "kmeans"
    n_init: int = 50
    random_state: int = 0
    label_z: float = 0.75  # a centroid feature with |z| >= label_z names the archetype


class ModelsConfig(StrictModel):
    """Sprint 3+ modelling. Time-based splits only; crop years after `test_year` are truncated."""

    target: str = "workers_certified"
    train_end: int = 2022  # fit on crop years <= train_end
    val_year: int = 2023
    test_year: int = 2024
    # rolling-origin backtest: for each origin t, fit on crop years <= t and predict t + 1
    backtest_origins: list[int] = Field(
        default_factory=lambda: [2018, 2019, 2020, 2021, 2022, 2023]
    )
    # NNLS revealed intensity: panel acre columns (workers per 1,000 acres per group)
    nnls_features: list[str] = Field(default_factory=list)
    hurdle: HurdleConfig = HurdleConfig()
    gap: GapConfig = GapConfig()


class RateRef(StrictModel):
    """A rate in the external wage-rate file (BT-04): type, optional skill level, the date it is in force."""

    rate_type: Literal["AEWR", "OEWS", "MI_MIN_WAGE"]
    skill_level: Literal["", "I", "II"] = ""
    in_force_on: date


class ScenarioDef(StrictModel):
    """Wage floor for Skill I and Skill II workers: the highest of the listed rates."""

    description: str
    skill_i: list[RateRef]
    skill_ii: list[RateRef]


class RateDocument(StrictModel):
    """One official source file under `rate_sources.dir`; the rate is read from it by `parser`."""

    file: str
    parser: Literal["fr_aewr", "fr_oews_table", "flag_xlsx", "mcl_min_wage"]
    url: str
    citation: str = ""
    # flag_xlsx only: the Federal Register notice whose DATES line gives the effective date
    dates_from: str = ""


class RateSourcesConfig(StrictModel):
    """BT-04 (D43): the official documents `aewr_file` is extracted from, under paths.external."""

    dir: str = "aewr/sources"
    state: str = "Michigan"
    state_code: str = "26"
    documents: list[RateDocument] = Field(default_factory=list)
    # pairs (xlsx, Federal Register pdf) whose Michigan OEWS rows must agree
    cross_checks: list[tuple[str, str]] = Field(default_factory=list)


class ScenariosConfig(StrictModel):
    """Sprint 3 exposure. Rates come only from `aewr_file` (BT-04), never from this file."""

    aewr_file: str = "aewr/aewr_mi.csv"  # under paths.external
    base_crop_year: int | None = None  # None = last complete crop year
    definitions: dict[str, ScenarioDef] = Field(default_factory=dict)
    rate_sources: RateSourcesConfig = RateSourcesConfig()


class DiscoveryConfig(StrictModel):
    anchors: dict[str, Any] = Field(default_factory=dict)


class Config(StrictModel):
    project: ProjectConfig = ProjectConfig()
    paths: PathsConfig = PathsConfig()
    data: DataConfig = DataConfig()
    h2a: H2AConfig = H2AConfig()
    geo: GeoConfig = GeoConfig()
    addenda: AddendaConfig = AddendaConfig()
    fsa: FSAConfig = FSAConfig()
    nass: NASSConfig = NASSConfig()
    models: ModelsConfig = ModelsConfig()
    cluster: ClusterConfig = ClusterConfig()
    scenarios: ScenariosConfig = ScenariosConfig()
    discovery: DiscoveryConfig = DiscoveryConfig()
    # Set by load_config; not part of the file.
    source: Path | None = Field(default=None, exclude=True)

    def config_hash(self) -> str:
        """SHA-256 (first 16 hex chars) of the parameters, excluding paths."""
        payload = self.model_dump(mode="json", exclude={"paths", "source"})
        blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()[:16]


def load_config(path: str | Path) -> Config:
    """Read, validate and resolve a YAML run config."""
    path = Path(path).resolve()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    config = Config.model_validate(data)
    base = path.parent
    data_cfg = config.data
    if data_cfg.source_data_root is not None and not data_cfg.source_data_root.is_absolute():
        data_cfg = data_cfg.model_copy(
            update={"source_data_root": (base / data_cfg.source_data_root).resolve()}
        )
    fsa_cfg = config.fsa
    if not fsa_cfg.crop_group_map.is_absolute():
        fsa_cfg = fsa_cfg.model_copy(
            update={"crop_group_map": (base / fsa_cfg.crop_group_map).resolve()}
        )
    h2a_cfg = config.h2a
    if not h2a_cfg.field_map.is_absolute():
        h2a_cfg = h2a_cfg.model_copy(update={"field_map": (base / h2a_cfg.field_map).resolve()})
    return config.model_copy(
        update={
            "paths": config.paths.resolved(base),
            "data": data_cfg,
            "h2a": h2a_cfg,
            "fsa": fsa_cfg,
            "source": path,
        }
    )


def default_config_path() -> Path:
    """configs/default.yaml of this repository (overridable with $CONFIG_PATH)."""
    from .settings import get_settings

    given = get_settings().config_path
    if given.is_absolute():
        return given
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / given).resolve()


def main() -> None:
    """`python -m h2a_exposure.config`: print the resolved paths of the default config."""
    config = load_config(default_config_path())
    print(f"config: {config.source}")
    print(f"hash:   {config.config_hash()}")
    for name, value in config.paths:
        print(f"  {name:<10} {value}")
    print(f"  {'source':<10} {config.data.source_data_root or '(in place: data/raw)'}")
    print(f"  {'field_map':<10} {config.h2a.field_map}")


if __name__ == "__main__":
    main()
