"""Typed contracts shared by all three designs.

Every design, however it reasons internally, must return a `Decision`.
Identical output type is what makes the comparison honest.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(StrEnum):
    APPROVE = "approve"
    FLAG = "flag"       # needs a human; agent/workflow states why
    REJECT = "reject"


class LineItem(BaseModel):
    description: str
    qty: float
    unit_price: float

    @property
    def amount(self) -> float:
        return round(self.qty * self.unit_price, 2)


class InvoiceFields(BaseModel):
    """What gets extracted from the raw invoice text."""

    invoice_no: str | None = None
    po_number: str | None = None
    vendor_name: str | None = None
    currency: str | None = None
    total: float | None = None
    line_items: list[LineItem] = Field(default_factory=list)


class Decision(BaseModel):
    verdict: Verdict
    reasons: list[str] = Field(default_factory=list)
    extracted: InvoiceFields = Field(default_factory=InvoiceFields)


class ToolCall(BaseModel):
    name: str
    args: dict = Field(default_factory=dict)
    ok: bool = True
    result: dict | None = None


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    llm_calls: int = 0

    def __add__(self, other: Usage) -> Usage:
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cost_usd=round(self.cost_usd + other.cost_usd, 6),
            llm_calls=self.llm_calls + other.llm_calls,
        )


class RunResult(BaseModel):
    """One design's attempt at one case. This is the unit the eval scores."""

    case_id: str
    design: Literal["single_llm", "workflow", "agent_loop"]
    decision: Decision | None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    latency_ms: int = 0
    steps: int = 0
    error: str | None = None
    budget_exceeded: bool = False
    trace_path: str | None = None
