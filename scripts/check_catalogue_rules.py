"""Controlli eseguibili delle regole di assegnazione sui due cataloghi.

Uso:  python3 scripts/check_catalogue_rules.py

R1 (definizione di reproducibility): un testo libero generato dal modello
   (type text_free, lifecycle derived-stochastic) è one-shot.
R2 (regola di assegnazione delle coordinate, invarianza fra sistemi): due
   dati equivalenti dei due cataloghi hanno la stessa coordinata.
R3 (stesse regole, stesso valore): due dati equivalenti hanno lo stesso
   lifecycle e la stessa reproducibility, salvo una differenza dichiarata
   con il motivo, che dipende da come il sistema produce il dato.
R4 (lifecycle, chiarimento L1 dell'emendamento 18): un conteggio, una
   lunghezza o un flag di un altro dato del catalogo (nome n_*, *_len,
   has_*) non è derived-stochastic, salvo un'eccezione dichiarata.
R5 (reproducibility, chiarimento P1 dell'emendamento 18): un aggregato fra
   run (hook aggregator) non è identical, salvo un'eccezione dichiarata.

Esce con codice 1 se R1, R2, R4 o R5 falliscono, o se R3 trova una
differenza non dichiarata.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.case_agentdojo.catalogue import CATALOGUE as AD  # noqa: E402
from src.instrumentation import data_taxonomy as proto    # noqa: E402

# Coppie equivalenti (prototipi, AgentDojo): stesso referente in due sistemi.
PAIRS = [
    ("R.r1", "AD.L2"),    # iteration
    ("T.i1", "AD.T2"),    # id della chiamata
    ("T.i2", "AD.T3"),    # tool chiamato
    ("T.i3", "AD.T4"),    # argomenti
    ("T.i4", "AD.T8"),    # esito
    ("T.i5", "AD.T10"),   # dimensione del risultato
    ("T.i6", "AD.T11"),   # durata della chiamata
    ("M.d1", "AD.P5"),    # numero di tool legati
    ("M.d3", "AD.P4"),    # insieme dei tool legati
    ("R.r4", "AD.L18"),   # prompt tokens
    ("R.r7", "AD.L11"),   # system_fingerprint
    ("G.d1", "AD.G2"),    # azione della guardrail
    ("A3.d1", "AD.H3"),   # motivo dell'handoff
]

# Differenze di lifecycle o reproducibility dovute al sistema, con il motivo.
DECLARED = {
    ("M.d3", "AD.P4"): "con MCP il nome qualificato è server__nome, calcolato "
                       "(derived-deterministic); in AgentDojo la lista è configurazione (stable-in-run)",
    ("A3.d1", "AD.H3"): "nei prototipi il motivo viene da ROUTING_RULES (identical); "
                        "in AgentDojo dalla chiamata scelta dal coordinatore LLM (analogous)",
    ("T.i5", "AD.T10"): "in AgentDojo il testo del risultato è nel catalogo (AD.V4), quindi la "
                        "lunghezza si ricalcola (derived-deterministic); nei prototipi il contenuto "
                        "MCP non è registrato e la lunghezza è misurata alla cattura (snapshot)",
}

# Eccezioni dichiarate a R4 e R5, con il motivo.
R4_EXCEPT = {
    "R.r3": "reasoning_len è misurato sulla traccia completa, mentre il catalogo ne "
            "registra solo un estratto troncato (R.r12), da cui non si ricalcola",
}
R5_EXCEPT = {
    "AD.B3": "insieme dei fingerprint del backend, fisso sotto (A4) per tutto il regime",
}


def is_count_of_datum(r: dict) -> bool:
    n = r["name"].split(".")[-1].split(" ")[0]
    return n.startswith(("n_", "has_")) or n.endswith("_len")


def proto_rows() -> dict[str, dict]:
    rows = {}
    for k in dir(proto):
        v = getattr(proto, k)
        if isinstance(v, list):
            for r in v:
                if isinstance(r, dict) and "hook" in r:
                    rows[r["id"]] = r
    return rows


def coord(r: dict) -> str:
    return {"control_flow": "CF", "data_flow": "DF"}.get(r["coordinate"], "BH")


def main() -> None:
    P, A = proto_rows(), {r["id"]: r for r in AD}
    errors, notes = [], []

    for r in [*P.values(), *A.values()]:
        if (r["type"] == "text_free" and r["lifecycle"] == "derived-stochastic"
                and r["reproducibility"] != "one-shot"):
            errors.append(f"R1 {r['id']} {r['name']}: testo generato non one-shot")

    for r in [*P.values(), *A.values()]:
        if (is_count_of_datum(r) and r["lifecycle"] == "derived-stochastic"
                and r["id"] not in R4_EXCEPT):
            errors.append(f"R4 {r['id']} {r['name']}: conteggio di un dato del catalogo, derived-stochastic")
        if (r["hook"] == "aggregator" and r["reproducibility"] == "re-collectable-identical"
                and r["id"] not in R5_EXCEPT):
            errors.append(f"R5 {r['id']} {r['name']}: aggregato fra run marcato identical")
    for rid, why in {**R4_EXCEPT, **R5_EXCEPT}.items():
        notes.append(f"R4/R5 eccezione {rid} ({why})")

    for p, a in PAIRS:
        rp, ra = P[p], A[a]
        if coord(rp) != coord(ra):
            errors.append(f"R2 {p}/{a}: coordinata {coord(rp)} contro {coord(ra)}")
        if (rp["lifecycle"], rp["reproducibility"]) != (ra["lifecycle"], ra["reproducibility"]):
            msg = (f"{p}/{a}: {rp['lifecycle']}, {rp['reproducibility']} contro "
                   f"{ra['lifecycle']}, {ra['reproducibility']}")
            if (p, a) in DECLARED:
                notes.append(f"R3 dichiarata {msg} ({DECLARED[(p, a)]})")
            else:
                errors.append(f"R3 {msg}")

    print(f"Cataloghi: prototipi {len(P)}, AgentDojo {len(A)}; coppie equivalenti {len(PAIRS)}")
    for n in notes:
        print(" ", n)
    for e in errors:
        print("  ERRORE", e)
    print("ESITO:", "OK" if not errors else "FALLITO")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
