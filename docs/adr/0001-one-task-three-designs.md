# ADR 0001 -- One task, three designs, one harness

**Status:** accepted
**Date:** 2026-11-27

## Context

The question this repo answers is not "can an agent review an invoice" -- it
can. The question is whether an agent is the right design for the job, and at
what cost. Answering that requires the alternatives to exist in the same repo,
scored by the same harness, on the same cases.

## Decision

Three designs implement one interface (`Design.decide -> Decision`) and share
one tool layer:

- `single_llm` -- one prompt, no tools. The baseline that makes the others
  earn their cost.
- `workflow` -- extract with the LLM, validate in code, decide by rule.
- `agent_loop` -- plan/act/observe, the agent picks its own tools.

Tools are identical across designs, so a difference in the results table is a
difference in control flow, not in tooling.

## Consequences

- The comparison is honest, and the README can state a verdict with numbers
  behind it.
- Three implementations of one task is more code than a single agent would be.
  That cost is the point of the exercise.
- Adding a fourth design (a router that picks per case) is cheap later.
