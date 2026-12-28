"""5.0: Nachweis der Reinigungskosten – exakte Anzahl beauftragter Reinigungen und jeder Posten einzeln, für einen
Zeitraum aus ganzen Monaten; als Excel, CSV oder PDF.

Beträge kommen unverändert aus ``reinigungskosten_kern.aufstellung`` (Summe der Posten = Betrag der Aufstellung), die
Nummern und Stornos aus dem Auftragsbuch (``reinigung_auftraege``). Gezählt wird jede Kennung einmal: fällig und nicht
storniert/entfallen. Prognosen (künftige Tage) und Nachträge aus früheren Monaten zählen nicht als neuer Auftrag."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from html import escape

from . import reinigung_auftraege as rau
from . import reinigung_austausch as ra
from . import reinigungskosten_kern as rk

ARTEN = {"grundreinigung": "Grundreinigung", "wasserhygiene": "Wasserhygiene", "sonder": "Sonderreinigung",
         "unterhalt": "Unterhaltsreinigung Zimmer", "turnus": "Unterhaltsreinigung Liegenschaft",
         "abzuege": "Abzug / Gutschrift", "malus": "Malus"}
STATUS = {**rk.STATUS, "storniert": "storniert", "beauftragt": "beauftragt"}
ZAEHLT = ("gezaehlt", "nachtrag")
KOPF = ["Nr.", "Leistungsart", "Standort", "Zimmer / Raum", "Datum", "Auslöser", "Status", "Menge", "Einzelpreis €",
        "Betrag €", "Beschreibung"]


@dataclass
class Posten:
    nr: str
    art: str
    standort: str
    ort: str
    datum: str
    ausloeser: str
    status: str
    menge: int
    einzel: str                    # "" = kein Satz
    betrag: Decimal                # mit Vorzeichen; nur abgerechnete Posten (sonst 0)
    text: str = ""
    kennung: str = ""
    auftrag: bool = False          # zählt als beauftragte Reinigung in diesem Zeitraum


@dataclass
class Bericht:
    von: str                       # JJJJ-MM
    bis: str
    standorte: list[str]
    posten: list[Posten] = field(default_factory=list)
    hinweise: list[str] = field(default_factory=list)

    def anzahl(self, art: str) -> int:
        return sum(p.menge for p in self.posten if p.art == art and p.auftrag)

    def storniert(self, art: str) -> int:
        return sum(p.menge for p in self.posten if p.art == art and p.status in ("storniert", "entfallen"))

    def summe(self, *arten: str) -> Decimal:
        return sum((p.betrag for p in self.posten if not arten or p.art in arten), Decimal(0))

    @property
    def zeitraum(self) -> str:
        return monat_text(self.von) if self.von == self.bis else f"{monat_text(self.von)} – {monat_text(self.bis)}"

    @property
    def dateiname(self) -> str:
        return "Reinigungskosten_" + (self.von if self.von == self.bis else f"{self.von}_bis_{self.bis}")


def monat_text(m: str) -> str:
    from .reinigungskosten_ui import MONATE

    return f"{MONATE[int(m[5:7]) - 1]} {m[:4]}"


def monate(von: str, bis: str) -> list[str]:
    """Alle Monate von–bis (JJJJ-MM), höchstens 24. Rein."""
    if von > bis:
        von, bis = bis, von
    erg = [von]
    while erg[-1] < bis and len(erg) < 24:
        erg.append(rk._folgemonat(erg[-1]))
    return erg


def _ausloeser(z: rk.Zeile) -> str:
    if z.ausloeser:
        return z.ausloeser
    if z.block == "wasserhygiene":
        return "Leerstand"
    if z.block == "grundreinigung":                    # Abschlüsse vor 5.0: steht nur im Text
        teile = z.text.split(" · ")
        return teile[1] if len(teile) > 1 and "abgehakt" not in teile[1] and "bestätigt" not in teile[1] else "Auszug"
    return {"unterhalt": "bewohnte Woche", "turnus": "Vertrag (Raumbuch)", "sonder": "Ticket", "abzuege": "Reklamation",
            "malus": "freigegebener Malus"}.get(z.block, "")


def bauen(aufstellungen: list[rk.Aufstellung], buecher: dict[str, dict], standorte: list[str], heute: date,
          sonder_offen: list[dict] | None = None) -> Bericht:
    """Aus den Monatsaufstellungen und den Auftragsbüchern {Standort: Buch}. Rein."""
    b = Bericht(aufstellungen[0].monat, aufstellungen[-1].monat, list(standorte))
    im = {a.monat for a in aufstellungen}
    gezaehlt: set[str] = set()
    for a in aufstellungen:
        for z in a.zeilen:
            e = buecher.get(z.standort, {}).get(z.kennung) or {}
            # ein Nachtrag gehört zum Auftrag seines Leistungsmonats – liegt der im Zeitraum, steht er dort schon
            auftrag = (z.block in rau.KUERZEL or z.block == "sonder") and z.status not in ("entfallen", "prognose") \
                and z.datum[:7] in im and z.datum <= heute.isoformat() and z.kennung not in gezaehlt
            if auftrag:
                gezaehlt.add(z.kennung)
            betrag = rk.D(z.betrag) if z.status in ZAEHLT and z.betrag else Decimal(0)
            b.posten.append(Posten(e.get("nr") or (z.kennung if z.block in ("sonder", "abzuege", "malus") else ""), z.block,
                                   z.standort, z.ort, z.datum, _ausloeser(z), z.status, z.menge, z.satz or (
                                       z.betrag if z.block == "sonder" else ""), -betrag if z.block in rk.MINUS else betrag,
                                   z.text, z.kennung, auftrag))
        b.hinweise += [h for h in a.hinweise if h not in b.hinweise]
    da = {p.kennung for p in b.posten}
    for st in standorte:
        for kennung, e in buecher.get(st, {}).items():
            if e.get("storniert") and e["datum"][:7] in im and kennung not in da:
                b.posten.append(Posten(e["nr"], e["art"], st, e.get("zimmer_kurz") or e.get("zimmer", ""), e["datum"],
                                       e.get("ausloeser", ""), "storniert", int(e.get("menge") or 1), "", Decimal(0),
                                       f"storniert am {e['storniert'][8:10]}.{e['storniert'][5:7]}.{e['storniert'][:4]} "
                                       "(Belegung geändert)", kennung))
    for t in sonder_offen or []:                       # Tickets ohne Erledigung: Datum = Auftrag
        if t["standort"] in standorte and t.get("angelegt", "")[:7] in im and t["id"] not in da:
            st = "storniert" if t.get("storniert") else "beauftragt"
            b.posten.append(Posten(t["id"], "sonder", t["standort"], t.get("raum_text") or "", t["angelegt"][:10], "Ticket",
                                   st, 1, "", Decimal(0), (t.get("beschreibung") or "")[:90], t["id"], st == "beauftragt"))
    reihe = list(ARTEN)
    b.posten.sort(key=lambda p: (reihe.index(p.art), p.standort, p.datum, p.ort, p.kennung))
    return b


def filtern(b: Bericht, art: str = "", status: str = "", suche: str = "") -> Bericht:
    """Nur passende Posten – die Summen rechnen dann genau diese Auswahl. Rein."""
    s = suche.strip().lower()
    return Bericht(b.von, b.bis, b.standorte, [p for p in b.posten if (not art or p.art == art)
                   and (not status or p.status == status)
                   and (not s or s in f"{p.nr} {p.ort} {p.ausloeser} {p.text}".lower())], b.hinweise)


def zusammenfassung(b: Bericht) -> list[tuple[str, int | None, Decimal]]:
    """(Bezeichnung, Anzahl, Betrag) – Endbetrag zuletzt. Rein."""
    erg = [(ARTEN[a], b.anzahl(a), b.summe(a)) for a in ("grundreinigung", "wasserhygiene", "sonder", "unterhalt")]
    erg.append((ARTEN["turnus"], None, b.summe("turnus")))
    for a in rk.MINUS:
        erg.append((ARTEN[a] if a != "malus" else "Malus (freigegeben)", sum(1 for p in b.posten if p.art == a), b.summe(a)))
    return erg + [("Endbetrag netto", None, b.summe())]


def laden(von: str, bis: str, standorte: list[str], heute: date | None = None) -> Bericht:
    heute = heute or date.today()
    buecher, hinweise = {}, []
    for st in standorte:
        try:
            buecher[st] = rau.laden(st)
        except ValueError as exc:                      # Beträge gehen trotzdem
            buecher[st], hinweise = {}, [*hinweise, str(exc)]
    b = bauen([rk.aufstellung(m, standorte, heute) for m in monate(von, bis)], buecher, standorte, heute,
              (ra.lesen(ra.RUECK, ra.pruefen_rueck).daten or {}).get("sonder_offen"))
    b.hinweise += hinweise
    return b


# ---- Export ----------------------------------------------------------------------------------------------------------

def _datum(s: str) -> str:
    return f"{s[8:10]}.{s[5:7]}.{s[:4]}" if len(s) >= 10 else s


def _zeile(p: Posten) -> list:
    return [p.nr, ARTEN[p.art], p.standort, p.ort, _datum(p.datum), p.ausloeser, STATUS.get(p.status, p.status), p.menge,
            rk.D(p.einzel) if p.einzel else None, p.betrag, p.text]


def _untertitel(b: Bericht, filter_text: str) -> str:
    return f"{b.zeitraum} · {', '.join(b.standorte)}" + (f" · Filter: {filter_text}" if filter_text else "")


def excel(pfad, b: Bericht, filter_text: str = "") -> None:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Zusammenfassung"
    ws.append(["Reinigungskosten"])
    ws.append([_untertitel(b, filter_text)])
    ws.append([])
    ws.append(["Leistung", "Anzahl beauftragt", "Betrag €"])
    for t, n, betrag in zusammenfassung(b):
        ws.append([t, n, float(betrag)])
    ws["A1"].font = Font(bold=True, size=14)
    for h in b.hinweise:
        ws.append([])
        ws.append([h])
    d = wb.create_sheet("Einzelposten")
    d.append(KOPF)
    for p in b.posten:
        d.append([float(x) if isinstance(x, Decimal) else x for x in _zeile(p)])
    fett, grau = Font(bold=True), PatternFill("solid", fgColor="E3ECEB")
    for zelle in [*ws[4], *d[1]]:
        zelle.font, zelle.fill = fett, grau
    for zelle in ws[4 + len(zusammenfassung(b))]:
        zelle.font = fett
    for z in ws.iter_rows(min_row=5, max_row=4 + len(zusammenfassung(b)), min_col=3, max_col=3):
        z[0].number_format = "#,##0.00"
    for z in d.iter_rows(min_row=2, min_col=9, max_col=10):
        z[0].number_format, z[1].number_format = "#,##0.00##", "#,##0.00"
    for i, w in enumerate((18, 32, 9, 14, 11, 24, 22, 7, 13, 12, 60), 1):
        d.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width = 38, 18, 14
    ws["A2"].alignment = Alignment(wrap_text=False)
    d.freeze_panes = "A2"
    d.auto_filter.ref = d.dimensions
    wb.save(pfad)


def csv_text(b: Bericht, filter_text: str = "") -> str:
    """Zusammenfassung und Posten in einer Datei – Semikolon und Komma wie im deutschen Excel."""
    aus = io.StringIO()
    w = csv.writer(aus, delimiter=";", lineterminator="\r\n")

    def z(x):
        if isinstance(x, Decimal):
            return f"{x:f}".replace(".", ",") if x else "0,00"
        s = "" if x is None else str(x)
        return f"'{s}" if s and (s[0] in "=@" or s[0] in "+-" and not s[1:2].isdigit()) else s       # nie als Formel ausführen
    w.writerow(["Reinigungskosten", _untertitel(b, filter_text)])
    w.writerow(["Leistung", "Anzahl beauftragt", "Betrag €"])
    for r in zusammenfassung(b):
        w.writerow([z(x) for x in r])
    w.writerow([])
    w.writerow(KOPF)
    for p in b.posten:
        w.writerow([z(x) for x in _zeile(p)])
    return aus.getvalue()


def html(b: Bericht, filter_text: str = "") -> str:
    """Druckansicht (A4 quer) – wird mit dem vorhandenen Browser als PDF gespeichert."""
    from .gebaeudereinigung_kern import eur

    def einzel(p: Posten) -> str:
        return (f"{rk.D(p.einzel):f}".replace(".", ",") + " €") if p.einzel else "–"
    oben = "".join(f"<tr{' class=ende' if t.startswith('Endbetrag') else ''}><td>{escape(t)}</td>"
                   f"<td class=r>{'' if n is None else n}</td><td class=r>{eur(x)}</td></tr>" for t, n, x in zusammenfassung(b))
    zeilen = "".join(
        f"<tr><td>{escape(p.nr)}</td><td>{escape(ARTEN[p.art])}</td><td>{p.standort} {escape(p.ort)}</td>"
        f"<td>{_datum(p.datum)}</td><td>{escape(p.ausloeser)}</td><td>{escape(STATUS.get(p.status, p.status))}</td>"
        f"<td class=r>{p.menge}</td><td class=r>{einzel(p)}</td><td class=r>{eur(p.betrag)}</td></tr>" for p in b.posten)
    hinw = "".join(f"<p class=h>{escape(h)}</p>" for h in b.hinweise)
    return f"""<!doctype html><html lang=de><meta charset=utf-8><title>{b.dateiname}</title><style>
