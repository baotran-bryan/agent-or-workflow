"""Every run writes a JSON trace: prompt, each step, each tool call, the verdict.

Two reasons this is not optional. The eval needs tool-call correctness, which
only a trace can supply. And a reviewer wants to see the agent deliberate,
not just its final answer.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

TRACE_DIR = Path("results/traces")


class Trace:
    def __init__(self, case_id: str, design: str) -> None:
        self.run_id = f"{design}-{case_id}-{uuid.uuid4().hex[:8]}"
        self.case_id = case_id
        self.design = design
        self.started = time.time()
        self.events: list[dict[str, Any]] = []

    def event(self, kind: str, **payload: Any) -> None:
        self.events.append(
            {"t_ms": int((time.time() - self.started) * 1000), "kind": kind, **payload}
        )

    def save(self) -> str:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        path = TRACE_DIR / f"{self.run_id}.json"
        path.write_text(
            json.dumps(
                {
                    "run_id": self.run_id,
                    "case_id": self.case_id,
                    "design": self.design,
                    "events": self.events,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return str(path)
