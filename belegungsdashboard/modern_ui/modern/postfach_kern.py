"""5.0: Wichtige E-Mails auf dem Dashboard – erkennen, filtern, mit Person, Zimmer oder Ticket verknüpfen.

Reihenfolge der Quellen: 1. klassisches Outlook an diesem PC (COM, nur lesen), 2. Ordner mit gespeicherten Mails
(``.msg``/``.eml``), 3. der letzte bekannte Stand mit Uhrzeit. Fällt eine Quelle aus, steht das da – das Dashboard
bleibt immer benutzbar. Nichts wird verschickt, verschoben oder als gelesen markiert.

**Filterregeln** (je Standort, Einstellungen): eine Mail zählt, wenn
1. der Absender auf „immer zeigen“ steht – auf „nie“ schließt sie immer aus (Vorrang),
2. sie eine Ticketnummer trägt (T-0012), 3. eine Zimmernummer des Standorts nennt, 4. eine Person nennt, die da ist oder
kommt (Vor- UND Nachname; nur der Nachname zählt allein im Betreff), 5. eines der Stichwörter enthält."""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from belegung import speicher

from . import outlook_kern as ok

log = logging.getLogger("pilot")
ANZAHL, DURCHSUCHEN, FRISCH_S = 25, 250, 120
REGELN = "postfach_regeln"
ARTEN = {"tickets": "Ticketnummern", "zimmer": "Zimmernummern", "personen": "Namen von Personen", "stichworte": "Stichwörter"}
STICHWORTE = ("Anreise", "Abreise", "Auszug", "Einzug", "Schlüssel", "Reinigung", "Reklamation", "Mangel", "defekt", "Kaution",
              "Mietvertrag", "Gästezimmer", "Unterbringung", "Umzug")
_TICKET = re.compile(r"\bT-\d{3,6}\b", re.I)
_ZWISCHEN: dict = {}


@dataclass(frozen=True)
class Bezug:
    art: str                       # ticket | zimmer | person | stichwort | absender
    text: str
    ziel: str = ""                 # Ticketnummer · Zimmer-ID · Name


@dataclass
class Roh:
    """Eine Mail aus irgendeiner Quelle. ``text`` erst bei Bedarf (über COM ist das der langsame Teil)."""
    betreff: str
    von: str
    adresse: str
    zeit: datetime
    text: Callable[[], str] = lambda: ""
    ungelesen: bool = False
    eintrag: str = ""
    ablage: str = ""
    datei: str = ""


@dataclass
class Post:
    betreff: str
    von: str
    adresse: str
    zeit: datetime
    bezuege: list[Bezug] = field(default_factory=list)
    ungelesen: bool = False
    eintrag: str = ""
    ablage: str = ""
    datei: str = ""

    @property
    def wann(self) -> str:
        return f"{self.zeit:%H:%M}" if self.zeit.date() == date.today() else f"{self.zeit:%d.%m. %H:%M}"


@dataclass
class Stand:
    mails: list[Post] = field(default_factory=list)
    zeit: datetime | None = None   # wann zuletzt gelesen
    quelle: str = ""               # outlook | ordner | "" (nichts eingerichtet)
    fehler: str = ""               # warum gerade nicht live
    alt: bool = False              # True = letzter bekannter Stand


@dataclass
class Kontext:
    zimmer: dict[str, str] = field(default_factory=dict)       # „2-101“ → Zimmer-ID
    personen: list[tuple[str, str]] = field(default_factory=list)   # (Nachname, Vorname)


# ---- Regeln ---------------------------------------------------------------------------------------------------------

def regeln() -> dict:
    d = speicher.einstellungen().get(REGELN)
    d = d if isinstance(d, dict) else {}
    w = d.get("woerter")
    return {**{k: bool(d.get(k, True)) for k in ARTEN},
            "woerter": [str(x).strip() for x in w if str(x).strip()] if isinstance(w, list) else list(STICHWORTE),
            "ordner": str(d.get("ordner") or "")}


