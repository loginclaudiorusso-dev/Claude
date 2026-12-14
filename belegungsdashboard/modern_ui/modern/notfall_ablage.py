"""4.5: Notfallliste (Brandmeldeliste) automatisch in Ordner speichern – wöchentlich oder täglich.

Bisher wird die Notfallliste nur auf Knopfdruck erzeugt und gedruckt. Jetzt kann je PC und Standort eingestellt werden:
Ordner (einer oder mehrere, z. B. „Brandschutz“ auf dem Laufwerk und ein OneDrive-Ordner für die Rufbereitschaft),
Rhythmus (wöchentlich an einem Wochentag oder täglich) und Uhrzeit. Der 5-Minuten-Takt (``qr_ui.takt``) prüft, ob ein
Termin fällig ist – war der PC zur Uhrzeit aus, wird beim nächsten Start nachgeholt.

Gespeichert wird dieselbe Druckansicht wie beim Knopf „Notfallliste“. 4.6: als PDF („Notfallliste_<Standort>_<Datum>.pdf“),
gedruckt unsichtbar von Edge/Chrome (``pdf_kern``). Geht das nicht (kein Browser gefunden), wird wie in 4.5 die
HTML-Datei gespeichert – die Meldung sagt das. Datenschutz: Die Liste enthält Namen. Ältere Stände
werden gelöscht, es bleiben nur die letzten ``behalten`` (Standard 4; 0 = alle behalten). Gelöscht werden nur Dateien,
die genau diesem Namensmuster folgen.
"""

from __future__ import annotations

import os
import re
import tempfile
from datetime import date, datetime, time, timedelta
from pathlib import Path

EINSTELLUNG = "notfall_ablage"                      # je PC und Standort (Pfade sind je PC verschieden)
EINSTELLUNG_ZULETZT = "notfall_ablage_zuletzt"
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
RHYTHMEN = {"woche": "wöchentlich", "tag": "täglich"}
STANDARD = {"ordner": [], "rhythmus": "woche", "wochentag": 0, "uhrzeit": "07:00", "behalten": 4}
_STAND = {"fehler": ""}


def einstellung_norm(e: dict | None) -> dict:
    """Fehlende/ungültige Werte durch Standardwerte ersetzen. Rein."""
    e = dict(e) if isinstance(e, dict) else {}
    erg = dict(STANDARD)
    ordner = e.get("ordner") or []
    if isinstance(ordner, str):
        ordner = ordner.splitlines()
    erg["ordner"] = [p for p in dict.fromkeys(str(x).strip().strip('"') for x in ordner) if p]
    erg["rhythmus"] = e.get("rhythmus") if e.get("rhythmus") in RHYTHMEN else "woche"
    try:
        erg["wochentag"] = int(e.get("wochentag", 0)) % 7
    except (TypeError, ValueError):
        erg["wochentag"] = 0
    erg["uhrzeit"] = f"{_uhr(e.get('uhrzeit')):%H:%M}"
    try:
        erg["behalten"] = max(0, int(e.get("behalten", 4)))
    except (TypeError, ValueError):
        erg["behalten"] = 4
    return erg


def _uhr(text) -> time:
    m = re.fullmatch(r"\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:uhr)?\s*", str(text or ""), re.I)
    if m and int(m[1]) < 24 and int(m[2] or 0) < 60:
        return time(int(m[1]), int(m[2] or 0))
    return time(7, 0)


def letzter_termin(jetzt: datetime, e: dict) -> datetime:
    """Der jüngste planmäßige Termin, der nicht in der Zukunft liegt. Rein."""
    e = einstellung_norm(e)
    t = datetime.combine(jetzt.date(), _uhr(e["uhrzeit"]))
    if e["rhythmus"] == "tag":
        return t if t <= jetzt else t - timedelta(days=1)
    t -= timedelta(days=(jetzt.weekday() - e["wochentag"]) % 7)
    return t if t <= jetzt else t - timedelta(days=7)


