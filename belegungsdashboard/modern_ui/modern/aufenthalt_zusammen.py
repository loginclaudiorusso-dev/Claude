"""1.84: Lückenlos aneinander anschließende Buchungen derselben Person im selben Zimmer = EIN Aufenthalt.

RIOS teilt einen Aufenthalt manchmal in mehrere Buchungen (z. B. vor und nach einem Praktikum, nach einer
Verlängerung oder Maßnahmewechsel: 21.01.–30.09., 01.10.–31.03., 01.04.–24.06.). Die Person ist dabei nicht mehrfach
angelegt und zählt je Tag nur einmal – aber an jeder Nahtstelle sah das Programm eine Abreise und eine neue Anreise:
Abreiseliste, Reinigung vor „Einzug“, Schlüssel zurück, „kommt“ in der Zimmerkarte.

Regel: gleiche Person (Schlüssel oder gleiche Namensteile), gleiches Zimmer, gleiche Art, keine Umzugs-/Halte-/
Kontingent-Teile, nächste Buchung beginnt spätestens am Tag nach dem Ende der vorigen (auch überlappend) → eine Buchung
vom ersten Beginn bis zum letzten Ende (Maßnahme der letzten). Die Einzelbuchungen stehen in ``lage.zusammengelegt``
(für die Zimmerkarte). Größere Lücken (Praktikum außer Haus) bleiben getrennt – die hält ``zimmer_halten``.
Nur im Speicher beim Laden – Gebäudeplan (RIOS) und Planung bleiben unverändert. Eingehängt in
``zimmerplan.lage_bauen`` (nur neue Oberfläche), vor ``zimmer_halten``.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import timedelta

_ORIG: dict = {}


def _woerter(name: str) -> frozenset[str]:
    return frozenset(w for w in re.split(r"[^\wäöüß]+", (name or "").lower()) if len(w) > 1)


def _teil(b) -> bool:
    """Kommt für das Zusammenlegen in Frage (eine Person, kein Umzugs-/Halte-/Kontingent-/Pivot-Teil)."""
    from belegung import zimmerplan as zp

    return (b.art in ("belegt", "geplant") and bool(b.name) and b.name != zp.PIVOT_NAME and not b.umzug
            and not (b.grund or "").startswith("gehalten") and not (b.person or "").startswith("kontingent:")
            and len(_woerter(b.name)) >= 2)


def _gleich(a, b) -> bool:
    if a.art != b.art:
        return False
    if a.person and b.person:
        return a.person == b.person
    return _woerter(a.name) == _woerter(b.name)


def zusammenlegen(belegungen: list) -> tuple[list, list[tuple]]:
    """(neue Liste, [(zusammengelegte Belegung, [(von, bis), …]), …]) für ein Zimmer – rein."""
    teile = sorted((b for b in belegungen if _teil(b)), key=lambda b: (b.von, b.bis))
    rest = [b for b in belegungen if not _teil(b)]
    fertig: list = []
    gruppen: list[list] = []
    for b in teile:
        g = next((g for g in gruppen if _gleich(g[-1], b) and b.von <= max(x.bis for x in g) + timedelta(days=1)), None)
        if g is None:
            gruppen.append([b])
        else:
            g.append(b)
    info = []
    for g in gruppen:
        if len(g) == 1:
            fertig.append(g[0])
            continue
        letzte = max(g, key=lambda x: x.bis)
        neu = replace(g[0], bis=letzte.bis, massnahme=letzte.massnahme or g[0].massnahme,
                      person=next((x.person for x in g if x.person), ""))
        fertig.append(neu)
        info.append((neu, [(x.von, x.bis) for x in g]))
    return rest + fertig, info


def anwenden(lage) -> int:
    n = 0
    zus = {}
    for zid, bs in list(lage.belegungen.items()):
        neu, info = zusammenlegen(bs)
        if info:
            lage.belegungen[zid] = neu
            for b, teile in info:
                zus[(zid, b.von, b.name)] = teile
                n += len(teile) - 1
    lage.zusammengelegt = zus
    return n


def teile(lage, zid: str, b) -> list[tuple]:
    """Die RIOS-Einzelbuchungen hinter einer zusammengelegten Belegung ([] = keine)."""
    return (getattr(lage, "zusammengelegt", None) or {}).get((zid, b.von, b.name), [])


def _lage_bauen(*args, **kwargs):
    lage = _ORIG["lage_bauen"](*args, **kwargs)
    try:
        anwenden(lage)
    except Exception:                              # noqa: BLE001 – darf das Laden nie verhindern
        pass
    return lage


def installieren() -> None:
    from belegung import zimmerplan as zp

    if _ORIG:
        return
    _ORIG["lage_bauen"] = zp.lage_bauen
    zp.lage_bauen = _lage_bauen
