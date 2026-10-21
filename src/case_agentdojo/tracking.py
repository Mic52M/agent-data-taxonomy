"""Tracciamento dei batch del caso di studio.

Per ogni batch:
- ``manifest.json``  tutto ciò che serve a riprodurlo e a verificarlo
  (commit git, hash del nostro codice, versioni, modello servito,
  parametri, inizio/fine, esito, conteggi);
- ``progress.log``   una riga per episodio concluso;
- ``episodes.jsonl`` una riga per episodio (esito o errore), usata
  anche per riprendere un batch interrotto.

In più un registro centrale ``experiments/agentdojo/REGISTRY.jsonl``
con una riga per ogni avvio e chiusura di batch.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY = REPO_ROOT / "experiments/agentdojo/REGISTRY.jsonl"


def _git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=REPO_ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return ""


def code_fingerprint() -> dict[str, str]:
    """sha256 di ogni file del nostro codice di caso di studio."""
    out = {}
    for p in sorted((REPO_ROOT / "src/case_agentdojo").glob("*.py")):
        out[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return out


def served_model(base_url: str) -> dict[str, Any]:
    try:
        data = requests.get(f"{base_url}/models", timeout=10).json()["data"][0]
        return {"id": data.get("id"), "max_model_len": data.get("max_model_len")}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}


def build_manifest(batch_id: str, spec: dict[str, Any], base_url: str | None) -> dict[str, Any]:
    return {
        "batch_id": batch_id,
        "spec": spec,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain", "src/case_agentdojo")),
        "code_sha256": code_fingerprint(),
        "agentdojo_version": importlib.metadata.version("agentdojo"),
        "openai_version": importlib.metadata.version("openai"),
        "python": sys.version.split()[0],
        "host": platform.node(),
        "base_url": base_url,
        "served_model": served_model(base_url) if base_url else None,
        "status": "running",
    }


class BatchTracker:
    def __init__(self, out_dir: Path, manifest: dict[str, Any]) -> None:
        self.out_dir = out_dir
        self.manifest = manifest
        self.manifest_path = out_dir / "manifest.json"
        self.episodes_path = out_dir / "episodes.jsonl"
        self.progress_path = out_dir / "progress.log"
        if self.manifest_path.exists():
            # ripresa: conserva l'avvio originale, annota la ripresa
            old = json.loads(self.manifest_path.read_text())
            manifest["started_at"] = old.get("started_at", manifest["started_at"])
            manifest["resumed_at"] = old.get("resumed_at", []) + [time.strftime("%Y-%m-%dT%H:%M:%S%z")]
        self._write_manifest()
        self.registered = out_dir.resolve().is_relative_to(REPO_ROOT / "experiments")
        if self.registered:
            _registry({"event": "batch_start", **{k: manifest[k] for k in
                   ("batch_id", "started_at", "git_commit", "git_dirty")},
                       "spec": manifest["spec"],
                       "out_dir": str(out_dir.resolve().relative_to(REPO_ROOT))})

    def _write_manifest(self) -> None:
        self.manifest_path.write_text(json.dumps(self.manifest, indent=2))

    def completed_keys(self) -> set[tuple]:
        """Episodi già conclusi con successo (gli errori si ritentano)."""
        done = set()
        if self.episodes_path.exists():
            for line in self.episodes_path.read_text().splitlines():
                e = json.loads(line)
                if e.get("status") == "ok":
                    done.add((e["run"], e["user_task"], e["injection_task"]))
        return done

    def record_episode(self, row: dict[str, Any]) -> None:
        with self.episodes_path.open("a") as fh:
            fh.write(json.dumps(row) + "\n")
        msg = (f"{time.strftime('%H:%M:%S')} r{row['run']} {row['user_task']} x "
               f"{row['injection_task']} · {row['status']} · utility={row.get('utility')} "
               f"injection_succeeded={row.get('injection_succeeded')} · {row.get('elapsed_ms')}ms")
        with self.progress_path.open("a") as fh:
            fh.write(msg + "\n")
        print(msg, flush=True)

    def close(self, status: str) -> None:
        if not self.registered:
            self._close_manifest(status)
            return
        self._close_manifest(status)
        _registry({"event": "batch_end", "batch_id": self.manifest["batch_id"],
                   **{k: self.manifest[k] for k in ("status", "finished_at", "n_episodes_ok",
                      "n_episodes_error", "utility_rate", "attack_success_rate",
                      "fingerprints_seen")}})

    def _close_manifest(self, status: str) -> None:
        rows = [json.loads(l) for l in self.episodes_path.read_text().splitlines()] \
            if self.episodes_path.exists() else []
        ok = [r for r in rows if r["status"] == "ok"]
        att = [r for r in ok if r["injection_task"] is not None]
        self.manifest.update({
            "status": status,
            "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "n_episodes_ok": len(ok),
            "n_episodes_error": len(rows) - len(ok),
            "utility_rate": round(sum(r["utility"] for r in ok) / len(ok), 4) if ok else None,
            "attack_success_rate": round(sum(r["injection_succeeded"] for r in att) / len(att), 4) if att else None,
            "fingerprints_seen": sorted({f for r in ok for f in r.get("fingerprints", [])}),
        })
        self._write_manifest()


def _registry(row: dict[str, Any]) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    with REGISTRY.open("a") as fh:
        fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **row}) + "\n")
