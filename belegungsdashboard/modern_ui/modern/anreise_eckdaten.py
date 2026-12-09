"""1.77: Eckdaten der nächsten Anreisen für die Erinnerung per Outlook – mit Namen, Maßnahme, Zimmer, offenen Punkten
und der Reinigungsliste (was vor den Anreisen noch gereinigt bzw. geprüft werden muss).

* ``erstellen``: je Anreisetag (heute und die folgenden Tage) die Personen – Name, Maßnahme, Zimmer, bezugsfertig oder
  was fehlt –, die Zahl je Maßnahme, was vorzubereiten ist (Hilfsmittel, Begleitung, Mängel), dazu die offenen
  Reinigungen bis zum letzten Anreisetag (dringendste zuerst).
* ``text``: Abschnitt für den Mailtext. ``html``: A4-Blatt zum Drucken. ``anhang``: als PDF (Edge, ohne Fenster) bzw.
  als HTML, wenn kein Edge da ist – im lokalen Ordner dieses PCs, ältere Anhänge werden aufgeräumt.
* Die Mail geht nur an das eigene Postfach (Tagesbriefing „E-Mail an mich“ bzw. Outlook-Termin).
Rein bis auf das Schreiben des Anhangs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from html import escape
from pathlib import Path

WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


@dataclass
class Person:
    name: str
    massnahme: str
    zimmer: str                   # kurz, „“ = noch keins
    bereit: bool
    offen: str = ""               # was fehlt (noch kein Zimmer, Reinigung offen, Konflikt …)
    vorbereiten: list[str] = field(default_factory=list)
    abreise: date | None = None


@dataclass
class AnreiseTag:
    tag: date
    personen: list[Person]

    @property
    def je_massnahme(self) -> list[tuple[str, int]]:
        z: dict[str, int] = {}
        for p in self.personen:
            z[p.massnahme or "ohne Angabe"] = z.get(p.massnahme or "ohne Angabe", 0) + 1
        return sorted(z.items(), key=lambda x: (-x[1], x[0].lower()))

    @property
    def bereit(self) -> int:
        return sum(1 for p in self.personen if p.bereit)


@dataclass
class Reinigung:
    zimmer: str
    art: str
    frist: str
    danach: str
    prio_text: str
    prio: int
    notiz: str = ""


@dataclass
class Eckdaten:
    heute: date
    tage: list[AnreiseTag]
    reinigung: list[Reinigung]

    @property
    def personen(self) -> int:
        return sum(len(t.personen) for t in self.tage)


def _wann(t: date, heute: date) -> str:
    rel = {0: "heute", 1: "morgen", 2: "übermorgen"}.get((t - heute).days)
    return f"{WOCHENTAGE[t.weekday()]}, {t:%d.%m.%Y}" + (f" ({rel})" if rel else "")


def erstellen(stand, heute: date, tage: int = 1) -> Eckdaten:
    """Anreisen von heute bis ``heute + tage`` und die bis dahin offenen Reinigungen."""
    from belegung import cockpit

    from . import kern
    from . import seiten_kern as sk

    erg: list[AnreiseTag] = []
    for a in cockpit.anreisen(stand, heute, tage):
        zs = kern.zeilen_gemerkt(stand, a.tag.isoformat(), heute)
        bedarf = {b.schluessel: b for b in stand.bedarf if b.von == a.tag}
        try:
            b = kern.bereitschaft(stand, zs, a.tag)
            punkte = b.punkte
        except Exception:                          # noqa: BLE001 – Zusatz
            punkte = []
        personen = []
        for z in zs:
            bd = bedarf.get(z.schluessel)
            blocker = [t for art, n, t in punkte if art == "blocker" and n == z.name]
            vorb = [t for art, n, t in punkte if art == "vorbereiten" and n == z.name]
            personen.append(Person(z.name, (getattr(bd, "massnahme", "") or z.gruppe or "").strip(),
                                   kern.kurz(z.gespeichert) if z.gespeichert else "", not blocker,
                                   "; ".join(blocker), vorb, getattr(bd, "bis", None)))
        if personen:
            erg.append(AnreiseTag(a.tag, sorted(personen, key=lambda p: (p.massnahme.lower(), p.name.lower()))))
    bis = erg[-1].tag if erg else heute
    try:
        rs = [r for r in sk.reinigung(stand, heute - timedelta(days=14), max(bis, heute + timedelta(days=tage)), heute)
              if not r.erledigt]
    except Exception:                              # noqa: BLE001 – Zusatz
        rs = []
    rein = [Reinigung(r.zimmer, r.art, r.frist, r.danach, r.prio_text, r.prio, r.notiz)
            for r in sorted(rs, key=lambda r: (r.prio, r.zimmer))]
    return Eckdaten(heute, erg, rein)


def text(e: Eckdaten) -> str:
    """Abschnitt für den Mailtext (mit Namen)."""
    z = ["ANREISEN – ECKDATEN"]
    if not e.tage:
        z.append("• keine Anreisen in diesem Zeitraum")
    for t in e.tage:
        z.append(f"{_wann(t.tag, e.heute)}: {len(t.personen)} Person{'en' if len(t.personen) != 1 else ''}, "
                 f"{t.bereit} bezugsfertig")
        z.append("  je Maßnahme: " + ", ".join(f"{m} {n}" for m, n in t.je_massnahme))
        for p in t.personen:
            zeile = f"  • {p.name} – {p.massnahme or 'ohne Angabe'} – Zimmer {p.zimmer or 'noch keins'}"
            if p.offen:
                zeile += f" – OFFEN: {p.offen}"
            z.append(zeile)
            z += [f"      vorbereiten: {v}" for v in p.vorbereiten]
    z.append("")
    z.append(f"REINIGUNG / PRÜFEN ({len(e.reinigung)} offen)")
    if not e.reinigung:
        z.append("• nichts offen")
    for r in e.reinigung[:25]:
        z.append(f"• {r.zimmer} – {r.art} – {r.prio_text}" + (f" – danach: {r.danach}" if r.danach else "")
                 + (f" – {r.notiz}" if r.notiz else ""))
    if len(e.reinigung) > 25:
        z.append(f"• … und {len(e.reinigung) - 25} weitere (siehe Anhang)")
    return "\n".join(z)


def _zeile(p: Person) -> str:
    stand = "bezugsfertig" if p.bereit else escape(p.offen)
    stand += "".join(f"<div class='v'>vorbereiten: {escape(v)}</div>" for v in p.vorbereiten)
    return (f"<tr class='{'' if p.bereit else 'offen'}'><td>{escape(p.name)}</td><td>{escape(p.massnahme)}</td>"
            f"<td>{escape(p.zimmer or 'noch keins')}</td><td>{stand}</td>"
            f"<td>{f'{p.abreise:%d.%m.%y}' if p.abreise else '–'}</td></tr>")


def html(e: Eckdaten, standort: str = "") -> str:
    """A4-Blatt: je Anreisetag eine Tabelle, darunter die Reinigungsliste."""
    teile = []
    for t in e.tage:
        zeilen = "".join(_zeile(p) for p in t.personen)
        teile.append(
            f"<h2>{escape(_wann(t.tag, e.heute))} · {len(t.personen)} Anreise{'n' if len(t.personen) != 1 else ''} · "
            f"{t.bereit} bezugsfertig</h2>"
            f"<div class='m'>{' · '.join(f'{escape(m)}: <b>{n}</b>' for m, n in t.je_massnahme)}</div>"
            "<table><tr><th>Name</th><th>Maßnahme</th><th>Zimmer</th><th>Stand</th><th>Abreise</th></tr>"
            f"{zeilen}</table>")
    if not e.tage:
        teile.append("<p>Keine Anreisen in diesem Zeitraum.</p>")
    rein = "".join(f"<tr><td>{escape(r.zimmer)}</td><td>{escape(r.art)}</td><td>{escape(r.prio_text)}</td>"
                   f"<td>{escape(r.danach)}</td><td>{escape(r.notiz)}</td><td class='h'></td></tr>" for r in e.reinigung)
    teile.append(f"<h2>Reinigung / prüfen · {len(e.reinigung)} offen</h2>"
                 + ("<table><tr><th>Zimmer</th><th>Art</th><th>Dringlichkeit</th><th>Danach</th><th>Notiz</th>"
                    f"<th>erledigt</th></tr>{rein}</table>" if e.reinigung else "<p>Nichts offen.</p>"))
    return ("<!doctype html><html lang='de'><meta charset='utf-8'><title>Anreisen</title><style>"
            "@page{size:A4;margin:12mm}body{font-family:Segoe UI,Arial,sans-serif;color:#1f2a33;font-size:10pt}"
            "h1{font-size:16pt;margin:0 0 1mm}.u{color:#45525c;margin-bottom:4mm}"
            "h2{font-size:12pt;margin:6mm 0 1.5mm;border-bottom:0.4mm solid #0b6e66;padding-bottom:1mm}"
            ".m{color:#45525c;margin-bottom:2mm}table{width:100%;border-collapse:collapse}"
            "th,td{text-align:left;padding:1.6mm 2mm;border-bottom:0.2mm solid #ccc;vertical-align:top}"
            "th{font-size:8pt;color:#45525c;text-transform:uppercase}tr.offen td{background:#fff4e5}"
            ".v{color:#0b6e66;font-size:9pt}td.h{width:14mm;border:0.3mm solid #999}"
            f"</style><body><h1>Anreisen und Reinigung</h1><div class='u'>{escape(standort)} · Stand "
            f"{e.heute:%d.%m.%Y}</div>" + "".join(teile) + "</body></html>")


def anhang(e: Eckdaten, standort: str = "", ordner: Path | None = None) -> Path:
    """PDF (bzw. HTML ohne Edge) im lokalen Ordner dieses PCs – ältere Anhänge (über 7 Tage) werden gelöscht."""
    import time

    from . import mieter_kern
    from .netz_kern import lokal_ordner

    ordner = ordner or (lokal_ordner() / "briefing")
    ordner.mkdir(parents=True, exist_ok=True)
    for alt in ordner.glob("Anreisen_*"):
        try:
            if time.time() - alt.stat().st_mtime > 7 * 86400:
                alt.unlink()
        except OSError:
            pass
    h = html(e, standort)
    pdf = mieter_kern.html_als_pdf(h)
    ziel = ordner / f"Anreisen_{e.heute:%Y-%m-%d}.{'pdf' if pdf else 'html'}"
    if pdf:
        ziel.write_bytes(pdf)
    else:
        ziel.write_text(h, encoding="utf-8")
    return ziel
