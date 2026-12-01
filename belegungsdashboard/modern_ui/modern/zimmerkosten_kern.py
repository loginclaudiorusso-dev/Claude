"""1.87: Kosten je Zimmer und je Übernachtung – den Erlösen gegenübergestellt (nur das Internat). Rein, ohne NiceGUI.

Zwei Sichten auf das Gebäude:
* **Kalkulatorisch** (Kostenrechnung, Preisfindung): Wiederbeschaffungswert = was das Gebäude heute neu kosten würde
  (Bruttogrundfläche × Baukosten je m² × (1 + Baunebenkosten)). Kalkulatorische Abschreibung = Wiederbeschaffungswert
  ÷ Nutzungsdauer – sie läuft weiter, auch wenn das Gebäude in der Bilanz längst abgeschrieben ist. Dazu kalkulatorische
  Zinsen auf das durchschnittlich gebundene Kapital (halber Wiederbeschaffungswert) – „was das Geld anderswo brächte“.
* **Bilanziell** (Handels-/Steuerbilanz): Anschaffungs-/Herstellungskosten ÷ Nutzungsdauer (linear, 2 % = 50 Jahre
  bei Wohngebäuden), nur solange das Gebäude nicht voll abgeschrieben ist. AHK und Baujahr stehen in der
  Anlagenbuchhaltung – ohne Eintrag bleibt die bilanzielle Sicht leer (nichts wird erfunden).

Dazu laufende Kosten (Instandhaltung in % vom Wiederbeschaffungswert, Betriebskosten je m², Personal, Gemeinkosten-
zuschlag) und variable Kosten je belegter Nacht (Reinigung, Wäsche, Verbrauch). Fixkosten ÷ belegte Nächte (aus der
Auslastung) + variable Kosten = Kosten je Übernachtung. Erlös je Nacht (je Gruppe, z. B. UWT) − Kosten = Ergebnis.

Richtwerte (alle änderbar, als Schätzung gekennzeichnet): Baukosten 2.600 €/m² BGF (BKI „Wohnheime und Internate“,
KG 300+400, Mittelwert, mit dem Baupreisindex Wohngebäude auf 2026 hochgerechnet), Baunebenkosten 18 %, 30 m² BGF je
Einzel- und 42 m² je Doppelzimmer (inkl. Anteil Flure, Treppen, Technik, Gemeinschaftsräume), Nutzungsdauer 50 Jahre,
kalkulatorischer Zins 3 %, Instandhaltung 1,2 % p. a., Betriebskosten 30 €/m² BGF p. a.
Gespeichert je Standort in ``importe/modern_zimmerkosten.json``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date

DATEI = "importe/modern_zimmerkosten.json"

STANDARD = {
    "baukosten_m2": 2600.0,        # €/m² BGF, Neubau heute (KG 300+400)
    "nebenkosten_prozent": 18.0,   # Baunebenkosten (KG 700)
    "m2_ez": 30.0,                 # m² BGF je Einzelzimmer inkl. Anteil Verkehrs-/Gemeinschaftsflächen
    "m2_dz": 42.0,                 # m² BGF je Doppelzimmer
    "nd_kalk": 50.0,               # kalkulatorische Nutzungsdauer (Jahre)
    "zins_prozent": 3.0,           # kalkulatorischer Zins auf das halbe Kapital
    "instandhaltung_prozent": 1.2, # vom Wiederbeschaffungswert p. a.
    "betriebskosten_m2": 30.0,     # €/m² BGF p. a.: Energie, Wasser, Müll, Versicherung, Grundsteuer
    "personal_jahr": 0.0,          # € p. a.: Internatsdienst, Pforte, Hausmeister (Anteil Internat)
    "gemeinkosten_prozent": 10.0,  # Zuschlag Verwaltung auf die Kosten
    "variabel_nacht": 6.0,         # € je belegter Nacht: Reinigung anteilig, Wäsche, Verbrauch
    "nd_bil": 50.0,                # bilanzielle Nutzungsdauer (Jahre, 2 %)
    "auslastung_prozent": 0.0,     # 0 = aus den Daten (letzte 12 Monate)
    "moebel_ez": 3000.0,           # 1.88: Möbel/Ausstattung je Einzelzimmer (Wiederbeschaffung, €)
    "moebel_dz": 5000.0,           # je Doppelzimmer
    "nd_moebel": 8.0,              # Nutzungsdauer Möbel (Jahre)
}
TEXTE = {
    "baukosten_m2": ("Baukosten Neubau heute", "€/m² BGF", "Richtwert BKI Wohnheime/Internate, auf 2026 hochgerechnet"),
    "nebenkosten_prozent": ("Baunebenkosten", "%", "Planung, Gutachten, Genehmigung (KG 700)"),
    "m2_ez": ("Fläche je Einzelzimmer", "m² BGF", "inkl. Bad und Anteil Flure, Treppen, Technik, Gemeinschaft"),
    "m2_dz": ("Fläche je Doppelzimmer", "m² BGF", "wie oben"),
    "nd_kalk": ("Nutzungsdauer kalkulatorisch", "Jahre", "üblich 50–80 bei massiven Wohngebäuden"),
    "zins_prozent": ("Kalkulatorischer Zins", "%", "auf das halbe gebundene Kapital; 0 = ohne"),
    "instandhaltung_prozent": ("Instandhaltung", "% p. a.", "vom Wiederbeschaffungswert; üblich 1–1,5 %"),
    "betriebskosten_m2": ("Betriebskosten", "€/m² BGF p. a.", "Energie, Wasser, Müll, Versicherung, Grundsteuer"),
    "personal_jahr": ("Personal pauschal (zusätzlich)", "€ p. a.", "nur falls nicht über die Kostenblöcke (Stellen)"),
    "gemeinkosten_prozent": ("Gemeinkosten-Zuschlag", "%", "Verwaltung, IT, Leitung"),
    "variabel_nacht": ("Variable Kosten je Nacht", "€", "Reinigung anteilig, Wäsche, Verbrauchsmaterial"),
    "nd_bil": ("Nutzungsdauer bilanziell", "Jahre", "Wohngebäude linear 2 % = 50 Jahre"),
    "auslastung_prozent": ("Auslastung (fest)", "%", "0 = aus den Belegungsdaten der letzten 12 Monate"),
    "moebel_ez": ("Möbel/Ausstattung je Einzelzimmer", "€", "Bett, Matratze, Schrank, Schreibtisch, Stuhl, Regal …"),
    "moebel_dz": ("Möbel/Ausstattung je Doppelzimmer", "€", "wie oben, doppelt ausgestattet"),
    "nd_moebel": ("Nutzungsdauer Möbel", "Jahre", "Ausstattung von Zimmern – hier 8 Jahre"),
}


# 1.89: Kostenblöcke – „Internat“ immer, „Gesamt“ zusätzlich zuschaltbar (Controlling-Sicht).
# art: personal = Stellen (VZÄ) × Kosten je Stelle (Arbeitgeber-Brutto) · sach = € im Jahr · nacht = € je belegter Nacht
BLOECKE = [
    {"key": "internatsdienst", "name": "Internatsdienst / Betreuung", "bereich": "internat", "art": "personal",
     "menge": 0.0, "satz": 52000.0, "an": True},
    {"key": "pforte", "name": "Pforte / Nachtdienst", "bereich": "internat", "art": "personal", "menge": 0.0,
     "satz": 48000.0, "an": True},
    {"key": "haustechnik", "name": "Hausmeister / Haustechnik", "bereich": "internat", "art": "personal", "menge": 0.0,
     "satz": 50000.0, "an": True},
    {"key": "reinigung", "name": "Reinigung (eigenes Personal oder Fremdfirma)", "bereich": "internat", "art": "sach",
     "menge": 0.0, "satz": 0.0, "an": True},
    {"key": "waesche", "name": "Wäsche / Bettwäsche", "bereich": "internat", "art": "nacht", "menge": 0.0, "satz": 0.0,
     "an": True},
    {"key": "sach_internat", "name": "Sonstige Sachkosten Internat (Material, Ersatz, Schlüssel)", "bereich": "internat",
     "art": "sach", "menge": 0.0, "satz": 0.0, "an": True},
    {"key": "verpflegung", "name": "Verpflegung (Küche, Kantine)", "bereich": "gesamt", "art": "nacht", "menge": 0.0,
     "satz": 0.0, "an": False},
    {"key": "sozialdienst", "name": "Sozialdienst / Freizeit", "bereich": "gesamt", "art": "personal", "menge": 0.0,
     "satz": 55000.0, "an": False},
    {"key": "verwaltung", "name": "Verwaltung und Leitung (Anteil)", "bereich": "gesamt", "art": "personal", "menge": 0.0,
     "satz": 65000.0, "an": False},
    {"key": "it", "name": "IT, Software, Telefon", "bereich": "gesamt", "art": "sach", "menge": 0.0, "satz": 0.0,
     "an": False},
    {"key": "fahrdienst", "name": "Fahrdienst", "bereich": "gesamt", "art": "sach", "menge": 0.0, "satz": 0.0,
     "an": False},
    {"key": "sonst_gesamt", "name": "Sonstige Gemeinkosten (Anteil)", "bereich": "gesamt", "art": "sach", "menge": 0.0,
     "satz": 0.0, "an": False},
]
EINHEIT = {"personal": "Stellen (VZÄ)", "sach": "€ im Jahr", "nacht": "€ je Nacht"}
SICHTEN = {"internat": "Internat", "gesamt": "Gesamt (Controlling)"}


def bloecke_mit(gespeichert: list | None) -> list[dict]:
    """Standard-Blöcke mit gespeicherten Werten (Menge, Satz, an) – eigene Blöcke dazu."""
    gesp = {b.get("key"): b for b in (gespeichert or []) if isinstance(b, dict)}
    erg = []
    for b in BLOECKE:
        x = dict(b)
        for k in ("menge", "satz", "an", "name"):
            if k in gesp.get(b["key"], {}):
                x[k] = gesp[b["key"]][k]
        erg.append(x)
    erg += [dict(b) for k, b in gesp.items() if k not in {x["key"] for x in BLOECKE}]
    return erg


def block_betrag(b: dict) -> float:
    """€ im Jahr (personal, sach) bzw. € je Nacht (nacht)."""
    m = float(b.get("menge") or 0)
    return m * float(b.get("satz") or 0) if b.get("art") == "personal" else m


def bloecke_in_sicht(bloecke: list[dict], sicht: str) -> list[dict]:
    return [b for b in bloecke if b.get("an") and (b.get("bereich") == "internat" or sicht == "gesamt")]


@dataclass
class Haus:
    haus: str
    ez: int
    dz: int
    betten: int
    bgf: float = 0.0
    wbw: float = 0.0               # Wiederbeschaffungswert
    afa_kalk: float = 0.0
    ahk: float | None = None       # bilanziell (aus der Anlagenbuchhaltung)
    baujahr: int | None = None
    afa_bil: float | None = None   # None = unbekannt
    bil_text: str = ""
    moebel: float = 0.0            # 1.88: Wiederbeschaffungswert der Möbel/Ausstattung
    afa_moebel: float = 0.0

    @property
    def zimmer(self) -> int:
        return self.ez + self.dz


@dataclass
class Gruppe:
    name: str
    naechte: float                 # belegte Personen-Nächte (12 Monate)
    erloes: float | None           # € je Nacht (None = nicht eingetragen)
    kosten: float = 0.0            # Vollkosten je belegter Nacht
    ergebnis: float | None = None  # je Nacht
    jahr: float | None = None      # Ergebnis im Jahr
    db: float | None = None        # Deckungsbeitrag je Nacht (Erlös − variabel)
    break_even: float | None = None   # nötige Auslastung, damit Erlös die Vollkosten deckt


@dataclass
class Ergebnis:
    p: dict
    haeuser: list[Haus]
    zimmer: int
    betten: int
    bgf: float
    wbw: float
    posten: list[tuple[str, float]]   # Jahreskosten (kalkulatorisch)
    fix: float                         # Fixkosten p. a. (kalkulatorisch, mit Gemeinkosten)
    afa_bil: float | None
    auslastung: float                  # 0–1
    naechte: float                     # belegte Nächte p. a.
    kosten_zimmer: float               # Fixkosten je Zimmer p. a.
    kosten_bett_tag: float             # Fixkosten je Bett und Tag (leer oder belegt)
    kosten_nacht: float                # Vollkosten je belegter Nacht
    fix_nacht: float
    gruppen: list[Gruppe] = field(default_factory=list)
    kosten_nacht_bil: float | None = None   # mit bilanzieller statt kalkulatorischer AfA, ohne Zinsen
    moebel: float = 0.0                # 1.88: Möbel/Ausstattung (Wiederbeschaffung)
    investition: float = 0.0           # Gebäude + Möbel (Wiederbeschaffung)
    erloes_jahr: float | None = None   # Σ Erlöse aller Gruppen (nur wenn alle Gruppen einen Erlös haben)
    rueckfluss: float | None = None    # Erlöse − laufende Kosten (ohne Abschreibung und Zinsen) je Jahr
    amortisation: float | None = None  # Jahre, bis die Investition zurückverdient ist (statisch)

    @property
    def jahr_gesamt(self) -> float:
        return self.fix + self.naechte * self.p["variabel_nacht"]


def laden(standort: str = "") -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, {}) or {}
    er = d.get("erloese") or {}
    if er and not isinstance(next(iter(er.values())), dict):      # bis 1.88: nur eine Erlösliste (= Internat)
        er = {"internat": er}
    return {"p": {**STANDARD, **{k: float(v) for k, v in (d.get("p") or {}).items() if k in STANDARD}},
            "haeuser": dict(d.get("haeuser") or {}), "erloese_je_sicht": {k: dict(v) for k, v in er.items()},
            "erloese": dict(er.get(d.get("sicht") or "internat") or {}),
            "bloecke": bloecke_mit(d.get("bloecke")), "sicht": d.get("sicht") or "internat"}


def speichern(p: dict | None = None, haeuser: dict | None = None, erloese: dict | None = None,
              bloecke: list | None = None, sicht: str | None = None) -> str:
    """Annahmen, Gebäudewerte (AHK, Baujahr je Haus) und Erlöse je Gruppe speichern (ein Rückgängig-Schritt)."""
    from belegung import speicher

    from .kern import _schritt

    d = laden()
    if p is not None:
        for k, v in p.items():
            if k not in STANDARD:
                continue
            v = float(v or 0)
            if v < 0:
                raise ValueError(f"„{TEXTE[k][0]}“ darf nicht negativ sein.")
            d["p"][k] = v
        if d["p"]["nd_kalk"] <= 0 or d["p"]["nd_bil"] <= 0:
            raise ValueError("Die Nutzungsdauer muss größer als 0 sein.")
    if haeuser is not None:
        for h, w in haeuser.items():
            ahk = w.get("ahk")
            bj = w.get("baujahr")
            d["haeuser"][h] = {"ahk": float(ahk) if ahk not in (None, "") else None,
                               "baujahr": int(bj) if bj not in (None, "") else None}
    alt_sicht = d["sicht"]
    if sicht is not None:
        if sicht not in SICHTEN:
            raise ValueError("Unbekannte Sicht.")
        d["sicht"] = sicht
    if erloese is not None:                            # Erlöse gelten für die Sicht, in der sie eingetragen wurden
        d["erloese_je_sicht"][alt_sicht] = {g: float(v) for g, v in erloese.items() if v not in (None, "")}
    if bloecke is not None:
        for b in bloecke:
            if float(b.get("menge") or 0) < 0 or float(b.get("satz") or 0) < 0:
                raise ValueError(f"„{b.get('name')}“: keine negativen Werte.")
        d["bloecke"] = [{k: b.get(k) for k in ("key", "name", "bereich", "art", "menge", "satz", "an")} for b in bloecke]
    roh = {"p": d["p"], "haeuser": d["haeuser"], "erloese": d["erloese_je_sicht"], "bloecke": d["bloecke"],
           "sicht": d["sicht"]}
    _schritt("Kosten je Zimmer: Annahmen", lambda: speicher.schreiben(DATEI, roh), [DATEI])
    return "Annahmen gespeichert"


def haeuser_aus(zimmer) -> dict[str, tuple[int, int, int]]:
    """Je Haus (Einzelzimmer, Doppelzimmer, Betten) aus den aktiven Zimmern der Stammdaten."""
    erg: dict[str, list[int]] = {}
    for z in zimmer:
        if not getattr(z, "aktiv", True):
            continue
        b = max(int(getattr(z, "betten", 1) or 1), 1)
        e = erg.setdefault(str(z.haus), [0, 0, 0])
        e[0 if b == 1 else 1] += 1
        e[2] += b
    return {h: tuple(v) for h, v in sorted(erg.items())}


def rechnen(haeuser: dict[str, tuple[int, int, int]], p: dict | None = None, gebaeude: dict | None = None,
            naechte_je_gruppe: dict[str, float] | None = None, tage: int = 365, erloese: dict | None = None,
            heute: date | None = None, bloecke: list | None = None, sicht: str = "internat") -> Ergebnis:
    """Die ganze Rechnung – rein. ``naechte_je_gruppe``: belegte Personen-Nächte im Zeitraum (``tage`` Tage)."""
    p = {**STANDARD, **(p or {})}
    gebaeude = gebaeude or {}
    heute = heute or date.today()
    naechte_je_gruppe = {g: float(n) for g, n in (naechte_je_gruppe or {}).items() if n}
    hs = []
    for h, (ez, dz, betten) in haeuser.items():
        bgf = ez * p["m2_ez"] + dz * p["m2_dz"]
        wbw = bgf * p["baukosten_m2"] * (1 + p["nebenkosten_prozent"] / 100)
        x = Haus(h, ez, dz, betten, bgf, wbw, wbw / p["nd_kalk"])
        x.moebel = ez * p["moebel_ez"] + dz * p["moebel_dz"]
        x.afa_moebel = x.moebel / p["nd_moebel"] if p["nd_moebel"] > 0 else 0.0
        g = gebaeude.get(h) or {}
        x.ahk, x.baujahr = g.get("ahk"), g.get("baujahr")
        if x.ahk and x.baujahr:
            ende = x.baujahr + p["nd_bil"]
            if heute.year >= ende:
                x.afa_bil, x.bil_text = 0.0, f"seit {int(ende)} voll abgeschrieben"
            else:
                x.afa_bil, x.bil_text = x.ahk / p["nd_bil"], f"noch bis {int(ende)}"
        elif x.ahk:
            x.afa_bil, x.bil_text = x.ahk / p["nd_bil"], "Baujahr fehlt – ohne Prüfung auf Vollabschreibung"
        hs.append(x)
    zimmer = sum(x.zimmer for x in hs)
    betten = sum(x.betten for x in hs)
    bgf = sum(x.bgf for x in hs)
    wbw = sum(x.wbw for x in hs)
    afa = wbw / p["nd_kalk"]
    moebel = sum(x.moebel for x in hs)
    afa_m = sum(x.afa_moebel for x in hs)
    zins = (wbw + moebel) / 2 * p["zins_prozent"] / 100
    inst = wbw * p["instandhaltung_prozent"] / 100
    betrieb = bgf * p["betriebskosten_m2"]
    aktiv = bloecke_in_sicht(bloecke_mit(None) if bloecke is None else bloecke, sicht)
    block_fix = [(b["name"], block_betrag(b)) for b in aktiv if b.get("art") != "nacht" and block_betrag(b)]
    block_nacht = sum(block_betrag(b) for b in aktiv if b.get("art") == "nacht")
    personal = p["personal_jahr"] + sum(w for _n, w in block_fix)
    basis = afa + afa_m + zins + inst + betrieb + personal
    gemein = basis * p["gemeinkosten_prozent"] / 100
    fix = basis + gemein
    posten = [("Kalkulatorische Abschreibung Gebäude", afa), ("Abschreibung Möbel/Ausstattung", afa_m),
              ("Kalkulatorische Zinsen", zins), ("Instandhaltung", inst), ("Betriebskosten", betrieb)] \
        + block_fix + ([("Personal pauschal", p["personal_jahr"])] if p["personal_jahr"] else []) \
        + [("Gemeinkosten-Zuschlag", gemein)]
    p = {**p, "variabel_nacht": p["variabel_nacht"] + block_nacht}     # Wäsche, Verpflegung … je Nacht
    summe_naechte = sum(naechte_je_gruppe.values()) * 365 / max(tage, 1)
    if p["auslastung_prozent"] > 0:
        auslastung = min(p["auslastung_prozent"] / 100, 1.0)
        naechte = betten * 365 * auslastung
    else:
        naechte = summe_naechte
        auslastung = naechte / (betten * 365) if betten else 0.0
    fix_nacht = fix / naechte if naechte else 0.0
    kosten_nacht = fix_nacht + p["variabel_nacht"]
    afa_bil = None
    if hs and all(x.afa_bil is not None for x in hs):
        afa_bil = sum(x.afa_bil for x in hs)
    kosten_nacht_bil = None
    if afa_bil is not None and naechte:
        basis_bil = afa_bil + afa_m + inst + betrieb + personal
        kosten_nacht_bil = basis_bil * (1 + p["gemeinkosten_prozent"] / 100) / naechte + p["variabel_nacht"]
    erg = Ergebnis(p, hs, zimmer, betten, bgf, wbw, posten, fix, afa_bil, auslastung, naechte,
                   fix / zimmer if zimmer else 0.0, fix / (betten * 365) if betten else 0.0, kosten_nacht, fix_nacht,
                   kosten_nacht_bil=kosten_nacht_bil, moebel=moebel, investition=wbw + moebel)
    erloese = erloese or {}
    namen = list(dict.fromkeys(list(naechte_je_gruppe) + list(erloese)))
    for g in namen:
        n = naechte_je_gruppe.get(g, 0.0) * 365 / max(tage, 1)
        e = erloese.get(g)
        gr = Gruppe(g, n, e, kosten_nacht)
        if e is not None:
            gr.ergebnis = e - kosten_nacht
            gr.jahr = gr.ergebnis * n
            gr.db = e - p["variabel_nacht"]
            fix_bett = fix / betten if betten else 0.0
            gr.break_even = fix_bett / (365 * gr.db) if gr.db > 0 else None
        erg.gruppen.append(gr)
    # 1.88: Amortisation (statisch) – nur, wenn jede belegende Gruppe einen Erlös hat
    mit_naechten = [g for g in erg.gruppen if g.naechte > 0]
    if mit_naechten and all(g.erloes is not None for g in mit_naechten):
        erg.erloes_jahr = sum(g.erloes * g.naechte for g in mit_naechten)
        laufend = (inst + betrieb + personal) * (1 + p["gemeinkosten_prozent"] / 100) + naechte * p["variabel_nacht"]
        erg.rueckfluss = erg.erloes_jahr - laufend
        erg.amortisation = erg.investition / erg.rueckfluss if erg.rueckfluss > 0 else None
    return erg


def eur(x: float, nk: int = 0) -> str:
    """Deutsches Format: 1.234 € bzw. 12,34 €."""
    t = f"{abs(x):,.{nk}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'−' if x < 0 else ''}{t} €"


def kurz_gesagt(e: Ergebnis) -> str:
    if not e.zimmer:
        return "Keine Zimmer in den Stammdaten."
    t = (f"Ein Zimmer kostet kalkulatorisch rund {eur(e.kosten_zimmer)} im Jahr. Bei {e.auslastung * 100:.0f} % "
         f"Auslastung kostet eine belegte Nacht rund {eur(e.kosten_nacht, 2)}.")
    for g in [g for g in e.gruppen if g.erloes is not None][:4]:
        t += (f" {g.name}: {eur(g.erloes, 2)} Erlös – {'Überschuss' if g.ergebnis >= 0 else 'Unterdeckung'} "
              f"{eur(abs(g.ergebnis), 2)} je Nacht" + (f", rund {eur(abs(g.jahr))} im Jahr." if g.jahr else "."))
    if e.amortisation is not None:
        t += (f" Gebäude und Möbel (rund {eur(e.investition)}) wären bei diesen Erlösen nach rund "
              f"{e.amortisation:.0f} Jahren zurückverdient.")
    elif e.rueckfluss is not None:
        t += " Die Erlöse decken nicht einmal die laufenden Kosten – die Investition wird nie zurückverdient."
    return t


def als_dict(e: Ergebnis) -> dict:
    return asdict(e)
