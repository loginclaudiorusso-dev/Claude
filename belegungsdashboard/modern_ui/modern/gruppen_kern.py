"""4.15: Gästegruppen – ganze Gruppen anlegen, auch bevor die Namen feststehen, Zimmer automatisch verteilen und die
Namen später nachpflegen (direkt, per Einfügen aus Excel oder als CSV/Excel-Datei).

* **Gruppe** (je Standort ``importe/modern_gaeste_gruppen.json``): Name, Zeitraum, Personenzahl, Belegung
  („einzeln“ = eine Person je Zimmer, „voll“ = alle Betten), Zimmer mit Stufe, Plätze (Platz → Zimmer → Gast).
* **Blockieren:** Jede Gruppe hält ihre Zimmer über ein Kontingent (``kontingent_kern``) – sie zählen überall als
  belegt. Steht ein Name im Zimmer, gibt das Kontingent dieses Bett von selbst frei.
* **Verteilung** (:func:`verteilen`, rein): Stufe 0 Gästezimmer (Gästeetage), dann dasselbe Haus nach Abstand zur
  Gästeetage – zuerst die Etage direkt darunter (in Goslar die 5. Etage), dann weiter weg; danach die anderen Häuser.
  Nie: EMR-Zimmer, Tier-UG, Mieter-Haus, Zimmer mit Bad über den Flur, belegte/gesperrte/unbewohnbare Zimmer.
* **Regel-Ausnahme:** Ein Gast einer Gruppe darf in den Zimmern *seiner* Gruppe wohnen, auch außerhalb der
  Gästeetage (``installieren`` hängt sich in ``zimmerplan.passt``). Für alle anderen gilt die Regel unverändert.

Ohne NiceGUI, damit es testbar bleibt.
"""

from __future__ import annotations

import csv
import io
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

from belegung import zimmerplan as zp

DATEI = "importe/modern_gaeste_gruppen.json"
BELEGUNG = {"einzeln": "eine Person je Zimmer", "voll": "alle Betten belegen"}
GESCHLECHT = {"m": "m", "w": "w", "d": "d", "": ""}
SPALTEN = ("Nachname", "Vorname", "Geschlecht", "Anreise", "Abreise", "Bemerkung")
MAX_PERSONEN = 200
_ORIG: dict = {}
_MITGLIEDER: dict[str, tuple[frozenset, frozenset]] = {}      # Gast-Schlüssel → (Zimmer der Gruppe, Kontingent-Betten)


@dataclass
class Platz:
    platz: int
    zimmer: str
    schluessel: str = ""            # Gast in der Anreiseliste ("" = Name fehlt noch)
    name: str = ""


@dataclass
class Gruppe:
    id: str
    name: str
    von: date
    bis: date
    personen: int
    belegung: str = "einzeln"
    zimmer: list[dict] = field(default_factory=list)       # [{"zid", "plaetze", "stufe"}]
    plaetze: list[Platz] = field(default_factory=list)
    kontingent: str = ""
    ansprechpartner: str = ""
    notiz: str = ""
    angelegt: str = ""

    def zu_dict(self) -> dict:
        d = asdict(self)
        d["von"], d["bis"] = self.von.isoformat(), self.bis.isoformat()
        return d

    @staticmethod
    def aus_dict(d: dict) -> "Gruppe":
        return Gruppe(str(d["id"]), str(d.get("name") or ""), date.fromisoformat(d["von"]), date.fromisoformat(d["bis"]),
                      int(d.get("personen") or 0), d.get("belegung") or "einzeln", list(d.get("zimmer") or []),
                      [Platz(int(p["platz"]), str(p["zimmer"]), str(p.get("schluessel") or ""), str(p.get("name") or ""))
                       for p in d.get("plaetze") or []], str(d.get("kontingent") or ""),
                      str(d.get("ansprechpartner") or ""), str(d.get("notiz") or ""), str(d.get("angelegt") or ""))

    @property
    def benannt(self) -> int:
        return sum(1 for p in self.plaetze if p.schluessel)

    def stufen_text(self) -> str:
        return orte_text(self.zimmer)


STUFEN = {0: "Gästeetage", 1: "Etage daneben", 2: "weitere Etage", 3: "anderes Haus"}


# ---- Speicher ---------------------------------------------------------------------------------------------------------

