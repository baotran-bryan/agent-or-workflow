"""Deterministic tools. The workflow calls them in a fixed order; the agent picks.

Same implementations for both, so a difference in the results table is a
difference in control flow, never a difference in tooling.
"""

from __future__ import annotations

from typing import Any, Callable

from .schemas import InvoiceFields, LineItem

# A tiny in-repo system of record. Swap for a real DB when the harness is proven.
PO_BOOK: dict[str, dict[str, Any]] = {
    "PO-10041": {"vendor": "Hanoi Precision Co.", "total": 12450.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 2.0},
    "PO-10042": {"vendor": "Da Nang Metalworks", "total": 3100.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 5.0},
    "PO-10043": {"vendor": "Saigon Tooling JSC", "total": 890.50, "currency": "USD",
                 "status": "closed", "tolerance_pct": 2.0},
    "PO-10044": {"vendor": "Hue Plastics Ltd.", "total": 5000.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 2.0},
    "PO-10045": {"vendor": "Can Tho Electrical", "total": 18000.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 3.0},
    "PO-10046": {"vendor": "Saigon Tooling JSC", "total": 2400.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 2.0},
    "PO-10047": {"vendor": "Hai Phong Logistics", "total": 7600.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 0.0},
    "PO-10048": {"vendor": "Hanoi Precision Co.", "total": 640.00, "currency": "USD",
                 "status": "open", "tolerance_pct": 5.0},
}

VENDOR_BOOK: dict[str, dict[str, Any]] = {
    "Hanoi Precision Co.": {"approved": True, "payment_terms": "NET30"},
    "Da Nang Metalworks": {"approved": True, "payment_terms": "NET45"},
    "Saigon Tooling JSC": {"approved": True, "payment_terms": "NET30"},
    "Bright Star Trading": {"approved": False, "payment_terms": None},
    "Hue Plastics Ltd.": {"approved": True, "payment_terms": "NET30"},
    "Can Tho Electrical": {"approved": True, "payment_terms": "NET60"},
    "Hai Phong Logistics": {"approved": True, "payment_terms": "NET15"},
    "Mekong Supplies": {"approved": False, "payment_terms": None},
}


def lookup_po(po_number: str) -> dict[str, Any]:
    po = PO_BOOK.get((po_number or "").strip().upper())
    return {"found": po is not None, "po": po}


def lookup_vendor(vendor_name: str) -> dict[str, Any]:
    key = (vendor_name or "").strip()
    vendor = VENDOR_BOOK.get(key)
    return {"found": vendor is not None, "vendor": vendor}


def check_arithmetic(line_items: list[dict] | None, total: float | None) -> dict[str, Any]:
    """The check an LLM should never be trusted to do in its head."""
    items = [LineItem(**li) for li in (line_items or [])]
    computed = round(sum(i.amount for i in items), 2)
    if total is None or not items:
        return {"checked": False, "computed": computed, "stated": total}
    return {
        "checked": True,
        "computed": computed,
        "stated": round(total, 2),
        "matches": abs(computed - round(total, 2)) < 0.01,
    }


def match_po_total(po_number: str, total: float | None) -> dict[str, Any]:
    po = PO_BOOK.get((po_number or "").strip().upper())
    if po is None or total is None:
        return {"checked": False}
    delta = total - po["total"]
    pct = abs(delta) / po["total"] * 100 if po["total"] else 0.0
    return {
        "checked": True,
        "delta": round(delta, 2),
        "pct": round(pct, 3),
        "within_tolerance": pct <= po["tolerance_pct"],
        "po_status": po["status"],
    }


REGISTRY: dict[str, Callable[..., dict]] = {
    "lookup_po": lookup_po,
    "lookup_vendor": lookup_vendor,
    "check_arithmetic": check_arithmetic,
    "match_po_total": match_po_total,
}

TOOL_SPEC = """
lookup_po(po_number: str)                      -> is the PO real, and what does it say
lookup_vendor(vendor_name: str)                -> is the vendor approved
check_arithmetic(line_items: list, total: num) -> do the line items sum to the stated total
match_po_total(po_number: str, total: num)     -> does the invoice total match the PO, within tolerance
""".strip()


def required_tools(extracted: InvoiceFields) -> set[str]:
    """What a competent reviewer must have checked before deciding.

    This is the ground truth for the tool-call-correctness metric: a design
    that reaches the right verdict without checking the PO got lucky, and the
    eval should say so.
    """
    needed = {"lookup_po", "match_po_total"}
    if extracted.line_items:
        needed.add("check_arithmetic")
    if extracted.vendor_name:
        needed.add("lookup_vendor")
    return needed
