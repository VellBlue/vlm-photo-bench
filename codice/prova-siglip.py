#!/usr/bin/env python3
"""SigLIP 2 sulle stesse fotografie del banco, con la stessa verita' umana.

L'articolo dichiara fra i suoi limiti: «Due modelli della stessa famiglia. Non
so se cio' che ho trovato valga per altre». Qui si prova su una famiglia
diversa davvero — non un modello visione-linguaggio che genera testo, ma un
doppio codificatore contrastivo, che non risponde a niente: mette fotografie e
frasi nello stesso spazio e le confronta.

**Come si evita di gonfiare il risultato.** Provando formulazioni finche' una
funziona, e poi riportando quella, si misura la propria pazienza. Quindi:

- le formulazioni sono **tre per tag, scritte prima di guardare i risultati** —
  la domanda del vocabolario cosi' com'e', una frase corta in italiano, la
  stessa in inglese — e si **riportano tutte e tre**, comprese quelle che vanno
  male;
- la metrica e' l'**average precision**, che non ha nessuna soglia da tarare.
  Una soglia scelta guardando i dati e' un parametro nascosto, e con 128
  fotografie basta a fabbricare qualunque risultato;
- il termine di paragone e' la **quota di base**, cioe' l'AP che avrebbe un
  ordinamento a caso. Un AP del 90% su un tag dove il 90% delle foto e' "si"
  non significa niente, esattamente come il pappagallo dell'articolo.

Le fotografie sono le 133 annotate a mano del banco, appaiate all'archivio con
l'impronta percettiva — la stessa tecnica di misura-archivio.py. Quelle che si
appaiano e hanno un vettore SigLIP sono 128.

    ~/.local/share/dashboard-modelli/visione/.venv/bin/python prova-siglip.py
"""
import json
import os
import sqlite3
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.join(os.path.dirname(QUI), "dashboard")
sys.path.insert(0, QUI)
sys.path.insert(0, DASH)

ARCHIVIO = os.path.expanduser("~/.local/share/dashboard-modelli/archivio.sqlite3")

# Tre formulazioni per tag, fissate prima di vedere un solo numero.
#   "vocabolario" — la domanda del banco, parola per parola
#   "corta"       — un sintagma, come lo scriverebbe uno che cerca
#   "inglese"     — lo stesso sintagma in inglese
FRASI = {
    "esterno":    ("Il punto di ripresa e' all'aperto?", "una scena all'aperto", "an outdoor photograph"),
    "notte":      ("La scena e' notturna, cioe' senza luce diurna?", "una scena di notte", "a night scene"),
    "persone":    ("C'e' almeno una persona, anche piccola o parziale?", "una persona", "a person"),
    "molte":      ("Ci sono piu' di cinque persone?", "una folla", "a crowd of people"),
    "mono":       ("L'immagine e' monocromatica, cioe' in bianco e nero o virata in un solo colore?",
                   "bianco e nero", "a black and white photograph"),
    "silhouette": ("Il soggetto principale è scuro e privo di dettaglio interno, con la luce che gli sta dietro?",
                   "una sagoma in controluce", "a backlit silhouette"),
    "volto":      ("Si distinguono i tratti di almeno un volto?", "un volto", "a human face"),
    "sorgente":   ("Si vede dentro l'inquadratura una sorgente di luce: sole, lampada, finestra o porta illuminata?",
                   "una luce accesa", "a lit lamp"),
    "mare":       ("Si vede il mare?", "il mare", "the sea"),
    "ombra":      ("Il fondo della scena è nero, senza dettaglio leggibile?", "fondo nero", "a black background"),
}
ETICHETTE = ("vocabolario", "corta", "inglese")


def average_precision(ordinati):
    """AP di una classifica binaria. Niente soglie: e' l'area sotto la curva.

    'ordinati' e' la lista delle verita' (0/1) nell'ordine dato dal modello.
    """
    positivi = sum(ordinati)
    if not positivi:
        return None
    presi = somma = 0
    for i, vero in enumerate(ordinati, 1):
        if vero:
            presi += 1
            somma += presi / i
    return somma / positivi


def appaia():
    """Le foto del banco che stanno anche in archivio, con il loro vettore."""
    from archivio import impronta_visiva
    from simili import spacchetta
    c = sqlite3.connect(f"file:{ARCHIVIO}?mode=ro", uri=True)
    per_impronta = {}
    for vis, sig in c.execute("select visiva, siglip from foto where siglip is not null"):
        per_impronta.setdefault(vis, sig)
    c.close()
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    ver = {f: x for f, x in ver.items() if not x.get("salta")}
    fuori = {}
    for f in ver:
        p = os.path.join(QUI, "foto", f + ".jpg")
        if not os.path.isfile(p):
            continue
        try:
            h = impronta_visiva(p)
        except Exception:
            continue
        if h in per_impronta:
            fuori[f] = spacchetta(per_impronta[h])
    return ver, fuori


def main():
    import numpy as np
    from simili import carica_modello, vettore_testo

    ver, vett = appaia()
    nomi = sorted(vett)
    M = np.array([vett[f] for f in nomi], dtype="float32")
    print(f"  {len(nomi)} fotografie con verita' umana e vettore visivo\n")

    proc, mod = carica_modello()
    print(f"  {'tag':12s} {'base':>6s} " +
          " ".join(f"{e:>12s}" for e in ETICHETTE) + "    n")
    riassunto = {e: [] for e in ETICHETTE}
    for tag, frasi in FRASI.items():
        veri = [ver[f][tag] for f in nomi]
        buoni = [(f, v) for f, v in zip(nomi, veri) if v != "x"]
        if not buoni:
            continue
        idx = [nomi.index(f) for f, _ in buoni]
        y = [v for _, v in buoni]
        base = sum(y) / len(y)
        Msub = M[idx]
        riga = []
        for eti, frase in zip(ETICHETTE, frasi):
            q = vettore_testo(proc, mod, frase)
            ordine = np.argsort(-(Msub @ q))
            ap = average_precision([y[i] for i in ordine])
            riga.append(ap)
            if ap is not None:
                riassunto[eti].append(ap - base)
        print(f"  {tag:12s} {base:6.0%} " +
              " ".join(f"{a:11.0%} " if a is not None else "          — " for a in riga) +
              f"   {len(y)}")
    print()
    for eti in ETICHETTE:
        v = riassunto[eti]
        # In punti percentuali: il valore e' una frazione, e stamparlo come
        # "+0,2" dopo una tabella in percentuale si legge come due decimi.
        print(f"  {eti:12s} guadagno medio sulla quota di base: "
              f"{100*sum(v)/len(v):+.0f} punti percentuali")
    print("\n  L'AP di un ordinamento a caso e' la quota di base. Un guadagno vicino")
    print("  a zero vuol dire che quel tag il modello non lo vede.")


if __name__ == "__main__":
    main()
