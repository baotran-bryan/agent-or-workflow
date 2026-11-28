"""The contract every design implements, and the timing/error wrapper around it."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod

from ..config import CONFIG, Config
from ..llm import LLM, BudgetExceeded
from ..schemas import Decision, RunResult, ToolCall
from ..tracing import Trace


class Design(ABC):
    name: str = "unnamed"

    def __init__(self, cfg: Config = CONFIG, llm: LLM | None = None) -> None:
        self.cfg = cfg
        self.llm = llm or LLM(cfg)
        self.tool_calls: list[ToolCall] = []
        self.steps = 0

    @abstractmethod
    def decide(self, case: dict, trace: Trace) -> Decision:
        """Produce a Decision for one case. Record tool calls on self.tool_calls."""

    def run(self, case: dict) -> RunResult:
        trace = Trace(case_id=case["id"], design=self.name)
        trace.event("case", invoice_text=case["invoice_text"], po_hint=case.get("po_hint"))
        started = time.perf_counter()
        decision: Decision | None = None
        error: str | None = None
        exceeded = False
        try:
            decision = self.decide(case, trace)
            trace.event("decision", **decision.model_dump(mode="json"))
        except BudgetExceeded as exc:
            exceeded, error = True, str(exc)
            trace.event("budget_exceeded", detail=str(exc))
        except Exception as exc:  # a design that crashes scores zero, it does not break the run
            error = f"{type(exc).__name__}: {exc}"
            trace.event("error", detail=error)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return RunResult(
            case_id=case["id"],
            design=self.name,  # type: ignore[arg-type]
            decision=decision,
            tool_calls=self.tool_calls,
            usage=self.llm.usage,
            latency_ms=latency_ms,
            steps=self.steps,
            error=error,
            budget_exceeded=exceeded,
            trace_path=trace.save(),
        )
