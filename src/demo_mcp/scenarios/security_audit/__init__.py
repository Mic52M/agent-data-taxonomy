"""Security-audit scenario.

Contains:
- ``target/`` — the demo codebase to be audited (contains planted
  vulnerabilities).
- ``vulnerabilities.json`` — ground truth: the list of planted issues,
  used for scoring.
- ``prompt.py`` — the system prompt that instructs the agent to
  perform a security review.
"""
