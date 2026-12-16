"""One narrow LLM seam, shared by all three designs.

Why a seam at all: the comparison is only fair if every design is charged for
tokens the same way, and CI has to run with no API key. `StubProvider` is a
deterministic fixture -- it is not a model, and the README says so.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Protocol

from .config import CONFIG, Config
from .schemas import Usage


class BudgetExceeded(RuntimeError):
    """Raised the moment a run would cross its cost ceiling."""


@dataclass
class Completion:
    text: str
    usage: Usage


class Provider(Protocol):
    def complete(self, system: str, messages: list[dict], max_tokens: int) -> Completion: ...


class StubProvider:
    """Deterministic fixture. Replies are keyed off markers in the prompt.

    Keeps CI free, offline and repeatable. It cannot tell you anything about
    model quality -- only about the harness and the control flow.
    """

    def complete(self, system: str, messages: list[dict], max_tokens: int) -> Completion:
        prompt = system + "\n" + "\n".join(m["content"] for m in messages)
        text = self._reply(prompt)
        usage = _price(len(prompt) // 4, len(text) // 4)
        return Completion(text=text, usage=usage)

    def _reply(self, prompt: str) -> str:
        # The extraction step of the workflow design.
        if "FIXTURE:extract" in prompt:
            return json.dumps(_fixture_extract(prompt))
        # The agent loop: walk one tool at a time, then finish. Keeps the
        # trajectory in a stub run shaped like a real one.
        if "FIXTURE:tool" in prompt:
            po = _grep_po(prompt)
            if "Result of lookup_po" not in prompt:
                return json.dumps(
                    {"thought": "check the PO exists", "tool": "lookup_po",
                     "args": {"po_number": po}}
                )
            if "Result of match_po_total" not in prompt:
                return json.dumps(
                    {"thought": "compare the totals", "tool": "match_po_total",
                     "args": {"po_number": po, "total": _fixture_extract(prompt)["total"]}}
                )
            return json.dumps(
                {
                    "thought": "stub provider: finishing without model reasoning",
                    "final": {
                        "verdict": "flag",
                        "reasons": ["stub provider: no model reasoning available"],
                        "extracted": _fixture_extract(prompt),
                    },
                }
            )
        return json.dumps(
            {
                "verdict": "flag",
                "reasons": ["stub provider: no model reasoning available"],
                "extracted": _fixture_extract(prompt),
            }
        )


class AnthropicProvider:
    def __init__(self, cfg: Config = CONFIG) -> None:
        import anthropic  # imported lazily: optional dependency

        self._client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self._cfg = cfg
        cfg.price()  # unknown model -> fail here, before the first paid call

    def complete(self, system: str, messages: list[dict], max_tokens: int) -> Completion:
        resp = self._client.messages.create(
            model=self._cfg.model,
            system=system,
            messages=messages,
            max_tokens=max_tokens,
            # No temperature: API version 2026-10-21 rejects sampling parameters
            # on every model. Effort is the one knob, and it is the same for all designs.
            output_config={"effort": self._cfg.effort},
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return Completion(
            text=text,
            usage=_price(resp.usage.input_tokens, resp.usage.output_tokens),
        )


class LLM:
    """Wraps a provider with per-run token accounting and a hard cost ceiling."""

    def __init__(self, cfg: Config = CONFIG, provider: Provider | None = None) -> None:
        self.cfg = cfg
        self.provider = provider or _build(cfg)
        self.usage = Usage()

    # 4096, not 1024: thinking tokens count against max_tokens, and a reply cut
    # off before its JSON is an error in the table, not a design failure.
    def complete(self, system: str, messages: list[dict], max_tokens: int = 4096) -> str:
        out = self.provider.complete(system, messages, max_tokens)
        self.usage = self.usage + out.usage
        self.usage.llm_calls = self.usage.llm_calls  # kept explicit for readers
        if self.usage.cost_usd > self.cfg.max_cost_usd:
            raise BudgetExceeded(
                f"{self.usage.cost_usd:.4f} USD > ceiling {self.cfg.max_cost_usd} USD"
            )
        return out.text


def _build(cfg: Config) -> Provider:
    if cfg.provider == "anthropic":
        return AnthropicProvider(cfg)
    return StubProvider()


def _price(inp: int, out: int) -> Usage:
    pin, pout = CONFIG.price()
    return Usage(
        input_tokens=inp,
        output_tokens=out,
        cost_usd=round(inp / 1e6 * pin + out / 1e6 * pout, 6),
        llm_calls=1,
    )


def parse_json(text: str) -> dict:
    """Models wrap JSON in prose and fences. Recover instead of crashing."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"no JSON object in model output: {text[:120]!r}")
    return json.loads(text[start : end + 1])


def _grep_po(prompt: str) -> str:
    m = re.search(r"PO[- ]?(\d{4,})", prompt)
    return f"PO-{m.group(1)}" if m else ""


def _fixture_extract(prompt: str) -> dict:
    """Pull what a real extractor would pull, with a regex, for the stub only."""
    total = re.search(r"(?:TOTAL|Total)\D{0,12}([\d,]+\.?\d*)", prompt)
    vendor = re.search(r"(?:Vendor|VENDOR|From)\s*:?\s*([^\n]{3,40})", prompt)
    inv = re.search(r"(?:Invoice|INV)[^\n]{0,8}?([A-Z0-9-]{4,})", prompt)
    return {
        "invoice_no": inv.group(1) if inv else None,
        "po_number": _grep_po(prompt) or None,
        "vendor_name": vendor.group(1).strip() if vendor else None,
        "currency": "USD" if "USD" in prompt or "$" in prompt else None,
        "total": float(total.group(1).replace(",", "")) if total else None,
        "line_items": [],
    }
