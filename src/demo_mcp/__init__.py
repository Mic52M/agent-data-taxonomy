"""MCP-aware single-agent prototype.

Separate from the earlier prototype (hub-and-spoke multi-agent in
``src/demo/``). Here a single iterative agent dynamically discovers tools
via the Model Context Protocol and invokes them through standard OpenAI
tool calling.

LLM: Qwen hosted on the SESAR Lab cluster (internal endpoint reachable
via VPN).

See the ``README.md`` of this module for the quickstart.
"""
