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


def results_dir() -> Path:
    """Stub runs go to results/stub/, real-model runs to results/.

    CI runs the stub on every PR and checks its table has not drifted. The
    published table comes from a real model. Keeping them in separate files
    means neither run can overwrite the other.
    """
    return Path("results/stub") if CONFIG.provider == "stub" else Path("results")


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

    out_path = results_dir() / "results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {"provider": CONFIG.provider, "model": CONFIG.model, "runs": results},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\n{len(results)} runs -> {out_path}")


if __name__ == "__main__":
    main()
