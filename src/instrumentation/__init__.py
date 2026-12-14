"""Instrumentation layer.

Transparently captures the observable evidence for the three research
macro-dimensions (Control Flow, Data Flow, Behavioural), as described in
the document "Probes and evidence for the three macro-dimensions". It issues
no verifiability judgement: only collection, typing and aggregation.
"""

from .events import EventKind, MacroCategory, TraceEvent, ChannelId  # noqa: F401
from .session import RunSessionManager  # noqa: F401
from .store import EventStore, ExperimentStore  # noqa: F401
from .aggregator import Aggregator, CHANNEL_LABELS  # noqa: F401
from .recorder import Recorder  # noqa: F401
