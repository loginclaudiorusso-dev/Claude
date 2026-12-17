"""4.20: Tierzimmer-Unterlagen – Vorbefüllen (DOCX-Formularfelder), Auslöser nur bei Tierzimmern, Status mit
Zeitstempeln, E-Mail (Outlook-Ersatz und .eml mit Anhang), fehlende Adresse, Erinnerung, Upload, Cockpit-Hinweis.
Synthetische Mini-Vorlage, erfundene Namen."""

import email
import io
import zipfile
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from modern import tierzimmer_kern as tk
from modern import tn_kontakt

JETZT = datetime(2027, 3, 1, 9, 30)
VON, BIS = date(2027, 3, 8), date(2027, 6, 30)

_FELD = ('<w:r><w:fldChar w:fldCharType="begin"><w:ffData><w:name w:val=""/></w:ffData></w:fldChar></w:r>'
         '<w:r><w:instrText xml:space="preserve"> FORMTEXT </w:instrText></w:r>'
         '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
         '<w:r><w:t xml:space="preserve">     </w:t></w:r>'
         '<w:r><w:fldChar w:fldCharType="end"/></w:r>')
_KASTEN = ('<w:r><w:fldChar w:fldCharType="begin"><w:ffData><w:checkBox/></w:ffData></w:fldChar></w:r>'
           '<w:r><w:instrText> FORMCHECKBOX </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')


def _zeile(label, inhalt=_FELD):
    return (f'<w:tr><w:tc><w:p><w:r><w:t>{label}</w:t></w:r></w:p></w:tc>'
            f'<w:tc><w:p>{inhalt}</w:p></w:tc></w:tr>')


def vorlage_docx() -> bytes:
    zeilen = "".join(_zeile(lab) for lab in ("Name, Vorname:", "Geburtsdatum:", "Maßnahme:",
                                             "Unterbringungszeitraum:", "Unterbringung in:", "Tierart / Rasse:",
                                             "Chipnummer:"))
    zeilen += _zeile("Haftpflicht", _KASTEN)
    doc = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="w"><w:body>'
           f'<w:tbl>{zeilen}</w:tbl>'
           '<w:p><w:r><w:t>Freigabe erteilt durch {{MITARBEITER}}</w:t></w:r></w:p>'
           '</w:body></w:document>')
    kopf = '<?xml version="1.0"?><w:hdr xmlns:w="w"><w:p><w:r><w:t>TN-ID: </w:t></w:r></w:p></w:hdr>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", doc)
        z.writestr("word/header1.xml", kopf)
        z.writestr("word/media/logo.png", b"\x89PNG-erfunden")
    return out.getvalue()


def _doc(docx: bytes, teil="word/document.xml") -> str:
    with zipfile.ZipFile(io.BytesIO(docx)) as z:
        return z.read(teil).decode("utf-8")


@pytest.fixture
def goslar(tmp_path, monkeypatch):
    from belegung import aenderungen
    from modern import kern, netz_kern, standort_kern  # noqa: F401

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    standort_kern.waehlen("GS", merken_=False)
    monkeypatch.setattr(netz_kern, "basis", lambda: tmp_path)
    monkeypatch.setattr(tk, "_wer", lambda: "Erika Probe")
    yield tmp_path
    aenderungen.verlauf_leeren()


def zimmer(zid="3.1-E01", tiere=True):
    return SimpleNamespace(id=zid, haus="3.1", etage="E", tiere=tiere, aktiv=True)


# ---- Vorbefüllen (rein) -----------------------------------------------------------------------------------------------

def test_felder_erkennt_zeilen_und_platzhalter():
    fs = tk.felder(vorlage_docx())
    schl = [f["schluessel"] for f in fs]
    assert "name, vorname" in schl and "unterbringung in" in schl and "{{MITARBEITER}}" in schl
    assert next(f for f in fs if f["schluessel"] == "haftpflicht")["kaestchen"] == 1


