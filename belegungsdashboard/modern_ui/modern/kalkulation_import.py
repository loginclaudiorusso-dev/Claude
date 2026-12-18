"""4.26: Kostensätze der Reinigung aus der Kalkulationsmappe des Reinigungsvertrags übernehmen.

Gelesen wird nur die Struktur der Mappe (dieselbe, aus der die Gebäudereinigung ihr Raumbuch einliest) – Preise
stehen nie im Programm, sie landen nach dem Übernehmen in den Kostensätzen im gemeinsamen Datenordner:

* **Sonderleistungen Los …** (Blatt je Standort): Zeile „Internats- und Gästezimmer bei Auszug / vor Einzug“
  → Grundreinigung; „Betten beziehen“ und „Service-Zimmer“ → Zuschläge für Gästezimmer; „Wasserhygiene …“ →
  Stundensatz der Wasserhygiene. Spalte „Preis pro Ausführung“ bzw. „Stundenverrechnungssatz“.
* **Unterhaltsreinigung der Zimmer:** Durchschnitt je Zimmer und Reinigung über alle Teilnehmerzimmer (Raumgruppe
  beginnt mit „B1“) des gewählten Standorts ohne Status („keine Reinigung“ zählt nicht): Fläche ÷ LKZ × SVS.

Rein bis auf das Öffnen der Datei.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

STANDORT_NAMEN = {"GS": "Goslar", "BP": "Bad Pyrmont", "WE": "Weser-Ems"}
ZIMMER_RG = re.compile(r"^B1")
_ZEILEN = {"grund": re.compile(r"zimmer bei auszug|vor einzug", re.I),
           "betten": re.compile(r"^betten beziehen", re.I),
           "service": re.compile(r"^service-zimmer", re.I),
           "wh_stunde": re.compile(r"^wasserhygiene", re.I)}


@dataclass
class Kalkulation:
    standort: str
    grund: str = ""                 # € je Grundreinigung (Auszug / vor Einzug)
    betten: str = ""                # € Betten beziehen (Gästezimmer)
    service: str = ""               # € Service-Zimmer (Gästezimmer)
    wh_stunde: str = ""             # €/h Wasserhygiene
    uhr_satz: str = ""              # Ø € je Zimmer und Unterhaltsreinigung
    zimmer: int = 0                 # gezählte Teilnehmerzimmer
    ohne_reinigung: int = 0         # Teilnehmerzimmer mit Status (z. B. „keine Reinigung“)
    flaeche_schnitt: str = ""
    quelle: dict = field(default_factory=dict)      # {Wert: Blatt}
    fehlt: list[str] = field(default_factory=list)

    @property
    def gaeste(self) -> str:
        from .internat_reinigung import betrag_text

        if not self.grund:
            return ""
        return betrag_text(sum((Decimal(x) for x in (self.grund, self.betten, self.service) if x), Decimal(0)))


def _zahl(v) -> Decimal | None:
    if v in (None, ""):
        return None
    try:
        return Decimal(str(v).replace(",", "."))
    except InvalidOperation:
        return None


def sonderleistungen(zeilen: list[list], ziel: Kalkulation, blatt: str) -> None:
    """Zeilen eines Blatts „Sonderleistungen Los …“: Leistung in Spalte B, Preis in Spalte D. Rein."""
    from .internat_reinigung import betrag_text

    for z in zeilen:
        z = list(z) + [None] * 5
        text = " ".join(str(z[1] or "").split())
        preis = _zahl(z[3])
        if not text or preis is None:
            continue
        for k, muster in _ZEILEN.items():
            if not getattr(ziel, k) and muster.search(text):
                setattr(ziel, k, betrag_text(preis))
                ziel.quelle[k] = blatt


def unterhalt(zeilen: list[list], ziel: Kalkulation) -> tuple[Decimal, Decimal]:
    """Raumliste eines Gebäudes (Blatt „… R“): (Summe Kosten je Reinigung, Summe Fläche) der Teilnehmerzimmer;
    zählt Zimmer und Zimmer ohne Reinigung in ``ziel``. Spalten wie im Raumbuch. Rein."""
    from .gebaeudereinigung_kern import COL

    kosten, flaeche = Decimal(0), Decimal(0)
    for z in zeilen:
        z = list(z) + [None] * 20
        rg = str(z[COL["rg"] - 1] or "").strip()
        if not ZIMMER_RG.match(rg):
            continue
        if str(z[COL["status"] - 1] or "").strip():
            ziel.ohne_reinigung += 1
            continue
        f, lkz, svs = (_zahl(z[COL[k] - 1]) for k in ("flaeche", "lkz_uhr", "svs"))
        if not f or not lkz or not svs:
            continue
        ziel.zimmer += 1
        flaeche += f
        kosten += f / lkz * svs
    return kosten, flaeche


def lesen(pfad, standort: str = "GS") -> Kalkulation:
    """Mappe lesen (nichts speichern). ``standort`` bestimmt Los und Zimmer für die Unterhaltsreinigung."""
    import openpyxl

    from .internat_reinigung import betrag_text

    name = STANDORT_NAMEN.get(standort, standort)
    erg = Kalkulation(standort)
    try:
        wb = openpyxl.load_workbook(pfad, read_only=True, data_only=True)
    except Exception as exc:                           # noqa: BLE001
        raise ValueError("Die Datei lässt sich nicht als Excel-Mappe öffnen.") from exc
    try:
        sl = [n for n in wb.sheetnames if n.strip().lower().startswith("sonderleistungen los")]
        if not sl:
            raise ValueError("Kein Blatt „Sonderleistungen Los …“ gefunden – ist das die Kalkulationsmappe?")
        eigene = [n for n in sl if name.lower() in " ".join(str(c or "") for z in
                                                            wb[n].iter_rows(max_row=6, values_only=True)
                                                            for c in z).lower()]
        for blatt in eigene + [n for n in sl if n not in eigene]:      # eigener Standort zuerst
            sonderleistungen(list(wb[blatt].iter_rows(values_only=True)), erg, blatt)
        kosten, flaeche = Decimal(0), Decimal(0)
        for blatt in wb.sheetnames:
            if blatt.startswith(name) and blatt.endswith(" R"):
                k, f = unterhalt(list(wb[blatt].iter_rows(values_only=True)), erg)
                kosten, flaeche = kosten + k, flaeche + f
        if erg.zimmer:
            erg.uhr_satz = betrag_text(kosten / erg.zimmer)
            erg.flaeche_schnitt = str((flaeche / erg.zimmer).quantize(Decimal("0.01")))
            erg.quelle["uhr_satz"] = f"Raumlisten {name}"
    finally:
        wb.close()
    erg.fehlt = [t for k, t in (("grund", "Grundreinigung"), ("wh_stunde", "Wasserhygiene"),
                                ("uhr_satz", f"Teilnehmerzimmer {name}")) if not getattr(erg, k)]
    return erg


def saetze_werte(k: Kalkulation, alt: dict, minuten: int) -> dict:
    """Werte für ``reinigungskosten_kern.saetze_setzen``: Grundreinigung für Einzel- und Doppelzimmer = Preis bei
    Auszug, Gästezimmer = + Betten beziehen + Service-Zimmer; Mieter-Apartment bleibt; Wasserhygiene = Stundensatz ×
    Minuten; Unterhaltsreinigung = Ø je Zimmer. Rein."""
    gr = {**alt["grundreinigung"]["saetze"]}
    if k.grund:
        gr.update(einzel=k.grund, doppel=k.grund, gaeste=k.gaeste)
    wh = {**alt["wasserhygiene"]}
    if k.wh_stunde:
        wh.update(stundensatz=k.wh_stunde, minuten=int(minuten), preis_gaeste="")
    werte = {"grundreinigung": {"saetze": gr, "zaehlweise": alt["grundreinigung"]["zaehlweise"]}, "wasserhygiene": wh}
    if k.uhr_satz:
        werte["unterhalt"] = {"satz": k.uhr_satz}
    return werte
