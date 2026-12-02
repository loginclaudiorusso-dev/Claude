"""1.94: Externe Programme (Beispiel Gebäudereinigung) über „Programme“ starten – Pfad als Einstellung, nie im Code."""

import pytest

from modern import programme_kern as pk


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    # 1.95: Gebäudereinigung ist eingebaut – der Mechanismus für externe Programme bleibt (hier mit Beispiel-Eintrag)
    monkeypatch.setattr(pk, "EXTERN", {"gebaeudereinigung": ("Gebäudereinigung", "extern")})
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    return tmp_path


def test_pfad_je_pc_vor_allen(ordner):
    assert pk.pfad("gebaeudereinigung") == ("", "")
    with pytest.raises(ValueError):
        pk.setzen("gebaeudereinigung", r"C:\Programme\liesmich.txt")
    with pytest.raises(ValueError):
        pk.setzen("gibt_es_nicht", r"C:\x.exe")
    pk.setzen("gebaeudereinigung", r'"\\server\freigabe\reinigung\starten.bat"', fuer_alle=True)   # Anführungszeichen weg
    assert pk.pfad("gebaeudereinigung") == (r"\\server\freigabe\reinigung\starten.bat", "alle")
    pk.setzen("gebaeudereinigung", r"D:\Beispiel\reinigung\starten.bat")
    assert pk.pfad("gebaeudereinigung") == (r"D:\Beispiel\reinigung\starten.bat", "PC")
    assert "entfernt" in pk.setzen("gebaeudereinigung", "")
    assert pk.pfad("gebaeudereinigung")[1] == "alle"


def test_starten_im_ordner_der_datei(ordner):
    with pytest.raises(ValueError, match="noch kein Pfad"):
        pk.starten("gebaeudereinigung")
    bat = ordner / "app" / "starten.bat"
    pk.setzen("gebaeudereinigung", str(bat))
    with pytest.raises(ValueError, match="nicht gefunden"):
        pk.starten("gebaeudereinigung")
    bat.parent.mkdir()
    bat.write_text("@echo off\n", encoding="utf-8")
    aufrufe = []
    assert "wird gestartet" in pk.starten("gebaeudereinigung", _start=lambda p, cwd: aufrufe.append((p, cwd)))
    assert aufrufe == [(str(bat), str(bat.parent))]
