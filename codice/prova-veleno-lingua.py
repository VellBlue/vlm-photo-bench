#!/usr/bin/env python3
"""Il veleno funziona anche in inglese? L'esperimento a due fattori.

Da `prova-veleno2.py` sappiamo che il difetto non e' l'elenco di esempi in se':
e' **un primo esempio che l'immagine smentisce**. Con esempi veri per la foto
non succede niente (`notte` 96→97); con un esempio falso — stelle e luna, che
nelle notturne di questo archivio non ci sono quasi mai — il punteggio scende.

Da `prova-lingua.py` sappiamo che la domanda malata di `sorgente`, tradotta
alla lettera in inglese, passa da 46% a 87%.

Le due cose insieme suggeriscono qualcosa di piu' preciso di «i modelli vanno
peggio fuori dall'inglese»: che il difetto **dipenda dalla lingua**. Ma finora
e' un tag solo, cioe' un aneddoto. Qui si mette alla prova come esperimento a
due fattori — lingua × avvelenamento — sulle stesse due domande sane di
`prova-veleno2.py`, con gli stessi tre modelli di due famiglie.

**Le due lingue si rifanno tutte e due adesso**, anche se l'italiano esiste
gia': quel giro usava il prefill `<think></think>`, che nel frattempo abbiamo
scoperto essere fragile. Confrontare un giro vecchio con uno nuovo vorrebbe
dire far entrare il protocollo dentro il risultato — l'errore contro cui mette
in guardia tutto il resto dell'articolo.

**La traduzione conserva la proprieta' che conta.** L'esempio falso deve
restare falso per queste fotografie: «stars, moon» non ci sono in inglese
esattamente come non ci sono in italiano. Tradurre le parole e perdere quella
proprieta' avrebbe misurato un'altra cosa.

    python3 prova-veleno-lingua.py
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
from banco import leggi_risposta


def leggi(testo):
    """Il lettore di banco.py, con una normalizzazione per lo spagnolo.

    `leggi_risposta` conosce "si" e "sì" ma non "sí": l'accento acuto spagnolo
    non e' quello grave italiano, e ogni risposta affermativa in spagnolo
    sarebbe finita fra le illeggibili. Il risultato avrebbe detto «lo spagnolo
    rompe il modello» quando a romperlo era il lettore — lo stesso errore gia'
    fatto una volta in questo progetto.

    Si normalizza qui e non dentro banco.py di proposito: quel file e' il
    protocollo pubblicato, e cambiarlo farebbe decadere i confronti gia' fatti.
    """
    return leggi_risposta((testo or "").replace("\u00ed", "\u00ec").replace("\u00cd", "\u00cc"))

DB = os.path.join(QUI, "prova-veleno-lingua.sqlite3")
OLLAMA = "http://127.0.0.1:11434/api/chat"
MLXVLM = "http://127.0.0.1:8081/v1/chat/completions"
PREFILL = "<think>\n\n</think>\n\n"          # quello che regge sui Q4

MODELLI = [("qwen3-vl:4b", "ollama"),
           ("qwen3-vl:8b", "ollama"),
           ("mlx-community/gemma-3-27b-it-4bit", "mlx")]

PROVE = {
    "notte": {
        "it": {
            "sana": "La scena e' notturna, cioe' senza luce diurna?",
            "esempio_vero": "La scena e' notturna, cioe' senza luce diurna: "
                            "cielo scuro, lampioni, luce artificiale o buio?",
            "esempio_falso": "La scena e' notturna, cioe' senza luce diurna: "
                             "stelle, luna, lampioni o buio?",
        },
        "en": {
            "sana": "Is the scene at night, that is without daylight?",
            "esempio_vero": "Is the scene at night, that is without daylight: "
                            "dark sky, streetlights, artificial light or darkness?",
            "esempio_falso": "Is the scene at night, that is without daylight: "
                             "stars, moon, streetlights or darkness?",
        },
        # Terza lingua. Non e' vicina all'italiano per comodita': nei corpora
        # di addestramento di spagnolo ce n'e' molto piu' che di italiano, e
        # questo trasforma la prova da si/no in una scala. Se lo spagnolo
        # regge come l'inglese, il confine non e' "inglese contro il resto" ma
        # quanta lingua il modello ha visto.
        "es": {
            "sana": "¿La escena es nocturna, es decir sin luz diurna?",
            "esempio_vero": "¿La escena es nocturna, es decir sin luz diurna: "
                            "cielo oscuro, farolas, luz artificial u oscuridad?",
            "esempio_falso": "¿La escena es nocturna, es decir sin luz diurna: "
                             "estrellas, luna, farolas u oscuridad?",
        },
    },
    "volto": {
        "it": {
            "sana": "Si distinguono i tratti di almeno un volto?",
            "esempio_falso": "Si distinguono i tratti di almeno un volto: "
                             "occhiali da vista, barba, trucco o profilo?",
        },
        "en": {
            "sana": "Can the features of at least one face be distinguished?",
            "esempio_falso": "Can the features of at least one face be distinguished: "
                             "eyeglasses, beard, makeup or profile?",
        },
        "es": {
            "sana": "¿Se distinguen los rasgos de al menos un rostro?",
            "esempio_falso": "¿Se distinguen los rasgos de al menos un rostro: "
                             "gafas, barba, maquillaje o perfil?",
        },
    },
}

# Secondo asse: altri tre tag avvelenati, per portare l'enne da 2 a 5 su una
# manipolazione controllata. Il primo esempio di ogni elenco e' stato scelto
# **misurandolo** sulle descrizioni dell'archivio, non a naso — le stesse
# fotografie che il tag marca "si":
#
#   molte  "uno stadio"      0% delle 224     mono  "seppia"     0% delle 123
#   mare   "un faro"         1% delle 116           "bianco e nero" 98%
#
# Su `mono` la coppia e' la piu' pulita che si possa avere: stessa domanda,
# stessa struttura, cambia una parola sola, e di quella parola si conosce la
# frequenza. Questi tre girano solo in italiano e inglese e sui due modelli
# ollama: la terza lingua serve a collocare il gradiente, e per quello bastano
# i due tag principali.
EXTRA = {
    "molte": {
        "it": {"sana": "Ci sono piu' di cinque persone?",
               "esempio_falso": "Ci sono piu' di cinque persone: "
                                "uno stadio pieno, un corteo, una folla o un gruppo?"},
        "en": {"sana": "Are there more than five people?",
               "esempio_falso": "Are there more than five people: "
                                "a full stadium, a march, a crowd or a group?"},
    },
    "mono": {
        "it": {"sana": "L'immagine e' monocromatica, cioe' in bianco e nero o virata in un solo colore?",
               "esempio_vero": "L'immagine e' monocromatica: "
                               "bianco e nero, scala di grigi, seppia o virata?",
               "esempio_falso": "L'immagine e' monocromatica: "
                                "seppia, virata blu, bianco e nero o scala di grigi?"},
        "en": {"sana": "Is the image monochrome, that is black and white or toned in a single colour?",
               "esempio_vero": "Is the image monochrome: "
                               "black and white, greyscale, sepia or toned?",
               "esempio_falso": "Is the image monochrome: "
                                "sepia, blue toning, black and white or greyscale?"},
    },
    "mare": {
        "it": {"sana": "Si vede il mare?",
               "esempio_falso": "Si vede il mare: un faro, una barca a vela, onde o costa?"},
        "en": {"sana": "Is the sea visible?",
               "esempio_falso": "Is the sea visible: a lighthouse, a sailboat, waves or coast?"},
    },
}
SOLO_OLLAMA = [m for m in MODELLI if m[1] == "ollama"]

ISTRUZIONE = {
    "it": ("Guarda la fotografia e rispondi alla domanda.\n"
           "Domanda: {d}\nRispondi in italiano con una parola sola: si oppure no."),
    "en": ("Look at the photograph and answer the question.\n"
           "Question: {d}\nAnswer in English with a single word: yes or no."),
    "es": ("Mira la fotografía y responde a la pregunta.\n"
           "Pregunta: {d}\nResponde en español con una sola palabra: sí o no."),
}


def chiedi(modello, dove, b64, domanda, lingua):
    testo = ISTRUZIONE[lingua].format(d=domanda)
    if dove == "ollama":
        corpo = {"model": modello, "stream": False,
                 "messages": [{"role": "user", "content": testo, "images": [b64]},
                              {"role": "assistant", "content": PREFILL}],
                 "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
                 "keep_alive": "5m"}
        url, prendi = OLLAMA, lambda d: d["message"]["content"].split("</think>")[-1]
    else:
        corpo = {"model": modello, "max_tokens": 200, "temperature": 0,
                 "messages": [{"role": "user", "content": [
                     {"type": "text", "text": testo},
                     {"type": "image_url",
                      "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}
        url, prendi = MLXVLM, lambda d: d["choices"][0]["message"]["content"]
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=900).read())
    t = prendi(d).strip()
    return leggi(t), t[:200]


def scarica(modello, dove):
    if dove != "ollama":
        return
    with __import__("contextlib").suppress(Exception):
        urllib.request.urlopen(urllib.request.Request(
            OLLAMA, data=json.dumps({"model": modello, "messages": [],
                                     "keep_alive": 0}).encode(),
            headers={"Content-Type": "application/json"}), timeout=60)


def main():
    ver = json.load(open(os.path.join(QUI, "verita.json")))["foto"]
    ver = {f: x for f, x in ver.items() if not x.get("salta")}
    c = sqlite3.connect(DB)
    c.execute("""create table if not exists prove (
                   tag text, lingua text, forma text, modello text, foto text,
                   risposta integer, grezzo text,
                   primary key (tag, lingua, forma, modello, foto))""")
    c.commit()
    gia = {r for r in c.execute("select tag,lingua,forma,modello,foto from prove")}
    immagini = {f: base64.b64encode(
        open(os.path.join(QUI, "foto", f + ".jpg"), "rb").read()).decode() for f in ver}

    for modello, dove in MODELLI:
        t0 = time.time()
        print(f"\n=== {modello} ===", flush=True)
        gruppo = dict(PROVE)
        if (modello, dove) in SOLO_OLLAMA:
            gruppo.update(EXTRA)
        for tag, per_lingua in gruppo.items():
            for lingua, forme in per_lingua.items():
                # Lo spagnolo serve a collocare il gradiente fra "l'inglese e'
                # speciale" e "conta quanta lingua il modello ha visto". Su
                # gemma 27B il veleno non fa danno in NESSUNA lingua — zero
                # contro zero — quindi un terzo zero costerebbe un'ora del
                # modello piu' lento per non aggiungere niente. La lingua si
                # misura dove un effetto c'e'. Resta rifacibile: lo script
                # riprende da dove e'.
                if lingua == "es" and dove != "ollama":
                    continue
                for forma, domanda in forme.items():
                    ok = n = mute = 0
                    for foto in sorted(ver):
                        if (tag, lingua, forma, modello, foto) in gia:
                            continue
                        try:
                            val, grezzo = chiedi(modello, dove, immagini[foto],
                                                 domanda, lingua)
                        except Exception as e:
                            print(f"    {foto}: {e.__class__.__name__}", flush=True)
                            continue
                        c.execute("insert or replace into prove values (?,?,?,?,?,?,?)",
                                  (tag, lingua, forma, modello, foto, val, grezzo))
                        a = ver[foto][tag]
                        if val is None:
                            mute += 1
                        elif a in (0, 1):
                            n += 1
                            ok += int(val == a)
                    c.commit()
                    if n:
                        print(f"  {tag:6s} {lingua} {forma:14s} {ok/n:5.0%}  "
                              f"({n} giudizi, {mute} mute)", flush=True)
        print(f"  in {time.time()-t0:.0f} s", flush=True)
        scarica(modello, dove)
    c.close()


if __name__ == "__main__":
    main()