def regeln_setzen(neu: dict) -> str:
    r = regeln()
    r.update({k: bool(neu[k]) for k in ARTEN if k in neu})
    if "woerter" in neu:
        r["woerter"] = list(dict.fromkeys(w.strip() for w in neu["woerter"] if w.strip()))[:80]
    if "ordner" in neu:
        o = str(neu["ordner"] or "").strip().strip('"')
        if o and not Path(o).is_dir():
            raise ValueError("Diesen Ordner gibt es nicht oder er ist gerade nicht erreichbar.")
        r["ordner"] = o
    speicher.einstellung_setzen(REGELN, r)
    _ZWISCHEN.clear()
    return "Regeln für wichtige E-Mails gespeichert"


def eingerichtet() -> bool:
    return bool(ok.ordner() or regeln()["ordner"])


# ---- Bezug erkennen (rein) ------------------------------------------------------------------------------------------

def _trenner(kurz: str) -> str:
    return r"[-./ ]?".join(re.escape(t) for t in re.split(r"[-./ ]", kurz) if t)


def _wort(w: str) -> str:
    return r"(?<!\w)" + re.escape(w) + r"(?!\w)"


def bezuege(betreff: str, text: str, k: Kontext, r: dict) -> list[Bezug]:
    """Worum geht es? Reihenfolge = Wichtigkeit, ohne Doppelte. Rein."""
    alles = f"{betreff}\n{(text or '')[:8000]}"
    erg: list[Bezug] = []
    if r["tickets"]:
        for m in _TICKET.finditer(alles):
            nr = "T-" + m.group(0)[2:].zfill(4)
            erg.append(Bezug("ticket", f"Ticket {nr}", nr))
    if r["zimmer"] and k.zimmer:
        muster = _zimmer_muster(tuple(sorted(k.zimmer)))
        norm = {re.sub(r"[-./ ]", "", z): z for z in k.zimmer}
        for m in muster.finditer(alles):
            z = norm.get(re.sub(r"[-./ ]", "", m.group(0)))
            if z:
                erg.append(Bezug("zimmer", f"Zimmer {z}", k.zimmer[z]))
    if r["personen"]:
        klein, kopf = alles.lower(), (betreff or "").lower()
        for nach, vor in k.personen:
            if len(nach) < 3 or nach.lower() not in klein:       # schneller Vorfilter
                continue
            voll = bool(vor) and re.search(_wort(nach.lower()), klein) and re.search(_wort(vor.lower().split()[0]), klein)
            if voll or (len(nach) >= 4 and re.search(_wort(nach.lower()), kopf)):
                name = f"{nach}, {vor}" if voll else nach
                erg.append(Bezug("person", name, name))
    if r["stichworte"] and not erg:
        for w in r["woerter"]:
            if re.search(r"(?<!\w)" + re.escape(w.lower()), alles.lower()):
                erg.append(Bezug("stichwort", w))
                break
    ganz = {b.text.split(",")[0] for b in erg if b.art == "person" and "," in b.text}     # „Muster, Mia“ schlägt „Muster“
    return [b for b in dict.fromkeys(erg) if not (b.art == "person" and b.text in ganz)][:5]


_MUSTER: dict[tuple, re.Pattern] = {}


def _zimmer_muster(kurze: tuple[str, ...]) -> re.Pattern:
    if kurze not in _MUSTER:
        _MUSTER.clear()
        _MUSTER[kurze] = re.compile(r"(?<![\w.,-])(?:" + "|".join(_trenner(z) for z in sorted(kurze, key=len, reverse=True))
                                    + r")(?![\w-]|[.,]\d)")
    return _MUSTER[kurze]


