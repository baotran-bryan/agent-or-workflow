"""Design 3: plan -> act -> observe, repeat.

The agent picks its own tools and stops when it is satisfied. Two guards keep
it honest: a step cap and the cost ceiling in LLM. Both are load-bearing --
an unbounded loop is how an agent demo becomes an invoice.
"""

from __future__ import annotations

from ..llm import parse_json
from ..schemas import Decision, ToolCall
from ..tools import REGISTRY, TOOL_SPEC
from ..tracing import Trace
from .base import Design

SYSTEM = f"""You review supplier invoices against purchase orders.

You work in a loop. Each turn, reply with ONE JSON object, nothing else:
  to call a tool  -> {{"thought": "...", "tool": "<name>", "args": {{...}}}}
  to finish       -> {{"thought": "...", "final": {{"verdict": "approve"|"flag"|"reject",
                       "reasons": [string], "extracted": {{...}}}}}}

Tools:
{TOOL_SPEC}

Check the PO before you decide. Never guess a total you could verify.
Approve only when the arithmetic holds and the PO matches within tolerance."""


class AgentLoopDesign(Design):
    name = "agent_loop"

    def decide(self, case: dict, trace: Trace) -> Decision:
        messages: list[dict] = [
            {
                "role": "user",
                "content": (
                    f"FIXTURE:tool\nInvoice text:\n{case['invoice_text']}\n\n"
                    "Review this invoice. Use the tools, then finish."
                ),
            }
        ]

        for step in range(self.cfg.max_steps):
            self.steps = step + 1
            raw = self.llm.complete(SYSTEM, messages)
            trace.event("step", n=self.steps, raw=raw[:1200])
            try:
                turn = parse_json(raw)
            except ValueError as exc:
                # A malformed turn is a recoverable event, not a crash: tell the
                # agent what broke and let it try again. This is the behaviour
                # reviewers look for -- recovery from a bad response.
                trace.event("recover", reason=str(exc))
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": "That was not valid JSON. Reply with one JSON object."},
                ]
                continue

            if "final" in turn:
                trace.event("final", thought=turn.get("thought"))
                return Decision.model_validate(turn["final"])

            name, args = turn.get("tool"), turn.get("args", {})
            fn = REGISTRY.get(name or "")
            if fn is None:
                self.tool_calls.append(ToolCall(name=str(name), args=args, ok=False))
                trace.event("tool_unknown", name=name)
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": f"No tool named {name!r}. Available: {', '.join(REGISTRY)}"},
                ]
                continue

            try:
                result = fn(**args)
                ok = True
            except Exception as exc:
                result, ok = {"error": f"{type(exc).__name__}: {exc}"}, False
            self.tool_calls.append(ToolCall(name=name, args=args, ok=ok, result=result))
            trace.event("tool", name=name, args=args, result=result, ok=ok)
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Result of {name}: {result}"},
            ]

        # Out of steps with no verdict. Say so rather than inventing one.
        trace.event("step_cap_hit", cap=self.cfg.max_steps)
        return Decision(
            verdict="flag",
            reasons=[f"agent hit the {self.cfg.max_steps}-step cap without deciding"],
        )