def laden() -> list[Gruppe]:
    from belegung import speicher

    try:
        roh = speicher.lesen(DATEI, {}) or {}
    except Exception:                                  # noqa: BLE001
        return []
    erg = []
    for d in roh.get("gruppen") or [] if isinstance(roh, dict) else []:
        try:
            erg.append(Gruppe.aus_dict(d))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(erg, key=lambda g: (g.von, g.name))


def _speichern(gs: list[Gruppe]) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, {"gruppen": [g.zu_dict() for g in gs]})
    _mitglieder_merken(gs)


def gruppe(gid: str) -> Gruppe:
    g = next((g for g in laden() if g.id == gid), None)
    if g is None:
        raise ValueError("Diese Gruppe gibt es nicht mehr.")
    return g


# ---- 4.22: Gruppen in der Anreiseliste ---------------------------------------------------------------------------------

def anreisetage(ab: date, gs: list[Gruppe] | None = None) -> dict[date, list[Gruppe]]:
    """Gruppen je Anreisetag ab ``ab`` – auch solche ohne Namen. Rein bis auf Lesen."""
    erg: dict[date, list[Gruppe]] = {}
    for g in (laden() if gs is None else gs):
        if g.von >= ab and g.personen:
            erg.setdefault(g.von, []).append(g)
    return erg


def offene_plaetze(g: Gruppe) -> list[Platz]:
    """Plätze ohne Namen (die Zimmer sind über das Kontingent schon reserviert). Rein."""
    return [p for p in g.plaetze if not p.schluessel]


def platzhalter_zuteilungen(kennung: str, lage, gs: list[Gruppe] | None = None) -> list:
    """Für die Anreiseliste: je Platz ohne Namen eine Zeile „Gruppe – Platz n (Name folgt)“ mit ihrem Zimmer. Die
    Gäste mit Namen stehen schon als Personen in der Anreise. Rein bis auf Lesen."""
    tag = date.fromisoformat(kennung)
    erg = []
    for g in anreisetage(tag, gs).get(tag, []):
        for p in offene_plaetze(g):
            b = zp.Bedarf(f"gruppe:{g.id}:{p.platz}", f"{g.name} – Platz {p.platz} (Name folgt)",
                          f"Gästegruppe {g.name}", "Gast", g.von, g.bis, anreise_kennung=f"{g.von.isoformat()}|Gast")
            erg.append(zp.Zuteilung(b, lage.zimmer.get(p.zimmer), "Gästegruppe"))
    return erg


# ---- Verteilung (rein) ------------------------------------------------------------------------------------------------

@dataclass
class Kandidat:
    zid: str
    haus: str
    etage: str
    nummer: int
    betten: int
    gaeste: bool
    tiere: bool = False               # Tier-Zimmer: nur nehmen, wenn nichts anderes frei ist


@dataclass
class Verteilung:
    zimmer: list[dict]                 # [{"zid", "plaetze", "stufe"}]
    plaetze: int
    fehlen: int

    def text(self) -> str:
        return orte_text(self.zimmer) + (f" – es fehlen {self.fehlen} Plätze" if self.fehlen else "")


def ort(k: Kandidat) -> str:
    return "Gästeetage" if k.gaeste else f"Haus {k.haus} · {zp.etage_text(k.etage)}"


def orte_text(zimmer: list[dict]) -> str:
    """„17 Gästeetage, 13 Haus 2 · 5. OG“ – Plätze je Ort in der Reihenfolge der Verteilung. Rein."""
    n: dict[str, int] = {}
    for z in zimmer:
        o = z.get("ort") or STUFEN.get(min(int(z.get("stufe", 3)), 3), "")
        n[o] = n.get(o, 0) + int(z["plaetze"])
    return ", ".join(f"{k} {o}" for o, k in n.items())


def _etage_zahl(e: str) -> int:
    return {"U": -1, "E": 0}.get(e, int(e) if str(e).isdigit() else 0)


def gaesteetage(kands: list[Kandidat]) -> tuple[str, int] | None:
    """(Haus, Etage) der Gästezimmer – die häufigste Etage, falls sie verteilt sind."""
    n: dict[tuple[str, int], int] = {}
    for k in kands:
        if k.gaeste:
            n[(k.haus, _etage_zahl(k.etage))] = n.get((k.haus, _etage_zahl(k.etage)), 0) + 1
    return max(n, key=lambda x: (n[x], x)) if n else None


