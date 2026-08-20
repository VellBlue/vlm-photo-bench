#!/usr/bin/env python3
"""Il foglio di stile, uno solo per le due pagine.

Qui sta anche l'indirizzo del repository. Non c'entra con lo stile, ma c'entra
con il fatto che serve a tre file diversi — le due pagine e `pubblica.py` — e
tre copie della stessa stringa divergono alla prima modifica. E' la stessa
regola per cui `indicizza-archivio.py` importa il protocollo da `banco.py`
invece di ricopiarlo.
"""

UTENTE = "VellBlue"
NOME_REPO = "vlm-photo-bench"
REPO = f"https://github.com/{UTENTE}/{NOME_REPO}"

CSS = """
:root{
  --fondo:#121110; --carta:#1b1917; --inchiostro:#ece7de; --fumo:#948c81;
  --filo:#2f2b27; --lampada:#dd9743; --errato:#c96054; --esatto:#8aa471;
  --serif:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,ui-serif,serif;
  --mono:ui-monospace,'SF Mono',Menlo,Consolas,monospace;
  --sans:ui-sans-serif,-apple-system,BlinkMacSystemFont,system-ui,sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--fondo);color:var(--inchiostro);
  font:19px/1.68 var(--serif);-webkit-font-smoothing:antialiased;
  padding:0 20px calc(80px + env(safe-area-inset-bottom))}
.col{max-width:34rem;margin:0 auto}
.largo{max-width:62rem;margin:0 auto}
h1{font:400 clamp(34px,6.2vw,56px)/1.08 var(--serif);letter-spacing:-.02em;
  text-wrap:balance;margin:0 0 .35em}
h2{font:400 clamp(23px,3.4vw,30px)/1.22 var(--serif);letter-spacing:-.01em;
  text-wrap:balance;margin:0 0 .3em}
h3{font:600 14px/1.35 var(--sans);letter-spacing:.02em;margin:0 0 .6em;color:var(--fumo)}
p{margin:0 0 1.15em}
strong{font-weight:600}
em{font-style:italic;color:var(--fumo)}
.occhiello{font:600 12px/1 var(--sans);letter-spacing:.16em;text-transform:uppercase;
  color:var(--fumo);margin:0 0 1.4em}
.sommario{font-size:21px;line-height:1.55;color:var(--fumo);margin:0 0 1.2em}
.firma{font:400 13.5px/1.55 var(--mono);color:var(--fumo);
  border-top:1px solid var(--filo);padding-top:14px;margin-top:28px}
/* I link: la sottolineatura e' smorzata perche' nella riga della firma ce ne
   sono due di fila, e a piena intensita' diventano piu' vistosi del titolo. */
a{color:var(--lampada);text-decoration:none;
  border-bottom:1px solid color-mix(in srgb,var(--lampada) 38%,transparent)}
a:hover{border-bottom-color:var(--lampada)}
a:focus-visible{outline:2px solid var(--lampada);outline-offset:3px;border-radius:2px}
header.testata{padding:clamp(52px,10vw,110px) 0 clamp(38px,7vw,68px)}
.risultato{border-top:1px solid var(--filo);padding-top:26px;margin:52px 0 0}
.peso{display:inline-flex;align-items:center;gap:7px;font:600 11px/1 var(--sans);
  letter-spacing:.13em;text-transform:uppercase;padding:5px 9px;border-radius:3px;
  margin-bottom:14px}
.peso::before{content:"";width:6px;height:6px;border-radius:50%}
.peso.forte{color:var(--esatto);background:color-mix(in srgb,var(--esatto) 13%,transparent)}
.peso.forte::before{background:var(--esatto)}
.peso.media{color:var(--lampada);background:color-mix(in srgb,var(--lampada) 13%,transparent)}
.peso.media::before{background:var(--lampada)}
.peso.contro{color:var(--errato);background:color-mix(in srgb,var(--errato) 13%,transparent)}
.peso.contro::before{background:var(--errato)}
table{border-collapse:collapse;width:100%;font:15px/1.4 var(--mono);
  font-variant-numeric:tabular-nums}
.scorre{overflow-x:auto;margin:0 0 1.6em;-webkit-overflow-scrolling:touch}
pre{background:var(--carta);border:1px solid var(--filo);border-radius:10px;
    padding:14px 16px;overflow-x:auto;margin:0 0 1.4em}
pre code{background:none;padding:0;font-size:14px;line-height:1.55;
         color:var(--inchiostro)}
blockquote{margin:0 0 1.4em;padding:2px 0 2px 18px;
           border-left:3px solid var(--lampada);color:var(--fumo)}
blockquote p:last-child{margin-bottom:0}
th,td{text-align:right;padding:9px 12px;border-bottom:1px solid var(--filo);white-space:nowrap}
th:first-child,td:first-child{text-align:left;white-space:normal;min-width:8rem}
thead th{font:600 11px/1.3 var(--sans);letter-spacing:.09em;text-transform:uppercase;
  color:var(--fumo);border-bottom-color:var(--fumo)}
tr.spicca td{color:var(--lampada)}
td .giu{color:var(--errato)}
td .su{color:var(--esatto)}
caption{caption-side:bottom;text-align:left;padding-top:12px;font:14px/1.55 var(--sans);
  color:var(--fumo)}
.caso{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:26px;
  align-items:start;padding:30px 0;border-top:1px solid var(--filo)}
.caso img{width:100%;height:auto;display:block;border-radius:2px;background:#000}
.caso .did{font:13px/1.5 var(--mono);color:var(--fumo);margin-top:9px}
.dom{font:15px/1.5 var(--sans);color:var(--fumo);margin:0 0 16px}
.risp{margin:0 0 14px}
.risp .et{font:600 11px/1 var(--sans);letter-spacing:.12em;text-transform:uppercase;
  color:var(--fumo);display:block;margin-bottom:5px}
.risp .q{font:17px/1.45 var(--mono)}
.risp.no .q{color:var(--errato)}
.risp.si .q{color:var(--esatto)}
@media(max-width:640px){.caso{grid-template-columns:1fr;gap:16px}}
.nota{background:var(--carta);border-left:2px solid var(--filo);padding:18px 20px;
  margin:0 0 1.6em;font-size:17px;color:var(--fumo)}
.nota strong{color:var(--inchiostro)}
ul{padding-left:1.1em;margin:0 0 1.15em}
li{margin-bottom:.55em}
code{font:.88em var(--mono);color:var(--lampada)}
"""
