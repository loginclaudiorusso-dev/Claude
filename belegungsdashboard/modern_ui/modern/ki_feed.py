"""4.13: KI-Feed – Meldungen der zweckgebundenen KI (wie ein Newsfeed auf „Heute“).

Ablauf im 15-Minuten-Takt (``oberflaeche._melde_takt`` → :func:`takt`):

1. **Regeln** finden, was zu melden ist (Tagesbriefing, Auffälligkeiten aus Belegung/Gebäudeplan) und tragen es
   sofort in den Feed ein – jeder PC, auf dem INNternat läuft, unter der gemeinsamen Sperre, ohne Doppelungen.
2. Nur der **Rechen-PC** (Einstellung je PC, Ollama lokal) ergänzt offene Meldungen mit dem KI-Text
   (:func:`anreichern`). Er reserviert sie vorher, damit zwei Rechen-PCs nicht dasselbe tun; die KI-Anfrage läuft
   außerhalb der Sperre.
3. Die KI **meldet nur**. Aus dem Feed heraus wird nichts geändert: „Öffnen“ springt zur Aufgabe, „Erledigt“ und
   „Verwerfen“ blenden die Meldung aus.

Daten je Standort: ``importe/modern_ki_meldungen.json``. Sichtbar ist nur, was man auch ohne KI sehen dürfte
(Recht je Meldung). Ohne NiceGUI, damit es testbar bleibt.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timedelta

from belegung import speicher

from . import ki_aktionen as ka
from . import ki_kern as kk

log = logging.getLogger(__name__)

DATEI = f"{speicher.IMPORT_ORDNER}/modern_ki_meldungen.json"
BEHALTEN_TAGE = 14
MAX_EINTRAEGE = 300
RESERVIERT_MIN = 10                     # so lange gilt eine Reservierung eines Rechen-PCs
JE_LAUF = 2                             # KI-Anfragen je Takt (Briefing + ein Belegungs-Paket)
STATUS = {"neu": "neu", "erledigt": "erledigt", "verworfen": "verworfen"}
KI_STATUS = {"offen": "wartet auf KI", "in_arbeit": "KI rechnet", "fertig": "mit KI", "ohne": "nur Regel"}


# ---- Speicher ---------------------------------------------------------------------------------------------------------

def laden() -> list[dict]:
    try:
        d = speicher.lesen(DATEI, [])
    except (OSError, ValueError):
        return []
    return [e for e in d if isinstance(e, dict) and e.get("id")] if isinstance(d, list) else []


def _schreiben(liste: list[dict], jetzt: datetime) -> None:
    try:                                       # 4.14: so lange wie das Archiv aufbewahrt
        from . import meldungen_archiv as ma

        tage = max(BEHALTEN_TAGE, ma.einstellungen()["aufheben_tage"])
    except Exception:                          # noqa: BLE001
        tage = BEHALTEN_TAGE
    grenze = (jetzt - timedelta(days=tage)).isoformat()
    liste = [e for e in liste if e.get("zeit", "") >= grenze]
    liste.sort(key=lambda e: e.get("zeit", ""), reverse=True)
    speicher.schreiben(DATEI, liste[:MAX_EINTRAEGE])


def aenderungszeit() -> float:
    """Für die Oberfläche: hat sich der Feed geändert? (0 = keine Datei)"""
    try:
        p = speicher.pfad(DATEI)
        return p.stat().st_mtime if p.exists() else 0.0
    except OSError:
        return 0.0


def _ich() -> str:
    from . import chat_kern, netz_kern

    return chat_kern.ich_id() or f"pc:{netz_kern.rechner()}"


def neu_eintrag(schluessel: str, bereich: str, titel: str, text: str, *, jetzt: datetime, prioritaet: str = "mittel",
                recht: str = "operativ", ziel: str = "", eingabe: dict | None = None, ki: str = "offen") -> dict:
    return {"id": "ki" + uuid.uuid4().hex[:10], "schluessel": schluessel, "bereich": bereich,
            "zeit": jetzt.isoformat(timespec="seconds"), "tag": jetzt.date().isoformat(), "titel": titel[:200],
            "text": text[:1500], "prioritaet": prioritaet, "recht": recht, "ziel": ziel, "status": "neu",
            "ki": ki, "ki_text": "", "ki_schritt": "", "ki_hinweise": [], "ki_grund": "", "ki_von": "",
            "ki_seit": "", "eingabe": eingabe or {}, "gelesen": []}


def eintragen(kandidaten: list[dict], jetzt: datetime | None = None, erledigt_bereiche: dict | None = None) -> int:
    """Kandidaten (aus :func:`neu_eintrag`) übernehmen: gleicher Schlüssel → Text aktualisieren (geänderter Titel
    → KI-Text neu anfordern), verworfene bleiben verworfen. ``erledigt_bereiche`` {bereich: tag}: Meldungen dieses
    Bereichs und Tages, die nicht mehr unter den Kandidaten sind, gelten als erledigt (Aufgabe nicht mehr offen).
    ``fest`` (Tagesbriefing): einmal am Tag angelegt, danach nicht mehr verändert. Rückgabe: Anzahl neuer Meldungen."""
    from . import netz_kern

    jetzt = jetzt or datetime.now()
    neu, geaendert = 0, False
    with netz_kern.sperre():
        liste = laden()
        je = {e["schluessel"]: e for e in liste}
        for k in kandidaten:
            alt = je.get(k["schluessel"])
            if alt is None:
                liste.append(k)
                je[k["schluessel"]] = k
                neu += 1
                continue
            if alt["status"] == "verworfen" or k.get("fest"):
                continue
            if alt["titel"] != k["titel"] or alt.get("eingabe") != k.get("eingabe"):
                geaendert = True
                alt.update(titel=k["titel"], text=k["text"], eingabe=k.get("eingabe", {}), ki=k.get("ki", "offen"),
                           ki_text=k.get("ki_text", ""), ki_schritt=k.get("ki_schritt", ""),
                           ki_hinweise=k.get("ki_hinweise", []), ki_grund=k.get("ki_grund", ""), gelesen=[],
                           prioritaet=k.get("prioritaet", alt.get("prioritaet", "mittel")))
                if alt["status"] == "erledigt":
                    alt["status"] = "neu"
        schl = {k["schluessel"] for k in kandidaten}
        for praefix, tag in (erledigt_bereiche or {}).items():     # 4.17: Schlüssel-Anfang; tag None = jeder Tag
            for e in liste:
                if e["schluessel"].startswith(praefix) and (tag is None or e.get("tag") == tag) \
                        and e["schluessel"] not in schl and e["status"] == "neu":
                    e["status"] = "erledigt"
                    e["ki_grund"] = "Aufgabe ist nicht mehr offen"
                    geaendert = True
        if neu or geaendert:                 # nur bei Änderungen schreiben – sonst baut jeder PC „Heute“ neu
            _schreiben(liste, jetzt)
    return neu


# ---- Sichtbarkeit und Bedienung ---------------------------------------------------------------------------------------

def _darf(e: dict, konto=None) -> bool:
    from . import rechte_kern

    return rechte_kern.darf(e.get("recht") or None, konto)


def sichtbar(konto=None, alle: bool = False, liste: list[dict] | None = None, archiv: bool = True) -> list[dict]:
    """Meldungen, die das Konto sehen darf – neueste zuerst, „hoch“ vor dem Rest; ``alle`` zeigt auch Erledigtes.
    4.14: ``archiv`` – ohne ``alle`` auch automatisch archivierte (``meldungen_archiv``) ausblenden."""
    rang = {"hoch": 0, "mittel": 1, "niedrig": 2}
    es = [e for e in (laden() if liste is None else liste) if _darf(e, konto)
          and (alle or e.get("status") == "neu")]
    if archiv and not alle:
        from . import meldungen_archiv as ma

        try:
            heute, einst, d = date.today(), ma.einstellungen(), ma._lesen()
            es = [e for e in es if not ma.ki_eintrag(e, heute, einst, d).archiviert]
        except Exception:                             # noqa: BLE001 – Archiv ist Zusatz
            log.debug("Archiv", exc_info=True)
    es.sort(key=lambda e: (e.get("tag", ""), e["bereich"] == "briefing", -rang.get(e.get("prioritaet"), 1),
                           e.get("zeit", "")), reverse=True)
    return es


def ungelesen(konto=None, liste: list[dict] | None = None) -> int:
    ich = _ich()
    return sum(1 for e in sichtbar(konto, liste=liste) if ich not in e.get("gelesen", []))


def _aendern(mid: str, fn, jetzt: datetime | None = None) -> dict:
    from . import netz_kern

    with netz_kern.sperre():
        liste = laden()
        e = next((x for x in liste if x["id"] == mid), None)
        if e is None or not _darf(e):
            raise ValueError("Diese KI-Meldung gibt es nicht (mehr).")
        fn(e)
        _schreiben(liste, jetzt or datetime.now())
        return e


def gelesen(ids: list[str] | None = None) -> int:
    """Als gelesen merken (je Person). Ohne ``ids``: alle sichtbaren."""
    from . import netz_kern

    ich = _ich()
    n = 0
    with netz_kern.sperre():
        liste = laden()
        for e in liste:
            if (ids is None or e["id"] in ids) and _darf(e) and ich not in e.setdefault("gelesen", []):
                e["gelesen"].append(ich)
                n += 1
        if n:
            _schreiben(liste, datetime.now())
    return n


def erledigt(mid: str) -> str:
    e = _aendern(mid, lambda e: e.update(status="erledigt", archiv_am=date.today().isoformat()))
    return f"KI-Meldung „{e['titel'][:60]}“ erledigt"


def verwerfen(mid: str) -> str:
    e = _aendern(mid, lambda e: e.update(status="verworfen", archiv_am=date.today().isoformat()))
    return f"KI-Meldung „{e['titel'][:60]}“ verworfen – kommt heute nicht wieder"


def wiederherstellen(mid: str) -> str:
    _aendern(mid, lambda e: e.update(status="neu"))
    return "KI-Meldung wieder aktiv"


# Rückgängig über den Änderungsverlauf gibt es hier nicht – „Wieder aktiv“ stellt eine Meldung zurück
for _f in (erledigt, verwerfen, wiederherstellen):
    _f.ohne_rueckgaengig = True


# ---- Kandidaten (Regeln) ----------------------------------------------------------------------------------------------

def kandidaten(stand, heute: date, karten: list, jetzt: datetime) -> tuple[list[dict], dict]:
    """Was die Regeln heute melden. Rückgabe: (Kandidaten, erledigt_bereiche)."""
    erg: list[dict] = []
    erledigt_b: dict = {}
    if kk.bereich_an("briefing") and jetzt.hour >= 5:      # erst morgens – nicht mit dem Stand von Mitternacht
        try:
            d = ka.briefing_daten(stand, heute, karten)
            erg.append(neu_eintrag(f"briefing:{heute.isoformat()}", "briefing",
                                   f"Tagesbriefing {heute:%d.%m.%Y}", ka.briefing_regeltext(d), jetzt=jetzt,
                                   prioritaet="mittel", ziel="heute", eingabe=d) | {"fest": True})
        except Exception:                             # noqa: BLE001 – Briefing ist Zusatz
            log.exception("KI-Briefing: Daten")
    if kk.bereich_an("hilfsmittel"):                  # 4.17: Maßnahmeende-Hinweise (Regel, ohne KI)
        try:
            from . import ki_postfach

            erg += ki_postfach.hm_kandidaten(heute, jetzt)
            erledigt_b["hilfsmittel:"] = None
        except Exception:                             # noqa: BLE001
            log.exception("KI-Feed: Hilfsmittel")
    if kk.bereich_an("belegung"):
        erledigt_b["belegung"] = heute.isoformat()
        for k in ka.belegung_befunde(karten):
            art = k.id.split(":")[0]
            erg.append(neu_eintrag(f"belegung:{heute.isoformat()}:{k.id}", "belegung", k.titel,
                                   "Regel: " + k.titel, jetzt=jetzt, prioritaet=ka.prioritaet_regel(k.stufe),
                                   ziel=f"karte:{k.id}", eingabe={"art": art, "stufe": k.stufe}))
    return erg, erledigt_b


# ---- KI ergänzen (nur Rechen-PC) --------------------------------------------------------------------------------------

def _reservieren(bereich: str, jetzt: datetime, max_n: int) -> list[dict]:
    """Offene Meldungen eines Bereichs für diesen PC reservieren (unter der Sperre)."""
    from . import netz_kern

    alt = (jetzt - timedelta(minutes=RESERVIERT_MIN)).isoformat(timespec="seconds")
    with netz_kern.sperre():
        liste = laden()
        frei = [e for e in liste if e["bereich"] == bereich and e["status"] == "neu" and
                (e["ki"] == "offen" or (e["ki"] == "in_arbeit" and e.get("ki_seit", "") < alt))]
        frei.sort(key=lambda e: e.get("zeit", ""), reverse=True)
        frei = frei[:max_n]
        if not frei:
            return []
        for e in frei:
            e.update(ki="in_arbeit", ki_von=netz_kern.rechner(), ki_seit=jetzt.isoformat(timespec="seconds"))
        _schreiben(liste, jetzt)
        return [dict(e) for e in frei]


def _zurueckschreiben(ergebnisse: dict[str, dict], jetzt: datetime) -> None:
    """``ergebnisse`` {id: Felder}. Nur übernehmen, wenn die Meldung noch von diesem PC reserviert ist."""
    from . import netz_kern

    with netz_kern.sperre():
        liste = laden()
        for e in liste:
            f = ergebnisse.get(e["id"])
            if f is not None and e["ki"] == "in_arbeit" and e.get("ki_von") == netz_kern.rechner():
                e.update(f)
        _schreiben(liste, jetzt)


def _ohne(grund: str) -> dict:
    return {"ki": "ohne", "ki_grund": grund}


def anreichern(anbieter: kk.Anbieter | None = None, jetzt: datetime | None = None) -> int:
    """Offene Meldungen mit KI-Text ergänzen. Rückgabe: wie viele mit KI fertig wurden."""
    jetzt = jetzt or datetime.now()
    fertig = 0
    if kk.bereich_an("briefing"):
        for e in _reservieren("briefing", jetzt, 1):
            r = kk.ausfuehren(ka.BRIEFING, e.get("eingabe", {}), anbieter, jetzt)
            if r.ok:
                fertig += 1
                f = {"ki": "fertig", "ki_text": r.werte["text"], "ki_grund": "",
                     "ki_hinweise": [{"text": h["text"], "beleg": [ka.KENNZAHLEN[b] for b in h["beleg"]]}
                                     for h in r.werte.get("hinweise", [])]}
            else:
                f = _ohne(r.grund)
            _zurueckschreiben({e["id"]: f}, jetzt)
    if kk.bereich_an("belegung"):
        es = _reservieren("belegung", jetzt, ka.MAX_BEFUNDE)
        if es:
            daten, zu = ka.belegung_daten(es)
            r = kk.ausfuehren(ka.BELEGUNG, daten, anbieter, jetzt)
            erg = {e["id"]: _ohne(r.grund or "Die KI hat dazu nichts ergänzt") for e in es}
            if r.ok:
                for b in r.werte.get("befunde", []):
                    erg[zu[b["schluessel"]]] = {"ki": "fertig", "ki_text": b["erklaerung"],
                                                "ki_schritt": b["naechster_schritt"],
                                                "prioritaet": b["prioritaet"], "ki_grund": ""}
                    fertig += 1
            _zurueckschreiben(erg, jetzt)
    return fertig


# ---- Takt -------------------------------------------------------------------------------------------------------------

def takt(stand=None, heute: date | None = None, jetzt: datetime | None = None, karten: list | None = None,
         anbieter: kk.Anbieter | None = None) -> str:
    """Ein Lauf: Regeln eintragen, auf dem Rechen-PC mit KI ergänzen. Nie eine Ausnahme nach außen."""
    if not kk.an():
        return "KI-Meldungen aus"
    jetzt = jetzt or datetime.now()
    heute = heute or jetzt.date()
    try:
        if stand is None:
            from belegung import zimmerplan as zp

            stand = zp.laden()
        if karten is None:
            from . import kern

            karten = kern.karten(stand, heute)
        ks, erl = kandidaten(stand, heute, karten, jetzt)
        neu = eintragen(ks, jetzt, erl)
    except Exception:                                 # noqa: BLE001 – der Takt läuft weiter
        log.exception("KI-Feed: Regeln")
        return "KI-Feed: Regeln fehlgeschlagen"
    fertig = 0
    if anbieter is not None or kk.pc()["rechnet"]:
        try:
            fertig = anreichern(anbieter, jetzt)
        except Exception:                             # noqa: BLE001
            log.exception("KI-Feed: KI")
        if kk.pc()["rechnet"]:                        # 4.18: Rückmeldungen der Reinigung prüfen
            try:
                from . import gr_ki

                gr_ki.rueckmeldungen_pruefen(jetzt, anbieter)
            except Exception:                         # noqa: BLE001
                log.exception("KI-Feed: Reinigung")
        if kk.pc()["rechnet"]:                        # 4.17: Postfach nur auf dem Rechen-PC (Outlook + Ollama)
            try:
                from . import ki_postfach

                neu += ki_postfach.postfach_lauf(heute, jetzt, anbieter=anbieter)
            except Exception:                         # noqa: BLE001
                log.exception("KI-Feed: Postfach")
    return f"KI-Feed: {neu} neu, {fertig} mit KI ergänzt"