def stufe(k: Kandidat, gast: tuple[str, int] | None) -> tuple[int, int]:
    """Nähe zur Gästeetage: (Stufe, Feinordnung). 0 Gästezimmer; gleiches Haus: 1 + Etagen-Abstand (bei gleichem
    Abstand zuerst unterhalb); andere Häuser: ab 100."""
    if k.gaeste:
        return 0, 0
    if gast is None:
        return 100, _etage_zahl(k.etage)
    haus, et = gast
    e = _etage_zahl(k.etage)
    if k.haus == haus:
        return max(1, abs(et - e)), 0 if e < et else 1
    return 100, e


def verteilen(kands: list[Kandidat], personen: int, belegung: str = "einzeln",
              gast: tuple[str, int] | None = None) -> Verteilung:
    """Zimmer für ``personen`` wählen: Gästeetage zuerst, dann nach Nähe; innerhalb einer Stufe nach Haus, Etage und
    Nummer, damit die Gruppe beieinander wohnt; Tier-Zimmer zuletzt. ``gast``: Lage der Gästeetage (aus allen
    Zimmern – sonst aus den Kandidaten). Rein."""
    gast = gast or gaesteetage(kands)
    reihe = sorted(kands, key=lambda k: (stufe(k, gast)[0], k.tiere, stufe(k, gast)[1], k.haus, _etage_zahl(k.etage),
                                         k.nummer, k.zid))
    gewaehlt, plaetze = [], 0
    for k in reihe:
        if plaetze >= personen:
            break
        p = 1 if belegung == "einzeln" else max(1, k.betten)
        p = min(p, personen - plaetze)
        s = stufe(k, gast)[0]
        gewaehlt.append({"zid": k.zid, "plaetze": p, "stufe": min(s, 3) if s < 100 else 3, "ort": ort(k)})
        plaetze += p
    return Verteilung(gewaehlt, plaetze, max(0, personen - plaetze))


# ---- Kandidaten aus dem Zimmerplan ------------------------------------------------------------------------------------

def _ausgeschlossen(z) -> bool:
    mieter_haeuser = {h for h, _e in zp.ERLAUBT.get("Mieter", [])}
    return (not z.aktiv or zp.nur_emr(z) or zp.nur_tier(z) or z.haus in mieter_haeuser or z.nur_maenner)


def _ohne(g: Gruppe | None) -> frozenset:
    if g is None:
        return frozenset()
    from . import kontingent_kern as kk

    betten = sum(int(z.get("betten", 2)) for z in g.zimmer) + 4
    return frozenset({p.schluessel for p in g.plaetze if p.schluessel} |
                     {f"{kk.PERSON}{g.kontingent}:{i}" for i in range(1, betten + 1)})


def kandidaten(lage, von: date, bis: date, g: Gruppe | None = None) -> list[Kandidat]:
    """Zimmer, die im ganzen Zeitraum völlig frei sind (die eigene Gruppe zählt nicht)."""
    ohne = _ohne(g)
    erg = []
    for z in lage.zimmer.values():
        if _ausgeschlossen(z) or z.id in lage.unbewohnbar:
            continue
        if lage.freie_betten(z.id, von, bis, ohne) < max(1, z.betten):
            continue
        erg.append(Kandidat(z.id, z.haus, z.etage, z.nummer, max(1, z.betten), bool(z.gaeste), bool(z.tiere)))
    return erg


def gaesteetage_lage(lage) -> tuple[str, int] | None:
    """Lage der Gästeetage aus ALLEN Zimmern (auch wenn sie gerade voll ist)."""
    return gaesteetage([Kandidat(z.id, z.haus, z.etage, z.nummer, 1, bool(z.gaeste)) for z in lage.zimmer.values()
                        if z.aktiv])


def vorschlag(von: date, bis: date, personen: int, belegung: str = "einzeln", gid: str = "") -> Verteilung:
    _werte_pruefen("x", von, bis, personen, belegung)
    g = gruppe(gid) if gid else None
    lage = zp.laden().lage
    return verteilen(kandidaten(lage, von, bis, g), personen, belegung, gaesteetage_lage(lage))


# ---- Anlegen / Ändern / Auflösen --------------------------------------------------------------------------------------

def _werte_pruefen(name: str, von: date, bis: date, personen: int, belegung: str) -> str:
    name = re.sub(r"\s+", " ", (name or "").strip())[:80]
    if not name:
        raise ValueError("Bitte einen Gruppennamen eingeben (z. B. „Schulklasse 9b“).")
    if von is None or bis is None or bis <= von:
        raise ValueError("Bitte eine Abreise nach der Anreise wählen.")
    if not isinstance(personen, int) or not 1 <= personen <= MAX_PERSONEN:
        raise ValueError(f"Bitte 1 bis {MAX_PERSONEN} Personen angeben.")
    if belegung not in BELEGUNG:
        raise ValueError("Unbekannte Belegung.")
    return name


