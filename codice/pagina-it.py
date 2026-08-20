#!/usr/bin/env python3
"""Rende ARTICOLO.md in una pagina HTML autoconsistente.

Gemello di pagina-en.py: stesso convertitore, stesso foglio di stile,
stesse tabelle generate. L'unica differenza voluta e' che nella
pagina inglese le dieci domande restano in italiano, con la traduzione a fianco.

Non usa librerie: il convertitore Markdown qui dentro copre soltanto quello che
l'articolo usa davvero — intestazioni, paragrafi, tabelle, grassetto, corsivo,
codice, citazioni, elenchi, righe orizzontali. Un convertitore generale sarebbe
piu' codice e piu' modi di sbagliare, per niente in piu'.

La pagina usa il foglio di stile di quella italiana, importato da pagina2.py.
Qui non ci sono le fotografie ne' la galleria dei fallimenti — quelle restano
sulla pagina italiana — ma tipografia, tabelle e colori sono gli stessi.

    python3 pagina-en.py     scrive article-en.html
"""
import html
import os
import re

QUI = os.path.dirname(os.path.abspath(__file__))

# Il foglio di stile e' quello della pagina italiana, importato e non copiato:
# due pagine dello stesso progetto devono somigliarsi, e una copia diverge alla
# prima modifica. E' la stessa regola del protocollo di interrogazione.
from stile import CSS, REPO
from veleno import mcnemar
from rendi import rendi



def tabella_veleno():
    """La tabella della sezione 7, costruita dai dati invece che dal Markdown.

    Serve per avere il valore p di McNemar, che il Markdown non sa esprimere e
    che sulla pagina italiana c'e'. Il test viene importato da pagina2: se un
    giorno lo si corregge, si corregge per tutte e due le pagine insieme.
    """
    import json
    import sqlite3
    ver = json.load(open(os.path.join(QUI, "verita.json"), encoding="utf-8"))["foto"]
    V = {}
    con = sqlite3.connect(f"file:{os.path.join(QUI,'prova-veleno-lingua.sqlite3')}?mode=ro",
                          uri=True)
    for tag, lin, forma, mod, foto, r in con.execute(
            "select tag,lingua,forma,modello,foto,risposta from prove"):
        V[(tag, f"{forma}|{lin}", mod, foto)] = r
    con.close()

    def punteggio(tag, forma, lin, m):
        fs = [f for f, x in ver.items() if not x.get("salta") and x[tag] != "x"]
        e = [(V.get((tag, f"{forma}|{lin}", m, f)) == ver[f][tag])
             for f in fs if V.get((tag, f"{forma}|{lin}", m, f)) is not None]
        return 100 * sum(e) / len(e) if e else None

    MOD = [("qwen3-vl:4b", "4b"), ("qwen3-vl:8b", "8b"),
           ("mlx-community/gemma-3-27b-it-4bit", "27B")]
    TAG = ["volto", "notte", "mare", "molte", "mono"]
    LIN = [("it", "italiano"), ("es", "spagnolo"), ("en", "inglese")]

    r = ['</div><div class="largo"><div class="scorre"><table><thead><tr><th>domanda</th><th>modello</th>'
         '<th>lingua</th><th>sana</th><th>avvelenata</th><th>danno</th>'
         '<th>p</th></tr></thead><tbody>']
    for tag in TAG:
        for m, eti in MOD:
            for lin, nome in LIN:
                s_ = punteggio(tag, "sana", lin, m)
                f_ = punteggio(tag, "esempio_falso", lin, m)
                if s_ is None or f_ is None:
                    continue
                d = f_ - s_
                # McNemar sulle stesse fotografie sotto due formulazioni.
                p = mcnemar(ver, {(t, fo.split("|")[0], mm, ff): v
                                  for (t, fo, mm, ff), v in V.items()
                                  if fo.endswith("|" + lin)}, tag, m, "esempio_falso")
                cl = ' class="spicca"' if d <= -9 else ""
                sig = "—" if p is None else (f'<span class="giu">{p:.0g}</span>'
                                             if p < .01 else f"{p:.2g}")
                r.append(f"<tr{cl}><td><code>{tag}</code></td><td>{eti}</td>"
                         f"<td>{nome}</td><td>{s_:.0f}%</td><td>{f_:.0f}%</td>"
                         f"<td>{d:+.0f}</td><td>{sig}</td></tr>")
    r.append("</tbody><caption>Il danno è la domanda avvelenata meno quella sana, "
             "sulle stesse fotografie. p è il test di McNemar sul confronto appaiato: "
             "le stesse foto sotto due formulazioni non sono campioni indipendenti, e "
             "il test ordinario darebbe una significatività gonfiata. In evidenza le "
             "righe che perdono 9 punti o più.</caption></table></div></div><div class=\"col\">")
    return "\n".join(r)



