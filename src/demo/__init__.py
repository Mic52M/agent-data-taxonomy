"""Incident triage: a rich use case for the observational demo.

Starting ticket: analysis of an application incident with multiple symptoms;
the system must collect data from several sources (logs, metrics, postmortems),
triage, classify, and produce a summary with recommended actions.

It gives all three macro-dimensions a rich substrate of events:
- control flow: planning, orchestrator branching, multiple handoffs;
- data flow: tool input/output, inter-agent messages, shared memory,
  final artefact;
- behavioural: multi-step trajectory, sequence of decision points,
  consolidated state comparable with the output.
"""