def _plaetze(zimmer: list[dict], alt: list[Platz] | None = None) -> list[Platz]:
    """Plätze aus den Zimmern; Plätze mit Namen behalten ihr Zimmer (sie stehen vorne)."""
    alt = [p for p in (alt or []) if p.schluessel]
    frei_je: dict[str, int] = {z["zid"]: int(z["plaetze"]) for z in zimmer}
    for p in alt:
        frei_je[p.zimmer] = frei_je.get(p.zimmer, 0) - 1
    erg = list(alt)
    for z in zimmer:
        for _ in range(max(0, frei_je.get(z["zid"], 0))):
            erg.append(Platz(0, z["zid"]))
    for i, p in enumerate(erg, 1):
        p.platz = i
    return erg


def _kontingent_setzen(g: Gruppe) -> None:
    from . import kontingent_kern as kk

    ks = [k for k in kk.laden() if k.id != g.kontingent]
    if not g.kontingent:
        g.kontingent = "gg" + uuid.uuid4().hex[:8]
    ks.append(kk.Kontingent(g.kontingent, f"Gästegruppe {g.name}", g.von, g.bis, [z["zid"] for z in g.zimmer],
                            f"{g.personen} Personen", datetime.now().isoformat(timespec="minutes"), _wer()))
    kk._speichern(ks)


def _wer() -> str:
    try:
        from . import netz_kern

        return netz_kern.wer()
    except Exception:                                  # noqa: BLE001
        return ""


def _zimmer_waehlen(lage, g: Gruppe, zimmer: list[str] | None) -> list[dict]:
    kands = kandidaten(lage, g.von, g.bis, g)
    gast = gaesteetage_lage(lage)
    if zimmer is None:
        v = verteilen(kands, g.personen, g.belegung, gast)
        if v.fehlen:
            raise ValueError(f"Nicht genug freie Zimmer: es fehlen {v.fehlen} Plätze im Zeitraum "
                             f"{g.von:%d.%m.}–{g.bis:%d.%m.%Y}. Bitte Zeitraum oder Personenzahl prüfen.")
        return v.zimmer
    je = {k.zid: k for k in kands}
    fremd = [z for z in zimmer if z not in je]
    if fremd:
        from .kern import kurz

        raise ValueError("Diese Zimmer sind im Zeitraum nicht frei oder nicht geeignet: "
                         + ", ".join(kurz(z) for z in fremd))
    erg, rest = [], g.personen
    for zid in zimmer:
        k = je[zid]
        p = min(1 if g.belegung == "einzeln" else k.betten, rest)
        if p <= 0:
            break
        s = stufe(k, gast)[0]
        erg.append({"zid": zid, "plaetze": p, "stufe": min(s, 3) if s < 100 else 3, "ort": ort(k)})
        rest -= p
    if rest > 0:
        raise ValueError(f"Die gewählten Zimmer reichen nicht – es fehlen {rest} Plätze.")
    return erg


def anlegen(name: str, von: date, bis: date, personen: int, belegung: str = "einzeln",
            zimmer: list[str] | None = None, ansprechpartner: str = "", notiz: str = "") -> str:
    """Gruppe anlegen und ihre Zimmer blockieren. ``zimmer`` None = automatisch verteilen."""
    from . import kontingent_kern as kk
    from .kern import _schritt, unter_sperre

    name = _werte_pruefen(name, von, bis, personen, belegung)

    def tun():
        g = Gruppe("g" + uuid.uuid4().hex[:8], name, von, bis, personen, belegung,
                   ansprechpartner=(ansprechpartner or "").strip()[:120], notiz=(notiz or "").strip()[:500],
                   angelegt=datetime.now().isoformat(timespec="minutes"))
        g.zimmer = _zimmer_waehlen(zp.laden().lage, g, zimmer)
        g.plaetze = _plaetze(g.zimmer)
        _kontingent_setzen(g)
        _speichern(laden() + [g])
        return g
    g = unter_sperre(lambda: _schritt(f"Gästegruppe {name}", tun, [DATEI, kk.DATEI]))()
    return f"Gästegruppe „{g.name}“ angelegt: {g.personen} Personen – {Verteilung(g.zimmer, g.personen, 0).text()}"


