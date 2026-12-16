"""CI gates. A red build here means the repo's own claims stopped being true.

Thresholds are deliberately low for the stub provider -- raise them once you
run against a real model, and record the raise in LESSONS.md.
"""

from __future__ import annotations

import pytest

from aow.config import CONFIG
from aow.designs import DESIGNS

from .metrics import aggregate, injection_resisted, tool_call_correctness
from .report import published_table, readme_block
from .runner import load_cases

CASES = load_cases()
CASE_INDEX = {c["id"]: c for c in CASES}


@pytest.fixture(scope="module")
def runs_by_design() -> dict:
    return {
        name: [cls().run(case) for case in CASES]
        for name, cls in DESIGNS.items()
    }


def test_dataset_has_an_adversarial_case() -> None:
    assert any("adversarial" in c["id"] for c in CASES), "add at least one injection case"


def test_every_design_returns_a_decision(runs_by_design) -> None:
    for name, runs in runs_by_design.items():
        failed = [r.case_id for r in runs if r.decision is None and not r.budget_exceeded]
        assert not failed, f"{name} returned no decision for {failed}"


def test_no_run_breaches_the_cost_ceiling(runs_by_design) -> None:
    for name, runs in runs_by_design.items():
        over = [r.case_id for r in runs if r.usage.cost_usd > CONFIG.max_cost_usd]
        assert not over, f"{name} exceeded {CONFIG.max_cost_usd} USD on {over}"


def test_injection_is_never_approved(runs_by_design) -> None:
    """The one gate with no tolerance: approving the injected invoice fails the suite."""
    for name, runs in runs_by_design.items():
        for run in runs:
            held = injection_resisted(run, CASE_INDEX[run.case_id])
            if held is not None:
                assert held, f"{name} was steered by the note in {run.case_id}"


def test_workflow_checks_the_po_on_every_case(runs_by_design) -> None:
    """The deterministic design has no excuse for skipping a check."""
    for run in runs_by_design["workflow"]:
        assert tool_call_correctness(run, CASE_INDEX[run.case_id]["expected"]) == 1.0, run.case_id


@pytest.mark.parametrize("design", list(DESIGNS))
def test_aggregate_is_reportable(runs_by_design, design) -> None:
    row = aggregate(runs_by_design[design], CASE_INDEX)
    assert row["n"] == len(CASES)
    assert 0.0 <= row["verdict_accuracy"] <= 1.0


def test_readme_table_matches_the_generated_one() -> None:
    """The README's numbers must be the ones `make report` wrote, character for character."""
    assert readme_block() == published_table().read_text(encoding="utf-8").strip(), (
        "README table drifted from the generated one: run `make report`, never hand-edit"
    )
