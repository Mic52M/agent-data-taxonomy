"""MCP-aware single-agent prototype.

Separato dal prototipo storico (multi-agente hub-and-spoke in
``src/demo/``). Qui viviamo con l'agente singolo iterativo che
scopre dinamicamente strumenti via Model Context Protocol e li
invoca tramite tool-calling standard OpenAI.

Modello LLM: Qwen3.8-flash-next ospitato sul cluster SESAR Lab
(endpoint interno raggiungibile via VPN pfSense).

Vedi ``README.md`` di questo modulo per il quickstart.
"""
