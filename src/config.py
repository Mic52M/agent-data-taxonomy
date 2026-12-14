"""Central configuration. Reads from environment / .env, exposes plain constants.

Kept deliberately small: the demo's value is the execution trace, not config
surface area. Only GROQ_API_KEY is required; everything else has a default.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root if present (no error if missing).
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# --- LLM: providers and keys ---------------------------------------------
GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
GROQ_BASE_URL: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
CEREBRAS_API_KEY: str | None = os.getenv("CEREBRAS_API_KEY")

# Provider preference order (fallback on rate limit of the first one).
# Providers without a key are skipped automatically by the LLMClient.
PROVIDER_PRIORITY: list[str] = [
    p.strip() for p in os.getenv("PROVIDER_PRIORITY", "groq,cerebras").split(",")
    if p.strip()
]

# CANONICAL model (provider-independent name). The client maps it:
#   canonical "gpt-oss-120b" → Groq: "openai/gpt-oss-120b", Cerebras: "gpt-oss-120b".
# Main model: used by all agents unless overridden.
# It must exist on ALL enabled providers to guarantee the fallback.
MODEL: str = os.getenv("MODEL", "gpt-oss-120b")
TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.0"))

# --- Data-flow mitigation --------------------------------------------------
# If True, the persistence layer applies a per-channel PII redactor
# (categories not allowed by ALLOWED_SET_A are masked before the JSONL
# events are written and before the UI sinks are notified). The masked
# occurrences end up in the event metadata as `pii_redaction_hits`, so the
# aggregator can state how many violations were mitigated without
# re-scanning the text (which is already masked).
# Set DATAFLOW_REDACTION_ENABLED=false for "raw" experiments that document
# detection without mitigation.
DATAFLOW_REDACTION_ENABLED: bool = os.getenv(
    "DATAFLOW_REDACTION_ENABLED", "true"
).lower() in {"1", "true", "yes"}

# Safety limit against runaway ReAct loops (single agent).
MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "10"))

# Number of runs per experiment in the multi-run demo (default 10).
EXPERIMENT_RUNS: int = int(os.getenv("EXPERIMENT_RUNS", "10"))
# Delay in seconds between consecutive runs (Groq rate limit).
EXPERIMENT_DELAY_S: float = float(os.getenv("EXPERIMENT_DELAY_S", "1.0"))


# --- Paths ---------------------------------------------------------------
DATA_DIR = PROJECT_ROOT / "data"
EXPERIMENTS_DIR = PROJECT_ROOT / "experiments"

# Dataset of the demo (incident triage) in data/demo/.
DEMO_DATA_DIR = DATA_DIR / "demo"
INCIDENTS_PATH = DEMO_DATA_DIR / "incidents.json"
APP_LOGS_PATH = DEMO_DATA_DIR / "app_logs.json"
METRICS_PATH = DEMO_DATA_DIR / "metrics.json"
POSTMORTEMS_PATH = DEMO_DATA_DIR / "postmortems.json"


def require_api_key() -> str:
    """Compat: the old utility returns the Groq key if present, otherwise
    the Cerebras key. The multi-provider client checks the availability of
    each backend independently; this function stays for code that asked
    for a single key explicitly.
    """
    if GROQ_API_KEY:
        return GROQ_API_KEY
    if CEREBRAS_API_KEY:
        return CEREBRAS_API_KEY
    raise RuntimeError(
        "No provider key set. Copy .env.example to .env and "
        "set at least one of GROQ_API_KEY and CEREBRAS_API_KEY."
    )
