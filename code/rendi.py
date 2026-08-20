#!/usr/bin/env python3
"""Il convertitore Markdown, condiviso dalle due pagine.

Sta in un file suo perche' lo usano l'italiana e l'inglese, e due copie
divergerebbero alla prima correzione — che e' esattamente quello che era
successo fra ARTICOLO.md e pagina2.py: due montaggi diversi dello stesso
materiale, con tabelle che non coincidevano piu'.

Copre solo cio' che gli articoli usano: intestazioni, paragrafi, tabelle con
didascalia, grassetto, corsivo, codice, citazioni, elenchi, righe orizzontali.

Due convenzioni in piu' rispetto al Markdown normale:
  · una riga in *corsivo* subito sotto una tabella ne diventa la didascalia
  · una riga di tabella il cui primo campo finisce con "!" va in evidenza
"""
import html
import re


def riga(t):
    """Grassetto, corsivo, codice, barrato. In quest'ordine: il codice per
    ultimo no, altrimenti gli asterischi dentro un `codice` verrebbero letti."""
    t = html.escape(t)
    pezzi = re.split(r"(`[^`]+`)", t)
    for i, p in enumerate(pezzi):
        if p.startswith("`"):
            pezzi[i] = f"<code>{p[1:-1]}</code>"
        else:
            p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
            p = re.sub(r"~~(.+?)~~", r"<del>\1</del>", p)
            p = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<em>\1</em>", p)
            pezzi[i] = p
    return "".join(pezzi)


def rendi(md):
    fuori, i, righe = [], 0, md.split("\n")
    while i < len(righe):
        r = righe[i]
        if r.startswith("```"):
            blocco = []
            i += 1
            while i < len(righe) and not righe[i].startswith("```"):
                blocco.append(html.escape(righe[i])); i += 1
            fuori.append("<pre><code>" + "\n".join(blocco) + "</code></pre>")
        elif r.startswith("|"):
            tab = []
            while i < len(righe) and righe[i].startswith("|"):
                tab.append(righe[i]); i += 1
            i -= 1
            celle = [[c.strip() for c in x.strip("|").split("|")] for x in tab]
            corpo = [c for c in celle[1:] if not set("".join(c)) <= set("-: ")]
            # Una riga in corsivo subito sotto la tabella diventa la didascalia.
            # Il Markdown non ha le didascalie, e senza, la pagina inglese
            # perdeva la spiegazione che quella italiana ha su ogni tabella.
            cap = ""
            if i + 2 < len(righe) and righe[i+2].startswith("*") and righe[i+2].endswith("*"):
                cap = f"<caption>{riga(righe[i+2].strip('*'))}</caption>"
                i += 2
            # Una riga la cui prima cella finisce con "!" va in evidenza.
            def tr(x):
                ev = x[0].endswith("!")
                if ev: x = [x[0][:-1]] + list(x[1:])
                return (f'<tr class="spicca">' if ev else "<tr>") + \
                       "".join(f"<td>{riga(c)}</td>" for c in x) + "</tr>"
            # La tabella esce dalla colonna del testo, che e' larga 34rem: con
            # sette colonne di numeri la prima — i nomi dei tag — finiva fuori
            # e bisognava scorrere per sapere di che riga si stavano leggendo i
            # valori. Qui si chiude la colonna, si apre il contenitore largo, e
            # si riapre la colonna dopo.
            fuori.append('</div><div class="largo"><div class="scorre">'
                         + "<table><thead><tr>"
                         + "".join(f"<th>{riga(c)}</th>" for c in celle[0])
                         + "</tr></thead><tbody>"
                         + "".join(tr(x) for x in corpo)
                         + "</tbody>" + cap
                         + '</table></div></div><div class="col">')
        elif r.startswith("### "):
            fuori.append(f"<h3>{riga(r[4:])}</h3>")
        elif r.startswith("## "):
            fuori.append(f"<h2>{riga(r[3:])}</h2>")
        elif r.startswith("> "):
            cit = []
            while i < len(righe) and righe[i].startswith(">"):
                cit.append(righe[i].lstrip("> ")); i += 1
            i -= 1
            fuori.append("<blockquote><p>" + riga(" ".join(cit)) + "</p></blockquote>")
        elif r.startswith("- "):
            el = []
            while i < len(righe) and (righe[i].startswith("- ") or righe[i].startswith("  ")):
                if righe[i].startswith("- "):
                    el.append(righe[i][2:])
                else:
                    el[-1] += " " + righe[i].strip()
                i += 1
            i -= 1
            fuori.append("<ul>" + "".join(f"<li>{riga(x)}</li>" for x in el) + "</ul>")
        elif r.strip() == "---":
            fuori.append("<hr>")
        elif r.strip():
            par = []
            while i < len(righe) and righe[i].strip() and \
                    not righe[i].startswith(("|", "#", "```", "> ", "- ", "---")):
                par.append(righe[i].strip()); i += 1
            i -= 1
            fuori.append(f"<p>{riga(' '.join(par))}</p>")
        i += 1
    return "\n".join(fuori)


