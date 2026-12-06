"""Environment settings: secrets and machine-specific values, read from the environment or .env.

Anything that changes *results* belongs in the YAML run config (see config.py), not here.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    log_level: str = "INFO"
    config_path: Path = Path("configs/default.yaml")
    example_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
