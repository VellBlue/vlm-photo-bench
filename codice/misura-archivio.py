"""Quanto e' affidabile la descrizione libera dell'archivio.

Confronta le descrizioni gia' scritte nell'archivio con la verita' annotata a
mano per il banco di prova. Le due raccolte si appaiano con l'impronta
percettiva: nel banco le foto sono rinominate e ridimensionate, ma l'immagine
e' la stessa. Nessun modello viene eseguito.

Tre esiti per ogni tag, e il terzo e' il punto: la descrizione puo' affermare,
negare, oppure non dire niente. Una descrizione che non si sbilancia non e'
sbagliata — e' inutilizzabile per cercare, che e' peggio.
"""
import sys, os, sqlite3, glob, json, re, unicodedata
# Il percorso e' relativo a questo file: scritto in assoluto conteneva il nome
# utente di chi l'ha scritto, che non ha niente da fare in un pacchetto pubblico.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "dashboard"))
from archivio import impronta_visiva

def num(v):
    if isinstance(v, int): return v & 0xFFFFFFFFFFFFFFFF
    try: return int(str(v), 16)
    except (ValueError, TypeError): return None

def pulisci(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")

NEG = re.compile(r"(nessun\w*|non si (vede|vedono|distingu\w+|riconosc\w+)|non ci sono|"
                 r"non e' |senza|assenza di|privo di|priva di|manca\w*)\s*[\w\s,]{0,12}$")

# Per ogni tag: parole che lo affermano, e parole che affermano il contrario.
# Il contrario esplicito conta come "negato", non come silenzio.
SPIE = {
 "esterno":    (["esterno", "all'aperto", "in strada", "scena esterna", "esterna"],
                ["interno", "scena interna", "al chiuso", "interna"]),
 "notte":      (["notte", "notturn", "di sera", "serale", "buio"],
                ["giorno", "diurn", "luce diurna", "pomeriggio", "mattina"]),
 "persone":    (["persona", "persone", "uomo", "uomini", "donna", "donne", "bambin",
                 "ragazz", "gente", "individu", "folla", "figura umana", "spettatori"],
                ["nessuna persona", "senza persone", "disabitat", "deserto"]),
 "molte":      (["folla", "molte persone", "numerose persone", "gruppo di persone",
                 "affollat", "spettatori", "decine di"], []),
 "mono":       (["bianco e nero", "monocromat", "scala di grigi", "in b/n"],
                ["a colori", "colorat"]),
 "silhouette": (["silhouette", "sagoma", "sagome", "controluce", "stagliat"], []),
 "volto":      (["volto", "volti", "viso", "visi", "faccia", "espressione del",
                 "lineamenti", "primo piano del"],
                ["volto non", "viso non", "volti non"]),
 "sorgente":   (["lampada", "lampione", "il sole", "luce accesa", "luci accese",
                 "candela", "candele", "faro", "fari", "neon", "insegna luminosa",
                 "finestra illuminata", "lampadina", "torcia", "riflettor"], []),
 "mare":       (["mare", "oceano", "onde", "spiaggia", "costa", "marittim"], []),
 "ombra":      (["sfondo nero", "fondo nero", "sfondo scuro", "fondo scuro",
                 "buio totale", "oscurita"], []),
}

def dice(desc, spie):
    d = pulisci(desc)
    for s in spie:
        for m in re.finditer(re.escape(pulisci(s)), d):
            if not NEG.search(d[max(0, m.start() - 30):m.start()]):
                return True
    return False

arc = sqlite3.connect(os.path.expanduser("~/.local/share/dashboard-modelli/archivio.sqlite3"))
imp = {}
for v, d in arc.execute("select visiva, descrizione from foto where visiva is not null"):
    k = num(v)
    if k is not None and d: imp[k] = d

ver = json.load(open("verita.json"))["foto"]
righe = {}
for p in sorted(glob.glob("foto/*.jpg")):
    b = os.path.splitext(os.path.basename(p))[0]
    d = ver.get(b) or {}
    if d.get("salta") or d.get("fuori") or d.get("doppione_di"): continue
    t = imp.get(num(impronta_visiva(p)))
    if t: righe[b] = t

print(f"  foto del banco ritrovate nell'archivio: {len(righe)}\n")
print("  tag          si sbilancia   se lo fa, ha ragione   tace")
print("  " + "-" * 62)
tot_zitto = tot_n = 0
for tag, (si, no) in SPIE.items():
    parla = giusti = zitto = n = 0
    for f, desc in righe.items():
        v = (ver[f] or {}).get(tag)
        if v is None or v == "x": continue
        n += 1
        aff, neg = dice(desc, si), dice(desc, no)
        if aff and not neg:   detto = 1
        elif neg and not aff: detto = 0
        else:                 zitto += 1; continue
        parla += 1; giusti += (detto == v)
    tot_zitto += zitto; tot_n += n
    print(f"  {tag:11s}  {100*parla/n:5.1f}%          {100*giusti/parla if parla else 0:5.1f}%"
          f"              {zitto:3d}/{n}")
print("  " + "-" * 62)
print(f"  in totale la descrizione non si esprime su {100*tot_zitto/tot_n:.0f}% delle domande")
