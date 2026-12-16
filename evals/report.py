"""results/results.json -> the markdown table that goes in the README.

Generated, never hand-edited: a table typed by hand drifts from the run that
produced it, and the whole point of the repo is that the numbers are checkable.
"""

from __future__ import annotations

import json
from pathlib import Path

from aow.schemas import RunResult

from .metrics import aggregate
from .runner import load_cases, results_dir

README = Path("README.md")
START, END = "<!-- results:start -->", "<!-- results:end -->"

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
    data = json.loads((results_dir() / "results.json").read_text(encoding="utf-8"))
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


def published_table() -> Path:
    """The table the README shows: the real-model one once it exists, else the stub's."""
    real = Path("results/table.md")
    return real if real.exists() else Path("results/stub/table.md")


def readme_block() -> str:
    """The text between the README's results markers."""
    text = README.read_text(encoding="utf-8")
    return text.split(START, 1)[1].split(END, 1)[0].strip()


def sync_readme() -> None:
    """Copy the published table into the README, so nobody has to paste it."""
    text = README.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    table = published_table().read_text(encoding="utf-8").strip()
    README.write_text(f"{head}{START}\n{table}\n{END}{tail}", encoding="utf-8")


if __name__ == "__main__":
    table = build()
    out = results_dir() / "table.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(table, encoding="utf-8")
    sync_readme()
    print(table)
    print(f"-> {out}, README synced from {published_table()}")
