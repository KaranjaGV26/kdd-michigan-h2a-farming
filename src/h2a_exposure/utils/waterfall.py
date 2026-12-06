"""Row-count waterfalls: every filter, dedupe or join records rows in, removed (why), rows out."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


@dataclass
class Waterfall:
    name: str
    steps: list[dict[str, object]] = field(default_factory=list)

    def add(
        self, step: str, rows_in: int, rows_out: int, reason: str = "", **extra: object
    ) -> None:
        if rows_out > rows_in and not extra.get("allow_growth"):
            raise ValueError(f"{self.name}/{step}: rows grew {rows_in} -> {rows_out}")
        row = {
            "waterfall": self.name,
            "step": step,
            "rows_in": rows_in,
            "removed": rows_in - rows_out,
            "rows_out": rows_out,
            "reason": reason,
        }
        row.update({k: v for k, v in extra.items() if k != "allow_growth"})
        self.steps.append(row)
        log.info("%s | %-28s %8d -> %8d  (%s)", self.name, step, rows_in, rows_out, reason)

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.steps)

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.frame().to_csv(path, index=False)
        return path
