"""5.0: Wichtige E-Mails – Bezug zu Person/Zimmer/Ticket, Filterregeln, Ausfall von Outlook. Alles erfunden."""

import struct
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS

import pytest

from modern import msg_lesen
from modern import outlook_kern as ok
from modern import postfach_kern as pk

K = pk.Kontext({"2-101": "GS2101", "3.2-105": "GS32105"}, [("Musterhoff", "Mia"), ("Klein", "Bo"), ("Li", "Jo")])
R = {"tickets": True, "zimmer": True, "personen": True, "stichworte": True, "woerter": ["Schlüssel", "Anreise"], "ordner": ""}
KEIN = {"immer": [], "nie": []}


def _bz(betreff, text="", r=R):
    return [(b.art, b.ziel or b.text) for b in pk.bezuege(betreff, text, K, r)]


def test_bezuege():
    assert _bz("AW: [INNternat T-0012] Flur") == [("ticket", "T-0012")]
    assert _bz("Frage", "In 2-101 und 3.2 105 klemmt etwas") == [("zimmer", "GS2101"), ("zimmer", "GS32105")]
    assert _bz("Info", "Mia Musterhoff kommt später") == [("person", "Musterhoff, Mia")]
    assert _bz("Abreise Musterhoff") == [("person", "Musterhoff")]
    assert _bz("Schlüssel verloren") == [("stichwort", "Schlüssel")]


def test_keine_falschen_treffer():
    assert _bz("Rechnung", "Betrag 12-101, Tel. 0532-101") == []                  # Zimmernummer nur für sich allein
    assert _bz("Wochenplan", "Der klein geschriebene Hinweis") == []             # Nachname allein im Text zählt nicht
    assert _bz("Kleinigkeit") == []


def test_regeln_schalten_ab():
    aus = {**R, "zimmer": False, "personen": False, "tickets": False, "stichworte": False}
    assert _bz("T-0012 Musterhoff 2-101 Schlüssel", r=aus) == []


def _roh(betreff, adresse="a@example.org", minuten=0, text=lambda: ""):
    return pk.Roh(betreff, "Absender", adresse, datetime(2027, 1, 5, 8) - timedelta(minutes=minuten), text)


def test_filtern_absender_und_kaputte_mail():
    def kaputt():
        raise RuntimeError("COM")
    ms = [_roh("Newsletter", "news@example.org"), _roh("2-101", "nie@example.org"), _roh("Hallo", "chef@example.org", 5),
          _roh("Kaputt", text=kaputt), _roh("Tropft", text=lambda: "Zimmer 2-101", minuten=1)]
    erg = pk.filtern(iter(ms), K, R, {"immer": ["chef@example.org"], "nie": ["nie@example.org"]})
    assert [(p.betreff, p.bezuege[0].art) for p in erg] == [("Tropft", "zimmer"), ("Hallo", "absender")]


