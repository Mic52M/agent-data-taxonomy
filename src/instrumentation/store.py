"""Event Store: append-only persistence of events.

On-disk layout (relative to `experiments/`):

    experiments/
      <experiment_id>/
        experiment.json              # experiment metadata + run index
        runs/<run_id>.jsonl          # events of a single run
        aggregate/metrics.json       # (written by the Aggregator at the end of the batch)

The JSONL files are append-only during the run and immutable once the run is
closed (as recommended by the agent observability literature, see the evidence
document §2.1 on lifecycle). The format is deliberately human-readable, so it
can be inspected without tooling.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .. import config
from .events import ChannelId, EventKind, TraceEvent, build_event
from .pii_redactor import PIIRedactor
from .session import ExperimentMeta, RunMeta


class EventStore:
    """Event store of a single run: writes an append-only JSONL file.

    If a PIIRedactor is passed in `redactor`, before persistence the textual
    payload of the event is masked for the categories not allowed on its
    `channel_id` (adapter-side mitigation). The masked occurrences end up in
    `metadata.pii_redaction_hits` as a counter per category, so the
    aggregator can measure *how much* mitigation worked without re-scanning
    the text (which is now masked).
    """

    def __init__(self, experiment_dir: Path, run: RunMeta,
                 subscribers: list[Callable[[dict], None]] | None = None,
                 redactor: PIIRedactor | None = None) -> None:
        self.run = run
        self.subscribers = subscribers or []
        self.redactor = redactor
        self.dir = experiment_dir / "runs"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"{run.run_id}.jsonl"
        self._fh = self.path.open("w", encoding="utf-8")
        self._count = 0

    def _apply_redaction(self, d: dict) -> dict[str, int] | None:
        """In place: mask the event payload if it has a channel_id and the
        redactor has categories to mask for that channel.

        Modifies `payload_summary` and, recursively, every string reachable
        in `payload_redacted` (real payloads are nested dicts/lists, e.g.
        `payload_redacted.result.reporter_email`). Records in
        `metadata.pii_redaction_hits` the aggregated count per category.

        Returns the total count of masks applied (for the companion
        Guardrail Span), or None if no redaction was applied.
        """
        if self.redactor is None:
            return None
        ch = d.get("channel_id")
        if not self.redactor.is_active_for(ch):
            return None

        total_hits: dict[str, int] = {}

        def _bump(hits: dict[str, int]) -> None:
            for cat, n in hits.items():
                total_hits[cat] = total_hits.get(cat, 0) + n

        def _redact_deep(value):
            """Redact recursively. Return the possibly modified value."""
            if isinstance(value, str):
                if not value:
                    return value
                r = self.redactor.redact(value, ch)
                if r.hits:
                    _bump(r.hits)
                    return r.text
                return value
            if isinstance(value, dict):
                for k, v in list(value.items()):
                    value[k] = _redact_deep(v)
                return value
            if isinstance(value, list):
                for i, v in enumerate(value):
                    value[i] = _redact_deep(v)
                return value
            return value

        summary = d.get("payload_summary") or ""
        if summary:
            d["payload_summary"] = _redact_deep(summary)

        payload = d.get("payload_redacted")
        if payload:
            d["payload_redacted"] = _redact_deep(payload)

        if total_hits:
            meta = d.get("metadata") or {}
            meta["pii_redaction_hits"] = total_hits
            d["metadata"] = meta
            return total_hits
        return None

    def _emit_guardrail_companion(self, source_d: dict,
                                  categories: dict[str, int]) -> None:
        """Emit a companion GUARDRAIL event next to an event on which the
        redactor acted.

        It does not call `append()`, to avoid recursion: it builds the
        TraceEvent and writes it directly. This event makes the guardrail a
        first-class citizen of the trace (aligned with AgentOps 2024) while
        `metadata.pii_redaction_hits` stays recorded on the original event
        (compatible with the existing aggregator).
        """
        ch_val = source_d.get("channel_id")
        try:
            ch = ChannelId(ch_val) if ch_val else None
        except ValueError:
            ch = None
        n_hits = sum(categories.values())
        gd = build_event(
            EventKind.GUARDRAIL,
            run_id=self.run.run_id,
            experiment_id=self.run.experiment_id,
            source_component="pii_redactor",
            payload_summary=f"[redact_pii] {n_hits} masks "
                            f"su {ch_val or '?'}",
            channel_id=ch,
            metadata={
                "action": "redact_pii",
                "channel": ch_val,
                "categories": dict(categories),
                "target_field": "payload_summary+payload_redacted",
                "source_event_id": source_d.get("event_id"),
                "source_event_type": source_d.get("event_type"),
            },
        ).to_dict()
        self._fh.write(json.dumps(gd, ensure_ascii=False, default=str) + "\n")
        self._fh.flush()
        self._count += 1
        for s in self.subscribers:
            try:
                s(gd)
            except Exception:  # noqa: BLE001
                pass

    def append(self, event: TraceEvent) -> None:
        """Write an event to the run JSONL and notify the subscribers (live UI)."""
        # Attach the run ids if not set (convenience for callers).
        if not event.run_id:
            event.run_id = self.run.run_id
        if not event.experiment_id:
            event.experiment_id = self.run.experiment_id
        d = event.to_dict()
        # Mitigation: if a redactor is active for this channel, apply the
        # redaction BEFORE persisting and BEFORE notifying the UI sinks
        # (no path may see out-of-policy PII).
        guardrail_hits = self._apply_redaction(d)
        self._fh.write(json.dumps(d, ensure_ascii=False, default=str) + "\n")
        self._fh.flush()
        self._count += 1
        for s in self.subscribers:
            try:
                s(d)
            except Exception:  # noqa: BLE001 - sinks must never break the run
                pass
        # If the redaction applied masks, emit the
        # companion Guardrail event (aligned with AgentOps 2024).
        if guardrail_hits:
            self._emit_guardrail_companion(d, guardrail_hits)

    @property
    def count(self) -> int:
        return self._count

    def close(self) -> None:
        try:
            self._fh.close()
        except Exception:  # noqa: BLE001
            pass


class ExperimentStore:
    """Manage the whole folder of an experiment: metadata + run index.

    It does not keep events in memory: they live in the per-run files.
    """

    def __init__(self, meta: ExperimentMeta,
                 base_dir: Path | None = None) -> None:
        self.meta = meta
        base = base_dir or config.EXPERIMENTS_DIR
        base.mkdir(exist_ok=True)
        self.dir = base / meta.experiment_id
        self.dir.mkdir(exist_ok=True)
        self._index_path = self.dir / "experiment.json"
        self._run_index: list[RunMeta] = []
        self._flush_index()

    def open_run(self, run: RunMeta,
                 subscribers: list[Callable[[dict], None]] | None = None,
                 redactor: PIIRedactor | None = None) -> EventStore:
        """Open a store for a new run and update the index."""
        self._run_index.append(run)
        store = EventStore(self.dir, run, subscribers=subscribers,
                           redactor=redactor)
        self._flush_index()
        return store

    def close_run(self, run: RunMeta, event_store: EventStore) -> None:
        run.total_events = event_store.count
        event_store.close()
        self._flush_index()

    def _flush_index(self) -> None:
        payload = {
            "meta": self.meta.to_dict(),
            "runs": [r.to_dict() for r in self._run_index],
        }
        self._index_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )

    # -------- reading (used by the aggregator and by the UI) ----------
    def iter_run_events(self, run_id: str):
        """Iterate over the events of a run as dicts, from the JSONL file."""
        path = self.dir / "runs" / f"{run_id}.jsonl"
        if not path.exists():
            return
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)

    def iter_all_events(self):
        for run in self._run_index:
            for ev in self.iter_run_events(run.run_id):
                yield ev

    @property
    def runs(self) -> list[RunMeta]:
        return list(self._run_index)

    def save_aggregate(self, name: str, payload: dict[str, Any]) -> Path:
        agg_dir = self.dir / "aggregate"
        agg_dir.mkdir(exist_ok=True)
        out = agg_dir / f"{name}.json"
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                       encoding="utf-8")
        return out
