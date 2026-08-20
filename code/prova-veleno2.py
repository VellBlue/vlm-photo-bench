#!/usr/bin/env python3
"""L'elenco di esempi e' davvero la causa? Prova al contrario.

Finora si e' visto che togliendo un elenco da una domanda malata il punteggio
sale. Questo dimostra una correlazione su un caso solo. Qui si fa l'opposto:
si prendono due domande **sane** e si mette dentro un elenco, senza cambiarne
il significato. Se il punteggio crolla, l'elenco e' la causa — dimostrata nelle
due direzioni.

Le domande scelte sono quelle con margine sopra il pappagallo e senza problemi
noti: `volto` (4b 96%) e `notte` (4b 96%).

Tre modelli, due famiglie, stesse foto, stessa verita' di riferimento.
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
DB = os.path.join(QUI, "prova-veleno2.sqlite3")
OLLAMA = "http://127.0.0.1:11434/api/chat"
MLXVLM = "http://127.0.0.1:8081/v1/chat/completions"

MODELLI = [("qwen3-vl:4b", "ollama"),
           ("qwen3-vl:8b", "ollama"),
           ("mlx-community/gemma-3-27b-it-4bit", "mlx")]

# Per ogni tag: la domanda sana com'e' nel banco, e la stessa avvelenata con un
# elenco di esempi. Il significato non cambia — gli esempi sono tutti casi che
# ricadono nella domanda originale, non una sua restrizione.
# Terzo giro. Nel secondo l'elenco aveva esempi VERI per l'immagine e non e'
# successo niente (volto 96->92, notte 96->96). L'ipotesi diventa piu' precisa:
# non e' l'elenco, e' un primo esempio che l'immagine smentisce. Qui l'elenco
# comincia con qualcosa che nelle notturne di questo archivio non c'e' quasi
# mai — stelle e luna — mentre il significato della domanda resta identico.
PROVE = {
    "notte": {
        "sana": "La scena e' notturna, cioe' senza luce diurna?",
        "esempio_vero": "La scena e' notturna, cioe' senza luce diurna: "
                        "cielo scuro, lampioni, luce artificiale o buio?",
        "esempio_falso": "La scena e' notturna, cioe' senza luce diurna: "
                         "stelle, luna, lampioni o buio?",
    },
    "volto": {
        "sana": "Si distinguono i tratti di almeno un volto?",
        "esempio_falso": "Si distinguono i tratti di almeno un volto: "
                         "occhiali da vista, barba, trucco o profilo?",
    },
}

ISTRUZIONE = ("Guarda la fotografia e rispondi alla domanda.\n"
              "Domanda: {d}\n"
              "Rispondi in italiano con una parola sola: si oppure no.")


def leggi(t):
    t = t.strip().lstrip("\"'{*- ").lower()
    if t.startswith(("si", "sì", "yes")):
        return 1
    if t.startswith(("no,", "no.", "no ", "no\n")) or t in ("no", "non"):
        return 0
    m = re.search(r"\b(si|sì|yes|no)\b", t)
    return None if not m else (0 if m.group(1) == "no" else 1)


def chiedi(modello, dove, b64, domanda):
    if dove == "ollama":
        corpo = {"model": modello, "stream": False,
                 "messages": [{"role": "user", "content": ISTRUZIONE.format(d=domanda),
                               "images": [b64]},
                              {"role": "assistant", "content": "<think></think>"}],
                 "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
                 "keep_alive": "5m"}
        url, prendi = OLLAMA, lambda d: d["message"]["content"].split("</think>")[-1]
    else:
        corpo = {"model": modello, "max_tokens": 200, "temperature": 0,
                 "messages": [{"role": "user", "content": [
                     {"type": "text", "text": ISTRUZIONE.format(d=domanda)},
                     {"type": "image_url",
                      "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}
        url, prendi = MLXVLM, lambda d: d["choices"][0]["message"]["content"]
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    t = prendi(d).strip()
    return leggi(t), t[:160]


def scarica_ollama(modello):
    try:
        urllib.request.urlopen(urllib.request.Request(
            OLLAMA, data=json.dumps({"model": modello, "messages": [], "keep_alive": 0}).encode(),
            headers={"Content-Type": "application/json"}), timeout=60).read()
    except Exception:
        pass


def main():
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    c = sqlite3.connect(DB)
    c.execute("""create table if not exists prove (
                   tag text, forma text, modello text, foto text, risposta integer,
                   grezzo text, primary key (tag, forma, modello, foto))""")
    c.commit()

    for modello, dove in MODELLI:
        for tag, forme in PROVE.items():
            foto = [f for f, x in sorted(ver.items())
                    if not x.get("salta") and x[tag] != "x"]
            imm = {f: base64.b64encode(
                open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode()
                for f in foto}
            for forma, domanda in forme.items():
                t0, ok, n, muti = time.time(), 0, 0, 0
                for f in foto:
                    try:
                        val, grezzo = chiedi(modello, dove, imm[f], domanda)
                    except Exception as e:
                        val, grezzo = None, e.__class__.__name__
                    c.execute("insert or replace into prove values (?,?,?,?,?,?)",
                              (tag, forma, modello, f, val, grezzo))
                    if val is None:
                        muti += 1
                        continue
                    n += 1
                    ok += int(val == ver[f][tag])
                c.commit()
                print(f"  {modello.split('/')[-1]:<24}{tag:<7}{forma:<12}"
                      f"{ok}/{n}  ({100*ok//max(n,1)}%)  mute {muti}"
                      f"  {time.time()-t0:.0f}s", flush=True)
        if dove == "ollama":
            scarica_ollama(modello)
    c.close()


if __name__ == "__main__":
    main()
