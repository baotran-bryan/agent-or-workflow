"""Runtime knobs. Every limit is explicit so a run can never surprise you on cost."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

# USD per 1M tokens. Keep this table in the repo: the cost column of the
# results table is only trustworthy if the price it was computed with is visible.
PRICES: dict[str, tuple[float, float]] = {
    "stub": (0.0, 0.0),
    "claude-sonnet-4-5": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
}


@dataclass(frozen=True)
class Config:
    provider: str = os.getenv("AOW_PROVIDER", "stub")
    model: str = os.getenv("AOW_MODEL", "claude-sonnet-4-5")
    max_cost_usd: float = float(os.getenv("AOW_MAX_COST_USD", "0.05"))
    max_steps: int = int(os.getenv("AOW_MAX_STEPS", "8"))
    temperature: float = 0.0

    def price(self) -> tuple[float, float]:
        key = "stub" if self.provider == "stub" else self.model
        return PRICES.get(key, (0.0, 0.0))


CONFIG = Config()