@pytest.fixture
def ort(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    (tmp_path / "mails").mkdir()
    monkeypatch.setattr(pk, "kontext_laden", lambda *a, **k: K)
    pk._ZWISCHEN.clear()
    yield tmp_path
    pk._ZWISCHEN.clear()


def _eml(o, name, betreff, text="Hallo"):
    (o / "mails" / name).write_bytes((f"From: Kim Probe <kim@example.org>\r\nSubject: {betreff}\r\nDate: Tue, 05 Jan 2027 08:30:00 +0000\r\n"
                                      f"Content-Type: text/plain; charset=utf-8\r\n\r\n{text}").encode())


def _com(mails):
    """Outlook über COM, nachgebaut."""
    it = NS(i=-1)

    def weiter():
        it.i += 1
        return mails[it.i] if it.i < len(mails) else None
    items = NS(Sort=lambda *a: None, GetFirst=weiter, GetNext=weiter)
    ordner = NS(Name="Dienst", StoreID="S", Items=items, Folders=NS(Count=0))
    ns = NS(Folders=NS(Count=1, Item=lambda i: ordner))
    return lambda *a: (NS(CoUninitialize=lambda: None), NS(GetNamespace=lambda _n: ns))


def test_outlook_dann_letzter_stand(ort, monkeypatch):
    ok.einstellen("Dienst")
    m = NS(Class=43, Subject="Defekt in 2-101", SenderName="Kim Probe", SenderEmailAddress="kim@example.org", UnRead=True, EntryID="E1",
           Body="", ReceivedTime=datetime(2027, 1, 5, 9, 15))
    monkeypatch.setattr(ok, "_outlook", _com([m]))
    s = pk.laden(neu=True)
    assert (s.quelle, s.fehler, s.alt) == ("outlook", "", False)
    p = s.mails[0]
    assert (p.von, p.betreff, p.zeit, p.bezuege[0].ziel, p.eintrag) == ("Kim Probe", "Defekt in 2-101", datetime(2027, 1, 5, 9, 15), "GS2101", "E1")

    def weg(*_a):
        raise ValueError("Outlook ist nicht geöffnet.")
    monkeypatch.setattr(ok, "_outlook", weg)                          # Ausfall: letzter Stand mit Uhrzeit, kein Absturz
    s = pk.laden(neu=True)
    assert s.alt and s.zeit is not None and "nicht geöffnet" in s.fehler and s.mails[0].betreff == "Defekt in 2-101"
    monkeypatch.setattr(ok, "_outlook", lambda *a: 1 / 0)             # auch ein unerwarteter COM-Fehler
    assert pk.laden(neu=True).alt


def test_ordner_als_reserve(ort, monkeypatch):
    ok.einstellen("Dienst")
    pk.regeln_setzen({"ordner": str(ort / "mails")})
    monkeypatch.setattr(ok, "_outlook", lambda *a: (_ for _ in ()).throw(ValueError("Outlook ist nicht geöffnet.")))
    _eml(ort, "a.eml", "Frage zu T-0012")
    _eml(ort, "b.eml", "Speiseplan")
    (ort / "mails" / "c.msg").write_bytes(b"kaputt")
    s = pk.laden(neu=True)
    assert s.quelle == "ordner" and not s.alt and s.fehler
    assert [(m.betreff, m.adresse, m.bezuege[0].ziel) for m in s.mails] == [("Frage zu T-0012", "kim@example.org", "T-0012")]


def test_ohne_einrichtung_und_ganz_ohne_quelle(ort, monkeypatch):
    assert not pk.eingerichtet() and pk.laden(neu=True) == pk.Stand()
    ok.einstellen("Dienst")                                           # hier gibt es kein Outlook und keinen alten Stand
    s = pk.laden(neu=True)
    assert s.mails == [] and s.fehler and s.zeit is None
    with pytest.raises(ValueError):
        pk.regeln_setzen({"ordner": str(ort / "gibtesnicht")})


# ---- .msg --------------------------------------------------------------------------------------------------------------

def _msg(stroeme: dict[str, bytes]) -> bytes:
    """Kleinste gültige Verbunddatei: alles in 512-Byte-Sektoren, große Ströme in der FAT, kleine im Mini-Strom."""
    fat, daten, mini, minifat, eintr = [], [], b"", [], []

    def anhaengen(b: bytes) -> int:
        start = len(daten)
        n = max(1, -(-len(b) // 512))
        for i in range(n):
            daten.append(b[i * 512:(i + 1) * 512].ljust(512, b"\0"))
            fat.append(start + i + 1 if i < n - 1 else 0xFFFFFFFE)
        return start
    for name, b in stroeme.items():
        if len(b) >= 4096:
            eintr.append((name, 2, anhaengen(b), len(b)))
        else:
            start, n = len(minifat), max(1, -(-len(b) // 64))
            minifat += [start + i + 1 if i < n - 1 else 0xFFFFFFFE for i in range(n)]
            mini += b.ljust(n * 64, b"\0")
            eintr.append((name, 2, start, len(b)))
    wurzel, mf = anhaengen(mini), anhaengen(struct.pack(f"<{len(minifat)}I", *minifat).ljust(512, b"\xff"))
    verz = b""
    for i, (name, art, start, gr) in enumerate([("Root Entry", 5, wurzel, len(mini)), *eintr]):
        n = name.encode("utf-16-le") + b"\0\0"
        rechts = i + 1 if 0 < i < len(eintr) else 0xFFFFFFFF
        verz += (n.ljust(64, b"\0") + struct.pack("<HBB", len(n), art, 1) + struct.pack("<III", 0xFFFFFFFF, rechts, 1 if i == 0 else 0xFFFFFFFF)
                 + b"\0" * 36 + struct.pack("<IQ", start, gr))
    vz = anhaengen(verz)
    fs = len(daten)
    fat.append(0xFFFFFFFD)
    daten.append(struct.pack(f"<{len(fat)}I", *fat).ljust(512, b"\xff"))
    kopf = (msg_lesen.KOPF + b"\0" * 16 + struct.pack("<HHHHH", 62, 3, 0xFFFE, 9, 6) + b"\0" * 10
            + struct.pack("<IIIIIIIII", 1, vz, 0, 4096, mf, 1, 0xFFFFFFFE, 0, fs)).ljust(512, b"\xff")
    return kopf + b"".join(daten)


def test_msg_datei(tmp_path):
    t = datetime(2027, 1, 5, 8, 30, tzinfo=timezone.utc)
    ft = int((t - datetime(1601, 1, 1, tzinfo=timezone.utc)).total_seconds()) * 10**7
    b = _msg({"__substg1.0_0037001F": "Schlüssel 2-101".encode("utf-16-le"), "__substg1.0_0C1A001F": "Kim Probe".encode("utf-16-le"),
              "__substg1.0_5D01001F": "kim@example.org".encode("utf-16-le"), "__substg1.0_1000001F": ("Text " * 1000).encode("utf-16-le"),
              "__properties_version1.0": b"\0" * 32 + struct.pack("<HHIQ", 0x40, 0x0E06, 6, ft)})
    p = tmp_path / "x.msg"
    p.write_bytes(b)
    d = msg_lesen.lesen(p)
    assert (d["betreff"], d["von"], d["adresse"]) == ("Schlüssel 2-101", "Kim Probe", "kim@example.org")
    assert d["text"].startswith("Text Text") and len(d["text"]) == 5000
    assert d["zeit"] == t.astimezone().replace(tzinfo=None)
    for kaputt in (b"", b"abc", b[:700], b[:512]):
        p.write_bytes(kaputt)
        with pytest.raises(ValueError):
            msg_lesen.lesen(p)