def filtern(roh: Iterator[Roh], k: Kontext, r: dict, absender: dict, anzahl: int = ANZAHL) -> list[Post]:
    """Die neuesten Mails, die nach den Regeln zählen. Eine kaputte Mail stoppt nichts."""
    erg: list[Post] = []
    for i, m in enumerate(roh):
        if i >= DURCHSUCHEN or len(erg) >= anzahl:
            break
        regel = ok._regel(m.adresse, absender)
        if regel == "nie":
            continue
        try:
            bz = bezuege(m.betreff, "", k, r)
            if not bz or bz[0].art == "stichwort" or (bz[0].art == "person" and "," not in bz[0].text):   # der Betreff verrät nicht genug → Text ansehen
                bz = bezuege(m.betreff, m.text(), k, r)
        except Exception:                                         # noqa: BLE001
            log.debug("Mail übersprungen", exc_info=True)
            continue
        if not bz and regel == "immer":
            bz = [Bezug("absender", "Absender immer zeigen")]
        if bz:
            erg.append(Post(m.betreff or "(ohne Betreff)", m.von, m.adresse, m.zeit, bz, m.ungelesen, m.eintrag, m.ablage, m.datei))
    return sorted(erg, key=lambda p: p.zeit, reverse=True)


def kontext_laden(stand=None, heute: date | None = None, tage: int = 60) -> Kontext:
    from belegung import zimmerplan as zp

    stand = stand if stand is not None else zp.laden()
    heute = heute or date.today()
    ab, bis = heute - timedelta(days=14), heute + timedelta(days=tage)
    namen = {b.name for bs in stand.lage.belegungen.values() for b in bs
             if b.art in ("belegt", "geplant") and b.name and b.name != zp.PIVOT_NAME and b.bis >= ab and b.von <= bis}
    namen |= {b.name for b in stand.bedarf if b.name and b.bis >= ab and b.von <= bis}
    personen = sorted({(n.split(",")[0].strip(), n.split(",")[1].strip() if "," in n else "") for n in namen})
    return Kontext({z.kurz: z.id for z in stand.zimmer if z.aktiv and any(c.isdigit() for c in z.kurz)}, personen)


# ---- Quellen --------------------------------------------------------------------------------------------------------

def aus_outlook(pfad: str, k: Kontext, r: dict, absender: dict) -> list[Post]:
    pythoncom, ol = ok._outlook("Outlook ist nicht geöffnet.")
    try:
        f = ok._ordner_finden(ol.GetNamespace("MAPI"), pfad)
        ablage = str(getattr(f, "StoreID", "") or "")
        items = f.Items
        items.Sort("[ReceivedTime]", True)

        def alle() -> Iterator[Roh]:
            m = items.GetFirst()
            while m is not None:
                try:
                    if getattr(m, "Class", 0) == 43:              # olMail
                        t = m.ReceivedTime
                        yield Roh(str(m.Subject or ""), str(m.SenderName or ""), ok._adresse(m),
                                  datetime(t.year, t.month, t.day, t.hour, t.minute), lambda m=m: str(m.Body or ""),
                                  bool(m.UnRead), str(getattr(m, "EntryID", "") or ""), ablage)
                except Exception:                                 # noqa: BLE001 – eine kaputte Mail stoppt nichts
                    log.debug("Mail übersprungen", exc_info=True)
                m = items.GetNext()
        return filtern(alle(), k, r, absender)
    finally:
        pythoncom.CoUninitialize()


def datei_lesen(pfad: Path) -> Roh:
    """Gespeicherte Mail (.msg oder .eml)."""
    zeit = datetime.fromtimestamp(pfad.stat().st_mtime)
    if pfad.suffix.lower() == ".msg":
        from . import msg_lesen

        d = msg_lesen.lesen(pfad)
        return Roh(d["betreff"], d["von"], d["adresse"], d["zeit"] or zeit, lambda: d["text"], datei=pfad.name)
    from email.utils import parseaddr, parsedate_to_datetime

    from belegung.mails import eml_lesen

    betreff, von, text = eml_lesen(pfad)
    name, adresse = parseaddr(von)
    try:
        from email.parser import BytesHeaderParser

        with open(pfad, "rb") as f:
            zeit = parsedate_to_datetime(BytesHeaderParser().parse(f)["Date"]).astimezone().replace(tzinfo=None)
    except (TypeError, ValueError, AttributeError):
        pass
    return Roh(betreff, name or adresse, adresse, zeit, lambda: text, datei=pfad.name)


