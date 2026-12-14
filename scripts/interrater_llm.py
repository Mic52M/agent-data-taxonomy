"""Valutatore automatico alla cieca sul campione dell'emendamento 16 (emendamento 17).

Uso:
  python3 scripts/interrater_llm.py                 # Qwen del cluster, temperatura 0
  python3 scripts/interrater_llm.py --dry-run       # stampa il prompt del primo item
  python3 scripts/interrater_llm.py --sample 2      # secondo campione (emendamento 19)
  python3 scripts/interrater_llm.py --model meta-llama/Llama-3.1-8B-Instruct \
      --base-url http://<host>/v1 --tag llama

Il modello riceve esattamente il materiale del valutatore umano: le regole
della scheda (estratte da rating_sheet.html, blocco <aside>) e le descrizioni
neutre di items.json. Ogni item è una richiesta separata, senza memoria degli
altri item. Lo script NON legge key_DO_NOT_SHARE.json: il confronto con la
chiave lo fa dopo scripts/interrater_kappa.py.

Uscite in experiments/interrater/:
  llm_<tag>.json           documento nel formato della scheda ({"answers", "done"}),
                           da passare a interrater_kappa.py
  llm_<tag>_raw.jsonl      una riga per item: prompt hash, risposta grezza,
                           fingerprint del backend, tempo
  llm_<tag>_manifest.json  modello, endpoint, temperatura, hash di regole e item
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "experiments/interrater"
SHEET = DIR / "rating_sheet.html"
ITEMS = DIR / "items.json"

DEFAULT_BASE_URL = os.environ.get(
    "QWEN_BASE_URL", "http://vllm-qwen38-27b.cluster.sesar.int") + "/v1"
DEFAULT_MODEL = os.environ.get("QWEN_MODEL", "Qwen/Qwen3.8-27B-FP8")

VALUES = {
    "coordinate": ["CF", "DF", "BH"],
    "lifecycle": ["derived-deterministic", "derived-stochastic", "stable-in-run",
                  "volatile", "decaying", "snapshot"],
    "reproducibility": ["identical", "analogous", "one-shot"],
}

# La nota viene prima dei valori: il modello scrive il motivo, poi sceglie.
SCHEMA = {
    "type": "object",
    "properties": {
        "note": {"type": "string"},
        **{k: {"type": "string", "enum": v} for k, v in VALUES.items()},
    },
    "required": ["note", *VALUES],
    "additionalProperties": False,
}

SYSTEM = (
    "You are an independent rater for a data taxonomy. For one raw datum you "
    "assign three values by applying the rules below, and nothing else. Use only "
    "the information given in the item. Answer with a JSON object with the keys "
    "note (one or two sentences on why), coordinate, lifecycle, reproducibility."
)


def rules_text() -> str:
    """Testo delle regole come lo vede il valutatore umano."""
    page = SHEET.read_text()
    m = re.search(r'<aside aria-label="Rules">(.*?)</aside>', page, re.S)
    if not m:
        sys.exit("regole non trovate in rating_sheet.html")
    t = m.group(1)
    t = re.sub(r"</(h2|h3|p|li|ol)>", "\n", t)
    t = re.sub(r"<li>", "- ", t)
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return "\n".join(l.strip() for l in t.splitlines() if l.strip())


def item_text(it: dict) -> str:
    fields = ("system", "name", "event", "producer", "moment", "type", "per_run", "description")
    labels = {"per_run": "cardinality per run"}
    return "\n".join(f"{labels.get(f, f)}: {it[f]}" for f in fields)


def parse(content: str) -> dict:
    """JSON dalla risposta; tollera un eventuale blocco di ragionamento o ```json."""
    content = re.sub(r"<think>.*?</think>", "", content or "", flags=re.S)
    m = re.search(r"\{.*\}", content, re.S)
    if not m:
        raise ValueError("nessun oggetto JSON nella risposta")
    d = json.loads(m.group(0))
    for k, v in VALUES.items():
        if d.get(k) not in v:
            raise ValueError(f"{k}={d.get(k)!r} fuori dai valori ammessi")
    return d


MAX_TOKENS = 16384  # il ragionamento di Qwen supera 4096 token su alcuni item


def ask(client, model: str, temperature: float, messages: list[dict], structured: bool):
    kw = dict(model=model, messages=messages, temperature=temperature, max_tokens=MAX_TOKENS)
    if structured:
        kw["response_format"] = {"type": "json_schema",
                                 "json_schema": {"name": "rating", "schema": SCHEMA}}
    return client.chat.completions.create(**kw)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--tag", default="qwen")
    ap.add_argument("--no-structured", action="store_true",
                    help="niente response_format: il JSON si estrae dal testo")
    ap.add_argument("--sample", default="1", help="1 = items.json, 2 = items2.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    suffix = "" if args.sample == "1" else args.sample
    items_path = DIR / f"items{suffix}.json"
    rules = rules_text()
    items = json.loads(items_path.read_text())
    system = f"{SYSTEM}\n\n# Rules\n{rules}"

    if args.dry_run:
        print(system, "\n\n# Item\n" + item_text(items[0]), sep="")
        return

    import openai  # solo per la valutazione vera; il dry-run non lo richiede
    client = openai.OpenAI(base_url=args.base_url, api_key="sesarlab-vpn-no-auth",
                           timeout=300, max_retries=2)
    name = f"llm_{args.tag}" + (f"_s{suffix}" if suffix else "")
    out = DIR / f"{name}.json"
    raw_path = DIR / f"{name}_raw.jsonl"
    answers: dict[str, dict] = {}
    structured = not args.no_structured
    started = datetime.now(timezone.utc).isoformat()

    with raw_path.open("w") as raw:
        for i, it in enumerate(items, 1):
            messages = [{"role": "system", "content": system},
                        {"role": "user", "content": "# Item\n" + item_text(it)}]
            rec = {"qid": it["qid"],
                   "prompt_sha256": hashlib.sha256(json.dumps(messages).encode()).hexdigest()}
            for attempt in range(1, 4):
                t0 = time.time()
                try:
                    r = ask(client, args.model, args.temperature, messages, structured)
                except openai.BadRequestError as e:
                    if structured:  # il server non accetta json_schema: si passa al testo
                        print(f"  response_format rifiutato ({e}); continuo senza")
                        structured = False
                        continue
                    raise
                content = r.choices[0].message.content
                rec.update(attempt=attempt, latency_s=round(time.time() - t0, 2),
                           content=content, finish_reason=r.choices[0].finish_reason,
                           system_fingerprint=r.system_fingerprint)
                try:
                    d = parse(content)
                    answers[it["qid"]] = {k: d[k] for k in VALUES} | {"note": d["note"]}
                    rec["ok"] = True
                    break
                except (ValueError, json.JSONDecodeError) as e:
                    rec.update(ok=False, parse_error=str(e))
            raw.write(json.dumps(rec) + "\n")
            raw.flush()
            a = answers.get(it["qid"])
            print(f"[{i:2d}/{len(items)}] {it['qid']} "
                  + (" ".join(a[k] for k in VALUES) if a else "NESSUNA RISPOSTA VALIDA"))

    out.write_text(json.dumps({"rater": f"{args.model} (automatic, blind)",
                               "done": len(answers) == len(items),
                               "answers": answers}, indent=2))
    (DIR / f"{name}_manifest.json").write_text(json.dumps({
        "model": args.model, "base_url": args.base_url, "temperature": args.temperature, "max_tokens": MAX_TOKENS,
        "structured_output": structured, "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "rules_sha256": hashlib.sha256(rules.encode()).hexdigest(),
        "items_file": items_path.name,
        "items_sha256": hashlib.sha256(items_path.read_bytes()).hexdigest(),
        "items_rated": len(answers), "items_total": len(items),
        "key_read": False,
    }, indent=2))
    print(f"\n{len(answers)}/{len(items)} item valutati -> {out.relative_to(ROOT)}")
    print(f"accordo con la chiave:  python3 scripts/interrater_kappa.py --sample {args.sample} {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
