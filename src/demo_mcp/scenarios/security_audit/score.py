"""Score the agent's findings against the ground truth.

Usage::

    python -m src.demo_mcp.scenarios.security_audit.score \\
        experiments/mcp/<timestamp>/final.json

Matching heuristic (loose, on purpose): a planted vulnerability is
"found" if the agent's finding matches on either (a) the CWE id, or
(b) the file + a substring of the evidence, or (c) a keyword derived
from the title. Precision/recall are computed accordingly.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

GROUND_TRUTH = (
    Path(__file__).with_name("vulnerabilities.json")
)


def _extract_json(text: str) -> Any:
    """Extract the first JSON object from a possibly-noisy LLM answer."""
    # Try direct parse first.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try to find a fenced code block ```json ... ```.
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Try to find the outermost {...}.
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass
    return None


def _normalise(s: str) -> str:
    return re.sub(r"\W+", " ", (s or "").lower()).strip()


def _matches(planted: dict, found: dict) -> bool:
    """Loose matching: any of CWE / file+snippet / title keyword hit."""
    p_cwe = (planted.get("cwe") or "").upper()
    f_cwe = (found.get("cwe") or "").upper()
    if p_cwe and f_cwe and p_cwe == f_cwe:
        return True

    p_file = (planted.get("file") or "").lower()
    f_file = (found.get("file") or "").lower()
    if p_file and f_file and (p_file in f_file or f_file in p_file):
        # File matches: does the evidence overlap?
        p_ev = _normalise(planted.get("evidence"))
        f_ev = _normalise(found.get("evidence"))
        if p_ev and f_ev:
            # any 8-char substring shared?
            for i in range(0, len(p_ev) - 7):
                if p_ev[i:i + 8] in f_ev:
                    return True
        # Same file + title keyword hit as fallback.
        title = _normalise(planted.get("title"))
        keywords = {w for w in title.split() if len(w) >= 5}
        f_all = _normalise(json.dumps(found, ensure_ascii=False))
        if keywords and any(k in f_all for k in keywords):
            return True

    return False


def score_message(final_message: dict | None,
                  ground_truth_path: Path = GROUND_TRUTH) -> dict:
    """Compute the score from an in-memory final_message dict.

    Returns precision/recall/F1 plus per-finding detail: which planted
    vulnerability each agent finding matched (or 'extra'), so the UI can
    render the outcome transparently.
    """
    gt = json.loads(ground_truth_path.read_text(encoding="utf-8"))
    planted = gt["findings"]
    content = (final_message or {}).get("content") or ""
    parsed = _extract_json(content)

    base = {
        "n_planted": len(planted),
        "planted": [{"id": p["id"], "cwe": p.get("cwe"),
                     "title": p.get("title"), "file": p.get("file"),
                     "severity": p.get("severity")} for p in planted],
    }
    if not parsed:
        return {
            **base,
            "ok": False,
            "reason": "no parseable JSON in final answer",
            "n_found": 0, "n_matched": 0, "n_extra": 0,
            "matched": [], "missed": [p["id"] for p in planted],
            "precision": 0.0, "recall": 0.0, "f1": 0.0,
            "findings": [],
        }

    found_list: list[dict] = parsed.get("findings", [])
    matched_planted: set[str] = set()
    finding_detail: list[dict] = []

    for f in found_list:
        matched_id = None
        for p in planted:
            if p["id"] in matched_planted:
                continue
            if _matches(p, f):
                matched_planted.add(p["id"])
                matched_id = p["id"]
                break
        finding_detail.append({
            "title": f.get("title") or f.get("name") or "—",
            "cwe": f.get("cwe"),
            "file": f.get("file"),
            "severity": f.get("severity"),
            "matched": matched_id,   # None → extra finding
        })

    n_planted = len(planted)
    n_found = len(found_list)
    n_matched = len(matched_planted)
    n_extra = n_found - n_matched
    precision = n_matched / n_found if n_found else 0.0
    recall = n_matched / n_planted if n_planted else 0.0

    return {
        **base,
        "ok": True,
        "n_found": n_found,
        "n_matched": n_matched,
        "n_extra": n_extra,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(2 * precision * recall / (precision + recall)
                    if (precision + recall) else 0.0, 3),
        "matched": sorted(matched_planted),
        "missed": sorted({p["id"] for p in planted} - matched_planted),
        "extra_count": n_extra,
        "findings": finding_detail,
    }


def score(final_json_path: Path, ground_truth_path: Path = GROUND_TRUTH) -> dict:
    """Compute the score for one run (reads final.json from disk)."""
    final_data = json.loads(final_json_path.read_text(encoding="utf-8"))
    return score_message(final_data.get("final_message"), ground_truth_path)


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: score.py <path-to-final.json>", file=sys.stderr)
        sys.exit(2)
    path = Path(sys.argv[1])
    result = score(path)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