@page {{ size: A4 landscape; margin: 12mm }} body {{ font: 9.5pt/1.35 'Segoe UI', Arial, sans-serif; color: #1c2b2a }}
h1 {{ font-size: 16pt; margin: 0 }} h2 {{ font-size: 11pt; margin: 14pt 0 4pt }} .u {{ color: #52615f; margin: 2pt 0 10pt }}
table {{ border-collapse: collapse; width: 100% }} .s {{ width: 60% }} thead {{ display: table-header-group }}
th {{ text-align: left; border-bottom: 1.2pt solid #14504d; padding: 3pt 5pt; font-size: 8.5pt }} tr {{ break-inside: avoid }}
td {{ border-bottom: .5pt solid #d5dedd; padding: 2.5pt 5pt; vertical-align: top }} .r {{ text-align: right; white-space: nowrap }}
.ende td {{ font-weight: 700; border-top: 1.2pt solid #14504d }} .h {{ color: #8a4b00 }}</style>
<h1>Reinigungskosten</h1><div class=u>{escape(_untertitel(b, filter_text))} · Beträge netto · Stand {date.today():%d.%m.%Y}</div>
<table class=s><thead><tr><th>Leistung<th class=r>Anzahl beauftragt<th class=r>Betrag</thead>{oben}</table>{hinw}
<h2>Einzelposten ({len(b.posten)})</h2><table><thead><tr><th>Nr.<th>Leistungsart<th>Zimmer / Raum<th>Datum<th>Auslöser
<th>Status<th class=r>Menge<th class=r>Einzelpreis<th class=r>Betrag</thead>{zeilen}</table></html>"""


def export(b: Bericht, art: str, filter_text: str = "", pdf_fn=None):
    """„xlsx“, „csv“ oder „pdf“ in den Export-Ordner. Rückgabe (Text, Pfad). Ohne Edge/Chrome wird statt der PDF die
    Druckansicht (HTML) gespeichert – der Text sagt es."""
    from pathlib import Path

    from . import export_ziel as ez
    from . import gr_zugriff as gz

    gz.pruefen("vorgesetzt", "Reinigungskosten exportieren")
    zusatz = ""
    if art == "xlsx":
        schreiben = lambda p: excel(p, b, filter_text)                                  # noqa: E731
    elif art == "csv":
        inhalt = csv_text(b, filter_text).encode("utf-8-sig")
        schreiben = lambda p: Path(p).write_bytes(inhalt)                               # noqa: E731
    elif art == "pdf":
        if pdf_fn is None:
            from .pdf_kern import html_zu_pdf

            pdf_fn = html_zu_pdf
        text = html(b, filter_text)
        inhalt = pdf_fn(text)
        if not inhalt:
            art, inhalt, zusatz = "html", text.encode("utf-8"), " – als HTML, weil Microsoft Edge nicht gefunden wurde"
        schreiben = lambda p: Path(p).write_bytes(inhalt)                               # noqa: E731
    else:
        raise ValueError("Unbekanntes Format.")
    name = f"{b.dateiname}.{art}"
    pfad = ez.speichern(name, schreiben)
    return f"Gespeichert: {pfad.name}{zusatz}{ez.hinweis(pfad, name)}", pfad
