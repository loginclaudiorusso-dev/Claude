"""Daten der Seite „Zimmer“ – Liste mit Filtern, Zimmer-/Personenkarte, Mängel, Notizen, Umzug – ohne NiceGUI,
über die Funktionen des Hauptprogramms. Jede Änderung ist ein Schritt mit Rückgängig."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from belegung import maengel as mg
from belegung import termine as tm
from belegung import umzug as um
from belegung import zimmerliste as zl
from belegung import zimmerplan as zp

from .kern import _schritt, kurz
from .kern import unter_sperre as _unter_sperre

STATUS = {"": "Alle", "frei": "Frei", "geplant": "Geplant", "belegt": "Belegt", "nicht_nutzbar": "Nicht nutzbar"}

# 0.70 – Zimmerzustände: VIER Zustände, die sich ausschließen und zusammen alle Zimmer ergeben, dazu ZWEI Markierungen,
# die auf jedem Zustand liegen können. Gerechnet wird nur hier (der Gebäudeplan und das Hauptprogramm bleiben gleich):
#   frei            mindestens ein Bett frei und bewohnbar (auch wenn die Reinigung vor dem Einzug noch offen ist –
#                   zuteilen geht, die Reinigung kommt vor der Anreise; das zeigt die Markierung „nicht bezugsfertig“)
#   geplant         nur geplant, noch nicht eingezogen
#   belegt          alle Betten belegt (ein belegtes Zimmer mit schwerem Mangel bleibt belegt – die Markierung warnt)
#   nicht nutzbar   gesperrt laut Gebäudeplan ODER frei, aber wegen eines Mangels nicht bewohnbar
# Markierungen: „nicht bezugsfertig“ (Reinigung offen / dringender Mangel) · „mit Mangel“ (offener Mangel jeder Stufe)
ZUSTAENDE = {"frei": "frei", "geplant": "geplant", "belegt": "belegt", "nicht_nutzbar": "nicht nutzbar"}
MARKEN = {"unfertig": "nicht bezugsfertig", "maengel": "mit Mangel"}
_ALT = {"gesperrt": "nicht_nutzbar", "unbewohnbar": "nicht_nutzbar"}       # Sprünge/gemerkte Filter aus älteren Versionen


def zustand(status: str, unbewohnbar: bool = False) -> str:
    """Zustand eines Zimmers aus dem Status am Tag (frei | teilweise | belegt | geplant | gesperrt) und „unbewohnbar“."""
    if status == "gesperrt":
        return "nicht_nutzbar"
    if status in ("belegt", "geplant"):
        return status
    return "nicht_nutzbar" if unbewohnbar else "frei"
MERKMALE = {"einzel": "Einzelzimmer", "doppel": "Doppelzimmer", "tiere": "Tier", "maenner": "Bad über Flur",
            "maengel": "Mängel", "reno": "Renoviert", "Vinyl": "Vinyl", "Teppich": "Teppich"}   # 1.11: + Einzelzimmer
# Seltenere Filter (wie „Filter ▾“ im bisherigen Programm)
MEHR_LEER = {"boeden": [], "merkmale": [], "renoviert": "alle", "gruppen": [], "modus": "wohnt", "alle": False, "maengel": []}


# ---------------------------------------------------------------------------------------
# Liste
# ---------------------------------------------------------------------------------------

@dataclass
class LZeile:
    zimmer: str           # ID
    kurz: str
    lage: str
    merkmale: str
    reno: str
    boden: str
    heute: str
    status: str
    maengel: str
    stufe: int            # höchste Mängelstufe (0 = keine)
    notiz: str


def filter_bauen(haus: str = "", status: str = "", schnell: set[str] | None = None, text: str = "",
                 mehr: dict | None = None) -> zl.Filter:
    schnell = schnell or set()
    m = {**MEHR_LEER, **(mehr or {})}
    status = _ALT.get(status, status)
    f = zl.Filter(haus=haus, status=status if status in ("belegt", "geplant") else "", text=text.strip(),
                     renoviert="ja" if "reno" in schnell else m["renoviert"],
                     boeden=set(m["boeden"]) | ({"Vinyl", "Teppich"} & schnell),
                     merkmale=set(m["merkmale"]) | {x for x in schnell if x in ("tiere", "doppel", "maenner")},
                     nur_internat=not m["alle"], gruppen=set(m["gruppen"]), gruppen_modus=m["modus"],
                     maengel=set(m["maengel"]) | ({"*"} if "maengel" in schnell else set()))
    f.zustand = status if status in ("frei", "nicht_nutzbar") else ""   # frei/nicht nutzbar: eigene Regel (s. zustand)
    f.einzel = "einzel" in schnell             # 1.11: Einzelzimmer (das Hauptprogramm kennt nur „Doppelzimmer“)
    return f


def _zustand_passt(stand: zp.Planstand, f, r) -> bool:
    if getattr(f, "einzel", False) and (r.zimmer.betten or 1) >= 2:
        return False
    z = getattr(f, "zustand", "")
    return not z or zustand(r.status, r.zimmer.id in stand.lage.unbewohnbar) == z


def uebersicht_passend(stand: zp.Planstand, schnell: set[str] | None, mehr: dict | None, tag: date) -> set[str] | None:
    """1.11: Zimmer-IDs, die zu den Zimmerfiltern passen (Einzel/Doppel, Tier, Boden, Renovierung, Gruppe …) – für die
    Kachel-Übersicht. None = kein solcher Filter gesetzt (Mangelart regelt die Übersicht selbst)."""
    m = {**MEHR_LEER, **(mehr or {}), "maengel": []}
    if not schnell and not mehr_aktiv(m):
        return None
    return {r.zimmer.id for r in _sortiert(stand, filter_bauen("", "", schnell, "", m), tag)}


def mehr_aktiv(mehr: dict | None) -> int:
    """Wie viele der selteneren Filter gesetzt sind (für die Zahl am Knopf „Filter“)."""
    m = {**MEHR_LEER, **(mehr or {})}
    return (len(m["boeden"]) + len(m["merkmale"]) + len(m["gruppen"]) + len(m["maengel"])
            + (m["renoviert"] != "alle") + bool(m["alle"]))


def filter_optionen(heute: date) -> dict:
    """Auswahl für „Filter“: Boden, Mangel (Stufe/Art), Renovierung, Merkmale, Personengruppe."""
    return {
        "boeden": {b: ("Boden unbekannt" if b == "unbekannt" else b)
                   for b in [x for x in zl.BOEDEN if x not in ("Vinyl", "Teppich")] + ["unbekannt"]},
        "maengel": {**{f"stufe:{st}": f"{mg.STUFEN[st][3].capitalize()} – {mg.STUFEN[st][0]}" for st in (3, 2, 1)},
                    **dict(mg.KATALOG)},
        "renoviert": {"alle": "egal", "nein": "nicht renoviert / unbekannt",
                      **{f"seit:{j}": f"renoviert seit {j}" for j in range(heute.year - 1, heute.year - 6, -1)}},
        "merkmale": {"maenner": "Bad über den Flur (nur Männer)", "gaeste": "Gästezimmer"},
        "gruppen": {g: zp.GRUPPE_LABEL.get(g, g) for g in zp.GRUPPEN},
        "modus": {"wohnt": "… wohnt dort", "darf": "… darf dort wohnen (Regeln)"},
    }


def zaehler(stand: zp.Planstand, haus: str, tag: date, alle: bool = False) -> dict[str, int]:
    """Zahlen an den Status-Knöpfen (für das gewählte Haus)."""
    zs = zl.filtern(stand, zl.Filter(nur_internat=not alle, haus=haus), tag)
    unbew = stand.lage.unbewohnbar
    n = {s: sum(1 for r in zs if zustand(r.status, r.zimmer.id in unbew) == s) for s in ZUSTAENDE}
    n[""] = len(zs)
    return n


def kennzahl_text(zs: list) -> str:
    """„335 Zimmer · 120 belegt/geplant · 215 frei · Auslastung 36 %“ – wie im Gebäudeplan. Die Gästeetage läuft
    unabhängig vom Tagesgeschäft: sie steht in der Liste, zählt aber nicht zur Auslastung."""
    bel, nutzbar = auslastung_basis(zs)
    frei = sum(1 for r in zs if r.status in ("frei", "teilweise"))
    gaeste = sum(1 for r in zs if r.zimmer.gaeste)
    return (f"{len(zs)} Zimmer · {bel} belegt/geplant · {frei} frei"
            + (f" · Auslastung {bel / nutzbar:.0%}".replace("%", " %") if nutzbar else "")
            + (f" (ohne {gaeste} Gästezimmer)" if gaeste and nutzbar else ""))


def auslastung_basis(zs: list) -> tuple[int, int]:
    """(belegt/geplant, nutzbar) für die Auslastung – ohne gesperrte Zimmer und ohne Gästezimmer."""
    ohne = [r for r in zs if not r.zimmer.gaeste]
    return (sum(1 for r in ohne if r.status in ("belegt", "geplant")), sum(1 for r in ohne if r.status != "gesperrt"))


def _sortiert(stand: zp.Planstand, f: zl.Filter, tag: date) -> list:
    return sorted((r for r in zl.filtern(stand, f, tag) if _zustand_passt(stand, f, r)), key=lambda r: (zp._haus_sort(r.zimmer.haus), zp._etage_sort(r.zimmer.etage),
                                                            r.zimmer.nummer))


def liste(stand: zp.Planstand, f: zl.Filter, tag: date) -> list[LZeile]:
    erg = []
    for r in _sortiert(stand, f, tag):
        z = r.zimmer
        st = mg.stufe(r.maengel)
        status = _status(stand, r, tag)                 # 1.53: EMR-Zimmer nicht als gesperrt
        zu = zustand(status, z.id in stand.lage.unbewohnbar)
        erg.append(LZeile(z.id, z.kurz, zp.flur_text(z).split(" · ", 1)[-1], zl.merkmal_kurz(z), zl.reno_text(z) or "",
                          r.boden or "", r.heute, "nicht_nutzbar" if zu == "nicht_nutzbar" else status, ", ".join(sorted({mg.NAMEN.get(m.art, m.art) for m in r.maengel})),
                          st, z.notiz))
    return erg


def liste_druck(stand: zp.Planstand, f: zl.Filter, tag: date, namen: bool = True) -> str:
    return zl.liste_html([r for r in zl.filtern(stand, f, tag) if _zustand_passt(stand, f, r)], f, namen)


def liste_tsv(stand: zp.Planstand, f: zl.Filter, tag: date) -> tuple[str, int]:
    """Die angezeigten Zimmer als Tabulator-Text – in Excel einfügen (Strg+V)."""
    zeilen = ["Zimmer\tEtage\tMerkmale\tRenoviert\tBoden\tAm Tag\tNotiz"]
    for r in _sortiert(stand, f, tag):
        z = r.zimmer
        zeilen.append("\t".join([z.kurz, zp.flur_text(z), zl.merkmal_kurz(z), zl.reno_text(z), r.boden, r.heute, z.notiz]))
    return "\n".join(zeilen), len(zeilen) - 1


def belegung_excel(stand: zp.Planstand, tag: date):
    """Excel-Liste (Zimmer, Etagen, freie Zimmer) am Stichtag – wie „Belegung am Tag als Excel“."""

    from belegung import zimmerexport

    from . import export_ziel as ez

    name = f"Freie_Zimmer_{tag:%Y-%m-%d}.xlsx"
    pfad = ez.speichern(name, lambda p: zimmerexport.exportieren(p, f"Belegung am {tag:%d.%m.%Y}", [], stand.lage, tag))
    return f"Excel gespeichert: {pfad.name}{ez.hinweis(pfad, name)}", pfad


# ---------------------------------------------------------------------------------------
# Karten: je Haus und Etage, je Zimmer Status, Merkmale, Mängel, Bewohner mit Zeitraum (wie der Gebäudeplan)
# ---------------------------------------------------------------------------------------

KARTEN_MAX = 120          # mehr Karten auf einmal werden träge – dann hausweise


@dataclass
class KBelegung:
    art: str              # belegt | geplant | gesperrt
    titel: str
    zeit: str


@dataclass
class KKarte:
    zimmer: str
    kurz: str
    betten: int
    status: str
    merkmale: str
    stufe: int            # höchste Mängelstufe
    maengel: str
    unbewohnbar: bool
    belegungen: list[KBelegung] = field(default_factory=list)
    frei_bis: str = ""


@dataclass
class KEtage:
    titel: str
    unter: str
    karten: list[KKarte]


@dataclass
class KHaus:
    haus: str
    unter: str
    etagen: list[KEtage]


def karten(stand: zp.Planstand, f: zl.Filter, tag: date) -> tuple[list[KHaus], str]:
    zs = _sortiert(stand, f, tag)
    haeuser: dict[str, list] = {}
    for r in zs:
        haeuser.setdefault(r.zimmer.haus, []).append(r)
    hinweis = ""
    if not f.haus and len(zs) > KARTEN_MAX and len(haeuser) > 1:
        erstes = next(iter(haeuser))
        hinweis = (f"Bei vielen Zimmern zeigen die Karten ein Haus auf einmal – hier Haus {erstes}. "
                   "Oben ein Haus wählen oder mit Filtern eingrenzen.")
        haeuser = {erstes: haeuser[erstes]}
    erg = []
    for haus, zeilen in haeuser.items():
        bel, nutzbar = auslastung_basis(zeilen)
        unter = f"{len(zeilen)} Zimmer · {bel} belegt · " + (f"{bel / nutzbar:.0%}".replace("%", " %") if nutzbar else "–") \
            + " Auslastung" + (" (ohne Gästezimmer)" if any(r.zimmer.gaeste for r in zeilen) else "")
        etagen = []
        for e in sorted({r.zimmer.etage for r in zeilen}, key=zp._etage_sort):
            ez = [r for r in zeilen if r.zimmer.etage == e]
            e_bel = sum(1 for r in ez if r.status in ("belegt", "geplant"))
            etagen.append(KEtage(zp.etage_text(e), f"{len(ez)} Zimmer · {e_bel} belegt", [_kkarte(stand, r, tag) for r in ez]))
        erg.append(KHaus(haus, unter, etagen))
    return erg, hinweis


def _kkarte(stand: zp.Planstand, r, tag: date) -> KKarte:
    z = r.zimmer
    merkmale = [x for x in (f"renoviert {zl.reno_text(z)}" if z.renoviert else "", r.boden, "Tier" if z.tiere else "",
                            "Bad über den Flur" if z.nur_maenner else "", "Gäste" if z.gaeste else "") if x]
    st = mg.stufe(r.maengel)
    status = _status(stand, r, tag)                     # 1.53: EMR-Zimmer nicht als gesperrt
    zu = zustand(status, z.id in stand.lage.unbewohnbar)
    k = KKarte(z.id, z.kurz, z.betten, "nicht_nutzbar" if zu == "nicht_nutzbar" else status, " · ".join(merkmale), st,
               " · ".join(m.text for m in sorted(r.maengel, key=lambda m: -m.stufe)),
               any(getattr(m, "unbewohnbar", False) for m in r.maengel))
    for b in r.belegungen:
        if b.art == "gesperrt":
            titel = b.grund or "gesperrt"
        else:
            titel = (zp.anzeige_name(b.name) if b.name != zp.PIVOT_NAME else "gebucht (Zimmer-Pivot)") \
                + (f" ({b.massnahme})" if b.massnahme else "")
        k.belegungen.append(KBelegung(b.art, titel, f"{b.von:%d.%m.%Y} – {b.bis:%d.%m.%Y}"))
    if r.status in ("frei", "teilweise"):
        bis = stand.lage.frei_bis(z.id, tag)
        k.frei_bis = f"frei bis {bis:%d.%m.%Y}" if bis else "frei ohne Folgebelegung"
    return k


# ---------------------------------------------------------------------------------------
# Eigenschaften mehrerer Zimmer, Renovierungsliste
# ---------------------------------------------------------------------------------------

def boeden() -> list[str]:
    return list(zl.BOEDEN)


def eigenschaften_setzen(zimmer: list[str], reno: str, reno_datum: date | None, boden: str | None,
                         vermutet: bool) -> str:
    """reno: „gleich“ | „datum“ | „entfernen“ · boden: None = nicht ändern, "" = entfernen, sonst Belag."""
    if not zimmer:
        raise ValueError("Bitte zuerst Zimmer markieren.")
    if reno == "gleich" and boden is None:
        raise ValueError("Es ist nichts zum Ändern gewählt.")

    def aktion():
        st = zp.laden()
        gewaehlt = set(zimmer)
        for z in st.zimmer:
            if z.id not in gewaehlt:
                continue
            if reno == "datum" and reno_datum:
                z.renoviert = reno_datum.isoformat()
            elif reno == "entfernen":
                z.renoviert = ""
            if boden is not None:
                z.boden, z.boden_vermutet = boden, bool(boden) and vermutet
        zp.stammdaten_speichern(st.zimmer, st.plan)
    _schritt(f"Eigenschaften für {len(zimmer)} Zimmer", aktion, [zp.STAMM_DATEI])
    return f"Eigenschaften für {len(zimmer)} Zimmer gespeichert"


def renovierungen_pruefen(stand: zp.Planstand, text: str) -> tuple[int, list[str]]:
    eintraege, fehler = zl.renovierungen_lesen(text, {z.id for z in stand.zimmer})
    return len(eintraege), fehler


def renovierungen_uebernehmen(text: str, boden: str, vermutet: bool) -> str:
    def aktion():
        st = zp.laden()
        eintraege, _f = zl.renovierungen_lesen(text, {z.id for z in st.zimmer})
        if not eintraege:
            raise ValueError("Keine Zimmer erkannt – Spalten Haus, Zimmer, (Notiz,) Datum einfügen.")
        return zl.renovierungen_anwenden(st, eintraege, boden, vermutet)
    n = _schritt("Renovierungsliste übernommen", aktion, [zp.STAMM_DATEI])
    return f"Renovierungen übernommen: {n} Zimmer geändert"


# ---------------------------------------------------------------------------------------
# Person direkt in ein Zimmer: neu anlegen oder aus den Anreisen ohne Zimmer
# ---------------------------------------------------------------------------------------

@dataclass
class Kandidat:
    schluessel: str
    name: str
    zweite: str
    zeit: str
    vorschlag: bool       # dieses Zimmer ist der grüne Vorschlag


def kandidaten(stand: zp.Planstand, zid: str, heute: date, wochen: int = 8) -> list[Kandidat]:
    """Personen der nächsten Wochen ohne Zimmer, denen dieses Zimmer angeboten wird (frei, passt zu den Regeln)."""
    from . import kern

    erg = []
    for an in kern.anreisen(stand, heute):
        if an.tag > heute + timedelta(weeks=wochen):
            continue
        for z in kern.zeilen_gemerkt(stand, an.kennung, heute):
            if z.gespeichert or zid not in {o.zimmer for o in z.optionen}:
                continue
            erg.append(Kandidat(z.schluessel, z.name, z.gruppe, z.zeitraum, z.vorschlag == zid))
    return erg


# Gruppen für „Neue Person anlegen“ – Details zur Maßnahme (z. B. FIAE, Hospitation) gehören in die Bemerkung
GRUPPEN_NEU = {"Reha": "Hauptmaßnahme", "RVT": "Vorbereitende Maßnahme", "ASS": "Assessment", "UWT": "UWT", "Gast": "Gast",
               "Mieter": "Mieter"}


@_unter_sperre
def person_ins_zimmer(zid: str, name: str, massnahme: str, gruppe: str, anreise: date, abreise: date,
                      geschlecht: str = "", tier: bool = False, bemerkung: str = "", tn_id: str = "") -> str:
    """Neue Person anlegen und gleich in dieses Zimmer setzen – ein Schritt (Rückgängig nimmt beides zurück)."""
    from belegung import anreiseliste

    from . import kern

    name = " ".join(name.split())
    if "," not in name or len(name) < 4:
        raise ValueError("Bitte den Namen als „Nachname, Vorname“ eingeben.")
    massnahme = massnahme.strip() or GRUPPEN_NEU.get(gruppe, "")    # ohne Maßnahme: die Gruppe („Gast“, „UWT“ …)
    if not massnahme:
        raise ValueError("Bitte eine Gruppe wählen.")
    if abreise is None or abreise <= anreise:
        raise ValueError("Bitte eine Abreise nach der Anreise angeben – sonst lässt sich nicht prüfen, ob das Zimmer frei ist.")
    p = anreiseliste.Person(name, massnahme.strip(), anreise, True, tn_id=tn_id.strip(), abreise=abreise,
                            geschlecht=geschlecht, tier=tier, bemerkung=bemerkung.strip(), abreise_quelle="hand")

    def aktion():
        anreiseliste.person_speichern(p)
        if gruppe:
            zp.angabe_setzen(p.schluessel, gruppe=gruppe)
        werte = {k: v for k, v in (("geschlecht", geschlecht), ("tier", tier)) if v}
        if werte:
            zp.angabe_setzen(p.schluessel, **werte)
        st = zp.laden()
        zt = kern._zuteilung(st, p.schluessel, zid)
        zp.zuweisungen_speichern([zt], "Neue Oberfläche")
    _schritt(f"{name} → {kurz(zid)}", aktion, [anreiseliste.DATEI, zp.PERSONEN_ANGABEN])
    return f"{name} angelegt und in {kurz(zid)} eingeplant ({anreise:%d.%m.} – {abreise:%d.%m.%Y})"


def fm_bericht() -> str:
    """Mängelbericht für das Facility-Management (HTML zum Drucken)."""
    stand = zp.laden()
    k = {z.id: z.kurz for z in stand.zimmer}
    return mg.fm_html(mg.offen(), lambda zid: k.get(zid, kurz(zid)))


# ---------------------------------------------------------------------------------------
# Zimmer- und Personenkarte
# ---------------------------------------------------------------------------------------

@dataclass
class Person:
    schluessel: str
    name: str
    gruppe: str
    von: date
    bis: date
    art: str                      # belegt | geplant
    quelle: str
    kommt: bool
    zimmer_waehlbar: dict = field(default_factory=dict)   # Zimmer-ID → Text (nur geplant, noch nicht angereist)
    zimmer_jetzt: str = ""
    fest_umschaltbar: bool = False
    fest: bool = False
    umzug: object = None          # bestehender Umzug (um.Umzug) oder None
    umzug_moeglich: bool = False
    notizen: list = field(default_factory=list)


@dataclass
class Karte:
    zimmer: str
    kurz: str
    lage: str
    betten: int
    merkmale: str
    hinweis: str
    unbewohnbar: str
    maengel: list                 # (art, Name, Stufe, unbewohnbar, seit)
    personen: list[Person]
    notizen: list                 # tm.Notiz (zum Zimmer)
    belegungen: list              # (Zeitraum, Text, Art) – kommende und laufende
    historie: list = field(default_factory=list)   # historie_kern.Aufenthalt – frühere Bewohner, neueste zuerst
    strittig: list = field(default_factory=list)   # kern.Strittig: Planung und Gebäudeplan widersprechen sich hier


def _umzug_von(stand: zp.Planstand, bw: zp.Bewohner):
    for u in um.zur_person(stand.lage, bw.schluessel):
        if u.status not in ("erledigt", "hinfaellig") and bw.zimmer in (u.von_zimmer, u.nach_zimmer):
            return u
    return None


def karte(stand: zp.Planstand, zid: str, heute: date) -> Karte:
    z = stand.lage.zimmer.get(zid)
    if z is None:
        raise ValueError(f"Zimmer {kurz(zid)} gibt es nicht.")
    personen = []
    for bw in zp.bewohner_im_zimmer(stand, zid, heute):
        nur_umzug = bw.art == "belegt" or bool(bw.umzug) or bw.von <= heute
        p = Person(bw.schluessel, zp.anzeige_name(bw.name), bw.massnahme or zp.GRUPPE_LABEL.get(bw.gruppe, bw.gruppe),
                   bw.von, bw.bis, bw.art, "im Programm geplant" if bw.eigene_belegung else "Gebäudeplan", bw.von > heute,
                   zimmer_jetzt=zid, notizen=tm.notizen(bw.schluessel))
        if bw.bedarf is not None and not nur_umzug:
            w = zp.zimmer_wahl(stand, bw.schluessel)
            if w is not None and not w.gebucht:
                p.zimmer_waehlbar = {zid: f"{z.kurz} (jetzt)"}
                p.zimmer_waehlbar.update({x.id: x.kurz + (" · DZ" if x.betten > 1 else "") for x in w.alternativen})
                p.zimmer_waehlbar.update({x.id: f"{x.kurz} · {g}" for x, g in w.ausnahmen})
        if bw.bedarf is not None and not bw.umzug and stand.zugewiesen(bw.schluessel):
            p.fest_umschaltbar, p.fest = True, bw.art == "belegt"
        p.umzug = _umzug_von(stand, bw)
        p.umzug_moeglich = nur_umzug and bw.bis >= heute
        personen.append(p)
    maengel = [(m.art, mg.NAMEN.get(m.art, m.art), m.stufe, m.unbewohnbar, m.seit) for m in mg.offen(zid)]
    from . import aufenthalt_zusammen as _zus

    belegungen = []
    for b in sorted(stand.lage.belegungen.get(zid, []), key=lambda b: b.von):
        if b.bis >= heute and b.art != "freigabe":
            text, art = zp.balken_text(b)
            if tl := _zus.teile(stand.lage, zid, b):          # 1.84: aus mehreren RIOS-Buchungen zusammengelegt
                text += f" · ein Aufenthalt aus {len(tl)} Buchungen (" + ", ".join(
                    f"{v:%d.%m.%y}–{e:%d.%m.%y}" for v, e in tl) + ")"
            belegungen.append((f"{b.von:%d.%m.%y} – {b.bis:%d.%m.%y}", text, art))
    from . import historie_kern as hk

    try:
        historie = hk.im_zimmer(zid, heute)
    except Exception:                      # noqa: BLE001 – Historie ist Zusatz
        historie = []
    from . import kern

    strittig = [x for x in kern.strittige(stand) if zid in (x.geplant, x.gebucht) and x.bis >= heute]
    return Karte(zid, z.kurz, zp.flur_text(z), z.betten, zl.merkmal_kurz(z), z.notiz,
                 stand.lage.unbewohnbar.get(zid, ""), maengel, personen, tm.notizen(zp.zimmer_schluessel(zid)), belegungen,
                 historie, strittig)


# ---- Ändern ---------------------------------------------------------------------------

def mangel_setzen(zid: str, art: str, an: bool, notiz: str = "") -> str:
    _schritt(f"Mangel {'gemeldet' if an else 'behoben'}", lambda: mg.setzen(zid, art, an, notiz=notiz), [mg.DATEI])
    return f"{mg.NAMEN.get(art, art)}: {'gemeldet' if an else 'behoben'} ({kurz(zid)})"


def unbewohnbar_setzen(zid: str, art: str, an: bool) -> str:
    _schritt("Unbewohnbar", lambda: mg.sperren_setzen(zid, art, an), [mg.DATEI])
    return f"{kurz(zid)}: {'unbewohnbar' if an else 'wieder bewohnbar'}"


def hinweis_setzen(zid: str, text: str) -> str:
    def aktion():
        st = zp.laden()
        for z in st.zimmer:
            if z.id == zid:
                z.notiz = text.strip()
        zp.stammdaten_speichern(st.zimmer, st.plan)
    _schritt(f"Hinweis {kurz(zid)}", aktion, [zp.STAMM_DATEI])
    return "Hinweis zum Zimmer gespeichert"


def notiz_hinzu(person: str, name: str, text: str, wiedervorlage: date | None) -> str:
    if not text.strip():
        raise ValueError("Bitte einen Text eingeben.")
    _schritt("Notiz", lambda: tm.notiz_speichern(tm.Notiz(person, name, text.strip(), date.today(), wiedervorlage)),
             [tm.DATEI])
    return "Notiz gespeichert" + (f", Wiedervorlage {wiedervorlage:%d.%m.%Y}" if wiedervorlage else "")


def notiz_loeschen(nid: str) -> str:
    _schritt("Notiz gelöscht", lambda: tm.notiz_loeschen(nid), [tm.DATEI])
    return "Notiz gelöscht"


@_unter_sperre
def zimmer_setzen(person: str, zimmer: str) -> str:
    stand = zp.laden()
    z = next((x for x in stand.zuweisungen if x["person"] == person), None)
    _schritt("Zimmer geändert", lambda: zp.zuweisung_setzen(stand, person, zimmer, "Zimmerkarte"))
    rios = " – bitte auch in RIOS ändern" if zimmer and z is not None and z.get("status") == "belegt" else ""   # 1.83
    return (f"Zimmer {kurz(zimmer)} gespeichert" + rios) if zimmer else "Planung entfernt"


# ---- Zimmer wechseln per Ziehen im Zeitstrahl (wie im Hauptprogramm: nur geplante Personen; wer eingezogen ist,
# zieht über „Umzug planen“ um) --------------------------------------------------------------------------------

@dataclass
class Wechsel:
    person: str
    name: str
    zeitraum: str
    vorher: str           # Zimmer bisher (kurz)
    nach: str             # Zimmer-ID
    nach_kurz: str
    fehler: str = ""      # geht nicht (belegt, gesperrt, fremder Mitbewohner …)
    hinweis: str = ""     # geht, ist aber eine Ausnahme
    war_fest: bool = False
    partner: list[tuple[str, str]] = field(default_factory=list)   # DZ-Partner im selben Zimmer (Schlüssel, Name)
    partner_passt: bool = False


AUSZUG_GRUENDE = ["Abbruch", "Vorzeitiger Auszug", "Sonstiges"]


@_unter_sperre
def auszug(zid: str, schluessel: str, datum: date, grund: str = "Abbruch") -> str:
    """Abbruch / vorzeitiger Auszug: der letzte Tag im Zimmer ist ``datum``. Kürzt in einem Schritt (ein Rückgängig)
    die Abreise in der Anreiseliste (Grund in die Bemerkung), die eigene Zuweisung und – bis zum nächsten
    Gebäudeplan – die Buchung im gespeicherten Gebäudeplan, damit das Zimmer danach wirklich frei ist."""
    from dataclasses import replace

    from belegung import anreiseliste, gebaeudeplan, protokoll, speicher

    stand = zp.laden()
    heute = date.today()
    bw = next((b for b in zp.bewohner_im_zimmer(stand, zid, heute) if b.schluessel == schluessel), None)
    if bw is None:
        raise ValueError("Die Person wohnt (nicht mehr) in diesem Zimmer.")
    if datum < bw.von:
        raise ValueError(f"Der Auszug liegt vor dem Einzug ({bw.von:%d.%m.%Y}) – kommt die Person gar nicht, unter "
                         "Anreisen → Person entfernen.")
    if datum >= bw.bis:
        raise ValueError(f"Der Auszug muss vor der bisherigen Abreise ({bw.bis:%d.%m.%Y}) liegen.")
    gruppe = bw.bedarf.gruppe if bw.bedarf else bw.gruppe
    if gruppe == "Mieter":
        raise ValueError("Bei Mietern das Vertragsende auf der Seite „Mieter“ ändern.")
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    plan, meta = gebaeudeplan.laden()
    woerter = zp._namenswoerter(bw.name)
    im_plan = [b for b in (plan.belegungen if plan else []) if b.zimmer == zid and b.art == "belegt" and b.name
               and (w := zp._namenswoerter(b.name)) and (woerter <= w or w <= woerter)
               and b.von <= bw.bis and bw.von <= b.bis and b.bis > datum]
    zuw = [z for z in stand.zuweisungen if z["person"] == schluessel and z["bis"] > datum.isoformat()]
    if p is None and not im_plan:
        raise ValueError("Diese Belegung lässt sich hier nicht kürzen (z. B. UWT-Block) – bitte im Hauptprogramm bzw. "
                         "im Belegungssystem ändern.")

    def aktion():
        if p is not None:
            text = f"{grund} am {datum:%d.%m.%Y}"
            neu = replace(p, abreise=datum, abreise_quelle="hand",
                          bemerkung=f"{p.bemerkung} · {text}" if p.bemerkung else text)
            anreiseliste.person_speichern(neu, p.schluessel)
            zp.person_umbenannt(p.schluessel, neu.schluessel)
        if im_plan:
            for b in im_plan:
                b.bis = datum
            gebaeudeplan.speichern(plan, meta.get("quelle"))
        if zuw:
            alle = zp.zuweisungen_laden()
            for z in alle:
                if z["person"] == schluessel and z["bis"] > datum.isoformat():
                    z["bis"] = datum.isoformat()
            speicher.schreiben(zp.ZUWEISUNGEN, {"zuweisungen": alle})
        protokoll.eintragen([{"aktion": grund, "name": bw.name, "person": schluessel, "alt": zid, "neu": "",
                              "von": datum.isoformat(), "quelle": "Zimmerkarte"}])
    _schritt(f"{bw.name}: {grund}", aktion, [anreiseliste.DATEI, gebaeudeplan.DATEI, zp.ZUWEISUNGEN])
    return (f"{bw.name}: {grund} am {datum:%d.%m.%Y} – {kurz(zid)} ist ab dem {datum + timedelta(days=1):%d.%m.} frei. "
            "Bitte auch im Belegungssystem buchen.")


from .nichtanreise_kern import NICHTANREISE_DATEI, nichtanreisen  # noqa: E402,F401 – 0.90


@_unter_sperre
def nichtanreise_zuruecknehmen(schluessel: str) -> str:
    """Doch angereist: Internat wieder ja, Eintrag aus der Schicht entfernen (Zimmer dann neu zuteilen)."""
    from dataclasses import replace

    from belegung import anreiseliste, speicher

    na = nichtanreisen()
    if schluessel not in na:
        raise ValueError("Diese Nichtanreise gibt es nicht (mehr).")
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)

    def aktion():
        rest = {k: v for k, v in na.items() if k != schluessel}
        speicher.schreiben(NICHTANREISE_DATEI, rest)
        if p is not None:
            anreiseliste.person_speichern(replace(p, internat=True), p.schluessel)
    _schritt(f"{na[schluessel].get('name', '')}: doch angereist", aktion, [anreiseliste.DATEI, NICHTANREISE_DATEI])
    return f"{na[schluessel].get('name', '')}: wieder als Anreise geführt – bitte ein Zimmer zuteilen"


@_unter_sperre
def nichtanreise(schluessel: str, tag: date | None = None) -> str:
    """0.89: angemeldet, aber nicht erschienen – die Person braucht kein Zimmer mehr (Internat = nein), die
    Zimmerzuweisung entfällt, der Grund steht in der Bemerkung. Ein Schritt, ein Rückgängig.
    Liefert eine neu eingelesene Anreiseliste die Person wieder mit Internat, braucht sie wieder ein Zimmer."""
    from dataclasses import replace

    from belegung import anreiseliste, protokoll, speicher

    tag = tag or date.today()
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    if p is None:
        raise ValueError("Nur Personen aus der Anreiseliste lassen sich als „nicht angereist“ buchen.")
    if p.internat is False and schluessel in nichtanreisen():
        raise ValueError(f"{p.name} ist schon als „nicht angereist“ gebucht.")
    if p.anreise > tag:
        raise ValueError(f"Die Anreise ist erst am {p.anreise:%d.%m.%Y} – erst ab dann als „nicht angereist“ buchen.")
    stand = zp.laden()
    zuw = stand.zugewiesen(schluessel)

    def aktion():
        text = f"Nichtanreise (gebucht {tag:%d.%m.%Y})"
        neu = replace(p, internat=False, bemerkung=f"{p.bemerkung} · {text}" if p.bemerkung else text)
        anreiseliste.person_speichern(neu, p.schluessel)
        alle = speicher.lesen(NICHTANREISE_DATEI, {}) or {}
        alle[schluessel] = {"name": p.name, "anreise": p.anreise.isoformat(), "gebucht": tag.isoformat()}
        speicher.schreiben(NICHTANREISE_DATEI, alle)
        if zuw:
            zp.zuweisungen_entfernen({schluessel}, "Nichtanreise")
        protokoll.eintragen([{"aktion": "Nichtanreise", "name": p.name, "person": schluessel,
                              "alt": zuw["zimmer"] if zuw else "", "neu": "", "von": tag.isoformat(), "quelle": "Zimmerkarte"}])
    _schritt(f"{p.name}: Nichtanreise", aktion, [anreiseliste.DATEI, zp.ZUWEISUNGEN, NICHTANREISE_DATEI])
    frei = f" – {kurz(zuw['zimmer'])} ist wieder frei" if zuw else ""
    return f"{p.name}: nicht angereist{frei}. Bitte auch im Belegungssystem stornieren."


def wechsel_pruefen(person: str, nach: str) -> Wechsel:
    from . import kern

    stand = zp.laden()
    fehler, hinweis, partner = zp.verschieben_pruefen(stand, person, nach)
    b = next((x for x in stand.bedarf if x.schluessel == person), None)
    zw = stand.zugewiesen(person) or {}
    z = stand.lage.zimmer.get(nach)
    w = Wechsel(person, b.name if b else person, f"{b.von:%d.%m.} – {b.bis:%d.%m.%Y}" if b else "",
                kurz(zw.get("zimmer", "")) if zw.get("zimmer") else "–", nach, z.kurz if z else kurz(nach),
                fehler or "", hinweis or "", zw.get("status") == "belegt", [(x.schluessel, x.name) for x in partner])
    if not fehler and zw.get("zimmer") == nach:
        w.fehler = f"{w.name} ist schon in {w.nach_kurz} geplant."
    if not w.fehler and b is not None and (st_ := kern.strittig_im_weg(stand, nach, b.von, b.bis, person)) is not None:
        w.fehler = kern.strittig_text(st_)
    if partner and b is not None and not w.fehler:
        ohne = frozenset({person} | {x.schluessel for x in partner})
        w.partner_passt = stand.lage.freie_betten(nach, b.von, b.bis, ohne) >= 1 + len(partner)
    return w


@_unter_sperre
def wechseln(person: str, nach: str, mit_partner: bool = False) -> str:
    """Prüft gegen den frischen Stand (inzwischen woanders geändert? dann nichts überschreiben) und speichert."""
    from belegung import aenderungen

    from . import kern

    stand = zp.laden()
    fehler, _hinweis, partner = zp.verschieben_pruefen(stand, person, nach)
    if fehler:
        raise ValueError(fehler)
    b = next(x for x in stand.bedarf if x.schluessel == person)
    if (st_ := kern.strittig_im_weg(stand, nach, b.von, b.bis, person)) is not None:
        raise ValueError(kern.strittig_text(st_))
    alt = kurz((stand.zugewiesen(person) or {}).get("zimmer", "")) or "–"
    z = stand.lage.zimmer[nach]
    zts = [zp.Zuteilung(x, z) for x in [b] + (partner if mit_partner else [])]
    v = aenderungen.zuweisungen_vorschau(stand, zts, gesehen=stand.zuweisungen)
    if v.konflikte:
        raise ValueError("\n".join(v.konflikte))
    namen = ", ".join(x.name for x in [b] + (partner if mit_partner else []))
    _schritt(f"{namen}: {alt} → {z.kurz}", lambda: zp.zuweisungen_speichern(zts, "Zeitstrahl (neue Oberfläche)"))
    return f"{namen}: {alt} → {z.kurz} – danach im Belegungssystem umbuchen"


@_unter_sperre
def fest_setzen(person: str, fest: bool) -> str:
    _schritt("Planung fest" if fest else "Wieder geplant", lambda: zp.status_setzen(person, fest))
    return "Steht fest (gilt als belegt)" if fest else "Wieder als geplant geführt"


def umzug_ziele(zid: str, person: str, name: str, ab: date) -> dict[str, str]:
    stand = zp.laden()
    b = um.belegung_zu(stand, zid, person, name)
    if b is None:
        return {}
    gut, ausnahmen = um.auswahl(stand, b, ab)
    erg = {z.id: z.kurz + (" · DZ" if z.betten > 1 else "") for z in gut}
    erg.update({z.id: f"{z.kurz} · {g}" for z, g in ausnahmen})
    return erg


@_unter_sperre
def umzug_speichern(zid: str, person: str, name: str, nach: str, ab: date, grund: str = "") -> str:
    stand = zp.laden()
    b = um.belegung_zu(stand, zid, person, name)
    if b is None:
        raise ValueError("Die Belegung gibt es nicht mehr.")
    fehler, _hinweis = um.pruefen(stand, b, nach, ab)
    if fehler:
        raise ValueError(fehler)
    _schritt(f"Umzug {name}", lambda: um.speichern(stand, b, nach, ab, grund, quelle="Neue Oberfläche"))
    return f"Umzug {kurz(zid)} → {kurz(nach)} ab {ab:%d.%m.%Y} gespeichert – bitte auch in RIOS eintragen"   # 1.83


def umzug_entfernen(uid: str) -> str:
    _schritt("Umzug zurückgenommen", lambda: um.entfernen(uid, "Neue Oberfläche"))
    return "Umzug zurückgenommen"


@_unter_sperre
def umzug_fest(uid: str, fest: bool) -> str:
    _schritt("Umzug fest" if fest else "Umzug geplant", lambda: um.status_setzen(uid, fest, "Neue Oberfläche"))
    return "Umzug steht fest" if fest else "Umzug wieder geplant"


# ---------------------------------------------------------------------------------------
# Defekte Zimmer (Mängel) und FM
# ---------------------------------------------------------------------------------------

STUFEN = {3: "Nicht bewohnbar", 2: "Dringend", 1: "Leicht"}


@dataclass
class MZeile:
    zimmer: str
    kurz: str
    lage: str
    stufe: int                    # höchste Stufe der offenen Mängel
    maengel: list                 # (art, Name, Stufe, unbewohnbar, seit, notiz)
    heute: str                    # frei | belegt | …
    naechste: date | None         # nächste Anreise ins Zimmer (ab heute)


def _status_heute(stand: zp.Planstand, heute: date) -> dict[str, str]:
    return {z.id: status_anzeige(stand.lage, z.id, heute)[0] for z in stand.zimmer if z.aktiv}


def _status(stand: zp.Planstand, r, tag: date) -> str:
    """Status einer Zimmerlisten-Zeile – bei EMR-Reservierung nach den Bewohnern statt „gesperrt“."""
    if r.status == "geplant":                          # 3.9: angereist → belegt
        return status_anzeige(stand.lage, r.zimmer.id, tag)[0]
    if r.status != "gesperrt":
        return r.status
    st, _bs, emr = status_anzeige(stand.lage, r.zimmer.id, tag)
    return st if emr else r.status


def maengel_liste(stand: zp.Planstand, heute: date) -> list[MZeile]:
    status = _status_heute(stand, heute)
    erg = []
    for zid, ms in mg.offen_je_zimmer().items():
        z = stand.lage.zimmer.get(zid)
        if z is None or not z.aktiv:
            continue
        naechste = min((b.von for b in stand.lage.belegungen.get(zid, []) if b.art in ("belegt", "geplant") and b.von >= heute),
                       default=None)
        erg.append(MZeile(zid, z.kurz, zp.flur_text(z), mg.stufe(ms),
                          [(m.art, mg.NAMEN.get(m.art, m.art), m.stufe, m.unbewohnbar, m.seit, m.notiz)
                           for m in sorted(ms, key=lambda m: -m.stufe)],
                          mg.ZIMMER_HEUTE.get(status.get(zid, ""), status.get(zid, "")), naechste))
    return sorted(erg, key=lambda r: (-r.stufe, r.naechste or date.max, zp._haus_sort(r.kurz.split("-")[0]), r.kurz))


def _kurz_map(stand: zp.Planstand) -> dict[str, str]:
    return {z.id: z.kurz for z in stand.zimmer}


def fm_bericht_html(stand: zp.Planstand, heute: date) -> str:
    k = _kurz_map(stand)
    return mg.fm_html(mg.offen(), lambda zid: k.get(zid, kurz(zid)), _status_heute(stand, heute), heute)


def fm_mailtext(stand: zp.Planstand) -> str:
    k = _kurz_map(stand)
    return mg.fm_text(mg.offen(), lambda zid: k.get(zid, kurz(zid)))


def _auftrag(stand: zp.Planstand, zid: str, art: str, heute: date):
    """Angaben zu EINEM Mangel für FM: (Zeilen, Zimmer kurz, Mangelname, Stufentext, Stufe, nächste Anreise)."""
    z = stand.lage.zimmer.get(zid)
    zkurz = z.kurz if z is not None else kurz(zid)
    m = next((x for x in mg.offen(zid) if x.art == art), None)
    name = mg.NAMEN.get(art, art or "Mangel")
    stufe = STUFEN.get(m.stufe, "") if m is not None else ""
    zeilen: list[tuple[str, str]] = [("Zimmer", zkurz + (f" ({zp.flur_text(z)})" if z is not None else "")),
                                     ("Mangel", name)]
    if stufe:
        zeilen.append(("Dringlichkeit", stufe + (" – Zimmer ist gesperrt" if m.unbewohnbar else "")))
    if m is not None:
        zeilen.append(("Gemeldet am", f"{m.seit:%d.%m.%Y}" + (f" (seit {(heute - m.seit).days} Tagen offen)"
                                                              if (heute - m.seit).days > 1 else "")))
        if (m.notiz or "").strip():
            zeilen.append(("Beschreibung", " ".join(m.notiz.split())))
    naechste = None
    if z is not None:
        st, bs, _emr = status_anzeige(stand.lage, zid, heute)
        drin = [b for b in bs if b.art in ("belegt", "geplant")]
        heute_txt = mg.ZIMMER_HEUTE.get(st, st)
        if drin:
            heute_txt += f" bis {max(b.bis for b in drin):%d.%m.%Y} – bitte vorher kurz anmelden"
        zeilen.append(("Zimmer heute", heute_txt))
        naechste = min((b.von for b in stand.lage.belegungen.get(zid, [])
                        if b.art in ("belegt", "geplant") and b.von > heute), default=None)
        zeilen.append(("Nächste Anreise", f"{naechste:%d.%m.%Y} – bitte bis dahin erledigen" if naechste
                       else "keine geplant"))
    return zeilen, zkurz, name, stufe, (m.stufe if m is not None else 0), naechste


def fm_auftrag(stand: zp.Planstand, zid: str, art: str, heute: date, absender: str = "") -> tuple[str, str]:
    """1.55: Betreff und Text einer FM-Mail zu EINEM Mangel – alles, was FM braucht: Zimmer, Lage, Mangel,
    Dringlichkeit, gemeldet am, Beschreibung, Zimmer heute, nächste Anreise als Frist. Ohne Namen von Bewohnern."""
    zeilen, zkurz, name, stufe, _st, naechste = _auftrag(stand, zid, art, heute)
    betreff = f"FM-Auftrag: Zimmer {zkurz} – {name}" + (f" ({stufe.lower()})" if stufe else "") + \
        (f", bis {naechste:%d.%m.}" if naechste else "")
    text = ["Hallo,", "", "bitte um Erledigung folgenden Mangels:", ""]
    text += [f"{k}: {v}" for k, v in zeilen]          # ohne Einrücken – Outlook setzt Proportionalschrift
    text += ["", "Vielen Dank!", absender or ""]
    return betreff, "\n".join(text).rstrip() + "\n"


def fm_sammelauftrag(stand: zp.Planstand, eintraege: list[tuple[str, str]], heute: date,
                     absender: str = "") -> tuple[str, str]:
    """1.55: EINE Mail an FM für mehrere Mängel – je Mangel ein nummerierter Block mit allen Angaben, sortiert nach
    Dringlichkeit und Frist (nächste Anreise); oben eine Kurzübersicht. Ohne Namen von Bewohnern."""
    if not eintraege:
        raise ValueError("Keine Mängel ausgewählt.")
    if len(eintraege) == 1:
        return fm_auftrag(stand, eintraege[0][0], eintraege[0][1], heute, absender)
    teile = [_auftrag(stand, zid, art, heute) for zid, art in dict.fromkeys(eintraege)]
    teile.sort(key=lambda t: (-t[4], t[5] or date.max, t[1]))
    zimmer = list(dict.fromkeys(t[1] for t in teile))
    frist = min((t[5] for t in teile if t[5]), default=None)
    n_dr = sum(1 for t in teile if t[4] >= 2)
    betreff = f"FM-Sammelauftrag: {len(teile)} Mängel in {len(zimmer)} Zimmer{'n' if len(zimmer) != 1 else ''}" + \
        (f" ({n_dr} dringend)" if n_dr else "") + (f", erste Frist {frist:%d.%m.}" if frist else "")
    text = ["Hallo,", "", f"bitte um Erledigung folgender {len(teile)} Mängel (nach Dringlichkeit und Frist sortiert):", ""]
    text += [f"{i}. Zimmer {t[1]} – {t[2]}" + (f" ({t[3].lower()})" if t[3] else "") +
             (f", bis {t[5]:%d.%m.}" if t[5] else "") for i, t in enumerate(teile, 1)]
    for i, t in enumerate(teile, 1):
        text += ["", f"--- {i}. Zimmer {t[0][0][1]} – {t[2]} ---"] + [f"{k}: {v}" for k, v in t[0][2:]]
    text += ["", "Vielen Dank!", absender or ""]
    return betreff, "\n".join(text).rstrip() + "\n"


def fm_excel(stand: zp.Planstand, heute: date):


    k = _kurz_map(stand)
    from . import export_ziel as ez

    name, n = f"Maengel_FM_{heute:%Y-%m-%d}.xlsx", [0]

    def schreiben(p):
        n[0] = mg.fm_excel(p, mg.offen(), lambda zid: k.get(zid, kurz(zid)), _status_heute(stand, heute), heute)
    pfad = ez.speichern(name, schreiben, "FM")
    return f"FM-Liste mit {n[0]} Mängeln gespeichert{ez.hinweis(pfad, name, 'FM')}", pfad


def fm_erledigte_lesen(pfad):
    eintraege, fehler = mg.fm_erledigte_lesen(pfad)
    offen = {(m.zimmer, m.art) for m in mg.offen()}
    return [e for e in eintraege if (e[0], e[1]) in offen], fehler


def fm_erledigte_uebernehmen(eintraege: list) -> str:
    n = _schritt("FM-Liste übernommen", lambda: mg.erledigte_uebernehmen(eintraege), [mg.DATEI])
    return f"{n} Mängel als behoben übernommen"


# ---------------------------------------------------------------------------------------
# Übersicht: alle Zimmer als Kacheln je Haus und Etage
# ---------------------------------------------------------------------------------------

@dataclass
class Kachel:
    zimmer: str
    kurz: str
    nr: str
    status: str                   # frei | teilweise | belegt | geplant | gesperrt
    stufe: int                    # Mängelstufe (0 = keine)
    unbewohnbar: bool
    titel: str
    arten: frozenset = frozenset()   # Arten der offenen Mängel (für den Mangelart-Filter)
    nicht_fertig: str = ""           # frei, aber nicht bezugsfertig: Grund (Reinigung offen, dringender Mangel)
    strittig: str = ""               # eigene Planung widerspricht dem Gebäudeplan (Text) – Zimmer erst klären
    emr: bool = False                # 1.53: EMR-Zimmer (laut Gebäudeplan für EMR reserviert) – Schraffur, nicht gesperrt
    gruppe: str = ""                 # 1.66: tn | uwt | mieter | gast – Farbe der belegten Kachel


def kachel_gruppe(bs: list) -> str:
    """1.66: Personengruppe der Bewohner (für die Kachelfarbe): Mieter > UWT > Gast > Teilnehmende. Leer = niemand."""
    gr = set()
    for b in bs:
        if b.art not in ("belegt", "geplant") or not b.name:
            continue
        if (b.person or "").startswith("mv:"):
            gr.add("mieter")
            continue
        g = zp.gruppe_von(b.massnahme or "")
        gr.add({"Mieter": "mieter", "UWT": "uwt", "Gast": "gast"}.get(g, "tn"))
    return next((g for g in ("mieter", "uwt", "gast", "tn") if g in gr), "")


def _seither_bezogen(stand: zp.Planstand, zid: str, gereinigt: date, tag: date) -> bool:
    """0.89: Zog nach dem Reinigungstag jemand ein (bis ``tag``), war das Zimmer offensichtlich fertig."""
    return any(b.art == "belegt" and gereinigt < b.von <= tag for b in stand.lage.belegungen.get(zid, []))


def nicht_bezugsfertig(stand: zp.Planstand, tag: date) -> dict[str, str]:
    """Zimmer, die am ``tag`` frei sind, aber noch nicht bezugsfertig: eine Reinigung bis zu diesem Tag ist offen oder
    ein dringender Mangel (Stufe 2) ist gemeldet. Unbewohnbare Zimmer sind eigens markiert und zählen hier nicht."""
    from belegung import reinigungsliste as rl

    from .seiten_kern import OFFEN_ZURUECK, _reinigungen

    fertig = rl.erledigt()
    erg: dict[str, str] = {}
    for r in _reinigungen(stand, tag - timedelta(days=OFFEN_ZURUECK), tag):   # ältere: meist nur nicht abgehakt
        if rl.schluessel(r) not in fertig and r.tag <= tag and not _seither_bezogen(stand, r.zimmer.id, r.tag, tag):
            erg.setdefault(r.zimmer.id, f"{r.art} vom {r.tag:%d.%m.} offen – abhaken: Reinigungsliste › Offen – auch ältere")
    for zid, ms in mg.offen_je_zimmer().items():
        if mg.stufe(ms) == 2 and zid not in erg:
            erg[zid] = "dringender Mangel: " + ", ".join(mg.NAMEN.get(m.art, m.art) for m in ms if m.stufe == 2)
    return {zid: g for zid, g in erg.items() if zid not in stand.lage.unbewohnbar and zid in stand.lage.zimmer
            and stand.lage.status_am(zid, tag)[0] in ("frei", "teilweise")}


# ---- 1.53: EMR-Zimmer sind nicht gesperrt, sondern für EMR reserviert ---------------------------------------------
# Im Gebäudeplan stehen EMR-Zimmer mit einem Status wie „Reserviert … EMR“ statt „belegt“ – das Programm las das als
# Sperre (grau, „nicht nutzbar“, ohne Namen). Für die Anzeige gilt jetzt: Eine Sperre, deren Text „EMR“ enthält, ist
# eine EMR-Reservierung – das Zimmer zählt nach seinen Bewohnern (belegt/teilweise/geplant/frei), die Namen aus dem
# Gebäudeplan-Text erscheinen beim Überfahren. Echte Sperren (Renovierung u. a.) bleiben „nicht nutzbar“.

import re as _re  # noqa: E402

_EMR = _re.compile(r"\bEMR\b", _re.I)
_PERSON = _re.compile(r"^(.+?)\s*\(([^()]*)\)$")


def emr_sperre(b) -> bool:
    return b.art == "gesperrt" and bool(_EMR.search(f"{b.grund} {b.name} {b.massnahme}"))


def _emr_name(b) -> str:
    """Name aus dem Sperrtext „Status: Nachname, Vorname (Maßnahme)“ – "" wenn dort niemand steht."""
    text = (b.grund.split(":", 1)[1] if ":" in b.grund else "").strip()
    m = _PERSON.match(text)
    kandidat = (m.group(1) if m else text).strip()
    if not kandidat or _EMR.fullmatch(kandidat) or ("," not in kandidat and " " not in kandidat):
        return ""
    return kandidat


def angereist(status: str, bs: list, heute: date | None = None) -> str:
    """3.9: „geplant“ heißt nur: noch nicht im Gebäudeplan. Ist der Anreisetag aller geplanten Personen im Zimmer
    erreicht, ist das Zimmer belegt – auch wenn der neue Gebäudeplan noch fehlt (der Datenabgleich listet die Person
    weiter zum Eintragen). Rein."""
    if status != "geplant":
        return status
    heute = heute or date.today()
    geplant = [b for b in bs if b.art == "geplant"]
    return "belegt" if geplant and all(b.von <= heute for b in geplant) else status


def nicht_im_plan(bs: list, heute: date | None = None) -> list:
    """Angereiste Personen, die im Gebäudeplan noch fehlen (für den Hinweis an der Kachel). Rein."""
    heute = heute or date.today()
    return [b for b in bs if b.art == "geplant" and b.von <= heute and b.name != zp.PIVOT_NAME]


def status_anzeige(lage, zid: str, tag: date) -> tuple[str, list, bool]:
    """(Status, Belegungen, EMR-Zimmer?) – wie ``Lage.status_am``, aber EMR-Reservierungen sind keine Sperre.
    3.9: angereiste geplante Personen zählen als belegt (``angereist``)."""
    status, bs, emr = _status_anzeige(lage, zid, tag)
    return angereist(status, bs), bs, emr


def _status_anzeige(lage, zid: str, tag: date) -> tuple[str, list, bool]:
    status, bs = lage.status_am(zid, tag)
    emr = [b for b in bs if emr_sperre(b)]
    if not emr or any(b.art == "gesperrt" and b not in emr for b in bs):
        return status, bs, bool(emr)
    rest = [b for b in bs if b not in emr]
    personen = [b for b in rest if b.art in ("belegt", "geplant")]
    bekannt = {b.name for b in personen}
    for b in emr:
        if (n := _emr_name(b)) and n not in bekannt:
            neu = zp.Belegung(zid, b.von, b.bis, "belegt", n, "EMR")
            personen.append(neu)
            rest.append(neu)
            bekannt.add(n)
    betten = lage.zimmer[zid].betten
    if not personen:
        return "frei", rest, True
    if len(personen) < betten:
        return "teilweise", rest, True
    return ("geplant" if all(b.art == "geplant" for b in personen) else "belegt"), rest, True


def uebersicht(stand: zp.Planstand, tag: date) -> dict[str, dict[str, list[Kachel]]]:
    """Haus → Etage-Text → Kacheln (am Tag ``tag``)."""
    offen = mg.offen_je_zimmer()
    try:
        unfertig = nicht_bezugsfertig(stand, tag)
    except Exception:                          # noqa: BLE001 – Zusatzinfo, die Übersicht bleibt
        unfertig = {}
    erg: dict[str, dict[str, list[Kachel]]] = {}
    from . import kern

    strittig = {}
    for x in kern.strittige(stand):
        if x.von <= tag <= x.bis or tag < x.von:
            strittig.setdefault(x.geplant, f"strittig: laut Planung {x.name}, im Gebäudeplan in {kurz(x.gebucht)}")
    for z in sorted((z for z in stand.zimmer if z.aktiv), key=lambda z: (zp._haus_sort(z.haus), zp._etage_sort(z.etage), z.nummer)):
        status, bs, emr = status_anzeige(stand.lage, z.id, tag)
        ms = offen.get(z.id, [])
        namen = ", ".join(zp.anzeige_name(b.name) for b in bs if b.art in ("belegt", "geplant") and b.name != zp.PIVOT_NAME)
        titel = f"{z.kurz} · {status}" + (" · EMR-Zimmer" if emr else "") + (f" · {namen}" if namen else "") + \
            ("\nMängel: " + ", ".join(mg.NAMEN.get(m.art, m.art) for m in ms) if ms else "") + \
            ("\nAngereist, im Gebäudeplan noch nicht eingetragen: " + ", ".join(
                zp.anzeige_name(b.name) for b in nip) + " (Anreisen → Abgleich)" if (nip := nicht_im_plan(bs)) else "") + \
            (f"\nNicht bezugsfertig: {unfertig[z.id]}" if z.id in unfertig else "")
        erg.setdefault(z.haus, {}).setdefault(zp.etage_text(z.etage), []).append(
            Kachel(z.id, z.kurz, z.nr, status, mg.stufe(ms), z.id in stand.lage.unbewohnbar,
                   titel + (f"\n⚠ {strittig[z.id]} – bitte klären" if z.id in strittig else ""),
                   frozenset(m.art for m in ms), unfertig.get(z.id, ""), strittig.get(z.id, ""), emr, kachel_gruppe(bs)))
    return erg


# Kachel-Auswahl der Übersicht: mehrere Kacheln gleichzeitig. Status-Kacheln schließen sich gegenseitig aus und werden
# deshalb mit „oder“ verknüpft (frei oder geplant), Mängel/unbewohnbar sind Eigenschaften und schränken zusätzlich ein
# (frei + mit Mängeln = freie Zimmer mit Mängeln). Der Mangelart-Filter (Stufe/Art) gilt immer zusätzlich.
KACHEL_STATUS = tuple(ZUSTAENDE)                       # 0.70: die vier Zustände (schließen sich aus → „oder“)
KACHEL_EIGENSCHAFT = tuple(MARKEN)                     # Markierungen (schränken zusätzlich ein)


def kacheln(wert) -> frozenset:
    """Kachel-Auswahl vereinheitlichen – andere Seiten springen mit einem einzelnen Schlüssel („frei“) hierher; alte
    Schlüssel („gesperrt“, „unbewohnbar“) werden zu „nicht nutzbar“."""
    if not wert:
        return frozenset()
    return frozenset(_ALT.get(w, w) for w in ({wert} if isinstance(wert, str) else wert))


def mangel_passt(stufe: int, arten, filt) -> bool:
    """Mangelart-Filter wie in der Liste: Stufen (rot/orange/gelb) und Arten, beides gesetzt = beides muss passen."""
    if not filt:
        return True
    stufen = {int(t[6:]) for t in filt if t.startswith("stufe:")}
    gesucht = {t for t in filt if not t.startswith("stufe:")}
    if stufen and stufe not in stufen:
        return False
    return not gesucht or bool(("*" in gesucht and stufe) or set(arten) & gesucht)


def kachel_passt(status: str, stufe: int, unbewohnbar: bool, arten, auswahl, filt=None, unfertig: bool = False) -> bool:
    auswahl = kacheln(auswahl)
    st = auswahl & set(KACHEL_STATUS)
    ei = auswahl & set(KACHEL_EIGENSCHAFT)
    if st and zustand(status, unbewohnbar) not in st:
        return False
    if ei and not (("maengel" in ei and stufe) or ("unfertig" in ei and unfertig)):
        return False
    return mangel_passt(stufe, arten, filt)


def kachel_text(auswahl, filt=None) -> str:
    """„frei oder geplant · mit Mängeln · Mangel: Heizung defekt“ – für Überschrift, Menü und Dateiname."""
    teile = []
    st = [KACHEL_TEXT[k] for k in KACHEL_STATUS if k in auswahl]
    if st:
        teile.append(" oder ".join(st))
    ei = [KACHEL_TEXT[k] for k in KACHEL_EIGENSCHAFT if k in auswahl]
    if ei:
        teile.append(" oder ".join(ei))
    if filt:
        teile.append(zl.Filter(maengel=set(filt)).beschreibung().split(" · ", 1)[1])
    return " · ".join(teile)


# ---------------------------------------------------------------------------------------
# Drucken & Excel: Zimmer nach Filter (Liste/Karten) bzw. Kachel (Übersicht) – mit „frei ab“ / „frei bis“
# ---------------------------------------------------------------------------------------

KACHEL_TEXT = {"frei": "frei", "belegt": "belegt", "geplant": "geplant", "nicht_nutzbar": "nicht nutzbar",
               "maengel": "mit Mängeln", "unfertig": "nicht bezugsfertig"}
STATUS_TEXT = {"frei": "frei", "teilweise": "1 Bett frei", "belegt": "belegt", "geplant": "geplant", "gesperrt": "gesperrt"}


@dataclass
class DZeile:
    haus: str
    etage: str
    zimmer: str
    betten: int
    status: str                   # frei | teilweise | belegt | geplant | gesperrt (am Stichtag)
    bewohner: str                 # Namen am Stichtag ("" ohne Namen)
    belegt_bis: date | None       # Ende der aktuellen Belegung
    frei_ab: date | None          # ab wann (wieder) frei – Stichtag, wenn schon frei
    frei_bis: date | None         # letzter freier Tag vor der nächsten Belegung (None = offen)
    frei_tage: int | None         # Länge der freien Zeit (None = offen bzw. nicht frei)
    merkmale: str
    boden: str
    renoviert: str
    maengel: str
    notiz: str


def druck_zeilen(stand: zp.Planstand, tag: date, f: zl.Filter | None = None, kachel=None,
                 namen: bool = True, maengel=None) -> list[DZeile]:
    """Die Zimmer der aktuellen Auswahl mit Status am Stichtag und der freien Zeit (frei ab … bis …).
    ``kachel`` = Kachel-Auswahl der Übersicht (ein Schlüssel oder mehrere), ``maengel`` = Mangelart-Filter."""
    lage = stand.lage
    auswahl = kacheln(kachel)
    unfertig = nicht_bezugsfertig(stand, tag) if "unfertig" in auswahl else {}
    erg = []
    for r in _sortiert(stand, f or zl.Filter(nur_internat=True), tag):
        z = r.zimmer
        if (auswahl or maengel) and not kachel_passt(r.status, mg.stufe(r.maengel), z.id in lage.unbewohnbar,
                                                     {m.art for m in r.maengel}, auswahl, maengel, z.id in unfertig):
            continue
        personen = [b for b in r.belegungen if b.art in ("belegt", "geplant")]
        belegt_bis = max((b.bis for b in personen), default=None)
        if r.status in ("frei", "teilweise"):
            frei_ab = tag
        elif r.status in ("belegt", "geplant") and belegt_bis:
            frei_ab = belegt_bis + timedelta(days=max(lage.puffer, 1))
        else:
            frei_ab = None
        frei_bis = lage.frei_bis(z.id, frei_ab - timedelta(days=1)) if frei_ab else None
        if frei_ab and frei_bis and frei_bis < frei_ab:          # Folgebelegung schließt direkt an
            frei_bis = frei_ab - timedelta(days=1)
        tage = (frei_bis - frei_ab).days + 1 if frei_ab and frei_bis else None
        bewohner = ", ".join(zp.anzeige_name(b.name) for b in personen if b.name and b.name != zp.PIVOT_NAME) if namen else ""
        if r.status == "gesperrt":
            bewohner = r.heute
        erg.append(DZeile(z.haus, zp.flur_text(z).removeprefix(f"Haus {z.haus} · "), z.kurz, z.betten, r.status, bewohner, belegt_bis, frei_ab, frei_bis,
                          tage if tage is None or tage > 0 else 0, zl.merkmal_kurz(z), r.boden or "", zl.reno_text(z) or "",
                          ", ".join(sorted({mg.NAMEN.get(m.art, m.art) for m in r.maengel})), z.notiz))
    return erg


def _auswahl_text(f: zl.Filter | None, kachel, maengel=None) -> str:
    if f is None and (kachel or maengel):
        return f"alle Häuser · {kachel_text(kacheln(kachel), maengel)}"
    return f.beschreibung() if f else "alle Häuser"


def _frei_bis_text(z: DZeile) -> str:
    if z.frei_ab is None:
        return ""
    return f"{z.frei_bis:%d.%m.%Y}" if z.frei_bis else "offen"


def druck_html(zeilen: list[DZeile], tag: date, f: zl.Filter | None = None, kachel=None,
               namen: bool = True, maengel=None) -> str:
    """Zimmerliste zum Drucken: je Haus, mit Status am Stichtag und „frei ab / frei bis“."""
    from html import escape

    from belegung.drucklisten import _STIL

    n = {s: sum(1 for z in zeilen if z.status == s) for s in STATUS_TEXT}
    teile = [_STIL, "<style>th,td{padding:2px 7px;text-align:left;white-space:nowrap} td:last-child{white-space:normal}"
             " td.r{text-align:right} td.frei{color:#0a7a3e;font-weight:600} td.fb{font-weight:600}"
             " tr.gesperrt td{color:#888} h2{font-size:11.5pt;margin:12px 0 4px}</style>",
             "<h1>Zimmer</h1>",
             f"<div class='klein'>Internat Goslar · {escape(_auswahl_text(f, kachel, maengel))} · Stand {tag:%d.%m.%Y} · "
             f"{len(zeilen)} Zimmer · {n['frei'] + n['teilweise']} frei · {n['belegt']} belegt · {n['geplant']} geplant · "
             f"{n['gesperrt']} gesperrt</div>"]
    kopf = ["Zimmer", "Etage", "Status"] + (["Bewohner"] if namen else []) + ["belegt bis", "frei ab", "frei bis",
                                                                               "freie Tage", "Merkmale", "Mängel"]
    haus = None
    for z in zeilen:
        if z.haus != haus:
            if haus is not None:
                teile.append("</table>")
            haus = z.haus
            teile.append(f"<h2>Haus {escape(haus)}</h2><table><tr>" + "".join(f"<th>{k}</th>" for k in kopf) + "</tr>")
        frei = z.status in ("frei", "teilweise")
        zellen = [escape(z.zimmer), escape(z.etage), escape(STATUS_TEXT.get(z.status, z.status))] + \
            ([escape(z.bewohner)] if namen else []) + \
            [f"{z.belegt_bis:%d.%m.%Y}" if z.belegt_bis else "", f"{z.frei_ab:%d.%m.%Y}" if z.frei_ab else "",
             _frei_bis_text(z), "" if z.frei_tage is None else str(z.frei_tage), escape(z.merkmale), escape(z.maengel)]
        teile.append(f"<tr class='{z.status}'>" + "".join(
            f"<td class='{'frei' if frei and i == 2 else ''}{' r' if i == len(zellen) - 3 else ''}{' fb' if i == len(zellen) - 4 else ''}'>{c}</td>"
            for i, c in enumerate(zellen)) + "</tr>")
    if haus is not None:
        teile.append("</table>")
    teile.append("<div class='klein' style='margin-top:10px'>„frei bis“ = letzter freier Tag vor der nächsten bekannten "
                 "Belegung (offen = keine Folgebelegung bekannt). Bei belegten Zimmern: frei ab dem Tag nach dem Auszug.</div>")
    return "".join(teile)


def druck_excel(zeilen: list[DZeile], tag: date, f: zl.Filter | None = None, kachel=None,
                namen: bool = True, maengel=None):
    """Dieselbe Auswahl als Excel-Tabelle (sortier- und filterbar), mit den Spalten „frei ab“, „frei bis“, „freie Tage“."""

    from openpyxl import Workbook

    from belegung import zimmerexport

    kopf = ["Haus", "Etage", "Zimmer", "Betten", "Status"] + (["Bewohner"] if namen else []) + \
        ["belegt bis", "frei ab", "frei bis", "freie Tage", "Merkmale", "Boden", "Renoviert", "Mängel", "Notiz"]
    breiten = [7, 22, 10, 7, 12] + ([30] if namen else []) + [12, 12, 12, 10, 14, 14, 14, 26, 30]
    daten, markierung = [], {}
    for i, z in enumerate(zeilen):
        frei_bis = z.frei_bis if z.frei_bis else ("offen" if z.frei_ab else None)
        daten.append([z.haus, z.etage, z.zimmer, z.betten, STATUS_TEXT.get(z.status, z.status)] + ([z.bewohner] if namen else [])
                     + [z.belegt_bis, z.frei_ab, frei_bis, z.frei_tage, z.merkmale, z.boden, z.renoviert, z.maengel, z.notiz])
        if z.status in ("frei", "teilweise"):
            markierung[i] = "E6F4EA"
    wb = Workbook()
    ws = wb.active
    ws.title = "Zimmer"
    n_frei = sum(1 for z in zeilen if z.status in ("frei", "teilweise"))
    zimmerexport._tabelle(ws, f"Zimmer am {tag:%d.%m.%Y}",
                          f"{_auswahl_text(f, kachel, maengel)} · {len(zeilen)} Zimmer · {n_frei} frei · „frei bis“ = letzter freier "
                          "Tag vor der nächsten bekannten Belegung (offen = keine bekannt)", kopf, daten, breiten, markierung)
    from . import export_ziel as ez

    teil = "_".join(k for k in KACHEL_STATUS + KACHEL_EIGENSCHAFT if k in kacheln(kachel)) or "Auswahl"
    name = f"Zimmer_{teil}{'_Maengelart' if maengel else ''}_{tag:%Y-%m-%d}{'' if namen else '_ohne_Namen'}.xlsx"
    pfad = ez.speichern(name, wb.save)                  # 1.63: belegt/gesperrt → freier Name bzw. persönlicher Ordner
    return f"Excel gespeichert: {pfad.name} ({len(zeilen)} Zimmer){ez.hinweis(pfad, name)}", pfad