def naechster_termin(jetzt: datetime, e: dict) -> datetime:
    """Der nächste Termin nach ``jetzt``. Rein."""
    e = einstellung_norm(e)
    return letzter_termin(jetzt, e) + timedelta(days=1 if e["rhythmus"] == "tag" else 7)


def faellig(jetzt: datetime, e: dict, zuletzt: datetime | None) -> bool:
    """Ist seit dem letzten Speichern ein Termin vergangen? (Auch nachholen, wenn der PC zur Uhrzeit aus war.) Rein."""
    e = einstellung_norm(e)
    if not e["ordner"]:
        return False
    return zuletzt is None or zuletzt < letzter_termin(jetzt, e)


def dateiname(kurz: str, tag: date, endung: str = "pdf") -> str:
    return f"Notfallliste_{kurz}_{tag:%Y-%m-%d}.{endung}"


def aufraeumen(ordner: Path, kurz: str, behalten: int) -> list[str]:
    """Ältere Stände löschen – nur Dateien genau nach dem Muster, die neuesten ``behalten`` bleiben (0 = alle)."""
    if behalten <= 0:
        return []
    muster = re.compile(rf"^Notfallliste_{re.escape(kurz)}_(\d{{4}}-\d{{2}}-\d{{2}})\.(?:pdf|html)$")
    alle = sorted((p for p in ordner.iterdir() if p.is_file() and muster.match(p.name)),
                  key=lambda p: (muster.match(p.name)[1], p.suffix == ".pdf"))
    weg = alle[:-behalten]
    for p in weg:
        p.unlink(missing_ok=True)
    return [p.name for p in weg]


