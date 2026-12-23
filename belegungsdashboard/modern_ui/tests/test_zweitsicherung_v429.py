"""4.29: Zweite Sicherung – ganzer Datenordner als geprüfte ZIP an einem anderen Ort. Erfundene Dateien."""

import zipfile
from datetime import datetime, timedelta

import pytest

from modern import kern, netz_kern
from modern import zweitsicherung_kern as zs

T = datetime(2027, 3, 1, 8, 0)


@pytest.fixture
def ort(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "INNternat" / "Daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    monkeypatch.setitem(zs._VERSUCH, "zeit", None)
    b = netz_kern.basis()
    (tmp_path / "INNternat" / "Programm").mkdir(parents=True)
    for n, t in {"termine.json": "[1]", "importe/anreisen.json": "{}", "Standorte/BP/termine.json": "[2]",
                 "Teilnehmer-Akten/TN1_Muster/Akte Ü.pdf": "PDF", "importe/personen/x.json": "{}",
                 "Sicherungen/alt/termine.json": "[0]", ".innternat_sperre_alt": "x", "modern_ui.log": "x",
                 "austausch_reinigung/abschluss/2027-01_GS.json": "{}"}.items():
        (b / n).parent.mkdir(parents=True, exist_ok=True)
        (b / n).write_text(t, encoding="utf-8")
    ziel = tmp_path / "woanders"
    ziel.mkdir()
    return ziel


def test_alles_drin_geprueft_und_zurueckspielbar(ort, tmp_path):
    assert "eingeschaltet" in zs.einstellen(str(ort), 14)
    assert "gespeichert und geprüft" in zs.pruefen(T)
    (z,) = zs.vorhanden(ort)
    assert z.name == "INNternat_Sicherung_2027-03-01_0800.zip"
    neu = tmp_path / "neu"
    with zipfile.ZipFile(z) as f:
        f.extractall(neu)
    namen = {p.relative_to(neu / "Daten").as_posix() for p in (neu / "Daten").rglob("*") if p.is_file()}
    assert namen == {"termine.json", "importe/anreisen.json", "Standorte/BP/termine.json", "importe/personen/x.json",
                     "Teilnehmer-Akten/TN1_Muster/Akte Ü.pdf", "austausch_reinigung/abschluss/2027-01_GS.json",
                     zs.DATEI}
    assert (neu / "Daten/Standorte/BP/termine.json").read_text(encoding="utf-8") == "[2]"
    assert "Daten umbenennen" in (neu / "WIEDERHERSTELLEN.txt").read_text(encoding="utf-8-sig").replace("„", "").replace(
        "“", "").replace("den Ordner ", "")
    assert zs.pruefen(T + timedelta(hours=3)) == ""                    # einmal am Tag
    assert zs.pruefen(T + timedelta(days=1)) and len(zs.vorhanden(ort)) == 2
    assert not list(ort.glob("*.teil")) + list(ort.glob(".*")) and not list(netz_kern.lokal_ordner().glob("*.teil"))


def test_ordner_wird_geprueft(ort, tmp_path):
    for falsch in ("", "irgendwo", str(tmp_path / "fehlt"), str(netz_kern.basis()), str(tmp_path / "INNternat"),
                   str(netz_kern.basis() / "importe"), str(tmp_path), str(tmp_path / "INNternat/Programm")):
        with pytest.raises(ValueError):
            zs.ordner_pruefen(falsch)
    assert "demselben Laufwerk" in zs.ordner_pruefen(str(ort))[1]      # im Test dieselbe Platte
    with pytest.raises(ValueError, match="3 bis 90"):
        zs.einstellen(str(ort), 1)
    assert "ausgeschaltet" in zs.einstellen("") and zs.pruefen(T) == ""


def test_kaputte_kopie_zaehlt_nicht(ort, monkeypatch):
    zs.einstellen(str(ort), 14)
    echt = zs.shutil.copyfile

    def halb(a, b):
        echt(a, b)
        with open(b, "r+b") as f:
            f.truncate(200)
    monkeypatch.setattr(zs.shutil, "copyfile", halb)
    with pytest.raises(ValueError, match="beschädigt"):
        zs.pruefen(T)
    assert list(ort.iterdir()) == [] and "beschädigt" in zs.laden()["fehler"] and not zs.laden()["laeuft"]
    monkeypatch.setattr(zs.shutil, "copyfile", echt)
    assert zs.pruefen(T + timedelta(minutes=10)) == ""                 # erst nach der Pause
    assert zs.pruefen(T + timedelta(minutes=31)) and zs.laden()["fehler"] == ""


def test_nur_ein_pc_und_ordner_weg(ort):
    zs.einstellen(str(ort), 14)
    zs._aendern(laeuft={"wer": "PC-2", "seit": T.isoformat()})
    assert zs.pruefen(T + timedelta(minutes=5)) == ""
    with pytest.raises(ValueError, match="anderer PC"):
        zs.sichern(T + timedelta(minutes=5), von_hand=True)
    assert zs.pruefen(T + timedelta(hours=3))                          # PC-2 ist wohl abgestürzt
    ort.rename(ort.parent / "weg")
    with pytest.raises(ValueError, match="nicht erreichbar"):
        zs.pruefen(T + timedelta(days=1))
    assert zs.laden()["zuletzt"].startswith("2027-03-01")


def test_viel_weniger_dateien_loescht_nichts(ort):
    b = netz_kern.basis()
    for i in range(30):
        (b / f"liste{i}.xlsx").write_text("x")
    zs.einstellen(str(ort), 3)
    for i in range(5):
        zs.pruefen(T + timedelta(days=i))
    assert len(zs.vorhanden(ort)) == 4                                 # 3 Tage + erster Stand des Monats
    for i in range(30):
        (b / f"liste{i}.xlsx").unlink()
    assert "prüfen, ob Daten fehlen" in zs.pruefen(T + timedelta(days=5))
    zs.pruefen(T + timedelta(days=6))
    assert len(zs.vorhanden(ort)) == 6 and zs.problem(zs.laden(), T + timedelta(days=6))
    zs.sichern(T + timedelta(days=6, hours=1), von_hand=True)          # geprüft und bestätigt
    assert not zs.problem(zs.laden(), T + timedelta(days=6)) and len(zs.vorhanden(ort)) == 4


def test_aufheben():
    namen = [f"INNternat_Sicherung_2027-{m:02d}-{t:02d}_0800.zip" for m in (1, 2, 3) for t in range(1, 29)]
    namen += ["INNternat_Sicherung_2027-03-28_1200.zip", "Urlaub.zip"]
    weg = zs.zu_loeschen(namen, 5)
    bleibt = sorted(set(namen) - set(weg))
    assert bleibt == ["INNternat_Sicherung_2027-01-01_0800.zip", "INNternat_Sicherung_2027-02-01_0800.zip",
                      "INNternat_Sicherung_2027-03-01_0800.zip", *(f"INNternat_Sicherung_2027-03-{t}_0800.zip" for t in
                                                                   (24, 25, 26, 27)),
                      "INNternat_Sicherung_2027-03-28_1200.zip", "Urlaub.zip"]


def test_warnung_im_cockpit(ort, monkeypatch):
    d = {"ordner": "S:/x", "seit": T.isoformat(), "zuletzt": T.isoformat(), "versuch": T.isoformat(), "fehler": ""}
    fehler = d | {"fehler": "Der Ordner ist nicht erreichbar."}
    assert zs.problem({}, T) == "" and zs.problem(d, T + timedelta(days=20)) == ""      # Ferien: noch kein Versuch
    assert zs.problem(fehler, T + timedelta(days=3)) == ""
    assert "01.03.2027. Der Ordner ist nicht" in zs.problem(fehler, T + timedelta(days=4))
    haengt = d | {"versuch": (T + timedelta(days=5)).isoformat()}
    assert "nicht fertig" in zs.problem(haengt, T + timedelta(days=5, hours=1))
    assert "noch keinen Stand" in zs.problem(fehler | {"zuletzt": ""}, T + timedelta(days=1))
    assert kern.zweitsicherung_karte() is None
    zs._aendern(ordner="S:/x", zuletzt="2020-01-01T08:00:00", fehler="nicht erreichbar")
    k = kern.zweitsicherung_karte()
    assert k.stufe == "dringend" and k.zweite.zeigen == "einstellungen/sicherung"
    from modern import benutzer_kern as bk

    monkeypatch.setattr(bk, "ist_admin", lambda: False)
    assert kern.zweitsicherung_karte() is None
