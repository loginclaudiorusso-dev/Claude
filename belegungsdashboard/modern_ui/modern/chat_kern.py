"""1.43: Chat im Programm – kurze Unterhaltung zwischen allen, die gerade mit INNternat arbeiten.

* Eine Datei für alle Standorte im gemeinsamen Datenordner: ``importe/modern_chat.json`` (Basis, wie die Benutzer).
* Zwei Kanäle: „Alle Standorte“ (``alle``) und je Standort ein eigener (Kurzname, z. B. ``GS``).
* Eine Nachricht hat Zeit, Absender (Konto bzw. Windows-Name), Kanal und Text. Aufgehoben werden die letzten
  ``MAX`` Nachrichten, höchstens ``TAGE`` Tage.
* „Gelesen bis“ merkt sich jede Person selbst (``chat_gelesen`` je Kanal, über ``netz_kern.persoenlich``).
* Unterschied zu „Nachrichten“: Nachrichten sind Notizen mit Antworten und „erledigt“; der Chat ist das Gespräch
  zwischendurch – ohne Erledigt, ohne Rückgängig.
4.12: **Private Chats** zwischen zwei Personen (Kanal ``p:<kennung>|<kennung>``) – nur die beiden sehen sie, auch
der Administrator nicht. Standort-Kanäle sieht nur, wer für den Standort freigegeben ist (Administrator: alle).
**Löschen:** eigene Beiträge immer; einen privaten Chat ganz löschen kann jede der beiden Personen; einen
Standort-Kanal leeren bzw. fremde Beiträge darin löschen können Administrator und Vorgesetzte dieses Standorts,
„Alle Standorte“ nur der Administrator. Gelöscht ist gelöscht (kein Rückgängig). **Reagieren** (Emoji) und
**Antworten** (mit Zitat). Alle Prüfungen hier im Kern – die Oberfläche blendet nur aus.
Grenze: Die Chatdatei liegt im gemeinsamen Datenordner; vor direktem Dateizugriff schützt die Ordnerfreigabe (IT).
Rein, ohne NiceGUI.
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

DATEI = "importe/modern_chat.json"
MAX = 3000                 # 4.12: mehr Platz – private Chats kommen dazu
TAGE = 60
MAX_TEXT = 1000
ALLE = "alle"
PRIVAT = "p:"
REAKTIONEN = ["👍", "❤️", "😂", "✅", "👀"]


@dataclass
class Beitrag:
    id: str
    zeit: str              # ISO, Sekunden
    von: str
    kanal: str
    text: str
    von_id: str = ""       # 4.12: Kennung des Kontos (für „eigene“ und private Chats)
    antwort: str = ""      # 4.12: ID des Beitrags, auf den geantwortet wird
    reaktionen: dict = field(default_factory=dict)       # 4.12: {Emoji: [Kennungen]}

    @property
    def uhr(self) -> str:
        return self.zeit[11:16]

    @property
    def tag(self) -> str:
        return self.zeit[:10]


def _pfad() -> Path:
    from . import netz_kern

    return netz_kern.basis() / DATEI


def stempel() -> float:
    """Änderungszeit der Chatdatei (0 = gibt es nicht) – zum billigen Nachsehen, ob etwas Neues da ist."""
    try:
        return _pfad().stat().st_mtime
    except OSError:
        return 0.0


def _lesen() -> list[Beitrag]:
    from . import netz_kern

    p = _pfad()
    if not p.exists():
        return []
    try:
        d = json.loads(netz_kern.text_lesen(p))
    except (OSError, ValueError):
        return []
    erg = []
    for x in d.get("beitraege", []) if isinstance(d, dict) else []:
        try:
            erg.append(Beitrag(**{k: str(x[k]) for k in ("id", "zeit", "von", "kanal", "text")},
                               von_id=str(x.get("von_id") or ""), antwort=str(x.get("antwort") or ""),
                               reaktionen={str(e): [str(w) for w in ws] for e, ws in (x.get("reaktionen") or {}).items()
                                           if isinstance(ws, list)}))
        except (KeyError, TypeError, AttributeError):
            continue
    return erg


def _schreiben(bs: list[Beitrag], jetzt: datetime) -> None:
    from . import netz_kern

    grenze = (jetzt - timedelta(days=TAGE)).isoformat(timespec="seconds")
    bs = [b for b in bs if b.zeit >= grenze][-MAX:]
    p = _pfad()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"beitraege": [asdict(b) for b in bs]}, f, ensure_ascii=False, indent=1)
        netz_kern.ersetzen(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def ich() -> str:
    from . import nachrichten_kern

    return nachrichten_kern.ich()


# ---- 4.12: wer bin ich, was darf ich ----------------------------------------------------------------------------------

def _konto():
    try:
        from . import benutzer_kern as bk

        return bk.aktuell()
    except Exception:                                   # noqa: BLE001
        return None


def ich_id() -> str:
    """Kennung des angemeldeten Kontos ("" ohne Konto – dann keine privaten Chats)."""
    k = _konto()
    return k.kennung if k is not None else ""


def _standorte(k) -> list[str]:
    from . import standort_kern

    if k is None:
        return [standort_kern.aktiv().kurz]             # ohne Konten wie bisher: der aktive Standort
    return list(k.erlaubt())


def privat_kanal(a: str, b: str) -> str:
    x, y = sorted((a, b))
    return f"{PRIVAT}{x}|{y}"


def teilnehmer(kanal: str) -> tuple[str, str] | None:
    if not kanal.startswith(PRIVAT) or "|" not in kanal:
        return None
    a, b = kanal[len(PRIVAT):].split("|", 1)
    return a, b


def darf_lesen(kanal: str, k=None) -> bool:
    k = _konto() if k is None else k
    if kanal == ALLE:
        return True
    if (t := teilnehmer(kanal)) is not None:
        return k is not None and k.kennung in t
    return kanal in _standorte(k)


def darf_verwalten(kanal: str, k=None) -> bool:
    """Fremde Beiträge löschen bzw. den Kanal leeren: Admin; Vorgesetzte in ihren Standorten; privat: die beiden."""
    k = _konto() if k is None else k
    if (t := teilnehmer(kanal)) is not None:
        return k is not None and k.kennung in t
    if k is None or getattr(k, "admin", False):
        return True                                     # ohne Konten wie bisher alles
    return getattr(k, "rolle", "") == "vorgesetzt" and kanal != ALLE and kanal in _standorte(k)


def _pruefen(kanal: str) -> None:
    if not darf_lesen(kanal):
        raise ValueError("Diesen Chat dürfen Sie nicht sehen.")


def partner(k=None) -> list[tuple[str, str]]:
    """Mit wem man privat schreiben kann: aktive Konten mit gemeinsamem Standort; Administratoren mit allen."""
    from . import benutzer_kern as bk

    k = _konto() if k is None else k
    if k is None:
        return []
    meine = set(k.erlaubt())
    erg = []
    for x in bk.konten():
        if x.kennung == k.kennung or not x.aktiv:
            continue
        if k.admin or x.admin or meine & set(x.erlaubt()):
            erg.append((x.kennung, x.name))
    return sorted(erg, key=lambda x: x[1].lower())


def _namen() -> dict[str, str]:
    try:
        from . import benutzer_kern as bk

        return {x.kennung: x.name for x in bk.konten()}
    except Exception:                                   # noqa: BLE001
        return {}


def kanaele(alle: list[Beitrag] | None = None) -> dict[str, str]:
    """{Kanal: Anzeigename} – „Alle Standorte“, die Standorte des Kontos, dann die eigenen privaten Chats (mit
    Beiträgen, neueste zuerst)."""
    from . import standort_kern

    k = _konto()
    erg = {ALLE: "Alle Standorte"}
    aktiv = standort_kern.aktiv()
    for s in _standorte(k):
        erg[s] = aktiv.name if s == aktiv.kurz else standort_kern.STANDORTE[s].name
    if k is not None:
        bs = _lesen() if alle is None else alle
        namen = _namen()
        privat = {}
        for b in reversed(bs):
            if (t := teilnehmer(b.kanal)) is not None and k.kennung in t and b.kanal not in privat:
                anderer = t[1] if t[0] == k.kennung else t[0]
                privat[b.kanal] = "🔒 " + namen.get(anderer, anderer)
        erg.update(privat)
    return erg


def beitraege(kanal: str, anzahl: int = 200) -> list[Beitrag]:
    _pruefen(kanal)
    return [b for b in _lesen() if b.kanal == kanal][-anzahl:]


def senden(kanal: str, text: str, von: str | None = None, jetzt: datetime | None = None, antwort: str = "") -> Beitrag:
    from . import netz_kern

    text = (text or "").strip()
    if not text:
        raise ValueError("Bitte etwas schreiben.")
    _pruefen(kanal)
    if (t := teilnehmer(kanal)) is not None:
        anderer = t[1] if t[0] == ich_id() else t[0]
        if anderer not in {x[0] for x in partner()}:
            raise ValueError("An diese Person können Sie nicht privat schreiben.")
    jetzt = jetzt or datetime.now()
    b = Beitrag(uuid.uuid4().hex[:10], jetzt.isoformat(timespec="seconds"), von or ich(), kanal, text[:MAX_TEXT],
                von_id=ich_id(), antwort=antwort or "")
    with netz_kern.sperre():
        bs = _lesen()
        if b.antwort and not any(x.id == b.antwort and x.kanal == kanal for x in bs):
            b.antwort = ""
        bs.append(b)
        _schreiben(bs, jetzt)
    return b


def ist_eigen(b: Beitrag, wer: str | None = None, wer_id: str | None = None) -> bool:
    wer_id = ich_id() if wer_id is None else wer_id
    if b.von_id and wer_id:
        return b.von_id == wer_id
    return b.von == (wer or ich())


def loeschen(bid: str, jetzt: datetime | None = None) -> str:
    """Einen Beitrag löschen – eigenen immer, fremde nur mit ``darf_verwalten``."""
    from . import netz_kern

    with netz_kern.sperre():
        bs = _lesen()
        b = next((x for x in bs if x.id == bid), None)
        if b is None:
            raise ValueError("Den Beitrag gibt es nicht mehr.")
        _pruefen(b.kanal)
        if not ist_eigen(b) and not darf_verwalten(b.kanal):
            raise ValueError("Fremde Beiträge dürfen Sie hier nicht löschen.")
        _schreiben([x for x in bs if x.id != bid], jetzt or datetime.now())
    return "Beitrag gelöscht"


def verlauf_loeschen(kanal: str, jetzt: datetime | None = None) -> str:
    """Ganzen Chat löschen – privat: jede der beiden Personen; Standort/alle: siehe ``darf_verwalten``."""
    from . import netz_kern

    _pruefen(kanal)
    if not darf_verwalten(kanal):
        raise ValueError("Diesen Chat dürfen Sie nicht löschen.")
    with netz_kern.sperre():
        bs = _lesen()
        n = sum(1 for b in bs if b.kanal == kanal)
        _schreiben([b for b in bs if b.kanal != kanal], jetzt or datetime.now())
    return f"Chat gelöscht ({n} Beiträge)"


def reagieren(bid: str, emoji: str, jetzt: datetime | None = None) -> None:
    """Reaktion setzen bzw. wieder wegnehmen (je Person und Emoji einmal)."""
    from . import netz_kern

    if emoji not in REAKTIONEN:
        raise ValueError("Unbekannte Reaktion.")
    wer = ich_id() or ich()
    with netz_kern.sperre():
        bs = _lesen()
        b = next((x for x in bs if x.id == bid), None)
        if b is None:
            raise ValueError("Den Beitrag gibt es nicht mehr.")
        _pruefen(b.kanal)
        ws = b.reaktionen.setdefault(emoji, [])
        if wer in ws:
            ws.remove(wer)
        else:
            ws.append(wer)
        b.reaktionen = {e: w for e, w in b.reaktionen.items() if w}
        _schreiben(bs, jetzt or datetime.now())


def gelesen_bis(kanal: str) -> str:
    from . import netz_kern

    d = netz_kern.persoenlich("chat_gelesen", {}, je_standort=False) or {}
    return str(d.get(kanal, "")) if isinstance(d, dict) else ""


def gelesen(kanal: str, bis: str | None = None) -> None:
    from . import netz_kern

    d = dict(netz_kern.persoenlich("chat_gelesen", {}, je_standort=False) or {})
    d[kanal] = bis or datetime.now().isoformat(timespec="seconds")
    netz_kern.persoenlich_setzen("chat_gelesen", d, je_standort=False)


def ungelesen(wer: str | None = None, alle: list[Beitrag] | None = None) -> dict[str, list[Beitrag]]:
    """{Kanal: neue Beiträge anderer seit „gelesen bis“} – nur Kanäle, die man sehen darf (alle + aktiver Standort)."""
    wer = wer or ich()
    alle = _lesen() if alle is None else alle
    wer_id = ich_id()
    erg = {}
    for k in kanaele(alle):
        seit = gelesen_bis(k)
        neu = [b for b in alle if b.kanal == k and not ist_eigen(b, wer, wer_id) and b.zeit > seit]
        if neu:
            erg[k] = neu
    return erg


def tagestrenner(bs: list[Beitrag], heute: str) -> list[tuple[str, Beitrag | None]]:
    """Für die Anzeige: vor dem ersten Beitrag eines Tages eine Zeile „Heute“ bzw. „Mo 23.11.“."""
    tage = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
    erg: list[tuple[str, Beitrag | None]] = []
    zuletzt = ""
    for b in bs:
        if b.tag != zuletzt:
            d = datetime.fromisoformat(b.zeit)
            erg.append(("Heute" if b.tag == heute else f"{tage[d.weekday()]} {d:%d.%m.}", None))
            zuletzt = b.tag
        erg.append(("", b))
    return erg