def test_befuellen_nur_gemappte_felder_feld_bleibt():
    roh = vorlage_docx()
    neu = tk.befuellen(roh, {"name, vorname": "Muster, Mia", "unterbringung in": "Haus 3.1 · EG · Zimmer E01"},
                       "4711", {"{{MITARBEITER}}": "Erika Probe"})
    x = _doc(neu)
    assert "Muster, Mia" in x and "Haus 3.1 · EG · Zimmer E01" in x
    assert x.count("FORMTEXT") == 7 and "FORMCHECKBOX" in x          # Felder bleiben in Word ausfüllbar
    assert x.count('<w:t xml:space="preserve">     </w:t>') == 5        # übrige Felder leer
    assert "Freigabe erteilt durch Erika Probe" in x and "{{MITARBEITER}}" not in x
    assert "TN-ID: 4711" in _doc(neu, "word/header1.xml")
    with zipfile.ZipFile(io.BytesIO(neu)) as z:
        assert z.read("word/media/logo.png") == b"\x89PNG-erfunden"


def test_befuellen_maskiert_sonderzeichen():
    x = _doc(tk.befuellen(vorlage_docx(), {"maßnahme": "A&B <Kurs>"}))
    assert "A&amp;B &lt;Kurs&gt;" in x


def test_mail_platzhalter():
    p = {"name": "Muster, Mia", "zimmer": "3.1-E01"}
    b, t = tk.mail_text(tk.VORLAGE_A, p)
    assert "Zimmer E01" in b or "Zimmer 3.1-E01" in b
    assert t.startswith("Hallo Mia Muster,") and "{{" not in b + t
    b2, t2 = tk.mail_text(tk.VORLAGE_B, p)
    assert b2.startswith("Kurze Erinnerung") and "{{" not in b2 + t2


def test_vorlage_setzen_lehnt_falsches_ab(goslar):
    with pytest.raises(ValueError, match="keine Word-Datei"):
        tk.vorlage_setzen(b"kein zip")
    leer = io.BytesIO()
    with zipfile.ZipFile(leer, "w") as z:
        z.writestr("word/document.xml", "<w:document/>")
    with pytest.raises(ValueError, match="keine Formularfelder"):
        tk.vorlage_setzen(leer.getvalue())
    assert "7 Textfelder" in tk.vorlage_setzen(vorlage_docx())


# ---- Auslöser ---------------------------------------------------------------------------------------------------------

def _zuweisen(monkeypatch, z, schl="id:4711", name="Muster, Mia"):
    monkeypatch.setitem(tk._ORIG, "zuweisungen_speichern", lambda zt, q: len(zt))
    b = SimpleNamespace(schluessel=schl, name=name, massnahme="Umschulung Lager", von=VON, bis=BIS)
    return tk._zuweisungen_speichern([SimpleNamespace(bedarf=b, zimmer=z)])


def test_ausloeser_nur_im_tierzimmer(goslar, monkeypatch):
    tk.vorlage_setzen(vorlage_docx())
    _zuweisen(monkeypatch, zimmer("2-501", tiere=False))
    assert tk.laden() == {}
    _zuweisen(monkeypatch, zimmer())
    r = tk.laden()["id:4711"]
    assert r["status"] == "vorbefuellt" and r["zimmer"] == "3.1-E01" and r["verlauf"][0]["wer"] == "Erika Probe"
    p = tk.datei("id:4711")
    assert p is not None and p.suffix == ".docx"
    x = _doc(p.read_bytes())
    assert "Muster, Mia" in x and "Umschulung Lager" in x and "08.03.2027 – 30.06.2027" in x
    assert "TN-ID: 4711" in _doc(p.read_bytes(), "word/header1.xml")


def test_zimmerwechsel_und_auszug(goslar, monkeypatch):
    tk.vorlage_setzen(vorlage_docx())
    _zuweisen(monkeypatch, zimmer())
    _zuweisen(monkeypatch, zimmer("3.1-E02"))
    r = tk.laden()["id:4711"]
    assert r["zimmer"] == "3.1-E02" and r["status"] == "vorbefuellt"
    assert "neu vorbefüllt" in r["verlauf"][-1]["notiz"]
    _zuweisen(monkeypatch, zimmer("2-501", tiere=False))
    assert tk.laden()["id:4711"]["status"] == "entfaellt"


