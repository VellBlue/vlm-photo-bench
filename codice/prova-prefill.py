#!/usr/bin/env python3
"""Q4 contro Q8, con un prefill che non ammutolisce nessuno dei quattro.

Perche' questo file esiste invece di rilanciare banco.py:

1. **banco.py scrive in banco.sqlite3 con `insert or replace`.** Rilanciarlo
   sovrascriverebbe le risposte su cui e' costruito l'articolo pubblicato.
   Qui si scrive in un archivio separato, e quello resta intatto.

2. **Il prefill di banco.py e' `<think></think>` e a Q8 rompe l'8b.** Misurato
   il 20 ago 2026: il modello genera UN token e si ferma — `done_reason: stop`,
   testo vuoto — 629 volte su 2040. Il punteggio veniva calcolato solo sulle
   volte in cui rispondeva, cioe' su un sottoinsieme scelto dal guasto stesso.
   Non era "Q8 sbaglia di piu'": era "Q8 non risponde".

   Su 60 coppie, quante volte arriva una risposta leggibile:

       prefill                4b Q4   4b Q8   8b Q4   8b Q8
       <think></think>         100%    100%    100%     69%
       nessuno                  76%    100%     78%    100%
       <think>\\n\\n</think>\\n\\n   100%     97%    100%    100%

   Solo il terzo tiene tutti e quattro. Si sceglie sul tasso di risposta e non
   sull'accuratezza: un protocollo che fa ammutolire un modello non lo misura,
   e su 60 casi l'accuratezza ha intervalli larghi il doppio della differenza.

3. **Cambiare protocollo invalida il confronto con i numeri gia' pubblicati.**
   Per questo si rifanno tutti e quattro i modelli, Q4 compresi: due modelli
   misurati in due modi diversi non si possono mettere nella stessa tabella.

Il modo di interrogare e di leggere la risposta viene importato da banco.py.
Riscriverlo, anche identico nelle intenzioni, farebbe decadere il confronto —
e in questa stessa giornata la copia semplificata del lettore mi ha fatto
contare come "vuote" delle risposte corrette, perche' il 4b a Q8 premette la
parola "assistant" al verdetto.

    python3 prova-prefill.py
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

from banco import leggi_risposta, scarica, OLLAMA      # non copie: gli originali

# Il prefill si sceglie perche' e' proprio la variabile in prova, e ogni
# variante ha il suo archivio: mescolarle nello stesso file vorrebbe dire
# perdere l'unica cosa che le distingue.
#
#   nuovo  <think>\n\n</think>\n\n   tiene 4b Q4, 8b Q4, 8b Q8 al 100% nel
#                                    formato; il 4b Q8 scrive prosa (10%)
#   senza  nessun prefill            tiene il 4b Q8 al 100%; ammutolisce i Q4
#
# Non esiste una variante che li tenga tutti e quattro: e' il risultato, non
# un ostacolo da aggirare.
MODO = os.environ.get("PREFILL_MODO", "nuovo")
PREFILL = None if MODO == "senza" else "<think>\n\n</think>\n\n"
DB = os.path.join(QUI, f"prova-prefill-{MODO}.sqlite3")
MODELLI = ["qwen3-vl:4b", "qwen3-vl:4b-instruct-q8_0",
           "qwen3-vl:8b", "qwen3-vl:8b-instruct-q8_0"]


def chiedi(modello, immagine_b64, domanda):
    """Identico a banco.chiedi tranne il prefill, che qui e' su piu' righe.

    Si tiene la copia solo di questa funzione, e solo perche' il prefill e'
    proprio la variabile in prova: importarla e poi modificarla dall'esterno
    sarebbe piu' fragile e meno leggibile di cosi'.
    """
    messaggi = [{"role": "user",
                 "content": "Guarda la fotografia e rispondi alla domanda.\n"
                            f"Domanda: {domanda}\n"
                            "Rispondi in italiano con una parola sola: si oppure no.",
                 "images": [immagine_b64]}]
    if PREFILL is not None:
        messaggi.append({"role": "assistant", "content": PREFILL})
    corpo = {
        "model": modello,
        "stream": False,
        "messages": messaggi,
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
        "keep_alive": "5m",
    }
    t0 = time.time()
    req = urllib.request.Request(OLLAMA, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=300).read())
    grezzo = d["message"]["content"]
    testo = grezzo.split("</think>")[-1].strip()
    val = leggi_risposta(testo)
    # "rotto" vuol dire: il modello ha detto qualcosa che non so leggere,
    # oppure non ha detto niente. Tenerlo separato dall'errore e' il punto:
    # senza, un modello muto sembra un modello che sbaglia.
    return val, int(val is None), round(time.time() - t0, 2), grezzo[:400]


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

    immagini = {f: base64.b64encode(
        open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode() for f in ver}

    for modello in modelli:
        t0, fatte, mute = time.time(), 0, 0
        print(f"\n=== {modello} ===", flush=True)
        for foto in sorted(ver):
            riga = []
            for tag in voc:
                val, rotto, sec, grezzo = chiedi(modello, immagini[foto], tag["domanda"])
                c.execute("insert or replace into risposte values (?,?,?,?,?,?,?)",
                          (modello, foto, tag["id"], val, rotto, sec, grezzo))
                mute += rotto
                atteso = ver[foto][tag["id"]]
                riga.append("·" if atteso == "x" else
                            "?" if val is None else
                            "ok" if val == atteso else "NO")
                fatte += 1
            c.commit()
            print(f"  {foto}  " + " ".join(f"{x:>2}" for x in riga), flush=True)
        print(f"  {fatte} domande in {time.time()-t0:.0f} s · {mute} senza risposta",
              flush=True)
        scarica(modello)
    c.close()


if __name__ == "__main__":
    main()
