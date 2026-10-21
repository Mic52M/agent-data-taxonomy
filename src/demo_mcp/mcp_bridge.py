"""Ponte fra Model Context Protocol e OpenAI tool-calling schema.

L'agente parla in schema OpenAI (``tools=[{...}]`` e ``tool_calls``
nelle risposte). I server MCP parlano lo schema MCP (tool con
``inputSchema``, ``call_tool`` che ritorna una lista di ``Content``).
Questo modulo fa la traduzione bidirezionale.

Componenti principali:

- :class:`ManagedServer` — descrittore di un server MCP da lanciare
  (nome logico + comando di avvio + argomenti). Nell'usarlo il chiamante
  lo passa a :class:`MCPToolRegistry`.
- :class:`MCPToolRegistry` — apre le connessioni con i server, esegue
  il **discovery dinamico** dei tool, li rende disponibili nello schema
  OpenAI e li invoca su richiesta.

Il registry è async (i client MCP sono async): l'agent loop lo usa
tramite ``async with``.
"""
from __future__ import annotations

import time
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# -------------------------------------------------------------------------
# Descrittori di configurazione
# -------------------------------------------------------------------------
@dataclass(frozen=True)
class ManagedServer:
    """Un server MCP da avviare via stdio.

    Args:
      name: nome logico usato come prefisso per disambiguare i tool
            (ci consente di collegarci a più server con lo stesso tool).
      command: eseguibile del server (es. ``npx``, ``uvx``, ``python``).
      args: argomenti (es. ``["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]``).
      env: env vars extra passate al processo.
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
    """Un tool esposto da un server MCP dopo il discovery."""
    server_name: str
    original_name: str          # nome nel server MCP (es. "read_file")
    qualified_name: str         # nome usato lato LLM (es. "fs__read_file")
    description: str
    input_schema: dict[str, Any]
    discovered_at_ms: int       # unix ms · quando è stato osservato


class MCPToolRegistry:
    """Gestisce il ciclo di vita di più server MCP e traduce fra i due
    schemi. Va usato come async context manager::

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
        """Apre il processo del server e la sessione MCP."""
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
        """Enumera i tool esposti da ogni server e li registra."""
        now = int(time.time() * 1000)
        for srv_name, session in self._sessions.items():
            resp = await session.list_tools()
            for tool in resp.tools:
                qname = f"{srv_name}__{tool.name}"
                # Il nome del campo dipende dalla versione dell'SDK
                # MCP Python: le versioni recenti usano snake_case
                # (input_schema), quelle vecchie camelCase (inputSchema).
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
        """Lista dei tool scoperti (per instrumentation e paper stats)."""
        return list(self._tools.values())

    def server_names(self) -> list[str]:
        return list(self._sessions.keys())

    def openai_tools(self) -> list[dict[str, Any]]:
        """I tool scoperti tradotti nello schema OpenAI function-calling.

        Nome qualificato ``<server>__<tool>`` per non collidere quando
        più server espongono un tool omonimo.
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
        """Invoca il tool ``qualified_name`` con ``arguments``.

        Ritorna un dict con ``ok`` (bool), ``content`` (stringa
        concatenata dei content ritornati dal server) e ``raw`` (i
        content grezzi dell'MCP, utile per instrumentation).
        """
        if qualified_name not in self._tools:
            return {"ok": False,
                    "content": f"unknown tool: {qualified_name}",
                    "raw": []}
        t = self._tools[qualified_name]
        session = self._sessions[t.server_name]
        result = await session.call_tool(t.original_name, arguments)

        # MCP ritorna una lista di Content; li normalizziamo a testo per
        # rimandarli al modello. L'oggetto raw resta a disposizione per
        # l'instrumentation (che vorrà i tipi originali).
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
