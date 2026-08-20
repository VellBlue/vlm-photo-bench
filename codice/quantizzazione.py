#!/usr/bin/env python3
"""Q4 contro Q8: la stessa taglia di modello, due precisioni diverse.

Era uno degli assi previsti fin dall'inizio e non era mai stato fatto, perche'
sulla macchina di allora — 16 GB — un 8B a Q8 non entrava. Ora entra.

Non si rifa' niente del protocollo: le risposte arrivano da banco.py, che ha
girato sugli stessi modelli con le stesse domande e le stesse fotografie. Qui
si contano soltanto.

**Perche' c'e' l'intervallo di confidenza.** Con 133 fotografie una differenza
di due o tre punti percentuali non si distingue dal rumore. Senza dirlo, un
+3% diventerebbe una scoperta; con l'intervallo si vede subito che non lo e'.
Si usa Wilson e non l'approssimazione normale: con accuratezze vicine al 100%
la seconda produce intervalli che escono dal possibile.

    python3 quantizzazione.py
"""
import json
import math
import os
import sqlite3
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
# L'archivio si sceglie: banco.sqlite3 e' quello dell'articolo, col prefill
# vecchio; prova-prefill.sqlite3 e' il confronto Q4/Q8 col prefill che non
# ammutolisce nessuno dei quattro.
DB = os.path.join(QUI, sys.argv[1] if len(sys.argv) > 1 else "banco.sqlite3")

COPPIE = [("qwen3-vl:4b", "qwen3-vl:4b-instruct-q8_0"),
          ("qwen3-vl:8b", "qwen3-vl:8b-instruct-q8_0")]


def wilson(ok, n, z=1.96):
    """Intervallo di confidenza al 95% su una proporzione."""
    if not n:
        return (0.0, 0.0)
    p = ok / n
    d = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    mezzo = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centro - mezzo), min(1.0, centro + mezzo))


def kappa(coppie):
    """Cohen: quanto l'accordo supera quello che verrebbe per caso.

    Serve perche' su un tag sbilanciato l'accuratezza mente: rispondere sempre
    "no" su una domanda dove il "si" e' il 3% fa il 97% e non misura niente.
    """
    n = len(coppie)
    if not n:
        return None
    acc = sum(1 for a, b in coppie if a == b) / n
    pa = sum(1 for a, _ in coppie if a == 1) / n
    pb = sum(1 for _, b in coppie if b == 1) / n
    atteso = pa * pb + (1 - pa) * (1 - pb)
    return None if atteso >= 1 else (acc - atteso) / (1 - atteso)


def punteggi(R, ver, tags, modello):
    fuori = {}
    for t in tags:
        coppie = []
        for f, x in ver.items():
            a = x[t]
            if a == "x":
                continue
            d = R.get((modello, f, t))
            if d is None:
                continue
            coppie.append((a, d))
        ok = sum(1 for a, b in coppie if a == b)
        fuori[t] = {"ok": ok, "n": len(coppie),
                    "acc": ok / len(coppie) if coppie else 0.0,
                    "kappa": kappa(coppie)}
    return fuori


def main():
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    ver = {f: x for f, x in ver.items() if not x.get("salta")}
    tags = [t["id"] for t in json.load(open(os.path.join(QUI, "vocabolario.json")))["tag"]]
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    R = {(m, f, t): r for m, f, t, r in
         c.execute("select modello, foto, tag, risposta from risposte")}
    c.close()

    for q4, q8 in COPPIE:
        A, B = punteggi(R, ver, tags, q4), punteggi(R, ver, tags, q8)
        nB = sum(v["n"] for v in B.values())
        if not nB:
            print(f"\n=== {q4} — il giro a Q8 non c'e' ancora ===")
            continue
        print(f"\n=== {q4.split(':')[1]} · Q4_K_M contro Q8_0 ===")
        print(f"  {'domanda':12s} {'Q4':>6s} {'Q8':>6s} {'diff':>7s}   {'kappa Q4':>8s} {'kappa Q8':>8s}")
        for t in tags:
            a, b = A[t], B[t]
            k4 = f"{a['kappa']:.2f}" if a["kappa"] is not None else "  —"
            k8 = f"{b['kappa']:.2f}" if b["kappa"] is not None else "  —"
            print(f"  {t:12s} {a['acc']:6.0%} {b['acc']:6.0%} "
                  f"{b['acc']-a['acc']:+7.1%}   {k4:>8s} {k8:>8s}")
        okA, nA = sum(v["ok"] for v in A.values()), sum(v["n"] for v in A.values())
        okB = sum(v["ok"] for v in B.values())
        lA, hA = wilson(okA, nA)
        lB, hB = wilson(okB, nB)
        print(f"\n  media   Q4 {okA/nA:.1%}  (95%: {lA:.1%}–{hA:.1%})   su {nA} giudizi")
        print(f"          Q8 {okB/nB:.1%}  (95%: {lB:.1%}–{hB:.1%})   su {nB} giudizi")
        # La conclusione onesta, non quella che fa piu' effetto.
        if lB > hA:
            print("  → Q8 meglio, e gli intervalli non si toccano.")
        elif lA > hB:
            print("  → Q4 meglio, e gli intervalli non si toccano.")
        else:
            print("  → gli intervalli si sovrappongono: con 133 fotografie questa")
            print("    differenza NON e' distinguibile dal rumore.")


if __name__ == "__main__":
    main()