def aendern(gid: str, name: str, von: date, bis: date, personen: int, belegung: str = "einzeln",
            ansprechpartner: str = "", notiz: str = "", neu_verteilen: bool = True) -> str:
    """Daten ändern; Zimmer neu verteilen – wer schon einen Namen hat, behält sein Zimmer (wenn es frei bleibt)."""
    from . import kontingent_kern as kk
    from .kern import _schritt, kurz, unter_sperre

    name = _werte_pruefen(name, von, bis, personen, belegung)

    def tun():
        gs = laden()
        g = next((x for x in gs if x.id == gid), None)
        if g is None:
            raise ValueError("Diese Gruppe gibt es nicht mehr.")
        benannt = [p for p in g.plaetze if p.schluessel]
        if personen < len(benannt):
            raise ValueError(f"Es stehen schon {len(benannt)} Namen in der Gruppe – bitte erst Namen entfernen.")
        if (von, bis) != (g.von, g.bis) and benannt:
            raise ValueError("Der Zeitraum lässt sich nur ändern, solange noch keine Namen eingetragen sind – sonst "
                             "bitte die An-/Abreise der Gäste einzeln anpassen.")
        g.name, g.von, g.bis, g.personen, g.belegung = name, von, bis, personen, belegung
        g.ansprechpartner, g.notiz = (ansprechpartner or "").strip()[:120], (notiz or "").strip()[:500]
        if neu_verteilen:
            lage = zp.laden().lage
            kands = {k.zid: k for k in kandidaten(lage, von, bis, g)}
            fest = {}
            for p in benannt:
                if p.zimmer not in kands:
                    raise ValueError(f"Zimmer {kurz(p.zimmer)} von {p.name} ist im neuen Zeitraum nicht frei.")
                fest[p.zimmer] = fest.get(p.zimmer, 0) + 1
            rest = personen - len(benannt)
            gast = gaesteetage_lage(lage)
            zimmer = [{"zid": z, "plaetze": n + (min(kands[z].betten, n + rest) - n if g.belegung == "voll" else 0),
                       "stufe": min(stufe(kands[z], gast)[0], 3), "ort": ort(kands[z])} for z, n in fest.items()]
            rest -= sum(z["plaetze"] for z in zimmer) - len(benannt)
            v = verteilen([k for z, k in kands.items() if z not in fest], max(0, rest), belegung, gast) if rest > 0 \
                else Verteilung([], 0, 0)
            if v.fehlen:
                raise ValueError(f"Nicht genug freie Zimmer: es fehlen {v.fehlen} Plätze.")
            g.zimmer = zimmer + v.zimmer
            g.plaetze = _plaetze(g.zimmer, g.plaetze)
        _kontingent_setzen(g)
        _speichern(gs)
        return g
    g = unter_sperre(lambda: _schritt(f"Gästegruppe {name} geändert", tun, [DATEI, kk.DATEI]))()
    return f"Gästegruppe „{g.name}“ gespeichert – {Verteilung(g.zimmer, g.personen, 0).text()}"


def aufloesen(gid: str) -> str:
    """Gruppe und Blockierung entfernen. Schon eingetragene Gäste bleiben mit ihrem Zimmer angelegt."""
    from . import kontingent_kern as kk
    from .kern import _schritt, unter_sperre

    def tun():
        gs = laden()
        g = next((x for x in gs if x.id == gid), None)
        if g is None:
            raise ValueError("Diese Gruppe gibt es nicht mehr.")
        kk._speichern([k for k in kk.laden() if k.id != g.kontingent])
        _speichern([x for x in gs if x.id != gid])
        return g
    g = unter_sperre(lambda: _schritt("Gästegruppe aufgelöst", tun, [DATEI, kk.DATEI]))()
    return (f"Gästegruppe „{g.name}“ aufgelöst" + (f" – {g.benannt} Gäste bleiben angelegt (unter Gäste)" if g.benannt
                                                    else ""))


# ---- Namen ------------------------------------------------------------------------------------------------------------

def _name_norm(nach: str, vor: str) -> str:
    nach, vor = " ".join((nach or "").split()), " ".join((vor or "").split())
    if not nach:
        raise ValueError("Nachname fehlt")
    return f"{nach}, {vor}" if vor else nach


def _geschlecht(w: str) -> str:
    w = (w or "").strip().lower()
    w = {"männlich": "m", "maennlich": "m", "mann": "m", "herr": "m", "weiblich": "w", "frau": "w", "divers": "d",
         "f": "w"}.get(w, w)
    if w not in GESCHLECHT:
        raise ValueError(f"Geschlecht „{w}“ unbekannt (m, w oder d)")
    return w


