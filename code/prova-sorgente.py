#!/usr/bin/env python3
"""Di chi e' la colpa del crollo su `sorgente`: della domanda o del modello?

Tre formulazioni sulle stesse foto e con la stessa verita' di riferimento.

  v1     quella usata nel banco, con quattro esempi in fila
  breve  stesso significato, sintassi piu' semplice e senza elenco
  negata polarita' rovesciata: se il modello dicesse "no" per abitudine
         invece che per aver guardato, qui sbaglierebbe al contrario

La verita' non cambia mai: e' quella annotata da Simone. Per la forma negata
la risposta del modello si rovescia prima del confronto.

Risultati in prova-sorgente.sqlite3, tabella `prove`.
"""
import base64
import json
import os
import sqlite3
import time
import urllib.request

import banco                     # riuso chiedi() e leggi_risposta(): stesso protocollo

QUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(QUI, os.environ.get("PROVA_DB", "prova-sorgente.sqlite3"))
MODELLI = ["qwen3-vl:4b", "qwen3-vl:8b"]

# Ogni prova: il tag del banco, la domanda attuale, e una riscrittura piu'
# semplice che deve dire ESATTAMENTE la stessa cosa — se cambia il significato,
# la verita' annotata non vale piu' e la prova non misura nulla.
TAG = os.environ.get("PROVA_TAG", "sorgente")
FORME = {
  "sorgente": {
    "v1": ("Si vede dentro l'inquadratura una sorgente di luce: "
           "sole, lampada, finestra o porta illuminata?", False),
    "breve": ("Nella fotografia si vede una luce accesa?", False),
    "negata": ("Nella fotografia manca qualsiasi luce accesa visibile?", True),
  },
  # Elenco con "o": la stessa forma che ha affossato sorgente.
  "mono": {
    "v1": ("L'immagine e' monocromatica, cioe' in bianco e nero o virata "
           "in un solo colore?", False),
    "breve": ("La fotografia e' senza colori?", False),
  },
  # Due condizioni in una frase sola.
  "silhouette": {
    "v1": ("Il soggetto principale e' scuro e privo di dettaglio interno, "
           "con la luce che gli sta dietro?", False),
    "breve": ("Il soggetto principale e' una sagoma nera?", False),
  },
  # Definizione dentro la domanda.
  "esterno": {
    "v1": ("Il punto di ripresa e' all'aperto?", False),
    "breve": ("Chi ha scattato era all'aperto?", False),
  },
}[TAG]


def main():
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    foto = [f for f, x in sorted(ver.items())
            if not x.get("salta") and x[TAG] != "x"]
    print(f"  {TAG}, foto in prova: {len(foto)}")

    c = sqlite3.connect(DB)
    c.execute("""create table if not exists prove (
                   forma text, modello text, foto text, risposta integer,
                   grezzo text, primary key (forma, modello, foto))""")
    c.commit()

    immagini = {f: base64.b64encode(
        open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode() for f in foto}

    for modello in MODELLI:
        for forma, (domanda, rovescia) in FORME.items():
            t0, ok, n, muti = time.time(), 0, 0, 0
            for f in foto:
                val, rotto, sec, grezzo = banco.chiedi(modello, immagini[f], domanda)
                c.execute("insert or replace into prove values (?,?,?,?,?)",
                          (forma, modello, f, val, grezzo))
                if val is None:
                    muti += 1
                    continue
                if rovescia:
                    val = 1 - val
                n += 1
                ok += int(val == ver[f][TAG])
            c.commit()
            print(f"  {modello:<14}{forma:<8}{ok}/{n}  ({100*ok//max(n,1)}%)"
                  f"  mute {muti}  {time.time()-t0:.0f}s", flush=True)
        banco.scarica(modello)
    c.close()


if __name__ == "__main__":
    main()
