#!/usr/bin/env python3
"""Etichetta l'archivio con le dieci domande validate dal banco.

L'archivio era indicizzato solo da descrizioni libere, e il banco ha mostrato
che quelle sono cieche su meta' delle cose: nominano la sorgente di luce in 3
fotografie su 61. Qui si aggiungono dieci campi si/no di cui **conosciamo
l'errore**, perche' e' stato misurato su 133 fotografie annotate a mano.

Il protocollo di interrogazione non viene riscritto: si importa da banco.py.
Riscriverlo, anche identico nell'intenzione, farebbe decadere le accuratezze
misurate — sarebbero numeri di un'altra prova.

Si puo' interrompere e rilanciare: riprende da dove era.

    python3 indicizza-archivio.py            tutto
    python3 indicizza-archivio.py 50         solo le prime 50, per provare
"""
import base64
import json
import os
import sqlite3
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.join(os.path.dirname(QUI), "dashboard")
sys.path.insert(0, QUI)
sys.path.insert(0, DASH)

from banco import chiedi, scarica          # il protocollo validato, non una copia
from archivio import ridimensiona, LATO    # 768px sul lato lungo, come il banco

ARCHIVIO = os.path.expanduser("~/.local/share/dashboard-modelli/archivio.sqlite3")

# La domanda di 'sorgente' NON e' quella del vocabolario: quella era rotta
# (47%), e l'elenco di esempi faceva rispondere al primo esempio invece che
# alla domanda. Qui va la riscrittura misurata, che fa 82% sul 4b e 91% sull'8b.
SORGENTE_BUONA = "Nella fotografia si vede una luce accesa?"

# Chi risponde a cosa, deciso dal banco e non a occhio:
#   'sorgente' all'8b   — 91% contro 82%
#   tutto il resto al 4b — su 'volto' fa 96% contro 81%, e altrove sono pari
MODELLO_BASE = "qwen3-vl:4b"
MODELLO_SORGENTE = "qwen3-vl:8b"


def domande():
    voc = json.load(open(os.path.join(QUI, "vocabolario.json")))["tag"]
    d = {x["id"]: x["domanda"] for x in voc}     # e' una lista, non un dizionario
    d["sorgente"] = SORGENTE_BUONA
    return d


def prepara(c):
    c.execute("""create table if not exists etichette (
                   impronta text, tag text, risposta integer,
                   modello text, quando integer,
                   primary key (impronta, tag))""")
    c.commit()


def da_fare(c, tags, modello_di):
    """Coppie (foto, tag) non ancora risposte dal modello giusto."""
    fatte = {(i, t) for i, t, m in
             c.execute("select impronta, tag, modello from etichette")
             if m == modello_di[t]}
    foto = c.execute("""select impronta, percorso from foto
                        where presente = 1 order by impronta""").fetchall()
    return foto, fatte


def main():
    limite = int(sys.argv[1]) if len(sys.argv) > 1 else None
    dom = domande()
    modello_di = {t: (MODELLO_SORGENTE if t == "sorgente" else MODELLO_BASE)
                  for t in dom}

    c = sqlite3.connect(ARCHIVIO)
    prepara(c)
    foto, fatte = da_fare(c, dom, modello_di)
    if limite:
        foto = foto[:limite]

    # Un modello per volta in memoria: e' il vincolo della macchina. Quindi si
    # fanno tutti i tag di un modello su tutte le foto, poi si cambia — non si
    # alterna per fotografia, che vorrebbe dire ricaricare 6 GB ogni volta.
    for modello in (MODELLO_BASE, MODELLO_SORGENTE):
        tags = [t for t in dom if modello_di[t] == modello]
        lavoro = [(i, p, t) for i, p in foto for t in tags if (i, t) not in fatte]
        if not lavoro:
            print(f"[{modello}] niente da fare", flush=True)
            continue
        print(f"[{modello}] {len(lavoro)} risposte da dare "
              f"su {len(tags)} domande", flush=True)

        t0 = time.time()
        cache_img, ultima = None, None
        for n, (imp, perc, tag) in enumerate(lavoro, 1):
            if imp != ultima:                       # la foto si ridimensiona una volta
                try:
                    jpeg, _ = ridimensiona(perc, LATO)
                    cache_img = base64.b64encode(jpeg).decode()
                    ultima = imp
                except Exception as e:
                    print(f"  {imp}: illeggibile ({e.__class__.__name__})", flush=True)
                    cache_img = None
            if cache_img is None:
                continue
            try:
                val, rotto, sec, grezzo = chiedi(modello, cache_img, dom[tag])
            except Exception as e:
                print(f"  {imp}/{tag}: {e.__class__.__name__}", flush=True)
                continue
            if val is None:
                continue                            # illeggibile: meglio niente che un valore inventato
            c.execute("""insert into etichette (impronta, tag, risposta, modello, quando)
                         values (?,?,?,?,?)
                         on conflict(impronta, tag) do update set
                           risposta=excluded.risposta, modello=excluded.modello,
                           quando=excluded.quando""",
                      (imp, tag, val, modello, int(time.time())))
            if n % 20 == 0:
                c.commit()
                fatto = n / len(lavoro)
                resta = (time.time() - t0) / fatto * (1 - fatto)
                print(f"  {n}/{len(lavoro)}  {100*fatto:4.1f}%  "
                      f"restano ~{resta/60:.0f} min", flush=True)
        c.commit()
        scarica(modello)                            # libera la memoria prima del prossimo
        print(f"[{modello}] finito in {(time.time()-t0)/60:.1f} min", flush=True)

    n = c.execute("select count(*) from etichette").fetchone()[0]
    f = c.execute("select count(distinct impronta) from etichette").fetchone()[0]
    print(f"\n  etichette in archivio: {n} su {f} fotografie", flush=True)


if __name__ == "__main__":
    main()