def _datum(w) -> date | None:
    if w in (None, ""):
        return None
    if isinstance(w, datetime):
        return w.date()
    if isinstance(w, date):
        return w
    s = str(w).strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Datum „{s}“ nicht lesbar (TT.MM.JJJJ)")


def namen_parsen(text: str) -> list[dict]:
    """Eingefügter Text (z. B. Spalten aus Excel kopiert): je Zeile eine Person – „Nachname, Vorname“ oder
    Nachname⇥Vorname[⇥Geschlecht]; optional „; m“ am Ende. Leere Zeilen und eine Kopfzeile werden übersprungen. Rein."""
    erg = []
    for nr, zeile in enumerate((text or "").splitlines(), 1):
        z = zeile.strip()
        if not z or z.lower().startswith("nachname"):
            continue
        if "\t" in z:
            teile = [t.strip() for t in z.split("\t")]
            erg.append({"zeile": nr, "nachname": teile[0], "vorname": teile[1] if len(teile) > 1 else "",
                        "geschlecht": teile[2] if len(teile) > 2 else ""})
            continue
        geschl = ""
        if ";" in z:
            z, geschl = (t.strip() for t in z.rsplit(";", 1))
        nach, _, vor = z.partition(",")
        if not vor and " " in nach.strip():                      # „Vorname Nachname“
            vor, _, nach = nach.strip().rpartition(" ")
        erg.append({"zeile": nr, "nachname": nach.strip(), "vorname": vor.strip(), "geschlecht": geschl})
    return erg


def _spalte(kopf: list, *namen) -> int | None:
    k = [str(x or "").strip().lower() for x in kopf]
    for n in namen:
        if n in k:
            return k.index(n)
    return None


def tabelle_lesen(zeilen: list[list]) -> list[dict]:
    """Zeilen einer Tabelle (erste Zeile = Kopf) → Personen. Spalten wie in der Vorlage; „Name“ mit „Nachname,
    Vorname“ geht auch. Rein."""
    if not zeilen:
        return []
    kopf = zeilen[0]
    sp = {"nachname": _spalte(kopf, "nachname"), "vorname": _spalte(kopf, "vorname"),
          "name": _spalte(kopf, "name", "teilnehmer", "gast"), "geschlecht": _spalte(kopf, "geschlecht", "m/w"),
          "anreise": _spalte(kopf, "anreise", "von"), "abreise": _spalte(kopf, "abreise", "bis"),
          "bemerkung": _spalte(kopf, "bemerkung", "hinweis", "notiz")}
    if sp["nachname"] is None and sp["name"] is None:
        raise ValueError("Die Datei braucht eine Spalte „Nachname“ (oder „Name“) – bitte die Vorlage verwenden.")
    erg = []
    for nr, z in enumerate(zeilen[1:], 2):
        def w(k, z=z):
            i = sp[k]
            return z[i] if i is not None and i < len(z) and z[i] is not None else ""
        if not any(str(x or "").strip() for x in z):
            continue
        if sp["nachname"] is not None:
            nach, vor = str(w("nachname")), str(w("vorname"))
        else:
            nach, _, vor = str(w("name")).partition(",")
        erg.append({"zeile": nr, "nachname": nach.strip(), "vorname": vor.strip(), "geschlecht": str(w("geschlecht")),
                    "anreise": w("anreise"), "abreise": w("abreise"), "bemerkung": str(w("bemerkung"))})
    return erg


def datei_lesen(pfad, inhalt: bytes | None = None) -> list[dict]:
    """CSV (Trennzeichen ; , oder Tab, UTF-8 oder Windows-1252) oder Excel (.xlsx) → Personen."""
    p = Path(pfad)
    daten = inhalt if inhalt is not None else p.read_bytes()
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(daten), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        zeilen = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return tabelle_lesen(zeilen)
    if p.suffix.lower() not in (".csv", ".txt"):
        raise ValueError("Bitte eine CSV- oder Excel-Datei (.csv, .xlsx) wählen.")
    for kod in ("utf-8-sig", "cp1252"):
        try:
            text = daten.decode(kod)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialekt = csv.Sniffer().sniff(text[:2000], delimiters=";,\t")
        trenner = dialekt.delimiter
    except csv.Error:
        trenner = ";"
    return tabelle_lesen([r for r in csv.reader(io.StringIO(text), delimiter=trenner)])


