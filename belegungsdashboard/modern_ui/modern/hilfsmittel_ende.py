"""4.6: Hilfsmittel zurückholen, wenn die Maßnahme endet – aus der Teilnehmerliste (Cubes) und aus Abbruch-Mails.

Die Maßnahmelaufzeit steht in den Cubes: solange eine Person in der Datumszeile eine 1 hat, läuft ihre Maßnahme
(``teilnehmer_kern``, 3.6). Endet die 1, ist der letzte Tag mit 1 das Maßnahmeende. Folgen mehrere Maßnahmen direkt
aufeinander (z. B. RVL → UWT), zählt das Ende der letzten – das Hilfsmittel bleibt so lange bei der Person.

* **Rückgabe nachtragen/anpassen:** Eine offene Ausgabe ohne Rückgabedatum bekommt das Maßnahmeende
  (``bis_quelle = "massnahme"``). Ändert sich das Ende in den Cubes (Abbruch → die 1 hört früher auf, oder
  Verlängerung), wird ein so eingetragenes Datum mitgezogen. Ein von Hand gesetztes Datum (oder aus der Anreiseliste)
  bleibt – liegt das Maßnahmeende davor, gibt es den Hinweis „endet früher“ mit „Rückgabe auf … setzen“.
* **Abbruch per Mail:** Wird im Posteingang eine Abbruch-Mail umgesetzt, kommt der letzte Tag laut Mail als Rückgabe
  (``bis_quelle = "mail"``) – das gilt dann vor den Cubes.
* **Meldungen:** „Maßnahme endet am …“ (bis 14 Tage vorher) und „Maßnahme beendet – noch nicht zurück“ in der
  Hilfsmittel-Übersicht („Zu tun“), in der Handy-Übersicht (Spalte „Hinweis“) und einmal je Ausgabe als Neuigkeit
  (Glocke) und Windows-Meldung: 7 Tage vorher und nach dem Ende, solange nicht zurück.

Zugeordnet wird über die TN-Nummer (nach dem Namensabgleich, 4.0) oder einen eindeutigen Namen; „Mitarbeitende“
(kein TN) werden übersprungen. Rein bis auf ``pruefen``/``mail_abbruch``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from . import hilfsmittel_kern as hk
from . import teilnehmer_kern as tk

VORLAUF_TAGE = 14          # „endet am …“ so lange vorher in „Zu tun“
MELDEN_TAGE = 7            # Glocke/Windows-Meldung so lange vorher
LUECKE_TAGE = 7            # Folgemaßnahme, die höchstens so viele Tage später beginnt, gilt als Fortsetzung
QUELLEN = {"massnahme": "laut Teilnehmerliste", "mail": "Abbruch laut Mail"}


@dataclass
class Hinweis:
    ausgabe: hk.Ausgabe
    nr: str                  # Gerätenummer („“ ohne Gerät)
    ende: date
    art: str                 # beendet | endet | frueher
    quelle: str              # massnahme | mail

    @property
    def text(self) -> str:
        was = f"{self.ausgabe.art}{f' {self.nr}' if self.nr else ''} bei {self.ausgabe.name}"
        if self.art == "beendet":
            return f"Maßnahme beendet am {self.ende:%d.%m.%Y} – {was} zurückholen"
        if self.art == "endet":
            return f"Maßnahme endet am {self.ende:%d.%m.%Y} – {was} dann zurückholen"
        return f"Maßnahme endet schon am {self.ende:%d.%m.%Y} – {was} (Rückgabe steht auf {_d(self.ausgabe.bis)})"

    @property
    def kurz(self) -> str:
        """Für die Handy-Übersicht."""
        if self.art == "beendet":
            return f"Maßnahme beendet {self.ende:%d.%m.} – zurückholen"
        return f"Maßnahme endet {self.ende:%d.%m.}"


def _iso(s: str) -> date | None:
    try:
        return date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def _d(s: str) -> str:
    d = _iso(s)
    return f"{d:%d.%m.%Y}" if d else "–"


def massnahmen_der_person(a: hk.Ausgabe, ps: list[tk.Person]) -> list[tk.Person]:
    """Maßnahmen der Person hinter der Ausgabe – über die TN-Nummer, sonst über einen eindeutigen Namen. Rein."""
    if a.name_geprueft == "kein_tn":
        return []
    if a.tn:
        return [p for p in ps if p.tn == a.tn]
    k = tk.name_schluessel(a.name)
    kand = [p for p in ps if tk.name_schluessel(p.name) == k]
    return kand if len({p.tn for p in kand}) == 1 else []          # unbekannt oder zwei Personen gleichen Namens


def massnahme_ende(a: hk.Ausgabe, ps: list[tk.Person]) -> date | None:
    """Letzter Tag der Maßnahme(n), in der die Person seit der Ausgabe ist; ``None``: läuft noch oder unbekannt. Rein."""
    ms = sorted(massnahmen_der_person(a, ps), key=lambda p: (_iso(p.von) or date.min, p.bis or "9999"))
    if not ms:
        return None
    aus = _iso(a.aus) or date.min
    # Start: die Maßnahme, die bei der Ausgabe lief – sonst die erste danach, sonst die zuletzt begonnene davor
    lief = [p for p in ms if (_iso(p.von) or date.min) <= aus and (not p.bis or _iso(p.bis) >= aus)]
    danach = [p for p in ms if (_iso(p.von) or date.min) > aus]
    erste = lief[0] if lief else (danach[0] if danach else ms[-1])
    if not erste.bis:
        return None
    ende = _iso(erste.bis)
    for p in ms:                                                     # direkt anschließende Maßnahmen
        v = _iso(p.von)
        if p is erste or v is None or ende is None or v <= (_iso(erste.von) or date.min):
            continue
        if v <= ende + timedelta(days=LUECKE_TAGE):
            if not p.bis:
                return None                                          # Folgemaßnahme läuft noch
            ende = max(ende, _iso(p.bis) or ende)
    return ende


def bis_abgleichen(d: dict, ps: list[tk.Person]) -> int:
    """Rückgabedatum offener Ausgaben aus dem Maßnahmeende setzen bzw. mitziehen (siehe oben). Ändert ``d``. Rein."""
    n = 0
    for x in d["ausgaben"]:
        if x.get("zurueck") or x.get("bis_quelle") == "mail":
            continue
        a = hk._aus_dict(hk.Ausgabe, x)
        e = massnahme_ende(a, ps)
        if e is None:
            continue
        if not x.get("bis") or (x.get("bis_quelle") == "massnahme" and x.get("bis") != e.isoformat()):
            x["bis"], x["bis_quelle"] = e.isoformat(), "massnahme"
            n += 1
    return n


def hinweise(heute: date, d: dict, ps: list[tk.Person], vorlauf: int = VORLAUF_TAGE) -> list[Hinweis]:
    """Offene Ausgaben, deren Maßnahme bald endet, beendet ist oder früher endet als die Rückgabe. Rein."""
    nrs = {g.get("id"): g.get("nr", "") for g in d["geraete"]}
    erg = []
    for x in d["ausgaben"]:
        if x.get("zurueck"):
            continue
        a = hk._aus_dict(hk.Ausgabe, x)
        quelle = x.get("bis_quelle", "")
        if quelle in QUELLEN:
            e = _iso(a.bis)
        else:
            e = massnahme_ende(a, ps)
            if e is not None and a.bis and _iso(a.bis) and e < _iso(a.bis):
                if e < heute + timedelta(days=vorlauf):
                    erg.append(Hinweis(a, nrs.get(a.geraet, ""), e, "frueher", "massnahme"))
                continue
            quelle = "massnahme"
        if e is None:
            continue
        if e < heute:
            erg.append(Hinweis(a, nrs.get(a.geraet, ""), e, "beendet", quelle))
        elif e <= heute + timedelta(days=vorlauf):
            erg.append(Hinweis(a, nrs.get(a.geraet, ""), e, "endet", quelle))
    return sorted(erg, key=lambda h: (h.art != "beendet", h.ende, h.ausgabe.name.lower()))


def je_geraet(heute: date, d: dict | None = None, ps: list[tk.Person] | None = None) -> dict[str, Hinweis]:
    """Geräte-ID → Hinweis (für die Handy-Übersicht)."""
    d = hk.laden() if d is None else d
    ps = tk.personen() if ps is None else ps
    return {h.ausgabe.geraet: h for h in hinweise(heute, d, ps) if h.ausgabe.geraet and h.art != "frueher"}


# ---- mit Speichern ----------------------------------------------------------------------------------------------------

def rueckgabe_setzen(aid: str, ende: date) -> str:
    """„Rückgabe auf … setzen“ beim Hinweis „endet früher“ – mit Rückgängig."""
    def aktion():
        d = hk.laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid and not x.get("zurueck")), None)
        if x is None:
            raise ValueError("Ausgabe nicht gefunden oder schon zurück.")
        x["bis"], x["bis_quelle"] = ende.isoformat(), "massnahme"
        hk._speichern(d)
    hk._schritt("Rückgabe auf Maßnahmeende gesetzt", aktion)
    return f"Zurück bis {ende:%d.%m.%Y} (Maßnahmeende)"


def mail_abbruch(name: str, tn: str, letzter_tag: date) -> list[str]:
    """Abbruch laut Mail: offene Ausgaben der Person bekommen den letzten Tag als Rückgabe. Texte der geänderten."""
    d = hk.laden()
    k = tk.name_schluessel(name)
    geaendert = []
    nrs = {g.get("id"): g.get("nr", "") for g in d["geraete"]}
    for x in d["ausgaben"]:
        if x.get("zurueck") or x.get("name_geprueft") == "kein_tn":
            continue
        if (tn and x.get("tn") == tn) or (k and tk.name_schluessel(x.get("name", "")) == k):
            x["bis"], x["bis_quelle"], x["ende_gemeldet"] = letzter_tag.isoformat(), "mail", ""
            geaendert.append(f"{x.get('art', '')} {nrs.get(x.get('geraet'), '')}".strip())
    if geaendert:
        hk._speichern(d)
    return geaendert


def ausgaben_der_person(name: str, tn: str = "", d: dict | None = None) -> list[hk.Ausgabe]:
    d = hk.laden() if d is None else d
    k = tk.name_schluessel(name)
    return [a for a in hk.ausgaben(d) if a.offen and a.name_geprueft != "kein_tn"
            and ((tn and a.tn == tn) or (k and tk.name_schluessel(a.name) == k))]


def zu_melden(heute: date, d: dict, ps: list[tk.Person]) -> list[tuple[Hinweis, str]]:
    """Hinweise, die noch nicht gemeldet wurden: (Hinweis, Stufe). Stufe „bald“ ab 7 Tage vorher, „beendet“ danach. Rein."""
    erg = []
    gemeldet = {x.get("id"): x.get("ende_gemeldet", "") for x in d["ausgaben"]}
    for h in hinweise(heute, d, ps, vorlauf=MELDEN_TAGE):
        stufe = "beendet" if h.art == "beendet" else "bald"
        if gemeldet.get(h.ausgabe.id) != f"{stufe}:{h.ende.isoformat()}":
            erg.append((h, stufe))
    return erg


def pruefen(heute: date | None = None) -> str:
    """Für den 5-Minuten-Takt: Rückgabedaten abgleichen und Neues melden (Glocke + Windows-Meldung, je Ausgabe einmal
    je Stufe). Text für das Protokoll ("" = nichts)."""
    from belegung import neuigkeiten

    from . import melder
    from .netz_kern import sperre

    heute = heute or date.today()
    ps = tk.personen()
    if not ps:
        return ""
    import copy

    probe = hk.laden()                                  # erst ohne Sperre schauen – meist ist nichts zu tun
    if not bis_abgleichen(copy.deepcopy(probe), ps) and not zu_melden(heute, probe, ps):
        return ""
    with sperre():
        d = hk.laden()
        n = bis_abgleichen(d, ps)
        neu = zu_melden(heute, d, ps)
        if neu:
            ids = {h.ausgabe.id: f"{s}:{h.ende.isoformat()}" for h, s in neu}
            for x in d["ausgaben"]:
                if x.get("id") in ids:
                    x["ende_gemeldet"] = ids[x["id"]]
        if n or neu:
            hk._speichern(d)
    for h, _s in neu:
        try:
            neuigkeiten.hinzufuegen(h.text, "warnung", "hilfsmittel")
        except OSError:
            pass
    if neu and melder.an():
        titel = ("Hilfsmittel zurückholen" if len(neu) == 1 else f"{len(neu)} Hilfsmittel zurückholen")
        melder.windows_zeigen(titel, "\n".join(h.text for h, _s in neu[:3]))
    teile = []
    if n:
        teile.append(f"bei {n} Ausgabe(n) Rückgabe aus dem Maßnahmeende")
    if neu:
        teile.append(f"{len(neu)} Meldung(en) zum Maßnahmeende")
    return ", ".join(teile)
