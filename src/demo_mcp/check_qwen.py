"""Verifica connettività al backend Qwen e stampa i modelli esposti.

Uso::

    python -m src.demo_mcp.check_qwen

Fa tre cose in ordine:
  1. DNS lookup dell'host del backend (per distinguere VPN giù da endpoint sbagliato).
  2. Chiama ``GET /v1/models`` sul backend e stampa la lista dei modelli disponibili.
  3. Confronta il default configurato (``QWEN_MODEL``) con quanto restituito e,
     se il default non compare, suggerisce il candidato più simile.

Ritorna exit code 0 se tutto ok, 1 se DNS/rete giù, 2 se il default non
è servito dal backend.
"""
from __future__ import annotations

import socket
import sys
from urllib.parse import urlparse

import httpx

from .config import QWEN_BASE_URL, QWEN_MODEL, QWEN_API_KEY, LLM_TIMEOUT_S


def _probe_dns(host: str) -> str | None:
    try:
        return socket.gethostbyname(host)
    except socket.gaierror:
        return None


def _fetch_models(base_url: str, api_key: str) -> list[dict]:
    url = f"{base_url.rstrip('/')}/v1/models"
    r = httpx.get(url, headers={"Authorization": f"Bearer {api_key}"},
                  timeout=min(15.0, LLM_TIMEOUT_S))
    r.raise_for_status()
    payload = r.json()
    return payload.get("data") or []


def _suggest(default: str, available: list[str]) -> str | None:
    if not available:
        return None
    # Substring match, both directions.
    for m in available:
        if default in m or m in default:
            return m
    # Same family (contains "qwen" or shares first token).
    fam = default.split("-")[0].lower()
    for m in available:
        if fam in m.lower():
            return m
    return available[0]


def main() -> int:
    host = urlparse(QWEN_BASE_URL).hostname or ""
    print(f"Backend       : {QWEN_BASE_URL}")
    print(f"Default model : {QWEN_MODEL}")
    print(f"Host          : {host}")

    ip = _probe_dns(host)
    if ip is None:
        print(f"\n[FAIL] DNS lookup for {host} returned NXDOMAIN.")
        print("       The VPN is probably not routing SESAR DNS.")
        print("       Connect the pfSense client and try again.")
        return 1
    print(f"DNS           : {host} -> {ip}")

    try:
        models = _fetch_models(QWEN_BASE_URL, QWEN_API_KEY)
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        print(f"\n[FAIL] Cannot reach {QWEN_BASE_URL}: "
              f"{type(exc).__name__}: {exc}")
        print("       DNS resolved but the route or the port is unreachable.")
        return 1
    except httpx.HTTPStatusError as exc:
        print(f"\n[FAIL] HTTP {exc.response.status_code} from /v1/models: "
              f"{exc.response.text[:200]}")
        return 1

    ids = [m.get("id") for m in models if m.get("id")]
    print(f"\nModels served ({len(ids)}):")
    for mid in ids:
        marker = "  *" if mid == QWEN_MODEL else "   "
        print(f"{marker} {mid}")

    if QWEN_MODEL not in ids:
        cand = _suggest(QWEN_MODEL, ids)
        print(f"\n[WARN] Default '{QWEN_MODEL}' is not served by the backend.")
        if cand:
            print(f"       Closest candidate: '{cand}'.")
            print(f"       To pin it: export QWEN_MODEL='{cand}'")
            print(f"       or edit src/demo_mcp/config.py.")
        return 2

    print(f"\n[OK] Default model '{QWEN_MODEL}' is served. Ready to run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