def vorlage_csv() -> bytes:
    """Vorlage zum Ausfüllen (Excel öffnet sie direkt): Kopfzeile und zwei Beispielzeilen."""
    zeilen = [";".join(SPALTEN), "Muster;Erika;w;;;Vegetarisch", "Beispiel;Max;m;;;"]
    return ("\ufeff" + "\r\n".join(zeilen) + "\r\n").encode("utf-8")


def _pruefen_zeilen(g: Gruppe, zeilen: list[dict]) -> list[dict]:
    """Zeilen prüfen und vereinheitlichen – alle Fehler auf einmal melden (mit Zeilennummer)."""
    fehler, erg, namen = [], [], set()
    for z in zeilen:
        nr = z.get("zeile", "?")
        try:
            name = _name_norm(z.get("nachname", ""), z.get("vorname", ""))
            an, ab = _datum(z.get("anreise")) or g.von, _datum(z.get("abreise")) or g.bis
            if ab <= an:
                raise ValueError("Abreise vor der Anreise")
            if an < g.von or ab > g.bis:
                raise ValueError(f"Zeitraum außerhalb der Gruppe ({g.von:%d.%m.}–{g.bis:%d.%m.%Y})")
            if name.lower() in namen:
                raise ValueError(f"{name} steht doppelt in der Liste")
            namen.add(name.lower())
            erg.append({**z, "name": name, "geschlecht": _geschlecht(z.get("geschlecht", "")), "anreise": an,
                        "abreise": ab, "bemerkung": str(z.get("bemerkung") or "").strip()[:200]})
        except ValueError as exc:
            fehler.append(f"Zeile {nr}: {exc}")
    if fehler:
        raise ValueError("Bitte prüfen – " + "; ".join(fehler[:8]) + (" …" if len(fehler) > 8 else ""))
    return erg


def namen_uebernehmen(gid: str, zeilen: list[dict]) -> str:
    """Namen eintragen: gleiche Namen werden aktualisiert, neue bekommen den nächsten freien Platz (oder den Platz
    aus ``zeile["platz"]``). Jeder Gast steht danach in der Anreiseliste (Gruppe „Gast“) im Zimmer seines Platzes."""
    from belegung import anreiseliste

    from . import gaeste_kern as gk
    from . import kontingent_kern as kk
    from .kern import _schritt, unter_sperre

    def tun():
        gs = laden()
        g = next((x for x in gs if x.id == gid), None)
        if g is None:
            raise ValueError("Diese Gruppe gibt es nicht mehr.")
        rows = _pruefen_zeilen(g, zeilen)
        if not rows:
            raise ValueError("Keine Namen gefunden.")
        je_name = {p.name.lower(): p for p in g.plaetze if p.schluessel}
        neu_n = sum(1 for r in rows if r["name"].lower() not in je_name and not r.get("platz"))
        frei = [p for p in g.plaetze if not p.schluessel]
        if neu_n > len(frei):
            raise ValueError(f"{neu_n} neue Namen, aber nur {len(frei)} freie Plätze (Gruppe: {g.personen}). "
                             "Bitte die Gruppe vergrößern oder Namen entfernen.")
        personen = {p.schluessel: p for p in anreiseliste.laden()[0]}
        neu, alt_weg = [], []
        for r in rows:
            platz = None
            if r.get("platz"):
                platz = next((p for p in g.plaetze if p.platz == int(r["platz"])), None)
            elif r["name"].lower() in je_name:
                platz = je_name[r["name"].lower()]
            if platz is None:
                platz = frei.pop(0)
            elif platz in frei:
                frei.remove(platz)
            if platz.schluessel and platz.name.lower() != r["name"].lower():
                alt_weg.append(platz.schluessel)          # anderer Name auf diesem Platz → alten Gast entfernen
            person = anreiseliste.Person(r["name"], gk.GRUPPE, r["anreise"], True, gruppe=gk.GRUPPE,
                                         abreise=r["abreise"], geschlecht=r["geschlecht"],
                                         bemerkung=(f"Gruppe {g.name}" + (f" – {r['bemerkung']}" if r["bemerkung"] else "")),
                                         abreise_quelle="hand")
            vorher = personen.get(platz.schluessel) if platz.schluessel and platz.name.lower() == r["name"].lower() else None
            neu.append((platz, person, vorher.schluessel if vorher else None))
        for s in alt_weg:
            gk._entfernen(s)
        for platz, person, alt_schl in neu:
            anreiseliste.person_speichern(person, alt_schl)
            werte = {"gruppe": gk.GRUPPE, "gaeste_gruppe": g.id}
            if person.geschlecht:
                werte["geschlecht"] = person.geschlecht
            zp.angabe_setzen(person.schluessel, **werte)
            platz.schluessel, platz.name = person.schluessel, person.name
        _speichern(gs)
        st = zp.laden()
        bedarf = {b.schluessel: b for b in st.bedarf}
        zt = [zp.Zuteilung(bedarf[p.schluessel], st.lage.zimmer[p.zimmer]) for p, _x, _y in neu
              if p.schluessel in bedarf and p.zimmer in st.lage.zimmer]
        if zt:
            zp.zuweisungen_speichern(zt, "Gästegruppe")
        return g, len(neu)
    g, n = unter_sperre(lambda: _schritt(f"Gästegruppe {gid}: Namen", tun,
                                         [DATEI, kk.DATEI, anreiseliste.DATEI, zp.PERSONEN_ANGABEN, zp.ZUWEISUNGEN]))()
    return f"{n} Name{'n' if n != 1 else ''} in „{g.name}“ eingetragen – {g.benannt} von {g.personen} Plätzen mit Namen"