def tabella_veleno_primo(lingua="it"):
    """Il PRIMO giro dell'esperimento: solo italiano, ma con quattro modelli.

    Vale la pena tenerlo accanto a quello nuovo perche' contiene una cosa che
    il secondo non ha: **gemma-3 4b**, cioe' una famiglia diversa alla stessa
    taglia del modello fragile. E' il controllo che distingue "difetto dei
    modelli piccoli" da "difetto di qwen".
    """
    import json
    import sqlite3
    from veleno import acc, mcnemar
    ver = json.load(open(os.path.join(QUI, "verita.json"), encoding="utf-8"))["foto"]
    V = {}
    for db in ("prova-veleno2.sqlite3", "prova-gemma4b.sqlite3"):
        p = os.path.join(QUI, db)
        if not os.path.exists(p):
            continue
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        for t, fo, m, f, r in c.execute("select tag,forma,modello,foto,risposta from prove"):
            V[(t, fo, m, f)] = r
        c.close()
    MOD = [("qwen3-vl:4b", "qwen3-vl 4b"), ("qwen3-vl:8b", "qwen3-vl 8b"),
           ("gemma3:4b", "gemma-3 4b"),
           ("mlx-community/gemma-3-27b-it-4bit", "gemma-3 27b")]
    T = ({"mod": "modello", "dom": "domanda", "sana": "sana", "veri": "esempi veri",
          "falso": "esempio falso",
          "cap": "p è il test di McNemar sul confronto appaiato con la domanda sana: "
                 "le stesse fotografie sotto due formulazioni non sono campioni "
                 "indipendenti, e il test ordinario darebbe una significatività gonfiata."}
         if lingua == "it" else
         {"mod": "model", "dom": "question", "sana": "healthy", "veri": "true examples",
          "falso": "false example",
          "cap": "p is McNemar's paired test against the healthy question: the same "
                 "photographs under two wordings are not independent samples, and an "
                 "ordinary test would report inflated significance."})
    r = [f'</div><div class="largo"><div class="scorre"><table><thead><tr><th>{T["mod"]}</th><th>{T["dom"]}</th>'
         f'<th>{T["sana"]}</th><th>{T["veri"]}</th><th>{T["falso"]}</th>'
         "<th>p</th></tr></thead><tbody>"]
    for m, eti in MOD:
        for tag in ("notte", "volto"):
            a = acc(ver, V, tag, "sana", m)
            if a is None:
                continue
            b = acc(ver, V, tag, "esempio_vero", m)
            c_ = acc(ver, V, tag, "esempio_falso", m)
            p = mcnemar(ver, V, tag, m, "esempio_falso")
            def cel(x):
                if x is None:
                    return "—"
                k = "giu" if x < a - 7 else ("su" if x > a + 7 else "")
                return f'<span class="{k}">{x:.0f}%</span>' if k else f"{x:.0f}%"
            sig = "—" if p is None else (f'<span class="giu">{p:.0g}</span>'
                                         if p < .01 else f"{p:.1g}")
            r.append(f"<tr><td>{eti}</td><td><code>{tag}</code></td><td>{a:.0f}%</td>"
                     f"<td>{cel(b)}</td><td>{cel(c_)}</td><td>{sig}</td></tr>")
    r.append(f'</tbody><caption>{T["cap"]}</caption></table></div>')
    return "\n".join(r)


def main():
    md = open(os.path.join(QUI, "ARTICOLO.md"), encoding="utf-8").read()
    righe = md.split("\n")
    titolo = righe[0].lstrip("# ").strip()
    sotto = next(r.lstrip("# ").strip() for r in righe if r.startswith("### "))
    # Il corpo comincia dopo il primo separatore: testata a parte.
    corpo = md.split("\n---\n", 1)[1]
    # La tabella grande della sezione 7 la genera il codice dai dati.
    corpo = corpo.replace("<!--TAVOLA veleno-->", "@@VELENO@@")
    corpo = corpo.replace("<!--TAVOLA veleno-primo-->", "@@VELENO1@@")

    P = [f"<!doctype html><html lang=it><meta charset=utf-8>",
         '<meta name=viewport content="width=device-width,initial-scale=1">',
         f"<title>{html.escape(titolo)}</title>",
         f"<style>{CSS}</style>",
         '<header class="testata"><div class="col">',
         '<p class="occhiello">Banco di prova · fotografia e modelli locali</p>',
         f"<h1>{html.escape(titolo)}</h1>",
         f'<p class="sommario">{html.escape(sotto)}</p>',
         '<p class="firma" style="border:0;padding:0;margin:0">'
         'Simone · agosto 2026 · interamente in locale · '
         # Questa pagina sta in it/, l'inglese alla radice. In locale, dove i
         # due file sono affiancati, il link non risolve: e' voluto, la forma
         # che conta e' quella online.
         '<a href="../">English</a></p>',
         "</div></header>",
         '<div class="col">', rendi(corpo).replace("@@VELENO@@", tabella_veleno())
                                  .replace("@@VELENO1@@", tabella_veleno_primo("it")),
         '<p class="firma">verita.json · vocabolario.json · banco.py · '
         'prova-prefill.py · quantizzazione.py · prova-siglip.py · '
         'prova-veleno-lingua.py · annota.html<br>'
         'Le fotografie non sono incluse. Misurato su un MacBook Air M4 (16 GB) '
         'e un MacBook Pro M5 Pro (24 GB). Interamente in locale.<br>'
         f'Dati, codice e risposte dei modelli: <a href="{REPO}">'
         f'{REPO.split("//")[1]}</a></p>',
         "</div></html>"]
    fuori = os.path.join(QUI, "articolo.html")
    open(fuori, "w", encoding="utf-8").write("\n".join(P))
    print(f"  scritto · {os.path.getsize(fuori)/1024:.0f} kB")


if __name__ == "__main__":
    main()
