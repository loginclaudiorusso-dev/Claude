"""5.0: Outlook-Dateien (.msg) lesen – Betreff, Absender, Datum, Text. Eigener kleiner Leser für das Containerformat
(„Compound File“, MS-CFB), damit kein weiteres Paket nötig ist. Nur lesen; kaputte Dateien → ValueError."""

from __future__ import annotations

import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path

KOPF = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ENDE, FREI = 0xFFFFFFFE, 0xFFFFFFFF
MAX = 40 * 1024 * 1024


class _Container:
    def __init__(self, b: bytes):
        if b[:8] != KOPF:
            raise ValueError("Keine Outlook-Datei (.msg).")
        self.b = b
        self.sek = 1 << struct.unpack_from("<H", b, 30)[0]
        self.mini = 1 << struct.unpack_from("<H", b, 32)[0]
        if self.sek not in (512, 4096) or self.mini != 64:
            raise ValueError("Unbekannte Sektorgröße.")
        verz, self.grenze, minifat = (struct.unpack_from("<I", b, o)[0] for o in (48, 56, 60))
        n_fat, difat = struct.unpack_from("<I", b, 44)[0], struct.unpack_from("<I", b, 68)[0]
        fat_sek = [s for s in struct.unpack_from("<109I", b, 76) if s < ENDE - 3]
        per = self.sek // 4
        gesehen: set[int] = set()
        while difat < ENDE - 3 and difat not in gesehen:
            gesehen.add(difat)
            w = struct.unpack(f"<{per}I", self._sektor(difat))
            fat_sek += [s for s in w[:-1] if s < ENDE - 3]
            difat = w[-1]
        self.fat: list[int] = []
        for s in fat_sek[:n_fat]:
            self.fat += struct.unpack(f"<{per}I", self._sektor(s))
        roh = self._kette(minifat)
        self.minifat = list(struct.unpack(f"<{len(roh) // 4}I", roh)) if roh else []
        self.eintraege = self._verzeichnis(self._kette(verz))
        self.ministrom = self._kette(self.eintraege[0][5]) if self.eintraege else b""

    def _sektor(self, n: int) -> bytes:
        s = self.b[(n + 1) * self.sek:(n + 2) * self.sek]
        if not s:
            raise ValueError("Die Outlook-Datei ist unvollständig.")
        return s.ljust(self.sek, b"\0")

    def _kette(self, n: int) -> bytes:
        teile, gesehen = [], set()
        while n < ENDE - 3 and n not in gesehen and n < len(self.fat):
            gesehen.add(n)
            teile.append(self._sektor(n))
            n = self.fat[n]
        return b"".join(teile)

    @staticmethod
    def _verzeichnis(roh: bytes) -> list[tuple]:
        erg = []
        for i in range(0, len(roh) - 127, 128):
            e = roh[i:i + 128]
            lang = struct.unpack_from("<H", e, 64)[0]
            name = e[:max(0, min(lang, 64) - 2)].decode("utf-16-le", "ignore")
            li, re_, kind, start, gr = (struct.unpack_from("<I", e, o)[0] for o in (68, 72, 76, 116, 120))
            erg.append((name, e[66], li, re_, kind, start, gr))
        return erg

    def _geschwister(self, wurzel: int) -> list[int]:
        erg, offen, gesehen = [], [wurzel], set()
        while offen:
            i = offen.pop()
            if i >= len(self.eintraege) or i in gesehen:
                continue
            gesehen.add(i)
            erg.append(i)
            offen += [self.eintraege[i][2], self.eintraege[i][3]]
        return erg

    def stroeme(self) -> dict[str, bytes]:
        """Nur die Ströme der obersten Ebene (= der Mail selbst, nicht der Anhänge oder Empfänger)."""
        if not self.eintraege:
            return {}
        return {e[0]: self._inhalt(e) for e in (self.eintraege[i] for i in self._geschwister(self.eintraege[0][4])) if e[1] == 2}

    def _inhalt(self, e: tuple) -> bytes:
        if e[6] >= self.grenze:
            return self._kette(e[5])[:e[6]]
        teile, n, gesehen = [], e[5], set()
        while n < ENDE - 3 and n not in gesehen and n < len(self.minifat):
            gesehen.add(n)
            teile.append(self.ministrom[n * 64:(n + 1) * 64])
            n = self.minifat[n]
        return b"".join(teile)[:e[6]]


def _text(s: dict[str, bytes], *felder: str) -> str:
    for f in felder:
        if (w := s.get(f"__substg1.0_{f}001F")) is not None:
            return w.decode("utf-16-le", "ignore").strip("\0")
        if (w := s.get(f"__substg1.0_{f}001E")) is not None:
            return w.decode("cp1252", "ignore").strip("\0")
    return ""


def _zeit(s: dict[str, bytes]) -> datetime | None:
    """Empfangen (0E06), sonst gesendet (0039) – aus dem Eigenschaften-Strom, in Ortszeit."""
    p = s.get("__properties_version1.0", b"")
    werte = {}
    for i in range(32, len(p) - 15, 16):
        typ, feld = struct.unpack_from("<HH", p, i)
        if typ == 0x40 and feld in (0x0E06, 0x0039):
            werte[feld] = struct.unpack_from("<Q", p, i + 8)[0]
    w = werte.get(0x0E06) or werte.get(0x0039)
    if not w:
        return None
    try:
        return (datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=w // 10)).astimezone().replace(tzinfo=None)
    except (OverflowError, ValueError, OSError):
        return None


def lesen(pfad) -> dict:
    """``{"betreff", "von", "adresse", "zeit", "text"}``."""
    pfad = Path(pfad)
    if pfad.stat().st_size > MAX:
        raise ValueError("Die Outlook-Datei ist zu groß.")
    try:
        s = _Container(pfad.read_bytes()).stroeme()
    except (struct.error, IndexError) as exc:
        raise ValueError("Die Outlook-Datei ist beschädigt.") from exc
    adresse = _text(s, "5D01", "0C1F", "0065")
    return {"betreff": _text(s, "0037"), "von": _text(s, "0C1A", "0042") or adresse, "adresse": adresse if "@" in adresse else "",
            "zeit": _zeit(s), "text": _text(s, "1000")}
