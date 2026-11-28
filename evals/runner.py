"""Run every design over every case and write results/results.json.

Usage:
    python -m evals.runner                      # all designs, stub provider
    python -m evals.runner --designs workflow   # one design
    AOW_PROVIDER=anthropic python -m evals.runner
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aow.config import CONFIG
from aow.designs import DESIGNS

CASES_PATH = Path("evals/dataset/cases.jsonl")
OUT_PATH = Path("results/results.json")


def load_cases() -> list[dict]:
    return [json.loads(line) for line in CASES_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", nargs="*", default=list(DESIGNS))
    args = ap.parse_args()

    cases = load_cases()
    results = []
    for design_name in args.designs:
        cls = DESIGNS[design_name]
        for case in cases:
            run = cls().run(case)   # a fresh instance: usage must not leak between cases
            results.append(run.model_dump(mode="json"))
            status = "ok" if not run.error else run.error[:40]
            print(f"{design_name:<11} {case['id']:<24} {run.latency_ms:>5}ms  {status}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(
            {"provider": CONFIG.provider, "model": CONFIG.model, "runs": results},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\n{len(results)} runs -> {OUT_PATH}")


if __name__ == "__main__":
    main()