def _atomar(ziel: Path, daten: bytes) -> None:
    fd, tmp = tempfile.mkstemp(prefix="~nf_", suffix=ziel.suffix, dir=ziel.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(daten)
        try:
            os.chmod(tmp, 0o644)                    # mkstemp legt „nur ich“ an – die Liste ist für alle im Ordner
        except OSError:
            pass
        os.replace(tmp, ziel)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def html_jetzt(jetzt: datetime) -> str:
    """Druckansicht der Notfallliste – wie der Knopf „Notfallliste“ (mit Abwesenheiten)."""
    from . import haus_kern as hk
    from . import notfall_kern as nk
    from . import planstand_merken, standort_kern

    stand = planstand_merken.laden()
    tag = jetzt.date()
    zs = nk.zeilen(stand, tag)
    ids = {z.kurz: z.id for z in stand.zimmer}
    zs = nk.abwesende_markieren(zs, hk.abw_laden(), tag, lambda k: ids.get(k, k))
    return nk.druck_html(zs, jetzt, getattr(standort_kern.aktiv(), "name", ""))


def speichern(e: dict, jetzt: datetime | None = None, html: str | None = None, kurz: str | None = None,
              pdf_fn=None) -> str:
    """In alle eingetragenen Ordner schreiben (und dort aufräumen). Text für die Meldung. ``pdf_fn``: HTML → PDF-Bytes
    oder ``None`` (Standard: ``pdf_kern.html_zu_pdf``)."""
    from . import standort_kern

    e = einstellung_norm(e)
    if not e["ordner"]:
        return ""
    jetzt = jetzt or datetime.now()
    kurz = kurz or standort_kern.aktiv().kurz
    html = html if html is not None else html_jetzt(jetzt)
    if pdf_fn is None:
        from . import pdf_kern

        pdf_fn = pdf_kern.html_zu_pdf
    pdf = pdf_fn(html)
    inhalt, endung = (pdf, "pdf") if pdf else (html.encode("utf-8"), "html")
    ok, fehler = [], []
    for o in e["ordner"]:
        p = Path(o)
        try:
            if not p.is_dir():
                raise OSError("Ordner nicht erreichbar")
            _atomar(p / dateiname(kurz, jetzt.date(), endung), inhalt)
            aufraeumen(p, kurz, e["behalten"])
            ok.append(o)
        except OSError as exc:
            fehler.append(f"{o}: {exc}")
    if fehler:
        _STAND["fehler"] = "Notfallliste nicht gespeichert – " + "; ".join(fehler)
        return _STAND["fehler"] + (f" (gespeichert in {len(ok)} weiteren Ordner{'n' if len(ok) != 1 else ''})"
                                   if ok else "")
    _STAND["fehler"] = ""
    return (f"Notfallliste gespeichert in {len(ok)} Ordner{'n' if len(ok) != 1 else ''}"
            + ("" if pdf else " – als HTML, PDF ging nicht (Microsoft Edge nicht gefunden)"))


# ---- Einstellung je PC ------------------------------------------------------------------------------------------------

def einstellung() -> dict:
    from .netz_kern import persoenlich

    return einstellung_norm(persoenlich(EINSTELLUNG, {}, je_standort=True))


def zuletzt() -> datetime | None:
    from .netz_kern import persoenlich

    try:
        return datetime.fromisoformat(persoenlich(EINSTELLUNG_ZULETZT, "", je_standort=True) or "")
    except (TypeError, ValueError):
        return None


def _zuletzt_setzen(t: datetime) -> None:
    from .netz_kern import persoenlich_setzen

    persoenlich_setzen(EINSTELLUNG_ZULETZT, t.isoformat(timespec="seconds"), je_standort=True)


def einstellen(ordner_text: str, rhythmus: str, wochentag: int, uhrzeit: str, behalten: int) -> str:
    from .netz_kern import persoenlich_setzen

    e = einstellung_norm({"ordner": ordner_text, "rhythmus": rhythmus, "wochentag": wochentag, "uhrzeit": uhrzeit,
                          "behalten": behalten})
    fehlt = [o for o in e["ordner"] if not Path(o).is_dir()]
    if fehlt:
        raise ValueError("Diesen Ordner gibt es auf diesem PC nicht: " + "; ".join(fehlt))
    persoenlich_setzen(EINSTELLUNG, e, je_standort=True)
    _STAND["fehler"] = ""
    if not e["ordner"]:
        return "Automatisches Speichern der Notfallliste ausgeschaltet"
    return f"Notfallliste wird {plan_text(e)} gespeichert"


einstellen.ohne_rueckgaengig = True                     # Einstellung je PC – kein Schritt zum Rückgängigmachen


def plan_text(e: dict) -> str:
    e = einstellung_norm(e)
    if e["rhythmus"] == "tag":
        return f"täglich um {e['uhrzeit']} Uhr"
    return f"jeden {WOCHENTAGE[e['wochentag']]} um {e['uhrzeit']} Uhr"


def jetzt_speichern(jetzt: datetime | None = None) -> str:
    jetzt = jetzt or datetime.now()
    text = speichern(einstellung(), jetzt)
    if text and (not _STAND["fehler"] or "gespeichert in" in text):    # alle Ordner weg: beim nächsten Takt nochmal
        _zuletzt_setzen(jetzt)
    return text


def pruefen(jetzt: datetime | None = None) -> str:
    """Für den Takt: speichern, wenn ein Termin fällig ist. "" = nichts zu tun."""
    jetzt = jetzt or datetime.now()
    e = einstellung()
    if not faellig(jetzt, e, zuletzt()):
        return ""
    return jetzt_speichern(jetzt)


def stand_text(jetzt: datetime | None = None) -> str:
    e = einstellung()
    if not e["ordner"]:
        return "Automatisches Speichern ist aus."
    z = zuletzt()
    teile = [f"Zuletzt gespeichert: {z:%d.%m.%Y %H:%M}" if z else "Noch nicht gespeichert",
             f"nächster Termin: {WOCHENTAGE[(n := naechster_termin(jetzt or datetime.now(), e)).weekday()][:2]} "
             f"{n:%d.%m.%Y %H:%M}"]
    if _STAND["fehler"]:
        teile.append(_STAND["fehler"])
    return " · ".join(teile)
