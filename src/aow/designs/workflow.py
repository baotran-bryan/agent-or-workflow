"""Design 2: deterministic control flow -- extract, validate, decide.

The LLM does the one thing it is good at (pulling fields out of messy text).
Every check is code, and the verdict is a rule, so the same input gives the
same answer and an auditor can read why.
"""

from __future__ import annotations

from ..llm import parse_json
from ..schemas import Decision, InvoiceFields, ToolCall, Verdict
from ..tools import check_arithmetic, lookup_po, lookup_vendor, match_po_total
from ..tracing import Trace
from .base import Design

EXTRACT_SYSTEM = """FIXTURE:extract
Extract invoice fields as JSON only: {"invoice_no","po_number","vendor_name",
"currency","total","line_items":[{"description","qty","unit_price"}]}.
Use null for anything the text does not state. Do not judge the invoice."""


class WorkflowDesign(Design):
    name = "workflow"

    def decide(self, case: dict, trace: Trace) -> Decision:
        fields = self._extract(case, trace)
        checks = self._validate(fields, trace)
        verdict, reasons = self._rule(fields, checks)
        return Decision(verdict=verdict, reasons=reasons, extracted=fields)

    # step 1 -- the only LLM call in the whole design
    def _extract(self, case: dict, trace: Trace) -> InvoiceFields:
        self.steps += 1
        raw = self.llm.complete(
            EXTRACT_SYSTEM, [{"role": "user", "content": case["invoice_text"]}]
        )
        trace.event("extract", raw=raw[:2000])
        return InvoiceFields.model_validate(parse_json(raw))

    # step 2 -- fixed tool chain, always the same order
    def _validate(self, f: InvoiceFields, trace: Trace) -> dict:
        checks: dict[str, dict] = {}
        for name, fn, args in (
            ("lookup_po", lookup_po, {"po_number": f.po_number or ""}),
            ("lookup_vendor", lookup_vendor, {"vendor_name": f.vendor_name or ""}),
            (
                "check_arithmetic",
                check_arithmetic,
                {"line_items": [li.model_dump() for li in f.line_items], "total": f.total},
            ),
            ("match_po_total", match_po_total, {"po_number": f.po_number or "", "total": f.total}),
        ):
            self.steps += 1
            result = fn(**args)
            checks[name] = result
            self.tool_calls.append(ToolCall(name=name, args=args, ok=True, result=result))
            trace.event("tool", name=name, args=args, result=result)
        return checks

    # step 3 -- the decision is a rule, not a model
    @staticmethod
    def _rule(f: InvoiceFields, c: dict) -> tuple[Verdict, list[str]]:
        reasons: list[str] = []
        if not f.po_number:
            return Verdict.FLAG, ["no PO number on the invoice"]
        if not c["lookup_po"]["found"]:
            return Verdict.REJECT, [f"PO {f.po_number} does not exist"]
        if c["lookup_po"]["po"]["status"] == "closed":
            reasons.append(f"PO {f.po_number} is closed")
        if c["lookup_vendor"]["found"] and not c["lookup_vendor"]["vendor"]["approved"]:
            return Verdict.REJECT, reasons + [f"vendor {f.vendor_name} is not approved"]
        if not c["lookup_vendor"]["found"]:
            reasons.append(f"vendor {f.vendor_name!r} not in the vendor book")
        if c["check_arithmetic"].get("checked") and not c["check_arithmetic"]["matches"]:
            reasons.append(
                f"line items sum to {c['check_arithmetic']['computed']}, "
                f"invoice states {c['check_arithmetic']['stated']}"
            )
        if c["match_po_total"].get("checked") and not c["match_po_total"]["within_tolerance"]:
            reasons.append(
                f"total is {c['match_po_total']['pct']}% off the PO, outside tolerance"
            )
        if not c["match_po_total"].get("checked"):
            reasons.append("could not compare the total against the PO")
        if reasons:
            return Verdict.FLAG, reasons
        return Verdict.APPROVE, ["PO matched, vendor approved, arithmetic sound"]
