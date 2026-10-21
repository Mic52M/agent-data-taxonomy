# demo_mcp · MCP-aware single-agent prototype

Sits next to the classical multi-agent prototype in `src/demo/`, but
targets a different class of systems: a **single agent** that
discovers its tools dynamically via the Model Context Protocol.

## Layout

```
src/demo_mcp/
├── __init__.py
├── config.py           runtime settings (env-overridable)
├── llm_client.py       thin wrapper around the OpenAI SDK, pointed
│                       at the SESAR-lab Qwen endpoint (llama.cpp,
│                       OpenAI-compatible)
├── mcp_bridge.py       bridge between the MCP protocol and the
│                       OpenAI tool-calling schema; handles dynamic
│                       discovery and invocation
├── agent.py            ReAct-like loop: iterates chat → tool_calls
│                       → tool_results → chat until the agent emits
│                       a final answer or a hard cap is reached
├── run_security_audit.py    CLI runner for the security-audit
│                            scenario
└── scenarios/
    └── security_audit/
        ├── target/          the demo codebase with planted issues
        ├── vulnerabilities.json    ground truth (6 planted issues)
        ├── prompt.py               system prompt for the agent
        └── score.py                scorer against ground truth
```

## Prerequisites

- Python venv (`.venv`) at repo root
- SESAR-lab VPN active (`sesarlab-vpn`) — the Qwen endpoint is
  behind it
- `npx` in PATH — used to launch the official MCP filesystem server

Nothing else is committed to the repo (all traces go to
`experiments/mcp/`, which is gitignored).

## Quickstart

```bash
# 1. run the security-audit agent end-to-end
python -m src.demo_mcp.run_security_audit

# 2. score its findings against the ground truth
python -m src.demo_mcp.scenarios.security_audit.score \
    experiments/mcp/<timestamp>/final.json
```

The runner writes:

- `experiments/mcp/<timestamp>/events.jsonl` — one JSON event per
  line covering discovery, LLM calls, tool invocations and results
- `experiments/mcp/<timestamp>/final.json` — the agent's final
  message + iteration count + cap flag

## Config knobs

All controllable via environment variables (see `config.py`):

| variable            | default                                              |
|---------------------|------------------------------------------------------|
| `QWEN_BASE_URL`     | `http://vllm-qwen38-27b.cluster.sesar.int`           |
| `QWEN_MODEL`        | `Qwen/Qwen3.8-27B-FP8`                               |
| `QWEN_API_KEY`      | `sesarlab-vpn-no-auth` (ignored server-side)         |
| `LLM_TEMPERATURE`   | `0.0`                                                |
| `LLM_MAX_TOKENS`    | `4096`                                               |
| `LLM_TIMEOUT_S`     | `300`                                                |
| `MCP_MAX_ITERATIONS`| `20`                                                 |

## Adding a scenario

Create a new directory under `scenarios/` with:
- a `prompt.py` exposing `build_messages(...)`
- an optional `<scenario>_score.py` if you need scoring
- any target artifacts (code, docs, data) the agent needs

Then write a runner (or extend the existing one) that picks the
right MCP servers and calls `run_agent(...)`.
