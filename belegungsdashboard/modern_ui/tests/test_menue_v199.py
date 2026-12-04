"""1.99: Werkzeuge unter dem Menüband (statt Zusatz-Registerkarte), Facility-Checks unter Schäden, technische Punkte
der Verwaltung unter Datei (nur mit Verwaltungszugang)."""

from types import SimpleNamespace as NS

from modern import benutzer_kern as bk
from modern import darstellung_modell as dk
from modern import menueband as mb
from modern import menueband_ui as mbu
from modern import rechte_kern as rk


def test_werkzeuge_unter_dem_menueband_einmal_fuer_alle():
    assert dk.bereinigen({})["werkzeuge_oben"] is False
    assert dk.bereinigen({"werkzeuge_oben": True})["werkzeuge_oben"] is False           # alte Konten umgestellt
    assert dk.bereinigen({"werkzeuge_oben": True, "wz_v": 2})["werkzeuge_oben"] is True  # danach frei (Datei › Optionen)


def test_facility_unter_schaeden():
    rs = {r.key: r for r in mb.reiter({})}
    schaeden = next(g for g in rs["zimmer"].gruppen if g.titel == "Schäden")
    assert [p.text for p in schaeden.punkte] == ["Defekte Zimmer", "Facility-Checks"]
    assert not any(g.titel == "Prüfgänge" for g in rs["reinigung"].gruppen)


def test_technik_unter_datei(monkeypatch):
    texte = [p.text for p in mb.DATEI]
    assert {"Automatisierung", "Versandprotokoll", "Ladezeiten"} <= set(texte)
    verw = [p.text.replace("\\u00ad", "") for g in {r.key: r for r in mb.reiter({})}["verwaltung"].gruppen for p in g.punkte]
    assert not {"Automatisierung", "Versandprotokoll", "Ladezeiten"} & set(verw)
    monkeypatch.setattr(bk, "aktuell", lambda: NS(admin=False, rechte=rk.vorlage("mitarbeiter")))
    assert "Ladezeiten" not in [p.text for p in mbu._datei_punkte()]                     # Mitarbeiter: ohne Technik
    monkeypatch.setattr(bk, "aktuell", lambda: NS(admin=True, rechte=[]))
    assert "Ladezeiten" in [p.text for p in mbu._datei_punkte()]
