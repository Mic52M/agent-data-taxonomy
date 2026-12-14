"""CLI runner for the security-audit scenario.

Usage::

    python -m src.demo_mcp.run_security_audit

Requires:
- VPN to the SESAR lab (Qwen endpoint).
- ``npx`` in PATH (used to launch the official MCP filesystem
  server).

Emits a JSONL trace to ``experiments/mcp/<timestamp>/events.jsonl``
and prints the final agent answer to stdout.
"""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from .agent import run_agent
from .mcp_bridge import ManagedServer, MCPToolRegistry
from .scenarios.security_audit.prompt import build_messages
from .taxonomy_map import annotate as taxonomy_annotate


REPO_ROOT = Path(__file__).resolve().parents[2]
TARGET_ROOT = REPO_ROOT / "src/demo_mcp/scenarios/security_audit/target"


async def main() -> None:
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_dir = REPO_ROOT / f"experiments/mcp/{ts}"
    out_dir.mkdir(parents=True, exist_ok=True)
    events_path = out_dir / "events.jsonl"

    events_fh = events_path.open("w", encoding="utf-8")

    def sink(ev: dict) -> None:
        # Annotate the event with the taxonomy_ids of the raw data it
        # produces, so every JSONL line is self-describing for the audit.
        annotated = taxonomy_annotate(ev)
        events_fh.write(json.dumps(annotated, ensure_ascii=False) + "\n")
        events_fh.flush()
        # short console breadcrumb
        kind = ev["kind"]
        if kind == "tools_discovered":
            print(f"[discovery] {ev['tool_count']} tool(s) from "
                  f"{ev['server_names']}")
        elif kind == "llm_call":
            print(f"[llm] iter {ev['iteration']} · "
                  f"messages={ev['n_messages']} tools={ev['tool_count']}")
        elif kind == "llm_response":
            print(f"[llm<-] finish={ev['finish_reason']} "
                  f"tool_calls={ev['has_tool_calls']} "
                  f"reasoning_len={ev['reasoning_len']}")
        elif kind == "tool_invoke":
            print(f"[tool] {ev['qualified_name']} "
                  f"args={list(ev['arguments'].keys())}")
        elif kind == "tool_result":
            print(f"[tool<-] ok={ev['ok']} len={ev['content_len']} "
                  f"{ev['elapsed_ms']}ms")
        elif kind == "final":
            print(f"[final] iter={ev['iteration']} "
                  f"cap={ev['reached_cap']}")

    # MCP servers to attach — start with filesystem only, easy to add
    # more (git, fetch, sqlite) as needed.
    servers = [
        ManagedServer(
            name="fs",
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem",
                  str(TARGET_ROOT)],
        ),
    ]

    async with MCPToolRegistry(servers) as registry:
        messages = build_messages(target_root=str(TARGET_ROOT))
        result = await run_agent(messages, registry, sink=sink)

    events_fh.close()

    # Persist the final answer + trace summary next to the events.
    (out_dir / "final.json").write_text(
        json.dumps({
            "final_message": result.final_message,
            "iterations": result.iterations,
            "reached_cap": result.reached_cap,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print()
    print("=" * 72)
    print(f"iterations : {result.iterations}")
    print(f"reached cap: {result.reached_cap}")
    print(f"events     : {events_path}")
    print()
    if result.final_message:
        content = result.final_message.get("content") or ""
        print("--- final answer ---")
        print(content[:2000])
        if len(content) > 2000:
            print(f"... ({len(content) - 2000} more chars)")


if __name__ == "__main__":
    asyncio.run(main())
