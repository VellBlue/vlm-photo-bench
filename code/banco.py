#!/usr/bin/env python3
"""Banco di prova: quanto sbagliano i modelli piccoli sulla fotografia vera.

Una domanda per tag, risposta vincolata a si/no da uno schema JSON. Non si
chiede mai al modello di descrivere: la generazione libera di un 4B e' fluente
e inutile da misurare.

    python3 banco.py            tutti i modelli
    python3 banco.py qwen3-vl:4b

I risultati stanno in banco.sqlite3 e si riscrivono a ogni giro: rilanciare
non duplica.
"""
import base64
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(QUI, "banco.sqlite3")
OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELLI = ["qwen3-vl:4b", "qwen3-vl:8b"]

# Nota misurata il 17 ago 2026: lo schema JSON di Ollama ("format") viene
# ignorato quando c'e' un turno assistant di prefill, e il modello risponde in
# prosa. Siccome il prefill <think></think> serve (senza, qwen3-vl consuma
# tutti i token a ragionare e non risponde), si tiene il prefill e si legge la
# prima parola: le risposte cominciano sempre con "Si" o "No".
def leggi_risposta(testo):
    t = testo.strip().lstrip("\"'{*- ").lower()
    if t.startswith(("si", "sì", "yes")):
        return 1
    if t.startswith(("no,", "no.", "no ", "no\n")) or t in ("no", "non"):
        return 0
    # Ripiego: l'8b a volte premette una frase, o risponde in inglese. Si cerca
    # la prima parola isolata di verdetto, non un "no" dentro un'altra parola.
    m = re.search(r"\b(si|sì|yes|no)\b", t)
    if m:
        return 0 if m.group(1) == "no" else 1
    return None


def chiedi(modello, immagine_b64, domanda):
    corpo = {
        "model": modello,
        "stream": False,
        "messages": [
            {"role": "user",
             # "Una parola sola" non e' pignoleria: senza, l'8b premette la
             # riformulazione della domanda e finisce i token prima del
             # verdetto. Misurato: 59 risposte su 120 illeggibili.
             "content": "Guarda la fotografia e rispondi alla domanda.\n"
                        f"Domanda: {domanda}\n"
                        "Rispondi in italiano con una parola sola: si oppure no.",
             "images": [immagine_b64]},
            # Prefill: un turno gia' "chiuso" convince i modelli thinking a non
            # ragionare. Senza, qwen3-vl consuma tutti i token nel pensiero e
            # la risposta non arriva mai.
            {"role": "assistant", "content": "<think></think>"},
        ],
        # 48 token non bastavano: l'8b premette la riformulazione della
        # domanda e la lunghezza della riformulazione segue quella della
        # domanda. Misurato il 17 ago 2026 su 2040 risposte: con domande da 16
        # caratteri zero mancate, con domande da 92 ne mancavano 174. Il 4b non
        # premette mai (1 mancata su 2040). Il tetto va tenuto largo, altrimenti
        # si misura il limite di token e lo si scambia per incapacita'.
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
        "keep_alive": "5m",
    }
    t0 = time.time()
    req = urllib.request.Request(OLLAMA, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=300).read())
    testo = d["message"]["content"].split("</think>")[-1].strip()
    val = leggi_risposta(testo)
    return val, int(val is None), round(time.time() - t0, 2), testo[:160]


def scarica(modello):
    """Un modello per volta in memoria: e' il vincolo di tutta la macchina."""
    corpo = {"model": modello, "messages": [], "keep_alive": 0}
    try:
        urllib.request.urlopen(urllib.request.Request(
            OLLAMA, data=json.dumps(corpo).encode(),
            headers={"Content-Type": "application/json"}), timeout=60).read()
    except Exception:
        pass


def main():
    voc = json.load(open(os.path.join(QUI, "vocabolario.json")))["tag"]
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    modelli = sys.argv[1:] or MODELLI

    c = sqlite3.connect(DB)
    c.execute("""create table if not exists risposte (
                   modello text, foto text, tag text, risposta integer,
                   rotto integer, secondi real, grezzo text,
                   primary key (modello, foto, tag))""")
    c.commit()

    immagini = {f: base64.b64encode(open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode()
                for f in ver}

    for modello in modelli:
        t0, fatte = time.time(), 0
        print(f"\n=== {modello} ===", flush=True)
        for foto in sorted(ver):
            riga = []
            for tag in voc:
                val, rotto, sec, grezzo = chiedi(modello, immagini[foto], tag["domanda"])
                c.execute("insert or replace into risposte values (?,?,?,?,?,?,?)",
                          (modello, foto, tag["id"], val, rotto, sec, grezzo))
                atteso = ver[foto][tag["id"]]
                if atteso == "x":
                    riga.append("·")
                elif val is None:
                    riga.append("?")
                else:
                    riga.append("ok" if val == atteso else "NO")
                fatte += 1
            c.commit()
            print(f"  {foto}  " + " ".join(f"{x:>2}" for x in riga), flush=True)
        print(f"  {fatte} domande in {time.time()-t0:.0f} s", flush=True)
        scarica(modello)
    c.close()


if __name__ == "__main__":
    main()