def test_ohne_vorlage_hinweis(goslar, monkeypatch):
    _zuweisen(monkeypatch, zimmer())
    r = tk.laden()["id:4711"]
    assert "Vorlage fehlt" in r["fehlt"] and tk.datei("id:4711") is None
    tk.vorlage_setzen(vorlage_docx())
    _zuweisen(monkeypatch, zimmer())                    # gleiche Zuweisung, jetzt mit Vorlage → erzeugt
    assert "fehlt" not in tk.laden()["id:4711"] and tk.datei("id:4711") is not None


def test_abgleichen_im_takt(goslar):
    tk.vorlage_setzen(vorlage_docx())
    z, z2 = zimmer(), zimmer("2-501", tiere=False)
    bel = SimpleNamespace(art="geplant", von=VON, bis=BIS, person="id:4712", name="Beispiel, Ben", massnahme="Kurs")
    stand = SimpleNamespace(lage=SimpleNamespace(zimmer={z.id: z, z2.id: z2}, belegungen={z.id: [bel]}))
    assert tk.abgleichen(stand, date(2027, 3, 1), JETZT) == 1
    assert tk.abgleichen(stand, date(2027, 3, 1), JETZT) == 0              # nichts Neues
    stand.lage.belegungen = {z2.id: [bel]}
    assert tk.abgleichen(stand, date(2027, 3, 1), JETZT) == 1
    assert tk.laden()["id:4712"]["status"] == "entfaellt"


def test_abgleichen_erfasst_keine_alten_bewohner(goslar):
    tk.vorlage_setzen(vorlage_docx())
    z = zimmer()
    bel = SimpleNamespace(art="belegt", von=date(2027, 1, 4), bis=BIS, person="id:4713", name="Alt, Anna",
                          massnahme="Kurs")
    stand = SimpleNamespace(lage=SimpleNamespace(zimmer={z.id: z}, belegungen={z.id: [bel]}))
    assert tk.abgleichen(stand, date(2027, 3, 1), JETZT) == 0 and tk.laden() == {}


# ---- Status, Versand, Upload, Cockpit ---------------------------------------------------------------------------------

@pytest.fixture
def mia(goslar, monkeypatch):
    tk.vorlage_setzen(vorlage_docx())
    _zuweisen(monkeypatch, zimmer())
    return "id:4711"


def test_ohne_email_kein_versand(mia):
    with pytest.raises(ValueError, match="Keine E-Mail-Adresse"):
        tk.senden(mia, "erst", sender=lambda *a: "")


def test_email_pruefung(goslar):
    with pytest.raises(ValueError):
        tn_kontakt.email_setzen("id:1", "keine-adresse")
    assert "gespeichert" in tn_kontakt.email_setzen("id:1", " mia@beispiel.de ")
    assert tn_kontakt.email("id:1") == "mia@beispiel.de"


def test_erstversand_und_erinnerung(mia):
    tn_kontakt.email_setzen(mia, "mia@beispiel.de")
    gesendet = []

    def sender(an, betreff, text, anhang, von, entwurf):
        gesendet.append((an, betreff, text, anhang.name))
        return ""
    erg = tk.senden(mia, "erst", sender=sender, jetzt=JETZT)
    assert erg["eml"] is None and "mia@beispiel.de" in erg["text"]
    an, betreff, text, anhang = gesendet[0]
    assert an == "mia@beispiel.de" and "Willkommen" in betreff and text.startswith("Hallo Mia Muster")
    assert anhang.startswith("Tierzimmer_vorbefuellt_Muster")
    r = tk.laden()[mia]
    assert r["status"] == "ausgehaendigt" and r["erstversand"] == "2027-03-01T09:30"
    tk.senden(mia, "erinnerung", sender=sender, jetzt=datetime(2027, 3, 5, 8, 0))
    tk.senden(mia, "erinnerung", sender=sender, jetzt=datetime(2027, 3, 6, 8, 0))
    r = tk.laden()[mia]
    assert r["erinnerungen"] == ["2027-03-05T08:00", "2027-03-06T08:00"] and r["status"] == "ausgehaendigt"
    assert gesendet[-1][1].startswith("Kurze Erinnerung")


