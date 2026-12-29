"""5.2: Standorttrennung – wer nur für bestimmte Standorte freigegeben ist, sieht und ändert nur dort etwas.

Die Tagesdaten liegen je Standort in eigenen Ordnern (``standort_kern``); dorthin kommt nur, wer den Standort wählen darf
(``standort_kern.waehlen`` prüft hier). Einige Quellen enthalten aber **alle** Standorte zusammen (Belegungs-Pivot,
Prognose, Kapazitäten, Statistik, Reinigungskosten). Dafür gilt:

* Auswahlen zeigen nur freigegebene Standorte (:func:`namen`, :func:`auswertung_standorte`, :func:`nur`).
* Seiten, die sich nicht trennen lassen (:data:`NUR_ALLE`), öffnet nur, wer für alle Standorte freigegeben ist.
* Gemeinsame Quellen ändert nur, wer strategisch arbeitet **und** alle Standorte hat (:func:`gemeinsam_pruefen`).
* Schnellauskunft: :func:`frage_eingrenzen` beschränkt jede Frage auf die freigegebenen Standorte.

Rein, ohne NiceGUI."""

from __future__ import annotations

import functools

from belegung import konfig

SCHLUESSEL = {"GS": "BFW GS", "BP": "BFW BP", "WE": "BFW WE"}
NUR_ALLE = {("auswertung", "prognose"), ("auswertung", "massnahmen"), ("steuerung", None)}


def erlaubt(konto=None) -> list[str]:
    from . import benutzer_kern as bk

    return bk.erlaubte_standorte() if konto is None else (konto.erlaubt() if hasattr(konto, "erlaubt") else [])


def alle(konto=None) -> bool:
    return set(erlaubt(konto)) >= set(SCHLUESSEL)


def pruefen(kurz: str) -> None:
    if kurz not in erlaubt():
        raise ValueError("Für diesen Standort ist Ihr Konto nicht freigegeben.")


def nur(standorte) -> list[str]:
    """Nur die freigegebenen aus ``standorte``."""
    e = erlaubt()
    return [s for s in standorte if s in e]


def namen(mit_alle: bool = False) -> dict[str, str]:
    """{Kurz: Name} der freigegebenen Standorte; „alle“ nur, wenn es mehrere sind."""
    from . import standort_kern

    d = {k: s.name for k, s in standort_kern.STANDORTE.items() if k in erlaubt()}
    if mit_alle and len(d) > 1:
        d["alle"] = "Alle Standorte" if alle() else "Meine Standorte"
    return d


# ---- Auswertung (gemeinsame Pivot) -----------------------------------------------------------------------------------

def auswertung_standorte() -> dict[str, str]:
    """Auswahl der Auswertung: mit allen Standorten auch „Gesamt“, sonst nur die eigenen."""
    from . import auswertung_kern as ak

    if alle():
        return dict(ak.STANDORTE)
    e = {SCHLUESSEL[k] for k in erlaubt()}
    return {k: t for k, t in ak.STANDORTE.items() if k in e}


def auswertung_richten(a) -> None:
    """``aw_standort`` auf einen freigegebenen Standort setzen (Start ist „Gesamt“)."""
    if alle():
        return
    from . import standort_kern

    e = [SCHLUESSEL[k] for k in erlaubt()]
    if getattr(a, "aw_standort", None) not in e:
        aktiv = standort_kern.aktiv().schluessel
        a.aw_standort = aktiv if aktiv in e else (e[0] if e else "")


def seite_erlaubt(seite: str, ansicht: str | None, konto=None) -> bool:
    return not ({(seite, ansicht), (seite, None)} & NUR_ALLE) or alle(konto)


# ---- Gemeinsame Quellen ----------------------------------------------------------------------------------------------

def gemeinsam_darf(konto=None) -> bool:
    from . import rechte_kern

    return rechte_kern.darf("strategisch", konto) and alle(konto)


def gemeinsam_pruefen() -> None:
    if not gemeinsam_darf():
        raise ValueError("Diese Daten gelten für alle Standorte – ändern darf sie nur, wer strategisch arbeitet und für alle "
                         "Standorte freigegeben ist.")


def nur_gemeinsam(fn):
    """Dekorator: Funktion ändert eine Quelle, die für alle Standorte gilt."""
    @functools.wraps(fn)
    def innen(*args, **kwargs):
        gemeinsam_pruefen()
        return fn(*args, **kwargs)
    return innen


# ---- Schnellauskunft -------------------------------------------------------------------------------------------------

FRAGEN = {"belegung", "auslastung", "frei", "extrem", "kapazitaet", "personentage", "trend", "vergleich", "anreisen", "mieter",
          "gaeste", "haeuser", "ueberblick", "hilfe", "abseits"}
_EINZELN = {"anreisen", "mieter", "gaeste", "haeuser"}           # diese Antworten kennen nur einen Standort je Frage


def frage_eingrenzen(anfrage) -> str:
    """Anfrage auf die freigegebenen Standorte beschränken (ändert ``anfrage``). Rückgabe: Ablehnung oder „“."""
    from . import standort_kern

    if alle():
        return ""
    e = [SCHLUESSEL[k] for k in erlaubt()]
    fremd = [s for s in anfrage.standorte if s != konfig.GESAMT and s not in e]
    if fremd:
        return ("Dazu darf ich nichts sagen – Ihr Konto ist nur für "
                + ", ".join(konfig.STANDORT_LABEL[s] for s in e) + " freigegeben.")
    if anfrage.absicht not in FRAGEN:
        return "Diese Auswertung gilt für alle Standorte und ist für Ihr Konto nicht freigegeben."
    genannt = [s for s in anfrage.standorte if s in e]
    if anfrage.absicht == "ueberblick" or (anfrage.absicht == "vergleich" and len(anfrage.zeitraeume) < 2):
        anfrage.absicht = "belegung"                    # beide zeigen sonst immer alle drei Standorte
    if anfrage.absicht in _EINZELN and not genannt:
        aktiv = standort_kern.aktiv().schluessel
        genannt = [aktiv if aktiv in e else e[0]]
    anfrage.standorte, anfrage.alle_standorte = genannt or list(e), False
    return ""


def antwort_pruefen(text: str, tabelle: list) -> bool:
    """Endkontrolle: Nennt die fertige Antwort einen fremden Standort oder die Gesamtzahl? Dann wird sie nicht gezeigt."""
    if alle():
        return True
    ganz = " ".join([text, *(str(z) for zeile in tabelle for z in zeile)]).lower()
    fremd = [konfig.STANDORT_LABEL[s].lower() for k, s in SCHLUESSEL.items() if k not in erlaubt()]
    return not any(x in ganz for x in (*fremd, "gesamt"))


def frage_passt(frage: str) -> bool:
    """Vorschläge ohne fremde Standorte, Vergleiche und Prognosen."""
    if alle():
        return True
    f = frage.lower()
    fremd = [konfig.STANDORT_LABEL[s].lower() for k, s in SCHLUESSEL.items() if k not in erlaubt()]
    return not any(x in f for x in (*fremd, "standort", "prognose", "vergleich", "insgesamt"))
