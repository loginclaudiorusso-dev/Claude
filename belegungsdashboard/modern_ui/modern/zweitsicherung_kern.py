"""4.29: Zweite Sicherung an einem anderen Ort – einmal am Tag der ganze Datenordner als geprüfte ZIP-Datei.

Die Tagessicherung (``netz_kern.tagessicherung``) liegt im Datenordner selbst und enthält nur die JSON-Dateien. Fällt
das Laufwerk aus, ist beides weg. Hier kommt alles aus dem Datenordner (Arbeitsdaten aller Standorte, Akten, Verträge,
Listen, Vorlagen; ohne ``Sicherungen``) in einen frei gewählten Ordner auf einem anderen Laufwerk.

* Ein PC macht es (Vermerk unter der Schreibsperre); erreicht er den Ordner nicht, versucht es der nächste.
* Erst lokal packen, dann kopieren, dort zurücklesen und prüfen, dann umbenennen – nie eine halbe Datei.
* JSON-Dateien werden unter der Schreibsperre gelesen (ein Stand), der Rest danach.
* Aufheben: die letzten ``behalten`` Tage und je Monat der erste Stand (``MONATE`` Monate). Enthält ein Stand plötzlich
  viel weniger Dateien als der vorige, wird nichts gelöscht und gewarnt.
* Bleibt die Sicherung aus, erscheint im Cockpit eine Aufgabe (Administratoren).

Einstellung und Stand: ``importe/modern_zweitsicherung.json`` im gemeinsamen Ordner. Die ZIP enthält personenbezogene
Daten – der Zielordner muss entsprechend geschützt sein.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import tempfile
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

DATEI = "importe/modern_zweitsicherung.json"
NAME = re.compile(r"^INNternat_Sicherung_(\d{4}-\d{2}-\d{2})_(\d{4})\.zip$")
TEIL = ".INNternat_Sicherung_"
BEHALTEN, MONATE = 14, 6
WARN_TAGE = 3                      # so viele Tage darf der letzte Stand alt sein (Wochenende)
LAEUFT = timedelta(hours=2)        # so lange gilt „ein anderer PC sichert gerade“
PAUSE = timedelta(minutes=30)      # nach einem Fehler auf diesem PC
AUSLASSEN = {"Sicherungen"}
_VERSUCH: dict = {"zeit": None}
log = logging.getLogger(__name__)

TEXT = """INNternat – Sicherung vom {zeit} (Version {version}, {n} Dateien)

So wird sie zurückgespielt:
1. INNternat auf allen PCs schließen.
2. Im INNternat-Ordner (dort liegen „INNternat starten.bat“ und „Programm“) den Ordner „Daten“ umbenennen, z. B. in
   „Daten_alt“. Nicht löschen!
