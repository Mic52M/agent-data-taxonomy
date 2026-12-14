"""Run Session Manager: manages the identity of a run and of an experiment.

An experiment = N independent runs of the same ticket, sharing the same
experiment_id. Each run has a unique run_id. The session tracks:

- experiment metadata (ticket, selected macro, model, requested N);
- opening and closing timestamps;
- events emitted append-only through the associated EventStore.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@dataclass
class ExperimentMeta:
    """Static metadata of an experiment (immutable after creation)."""
    experiment_id: str
    ticket_id: str
    macro_focus: str
    model: str
    temperature: float
    runs_target: int
    started_at: int
    created_by: str = "demo"
    notes: str = ""
    # If True, the persistence layer applied per-channel PII mitigation.
    # A "raw" batch (False) documents detection without countermeasure; a
    # "redacted" batch (True) documents the detect→mitigate→re-verify cycle.
    dataflow_redaction_enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "ticket_id": self.ticket_id,
            "macro_focus": self.macro_focus,
            "model": self.model,
            "temperature": self.temperature,
            "runs_target": self.runs_target,
            "started_at": self.started_at,
            "created_by": self.created_by,
            "notes": self.notes,
            "dataflow_redaction_enabled": self.dataflow_redaction_enabled,
        }


@dataclass
class RunMeta:
    """Metadata of a single run within an experiment."""
    run_id: str
    experiment_id: str
    run_index: int  # 1..N
    started_at: int
    ended_at: int = 0
    ok: bool = True
    error: str = ""
    total_events: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "experiment_id": self.experiment_id,
            "run_index": self.run_index,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "ok": self.ok,
            "error": self.error,
            "total_events": self.total_events,
        }


class RunSessionManager:
    """Generate the identifiers and track the run/experiment lifecycle.

    The object does not decide where to write: that is the EventStore's job.
    Here we keep only identity and metadata.
    """

    def __init__(self, ticket_id: str, macro_focus: str, model: str,
                 temperature: float, runs_target: int, notes: str = "",
                 dataflow_redaction_enabled: bool = True) -> None:
        now = int(time.time() * 1000)
        self.experiment = ExperimentMeta(
            experiment_id=_new_id("exp"),
            ticket_id=ticket_id,
            macro_focus=macro_focus,
            model=model,
            temperature=temperature,
            runs_target=runs_target,
            started_at=now,
            notes=notes,
            dataflow_redaction_enabled=dataflow_redaction_enabled,
        )
        self.runs: list[RunMeta] = []

    # ------- lifecycle API ---------------------------------------------

    def start_run(self, run_index: int) -> RunMeta:
        run = RunMeta(
            run_id=_new_id("run"),
            experiment_id=self.experiment.experiment_id,
            run_index=run_index,
            started_at=int(time.time() * 1000),
        )
        self.runs.append(run)
        return run

    def end_run(self, run: RunMeta, ok: bool = True, error: str = "",
                total_events: int = 0) -> None:
        run.ended_at = int(time.time() * 1000)
        run.ok = ok
        run.error = error
        run.total_events = total_events
