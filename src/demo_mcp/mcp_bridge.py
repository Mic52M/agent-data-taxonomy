"""Bridge between the Model Context Protocol and the OpenAI tool-calling schema.

The agent speaks the OpenAI schema (``tools=[{...}]`` and ``tool_calls``
in the responses). MCP servers speak the MCP schema (tools with
``inputSchema``, ``call_tool`` returning a list of ``Content``). This
module translates in both directions.

Main components:

- :class:`ManagedServer` — descriptor of an MCP server to launch
  (logical name + start command + arguments). The caller passes it to
  :class:`MCPToolRegistry`.
- :class:`MCPToolRegistry` — opens the connections with the servers,
  performs the **dynamic discovery** of the tools, makes them available
  in the OpenAI schema and invokes them on request.

The registry is async (MCP clients are async): the agent loop uses it
through ``async with``.
"""
from __future__ import annotations

import time
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# -------------------------------------------------------------------------
# Configuration descriptors
# -------------------------------------------------------------------------
@dataclass(frozen=True)
class ManagedServer:
    """An MCP server to start over stdio.

    Args:
      name: logical name used as a prefix to disambiguate the tools
            (it allows connecting to several servers with the same tool).
      command: server executable (e.g. ``npx``, ``uvx``, ``python``).
      args: arguments (e.g. ``["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]``).
      env: extra env vars passed to the process.
    """
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] | None = None


# -------------------------------------------------------------------------
# Discovery + invocation
# -------------------------------------------------------------------------
@dataclass
class DiscoveredTool:
    """A tool exposed by an MCP server after discovery."""
    server_name: str
    original_name: str          # name in the MCP server (e.g. "read_file")
    qualified_name: str         # name used on the LLM side (e.g. "fs__read_file")
    description: str
    input_schema: dict[str, Any]
    discovered_at_ms: int       # unix ms · when it was observed


class MCPToolRegistry:
    """Manage the lifecycle of several MCP servers and translate between
    the two schemas. Use it as an async context manager::

        async with MCPToolRegistry([srv1, srv2]) as reg:
            openai_tools = reg.openai_tools()
            result = await reg.invoke("fs__read_file", {"path": "..."})
    """

    def __init__(self, servers: list[ManagedServer]):
        self._servers = servers
        self._stack: AsyncExitStack | None = None
        self._sessions: dict[str, ClientSession] = {}
        self._tools: dict[str, DiscoveredTool] = {}

    async def __aenter__(self) -> "MCPToolRegistry":
        self._stack = AsyncExitStack()
        await self._stack.__aenter__()
        for srv in self._servers:
            await self._connect(srv)
        await self._discover_all()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._stack:
            await self._stack.__aexit__(exc_type, exc, tb)
            self._stack = None
        self._sessions.clear()

    # -- setup ------------------------------------------------------------
    async def _connect(self, srv: ManagedServer) -> None:
        """Open the server process and the MCP session."""
        assert self._stack is not None
        params = StdioServerParameters(
            command=srv.command, args=srv.args, env=srv.env,
        )
        read, write = await self._stack.enter_async_context(
            stdio_client(params)
        )
        session = await self._stack.enter_async_context(
            ClientSession(read, write)
        )
        await session.initialize()
        self._sessions[srv.name] = session

    async def _discover_all(self) -> None:
        """Enumerate the tools exposed by each server and register them."""
        now = int(time.time() * 1000)
        for srv_name, session in self._sessions.items():
            resp = await session.list_tools()
            for tool in resp.tools:
                qname = f"{srv_name}__{tool.name}"
                # The field name depends on the version of the MCP
                # Python SDK: recent versions use snake_case
                # (input_schema), older ones camelCase (inputSchema).
                schema = (
                    getattr(tool, "input_schema", None)
                    or getattr(tool, "inputSchema", None)
                    or {"type": "object"}
                )
                self._tools[qname] = DiscoveredTool(
                    server_name=srv_name,
                    original_name=tool.name,
                    qualified_name=qname,
                    description=tool.description or "",
                    input_schema=schema,
                    discovered_at_ms=now,
                )

    # -- introspection ----------------------------------------------------
    def tools(self) -> list[DiscoveredTool]:
        """List of discovered tools (for instrumentation and paper stats)."""
        return list(self._tools.values())

    def server_names(self) -> list[str]:
        return list(self._sessions.keys())

    def openai_tools(self) -> list[dict[str, Any]]:
        """The discovered tools translated into the OpenAI function-calling schema.

        Qualified name ``<server>__<tool>`` to avoid collisions when
        several servers expose a tool with the same name.
        """
        out: list[dict[str, Any]] = []
        for t in self._tools.values():
            out.append({
                "type": "function",
                "function": {
                    "name": t.qualified_name,
                    "description": t.description,
                    "parameters": t.input_schema,
                },
            })
        return out

    # -- invocation -------------------------------------------------------
    async def invoke(self, qualified_name: str,
                     arguments: dict[str, Any]) -> dict[str, Any]:
        """Invoke the tool ``qualified_name`` with ``arguments``.

        Returns a dict with ``ok`` (bool), ``content`` (concatenated
        string of the contents returned by the server) and ``raw`` (the
        raw MCP contents, useful for instrumentation).
        """
        if qualified_name not in self._tools:
            return {"ok": False,
                    "content": f"unknown tool: {qualified_name}",
                    "raw": []}
        t = self._tools[qualified_name]
        session = self._sessions[t.server_name]
        result = await session.call_tool(t.original_name, arguments)

        # MCP returns a list of Content; they are normalised to text to
        # send them back to the model. The raw object stays available for
        # the instrumentation (which wants the original types).
        text_parts: list[str] = []
        raw: list[dict[str, Any]] = []
        for c in result.content:
            raw.append(c.model_dump())
            if getattr(c, "text", None):
                text_parts.append(c.text)
            elif getattr(c, "type", None):
                text_parts.append(f"[{c.type} content]")
        is_err = (getattr(result, "is_error", None)
                  if hasattr(result, "is_error")
                  else getattr(result, "isError", False))
        return {
            "ok": not bool(is_err),
            "content": "\n".join(text_parts) if text_parts else "",
            "raw": raw,
        }