3. Diese ZIP-Datei in den INNternat-Ordner entpacken – es entsteht ein neuer Ordner „Daten“.
4. INNternat starten und prüfen. Fehlt auch das Programm, zuerst INNternat.zip entpacken.
{fehlend}"""


# ---- Einstellung und Stand -------------------------------------------------------------------------------------------

def _pfad() -> Path:
    from . import netz_kern

    return netz_kern.basis() / DATEI


def laden() -> dict:
    """{ordner, behalten, seit, zuletzt, datei, groesse, dateien, wer, fehlend, warnung, versuch, fehler, laeuft}"""
    try:
        d = json.loads(_pfad().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _aendern(**werte) -> dict:
    from . import netz_kern
    from . import reinigung_austausch as ra

    with netz_kern.sperre(warten=30):
        d = laden() | werte
        ra._atomar(_pfad(), d)
    return d


def _zeit(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s or "")
    except (TypeError, ValueError):
        return None


def _in(p: Path, ordner: Path) -> bool:
    return p == ordner or ordner in p.parents


def ordner_pruefen(text: str) -> tuple[Path, str]:
    """(Pfad, Hinweis) – ValueError, wenn der Ordner nicht taugt. Hinweis: gleiches Laufwerk wie die Daten."""
    from . import netz_kern

    p = Path(str(text or "").strip().strip('"'))
    if not str(text or "").strip() or not p.is_absolute():
        raise ValueError("Bitte den vollständigen Ordner angeben, z. B. S:\\INNternat-Sicherung oder \\\\server\\ordner.")
    if not p.is_dir():
        raise ValueError(f"Den Ordner „{p}“ gibt es von diesem PC aus nicht – bitte zuerst anlegen.")
    basis = netz_kern.basis().resolve()
    ziel = p.resolve()
    install = basis.parent if (basis.parent / "Programm").is_dir() else basis
    if _in(ziel, install) or _in(basis, ziel):
        raise ValueError("Der Ordner gehört zum INNternat-Ordner – die zweite Sicherung muss woanders liegen.")
    try:
        fd, probe = tempfile.mkstemp(prefix=TEIL, suffix=".teil", dir=p)
        os.close(fd)
        os.unlink(probe)
    except OSError as exc:
        raise ValueError(f"In „{p}“ darf INNternat nicht schreiben ({exc.strerror or exc}).") from exc
    gleich = os.path.splitdrive(ziel)[0].lower() == os.path.splitdrive(basis)[0].lower()
    if gleich:
        try:
            gleich = ziel.stat().st_dev == basis.stat().st_dev
        except OSError:
            pass
    return p, ("Achtung: Der Ordner liegt auf demselben Laufwerk wie die Daten. Fällt es aus, ist auch diese Sicherung "
               "weg." if gleich else "")


def einstellen(ordner: str, behalten: int = BEHALTEN) -> str:
    """Nur Administratoren. Leerer Ordner = ausschalten (vorhandene Sicherungen bleiben)."""
    from .benutzer_kern import admin_pruefen

    admin_pruefen("Die zweite Sicherung einstellen")
    if not str(ordner or "").strip():
        _aendern(ordner="", fehler="", laeuft=None)
        return "Zweite Sicherung ausgeschaltet"
    if not 3 <= int(behalten or 0) <= 90:
        raise ValueError("Bitte 3 bis 90 Tage aufheben.")
    p, hinweis = ordner_pruefen(ordner)
    d = laden()
    neu = d.get("ordner") != str(p)
    werte = {"ordner": str(p), "behalten": int(behalten), "fehler": "", "laeuft": None}
    if neu:                                            # neuer Ort: dort liegt noch nichts
        werte |= {"seit": datetime.now().isoformat(timespec="seconds"), "zuletzt": "", "datei": "", "dateien": 0,
                  "groesse": 0, "fehlend": [], "warnung": "", "versuch": ""}
        _VERSUCH["zeit"] = None
    _aendern(**werte)
    return "Zweite Sicherung eingeschaltet – einmal am Tag" + (f". {hinweis}" if hinweis else "")


einstellen.ohne_rueckgaengig = True


# ---- Packen ----------------------------------------------------------------------------------------------------------

def dateien(basis: Path) -> list[Path]:
    """Alle Datendateien (relativ), ohne Sicherungen, Programmteile und Hilfsdateien."""
    from . import netz_kern

    erg = []

    def melden(exc):                                   # ein unlesbarer Ordner darf nicht still fehlen
        raise exc
    for wurzel, ordner, namen in os.walk(basis, onerror=melden):
        rel = Path(wurzel).relative_to(basis)
        ordner[:] = sorted(o for o in ordner if o not in AUSLASSEN and o not in netz_kern.PROGRAMM_ORDNER)
        erg += [rel / n for n in namen if not netz_kern.ist_programmteil(rel / n)
                and not n.startswith((".innternat_", TEIL))]
    return sorted(erg)


def _lesen(p: Path) -> bytes:
    for i in range(4):
        try:
            return p.read_bytes()
        except FileNotFoundError:
            raise
        except OSError:
            if i == 3:
                raise
            time.sleep(0.5 * (i + 1))
    raise AssertionError


def packen(basis: Path, ziel: Path, jetzt: datetime) -> tuple[int, list[str]]:
    """ZIP mit ``Daten/…`` und Anleitung schreiben. Rückgabe: (Anzahl Dateien, nicht lesbare Dateien). Eine nicht
    lesbare JSON-Datei bricht ab – ohne sie wäre die Sicherung unvollständig."""
    from . import __version__, netz_kern

    fehlend: list[str] = []
    n = 0
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        with netz_kern.sperre(warten=60):              # ein zusammengehöriger Stand der Arbeitsdaten
            alle = dateien(basis)
            kern = {}
            for rel in alle:
                if rel.suffix.lower() == ".json":
                    try:
                        kern[rel] = _lesen(basis / rel)
                    except FileNotFoundError:
                        pass
        for rel, inhalt in kern.items():
            z.writestr(zipfile.ZipInfo(f"Daten/{rel.as_posix()}", jetzt.timetuple()[:6]), inhalt, zipfile.ZIP_DEFLATED)
            n += 1
        for rel in alle:
            if rel.suffix.lower() == ".json":
                continue
            try:
                with open(basis / rel, "rb"):          # vorher probieren – sonst bliebe ein halber Eintrag in der ZIP
                    pass
                z.write(basis / rel, f"Daten/{rel.as_posix()}")
                n += 1
            except FileNotFoundError:
                continue                               # inzwischen gelöscht
            except PermissionError:
                fehlend.append(rel.as_posix())
        z.writestr("WIEDERHERSTELLEN.txt", TEXT.format(
            zeit=f"{jetzt:%d.%m.%Y %H:%M}", version=__version__, n=n,
            fehlend=("\nNicht lesbar (gerade geöffnet) und deshalb nicht enthalten:\n" + "\n".join(fehlend) + "\n")
            if fehlend else "").replace("\n", "\r\n").encode("utf-8-sig"))
    if not n:
        raise ValueError("Im Datenordner liegen keine Daten – nichts gesichert.")
    return n, fehlend


def pruefen_zip(p: Path, erwartet: int) -> None:
    """Zurücklesen: jede Datei vollständig und mit richtiger Prüfsumme, Anzahl stimmt."""
    try:
        with zipfile.ZipFile(p) as z:
            kaputt = z.testzip()
            if kaputt or sum(1 for x in z.namelist() if x.startswith("Daten/")) != erwartet:
                raise ValueError("Die Kopie ist beschädigt" + (f" ({kaputt})" if kaputt else "") + ".")
    except zipfile.BadZipFile as exc:
        raise ValueError("Die Kopie ist beschädigt.") from exc


def vorhanden(ordner: Path) -> list[Path]:
    """Sicherungen im Zielordner, neueste zuerst."""
    return sorted((p for p in ordner.iterdir() if NAME.match(p.name)), key=lambda p: p.name, reverse=True)


def zu_loeschen(namen: list[str], behalten: int, monate: int = MONATE) -> list[str]:
    """Aufheben: je Tag der neueste Stand der letzten ``behalten`` Sicherungstage und je Monat der älteste Stand der
    letzten ``monate`` Monate. Rein."""
    je_tag: dict[str, str] = {}
    je_monat: dict[str, str] = {}
    for n in sorted(x for x in namen if NAME.match(x)):
        tag = NAME.match(n)[1]
        je_tag[tag] = n
        je_monat.setdefault(tag[:7], n)
    bleibt = {je_tag[t] for t in sorted(je_tag)[-behalten:]} | {je_monat[m] for m in sorted(je_monat)[-monate:]}
    return [n for n in namen if NAME.match(n) and n not in bleibt]


def _aufraeumen(ordner: Path, behalten: int) -> None:
    for n in zu_loeschen([p.name for p in vorhanden(ordner)], behalten):
        (ordner / n).unlink(missing_ok=True)
    for p in ordner.glob(f"{TEIL}*.teil"):             # abgebrochene Kopien von früher
        if time.time() - p.stat().st_mtime > 86400:
            p.unlink(missing_ok=True)


# ---- Sichern ---------------------------------------------------------------------------------------------------------

def faellig(d: dict, jetzt: datetime) -> bool:
    """Eingeschaltet, heute noch kein Stand und kein anderer PC dabei. Rein."""
    if not d.get("ordner"):
        return False
    z, laeuft = _zeit(d.get("zuletzt")), _zeit((d.get("laeuft") or {}).get("seit"))
    if z is not None and z.date() >= jetzt.date():
        return False
    return laeuft is None or not timedelta(0) <= jetzt - laeuft < LAEUFT


def sichern(jetzt: datetime | None = None, von_hand: bool = False) -> str:
    """Jetzt sichern. Rückgabe: Text; "" = nicht dran. Fehler → ValueError (und im Stand vermerkt)."""
    from . import netz_kern

    jetzt = jetzt or datetime.now()
    with netz_kern.sperre(warten=30):                  # prüfen und vormerken in einem Schritt
        d = laden()
        if not d.get("ordner"):
            if von_hand:
                raise ValueError("Bitte zuerst einen Ordner eintragen und speichern.")
            return ""
        if not faellig(d | ({"zuletzt": ""} if von_hand else {}), jetzt):
            if von_hand:
                raise ValueError("Ein anderer PC sichert gerade – bitte später noch einmal.")
            return ""
        ich = {"wer": netz_kern.wer(), "seit": jetzt.isoformat(timespec="seconds")}
        _aendern(laeuft=ich, versuch=ich["seit"])
    ziel = Path(d["ordner"])
    lokal = teil = None
    try:
        if not ziel.is_dir():
            raise ValueError(f"Der Ordner „{ziel}“ ist von {netz_kern.wer()} aus nicht erreichbar.")
        netz_kern.lokal_ordner().mkdir(parents=True, exist_ok=True)
        fd, lokal = tempfile.mkstemp(prefix=TEIL, suffix=".teil", dir=netz_kern.lokal_ordner())
        os.close(fd)
        n, fehlend = packen(netz_kern.basis(), Path(lokal), jetzt)
        name = f"INNternat_Sicherung_{jetzt:%Y-%m-%d_%H%M}.zip"
        fd, teil = tempfile.mkstemp(prefix=TEIL, suffix=".teil", dir=ziel)
        os.close(fd)
        shutil.copyfile(lokal, teil)
        pruefen_zip(Path(teil), n)
        netz_kern.ersetzen(teil, ziel / name)
        teil = None
        vorher = int(d.get("dateien") or 0)
        warnung = (f"Der letzte Stand enthält nur {n} Dateien, der davor {vorher}. Ältere Sicherungen werden nicht "
                   "gelöscht – bitte prüfen, ob Daten fehlen.") if vorher >= 10 and n < vorher / 2 else ""
        if d.get("warnung") and not von_hand and not warnung and n < vorher * 1.5:
            warnung = d["warnung"]                     # bleibt, bis die Daten zurück sind oder jemand von Hand sichert
        if not warnung:
            try:
                _aufraeumen(ziel, int(d.get("behalten") or BEHALTEN))
            except OSError as exc:                     # die Sicherung selbst ist gut
                log.warning("Zweite Sicherung: Aufräumen: %s", exc)
        _aendern(zuletzt=jetzt.isoformat(timespec="seconds"), datei=name, groesse=(ziel / name).stat().st_size,
                 dateien=n, wer=netz_kern.wer(), fehlend=fehlend, warnung=warnung, fehler="", laeuft=None)
        return f"Zweite Sicherung gespeichert und geprüft: {n} Dateien, {groesse_text((ziel / name).stat().st_size)}" + (
            f" – {len(fehlend)} geöffnete Dateien fehlen" if fehlend else "") + (f". {warnung}" if warnung else "")
    except Exception as exc:
        text = str(exc) if isinstance(exc, ValueError) else f"{type(exc).__name__}: {exc}"
        _aendern(fehler=text, laeuft=None)
        raise ValueError(f"Zweite Sicherung nicht gespeichert: {text}") from exc
    finally:
        for p in (lokal, teil):
            if p:
                try:
                    Path(p).unlink(missing_ok=True)
                except OSError:
                    pass


sichern.ohne_rueckgaengig = True


def pruefen(jetzt: datetime | None = None) -> str:
    """Für den Takt: einmal am Tag; nach einem Fehler auf diesem PC erst nach einer Pause wieder."""
    jetzt = jetzt or datetime.now()
    if _VERSUCH["zeit"] and jetzt - _VERSUCH["zeit"] < PAUSE or not faellig(laden(), jetzt):
        return ""
    _VERSUCH["zeit"] = jetzt
    text = sichern(jetzt)
    _VERSUCH["zeit"] = None
    return text


# ---- Anzeige ---------------------------------------------------------------------------------------------------------

def groesse_text(b) -> str:
    mb = float(b or 0) / 1_000_000
    return f"{mb:.1f} MB".replace(".", ",") if mb < 1000 else f"{mb / 1000:.1f} GB".replace(".", ",")


def problem(d: dict, jetzt: datetime) -> str:
    """Text für die Aufgabe im Cockpit; "" = in Ordnung oder ausgeschaltet. Kurze Aussetzer (Wochenende, ein PC ohne
    das Laufwerk) melden nichts. Rein."""
    if not d.get("ordner"):
        return ""
    if d.get("warnung"):
        return d["warnung"]
    z, versuch = _zeit(d.get("zuletzt")), _zeit(d.get("versuch"))
    bezug = z or _zeit(d.get("seit"))
    if bezug is None or (jetzt.date() - bezug.date()).days <= (WARN_TAGE if z else 0):
        return ""
    if not d.get("fehler") and (versuch is None or versuch <= bezug or jetzt - versuch < PAUSE):
        return ""                                      # nach Ferien: der erste Versuch läuft gerade erst
    return (f"Letzter Stand: {z:%d.%m.%Y}." if z else "Es gibt noch keinen Stand.") + (
        f" {d['fehler']}" if d.get("fehler") else " Die Sicherung wurde begonnen, aber nicht fertig.")


def stand_text(d: dict) -> str:
    if not d.get("ordner"):
        return "Noch nicht eingerichtet – fällt das Laufwerk mit den Daten aus, sind auch die Sicherungen weg."
    z = _zeit(d.get("zuletzt"))
    if z is None:
        return "Eingerichtet, noch kein Stand – die erste Sicherung läuft in den nächsten Minuten."
    return (f"Letzter Stand: {z:%d.%m.%Y %H:%M} · {d.get('dateien', 0)} Dateien · {groesse_text(d.get('groesse'))} · "
            f"geprüft · {d.get('wer', '')}")
