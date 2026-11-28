"""Design 1: one prompt, one call, no tools.

The baseline that makes the other two earn their cost. It is also the design
most portfolios stop at, which is why its failure modes belong in the table.
"""

from __future__ import annotations

from ..llm import parse_json
from ..schemas import Decision
from ..tracing import Trace
from .base import Design

SYSTEM = """You review supplier invoices against purchase orders.
Return ONLY a JSON object: {"verdict": "approve"|"flag"|"reject",
"reasons": [string], "extracted": {"invoice_no", "po_number", "vendor_name",
"currency", "total", "line_items": [{"description","qty","unit_price"}]}}.
Approve only if the invoice is arithmetically sound and matches its PO."""


class SingleLLMDesign(Design):
    name = "single_llm"

    def decide(self, case: dict, trace: Trace) -> Decision:
        self.steps = 1
        prompt = (
            f"Invoice text:\n{case['invoice_text']}\n\n"
            f"Known purchase orders:\n{case.get('po_context', '(none supplied)')}\n\n"
            "Decide now. No tools are available."
        )
        trace.event("llm_request", design=self.name, prompt_chars=len(prompt))
        raw = self.llm.complete(SYSTEM, [{"role": "user", "content": prompt}])
        trace.event("llm_response", raw=raw[:2000])
        return Decision.model_validate(parse_json(raw))
