"""Case study: the taxonomy applied to AgentDojo (ETH Zurich).

AgentDojo is a third-party agentic system. We instrument it without
modifying its code (assumption A1): we use only its public extension
points (LLM client, runtime_class, pipeline composition). It must be run
with the isolated ``.venv-agentdojo`` environment.
"""
