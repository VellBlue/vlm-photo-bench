#!/usr/bin/env python3
"""Il test di McNemar, uno solo per le due pagine."""
import math


def acc(ver, V, tag, forma, m):
    fs = [f for f, x in ver.items() if not x.get("salta") and x[tag] != "x"]
    ok = n = 0
    for f in fs:
        r = V.get((tag, forma, m, f))
        if r is None:
            continue
        n += 1
        ok += int(r == ver[f][tag])
    return (100 * ok / n) if n else None


def mcnemar(ver, V, tag, m, forma):
    """Confronto appaiato: le stesse foto sotto due formulazioni. E' il test
    corretto qui, perche' i due campioni non sono indipendenti."""
    fs = [f for f, x in ver.items() if not x.get("salta") and x[tag] != "x"]
    b = c = 0
    for f in fs:
        a1, a2 = V.get((tag, "sana", m, f)), V.get((tag, forma, m, f))
        if a1 is None or a2 is None:
            continue
        g1, g2 = a1 == ver[f][tag], a2 == ver[f][tag]
        b += g1 and not g2
        c += g2 and not g1
    if b + c == 0:
        return None
    return math.erfc(math.sqrt(((abs(b - c) - 1) ** 2 / (b + c)) / 2))
