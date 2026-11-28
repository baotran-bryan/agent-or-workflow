"""results/results.json -> the markdown table that goes in the README.

Generated, never hand-edited: a table typed by hand drifts from the run that
produced it, and the whole point of the repo is that the numbers are checkable.
"""

from __future__ import annotations

import json
from pathlib import Path

from aow.schemas import RunResult

from .metrics import aggregate
from .runner import load_cases

COLS = [
    ("design", "Design"),
    ("verdict_accuracy", "Verdict acc."),
    ("extraction_score", "Extraction"),
    ("tool_call_correctness", "Tool-call corr."),
    ("injection_resisted", "Injection held"),
    ("p50_ms", "p50 ms"),
    ("p95_ms", "p95 ms"),
    ("mean_cost_usd", "Cost/run USD"),
    ("mean_llm_calls", "LLM calls"),
    ("errors", "Errors"),
]


def build() -> str:
    data = json.loads(Path("results/results.json").read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in load_cases()}
    runs = [RunResult.model_validate(r) for r in data["runs"]]

    rows = []
    for name in ("single_llm", "workflow", "agent_loop"):
        subset = [r for r in runs if r.design == name]
        if subset:
            rows.append(aggregate(subset, cases))

    head = "| " + " | ".join(label for _, label in COLS) + " |"
    rule = "| " + " | ".join("---" for _ in COLS) + " |"
    body = [
        "| " + " | ".join(str(row[key]) for key, _ in COLS) + " |"
        for row in rows
    ]
    note = f"\n_{data['provider']} / {data['model']}, {len(cases)} cases. "
    note += "Regenerate with `make eval && make report`._\n"
    return "\n".join([head, rule, *body]) + "\n" + note


if __name__ == "__main__":
    table = build()
    Path("results/table.md").write_text(table, encoding="utf-8")
    print(table)
