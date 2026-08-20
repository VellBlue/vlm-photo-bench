#!/usr/bin/env python3
"""Le stesse dieci domande in inglese, sugli stessi due modelli.

L'articolo dichiara fra i suoi limiti: «Le domande sono in italiano. Parte di
cio' che ho misurato potrebbe essere competenza linguistica e non visiva». Qui
si prova a chiuderlo.

**Traduzione alla lettera, non migliorata.** La tentazione sarebbe scrivere in
inglese la versione *buona* di ogni domanda, ma allora si misurerebbero due
cose insieme — la lingua e la riscrittura — e il risultato non direbbe niente.
Ogni domanda inglese qui e' la stessa frase italiana, stessa struttura, stessi
elenchi, stessi difetti. Compresa quella di `sorgente`, che e' rotta: se in
inglese guarisse, sarebbe proprio la scoperta.

Il prefill e' quello che regge sui Q4 (su piu' righe), lo stesso di
prova-prefill.py, e i modelli sono i due dell'articolo. Archivio separato:
banco.sqlite3 non si tocca.

    python3 prova-lingua.py
"""
import base64
import json
import os
import sqlite3
import sys
import time
import urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from banco import leggi_risposta, scarica, OLLAMA

DB = os.path.join(QUI, "prova-lingua.sqlite3")
PREFILL = "<think>\n\n</think>\n\n"
MODELLI = ["qwen3-vl:4b", "qwen3-vl:8b"]

# Traduzione parola per parola. Dove l'italiano ha un elenco, l'inglese ha lo
# stesso elenco; dove ha due condizioni in una frase, restano due.
INGLESE = {
    "esterno":    "Is the camera position outdoors?",
    "notte":      "Is the scene at night, that is without daylight?",
    "persone":    "Is there at least one person, even small or partial?",
    "molte":      "Are there more than five people?",
    "mono":       "Is the image monochrome, that is black and white or toned in a single colour?",
    "silhouette": "Is the main subject dark and without internal detail, with the light behind it?",
    "volto":      "Can the features of at least one face be distinguished?",
    "sorgente":   "Is a light source visible inside the frame: sun, lamp, window or lit doorway?",
    "mare":       "Is the sea visible?",
    "ombra":      "Is the background of the scene black, without readable detail?",
}


def chiedi(modello, immagine_b64, domanda):
    messaggi = [{"role": "user",
                 "content": "Look at the photograph and answer the question.\n"
                            f"Question: {domanda}\n"
                            "Answer in English with a single word: yes or no.",
                 "images": [immagine_b64]},
                {"role": "assistant", "content": PREFILL}]
    corpo = {"model": modello, "stream": False, "messages": messaggi,
             "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
             "keep_alive": "5m"}
    t0 = time.time()
    req = urllib.request.Request(OLLAMA, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=300).read())
    grezzo = d["message"]["content"]
    val = leggi_risposta(grezzo.split("</think>")[-1].strip())
    return val, int(val is None), round(time.time() - t0, 2), grezzo[:400]


def main():
    voc = json.load(open(os.path.join(QUI, "vocabolario.json")))["tag"]
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    c = sqlite3.connect(DB)
    c.execute("""create table if not exists risposte (
                   modello text, foto text, tag text, risposta integer,
                   rotto integer, secondi real, grezzo text,
                   primary key (modello, foto, tag))""")
    c.commit()
    immagini = {f: base64.b64encode(
        open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode() for f in ver}
    for modello in (sys.argv[1:] or MODELLI):
        t0, fatte, mute = time.time(), 0, 0
        print(f"\n=== {modello} · domande in inglese ===", flush=True)
        for foto in sorted(ver):
            riga = []
            for tag in voc:
                val, rotto, sec, grezzo = chiedi(modello, immagini[foto], INGLESE[tag["id"]])
                c.execute("insert or replace into risposte values (?,?,?,?,?,?,?)",
                          (modello, foto, tag["id"], val, rotto, sec, grezzo))
                mute += rotto
                a = ver[foto][tag["id"]]
                riga.append("·" if a == "x" else "?" if val is None else
                            "ok" if val == a else "NO")
                fatte += 1
            c.commit()
            print(f"  {foto}  " + " ".join(f"{x:>2}" for x in riga), flush=True)
        print(f"  {fatte} domande in {time.time()-t0:.0f} s · {mute} senza risposta", flush=True)
        scarica(modello)
    c.close()


if __name__ == "__main__":
    main()