def test_ohne_outlook_eml_mit_anhang(mia):
    tn_kontakt.email_setzen(mia, "mia@beispiel.de")
    erg = tk.senden(mia, "erst", sender=lambda *a: "Outlook ist nicht geöffnet.", jetzt=JETZT)
    assert erg["name"].endswith(".eml")
    m = email.message_from_bytes(erg["eml"])
    assert m["To"] == "mia@beispiel.de" and m["X-Unsent"] == "1"
    anh = [t for t in m.walk() if t.get_filename()]
    assert anh and anh[0].get_filename().endswith(".docx")
    assert zipfile.ZipFile(io.BytesIO(anh[0].get_payload(decode=True))).read("word/document.xml")
    assert tk.laden()[mia]["status"] == "vorbefuellt"          # erst nach „Als ausgehändigt markieren“
    tk.aushaendigen(mia, jetzt=JETZT)
    assert tk.laden()[mia]["status"] == "ausgehaendigt"


def test_anderer_fehler_wird_gemeldet(mia):
    tn_kontakt.email_setzen(mia, "mia@beispiel.de")
    with pytest.raises(ValueError, match="Postfach voll"):
        tk.senden(mia, "erst", sender=lambda *a: "Postfach voll")
    assert tk.laden()[mia]["status"] == "vorbefuellt"


def test_upload_erledigt_und_hinweis_verschwindet(mia):
    heute = date(2027, 3, 2)
    off = tk.offen(heute)
    assert [o["schluessel"] for o in off] == [mia] and not off[0]["bald"]
    stufe, titel, _ = tk.karte_text(off)
    assert stufe == "bald" and "1 unterschriebene Unterlage fehlt" in titel
    assert tk.offen(date(2027, 3, 6))[0]["bald"]                 # kurz vor der Anreise → dringend
    tk.unterschrieben_hochladen(mia, "scan.pdf", b"%PDF-erfunden", jetzt=JETZT)
    r = tk.laden()[mia]
    assert r["status"] == "unterschrieben" and tk.datei(mia, True).read_bytes() == b"%PDF-erfunden"
    assert tk.offen(heute) == []
    with pytest.raises(ValueError, match="schon unterschrieben"):
        tk.senden(mia, "erinnerung", sender=lambda *a: "")
    tk.zuruecksetzen(mia, jetzt=JETZT)
    assert tk.laden()[mia]["status"] == "vorbefuellt" and len(tk.offen(heute)) == 1


def test_hinweis_tage(mia):
    tk.einstellungen_setzen({"hinweis_tage": 5})
    d = tk.laden()
    d[mia]["verlauf"][0]["zeit"] = "2027-02-01T10:00"
    assert tk.offen(date(2027, 2, 3), d) == []                  # Frist läuft noch
    assert len(tk.offen(date(2027, 2, 6), d)) == 1              # 5 Tage um
    assert len(tk.offen(date(2027, 2, 2), {mia: {**d[mia], "von": "2027-02-04"}})) == 1   # Anreise naht


def test_einstellungen_mapping_und_vorlagen(goslar):
    tk.einstellungen_setzen({"mapping": {"Chipnummer:": "tn_id", "Name, Vorname": "", "x": "unsinn"},
                             "mail_a": ["Betreff {{Vorname}}", "Text"]})
    e = tk.einstellungen()
    assert e["mapping"] == {"chipnummer": "tn_id"} and e["mail_a"] == ["Betreff {{Vorname}}", "Text"]
    with pytest.raises(ValueError, match="nicht leer"):
        tk.einstellungen_setzen({"mail_b": ["", "Text"]})


def test_box_daten(mia):
    d = tk.box_daten(mia)
    assert d["hat_datei"] and not d["hat_unterschrieben"] and d["email"] == ""
    assert tk.box_daten("id:9999") is None