def aus_ordner(ordner: str, k: Kontext, r: dict, absender: dict) -> list[Post]:
    o = Path(ordner)
    if not o.is_dir():
        raise ValueError("Der Mail-Ordner ist nicht erreichbar.")
    dateien = sorted((p for p in o.iterdir() if p.suffix.lower() in (".msg", ".eml")), key=lambda p: p.stat().st_mtime, reverse=True)

    def alle() -> Iterator[Roh]:
        for p in dateien[:DURCHSUCHEN]:
            try:
                yield datei_lesen(p)
            except Exception as exc:                              # noqa: BLE001
                log.warning("Mail-Datei nicht lesbar (%s)", type(exc).__name__)
    return filtern(alle(), k, r, absender)


# ---- Letzter Stand (nur auf diesem PC, ohne Mailtext) ----------------------------------------------------------------

def _merk_datei() -> Path:
    from . import standort_kern
    from .netz_kern import lokal_ordner

    return lokal_ordner() / f"postfach_{standort_kern.aktiv().kurz}.json"


def merken(s: Stand) -> None:
    try:
        p = _merk_datei()
        p.parent.mkdir(parents=True, exist_ok=True)
        d = {"zeit": s.zeit.isoformat(), "quelle": s.quelle, "mails": [asdict(m) | {"zeit": m.zeit.isoformat()} for m in s.mails]}
        neben = p.with_suffix(".neu")
        neben.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        neben.replace(p)
    except OSError:
        log.debug("Mail-Stand nicht gemerkt", exc_info=True)


def gemerkt() -> Stand | None:
    try:
        d = json.loads(_merk_datei().read_text(encoding="utf-8"))
        ms = [Post(**{**m, "zeit": datetime.fromisoformat(m["zeit"]), "bezuege": [Bezug(**b) for b in m["bezuege"]]})
              for m in d["mails"]]
        return Stand(ms, datetime.fromisoformat(d["zeit"]), d["quelle"], alt=True)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def laden(stand=None, heute: date | None = None, neu: bool = False) -> Stand:
    """Wichtige Mails – wirft nie. Bei einem Ausfall: nächste Quelle, sonst der letzte Stand mit Uhrzeit."""
    from . import rechte_kern, standort_kern

    if rechte_kern.nur_leitung():
        return Stand()
    kurz = standort_kern.aktiv().kurz
    z = _ZWISCHEN.get(kurz)
    if z and not neu and time.monotonic() - z[0] < FRISCH_S:
        return z[1]
    s = _lesen(stand, heute)
    _ZWISCHEN[kurz] = (time.monotonic(), s)
    return s


def _lesen(stand, heute) -> Stand:
    fehler: list[str] = []
    try:
        r, pfad, absender = regeln(), ok.ordner(), ok.absender_regeln()
        if not (pfad or r["ordner"]):
            return Stand()
        k = kontext_laden(stand, heute)
    except Exception:                                             # noqa: BLE001
        log.exception("Wichtige E-Mails")
        return gemerkt() or Stand(fehler="Die E-Mails konnten nicht geladen werden.")
    for quelle, lesen, ort in (("outlook", aus_outlook, pfad), ("ordner", aus_ordner, r["ordner"])):
        if not ort:
            continue
        try:
            s = Stand(lesen(ort, k, r, absender), datetime.now(), quelle, " ".join(fehler))
            merken(s)
            return s
        except ValueError as exc:
            fehler.append(str(exc))
        except Exception:                                         # noqa: BLE001 – z. B. COM-Fehler: nie bis zur Oberfläche
            log.warning("Mail-Quelle %s nicht lesbar", quelle, exc_info=True)
            fehler.append("Outlook antwortet gerade nicht." if quelle == "outlook" else "Der Mail-Ordner ist nicht lesbar.")
    s = gemerkt() or Stand()
    s.fehler = " ".join(fehler)
    return s
