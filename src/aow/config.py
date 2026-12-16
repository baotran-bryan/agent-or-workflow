"""Runtime knobs. Every limit is explicit so a run can never surprise you on cost."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

# USD per 1M tokens. Keep this table in the repo: the cost column of the
# results table is only trustworthy if the price it was computed with is visible.
# Thinking tokens are billed as output, so they land in the cost column too.
PRICES: dict[str, tuple[float, float]] = {
    "stub": (0.0, 0.0),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


@dataclass(frozen=True)
class Config:
    provider: str = os.getenv("AOW_PROVIDER", "stub")
    model: str = os.getenv("AOW_MODEL", "claude-sonnet-5-5")
    max_cost_usd: float = float(os.getenv("AOW_MAX_COST_USD", "0.05"))
    max_steps: int = int(os.getenv("AOW_MAX_STEPS", "8"))
    # One effort level for every design, so a gap in the table is control flow,
    # not one design being allowed to think harder than another.
    effort: str = os.getenv("AOW_EFFORT", "medium")

    def price(self) -> tuple[float, float]:
        key = "stub" if self.provider == "stub" else self.model
        if key not in PRICES:
            # A missing price would report every run as free and the cost
            # ceiling would never fire. Fail before spending anything instead.
            raise KeyError(f"no price for model {key!r}: add it to PRICES in config.py")
        return PRICES[key]


CONFIG = Config()