def name_entfernen(gid: str, platz: int) -> str:
    """Namen von einem Platz nehmen (Gast wird entfernt, der Platz bleibt für die Gruppe blockiert)."""
    from belegung import anreiseliste

    from . import gaeste_kern as gk
    from . import kontingent_kern as kk
    from .kern import _schritt, unter_sperre

    def tun():
        gs = laden()
        g = next((x for x in gs if x.id == gid), None)
        p = next((x for x in (g.plaetze if g else []) if x.platz == platz), None)
        if p is None or not p.schluessel:
            raise ValueError("Auf diesem Platz steht kein Name.")
        gk._entfernen(p.schluessel)
        name = p.name
        p.schluessel = p.name = ""
        _speichern(gs)
        return name
    name = unter_sperre(lambda: _schritt("Gästegruppe: Name entfernt", tun,
                                         [DATEI, kk.DATEI, anreiseliste.DATEI, zp.PERSONEN_ANGABEN, zp.ZUWEISUNGEN]))()
    return f"{name} aus der Gruppe genommen – der Platz bleibt frei"


for _f in (anlegen, aendern, aufloesen, namen_uebernehmen, name_entfernen):
    _f.recht = "anreisen"


# ---- Regel-Ausnahme: Gäste einer Gruppe in den Zimmern ihrer Gruppe ---------------------------------------------------

def _mitglieder_merken(gs: list[Gruppe] | None = None) -> None:
    gs = laden() if gs is None else gs
    m: dict[str, tuple[frozenset, frozenset]] = {}
    for g in gs:
        zs, ohne = frozenset(z["zid"] for z in g.zimmer), _ohne(g)
        for p in g.plaetze:
            if p.schluessel:
                m[p.schluessel] = (zs, ohne)
    _MITGLIEDER.clear()
    _MITGLIEDER.update(m)


def _ausnahme(grund: str) -> bool:
    from . import gaeste_kern as gk

    return (grund.startswith(f"{zp.GRUPPE_LABEL['Gast']} nicht in") or grund in gk.DZ_TEXTE
            or grund in ("Haus 2, 1. OG nur für Kurzmaßnahmen", "im Zeitraum belegt oder gesperrt"))


def _passt(lage, z, b, ohne=frozenset()):
    grund = _ORIG["passt"](lage, z, b, ohne)
    if grund is None or b.schluessel not in _MITGLIEDER:
        return grund
    zs, eigene = _MITGLIEDER[b.schluessel]
    if z.id not in zs or not _ausnahme(grund):
        return grund
    if not z.aktiv or z.id in lage.unbewohnbar:
        return grund
    if lage.freie_betten(z.id, b.von, b.bis, frozenset(ohne) | eigene) <= 0:
        return "im Zeitraum belegt oder gesperrt"
    return None


def _lage_bauen(*args, **kwargs):
    try:
        _mitglieder_merken()
    except Exception:                                  # noqa: BLE001 – darf das Laden nie verhindern
        pass
    return _ORIG["lage_bauen"](*args, **kwargs)


def installieren() -> None:
    if _ORIG:
        return
    _ORIG["passt"], _ORIG["lage_bauen"] = zp.passt, zp.lage_bauen
    zp.passt, zp.lage_bauen = _passt, _lage_bauen


def deinstallieren() -> None:
    if _ORIG:
        zp.passt, zp.lage_bauen = _ORIG.pop("passt"), _ORIG.pop("lage_bauen")
