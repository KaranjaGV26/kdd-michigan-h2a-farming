"""Logging setup shared by every CLI entry point (use logging, never print, in src/)."""

from __future__ import annotations

import logging

FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def setup_logging(level: str | None = None) -> None:
    from ..settings import get_settings

    logging.basicConfig(level=(level or get_settings().log_level).upper(), format=FORMAT)
