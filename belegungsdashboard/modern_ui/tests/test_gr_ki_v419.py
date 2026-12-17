"""4.19: Lokale KI in der Gebäudereinigung – Malus-Entwurf (nur Vorgesetzte, nur vorausfüllen, Katalog-Code und
Bezüge geprüft) und Musteranalyse (Zahlen von INNternat, KI ordnet nur ein). Erfundene Daten."""

import contextlib
from datetime import datetime

import pytest

from belegung import speicher
from modern import benutzer_kern as bk
from modern import gebaeudereinigung_kern as gr
from modern import gr_ki
from modern import gr_zugriff as gz
from modern import ki_kern as kk

T = datetime(2026, 12, 17, 10, 0)


class Anbieter:
    def __init__(self, *antworten):
        self.antworten, self.anfragen = list(antworten), []

    def json_antwort(self, system, daten, schema):
        self.anfragen.append((system, daten))
        a = self.antworten.pop(0) if len(self.antworten) > 1 else self.antworten[0]
        if isinstance(a, Exception):
            raise a
        return a


@pytest.fixture
def d(tmp_path, monkeypatch):
    from modern import netz_kern

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    monkeypatch.delenv(kk.ENV_AUS, raising=False)
    monkeypatch.setattr(netz_kern, "sperre", contextlib.nullcontext)
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {k: True for k in kk.BEREICHE}})
    kk.pause_aufheben()
    yield tmp_path
    kk.pause_aufheben()
    bk.setzen(None)


def reklamation():
    v = gr.vorgaenge()
    v["reklamationen"].append({"id": "R-0001", "standort": "GS", "raum": "", "art": "unterhalt", "quelle": "",
                               "status": "abgelaufen", "frist": 24, "beschreibung": "Sanitärbereich Haus 7 am 14.12. nicht gereinigt",
                               "frist_bis": "2026-12-15T10:00:00", "erstellt": "2026-12-14T10:00:00",
                               "nachrichten": [{"zeit": "2026-12-14T10:00:00", "von": "Frau Fiktiv",
                                                "text": "Reklamation angelegt"}], "ticket": ""})
    gr._schreiben(gr.VORGAENGE, v)
    return "R-0001"


# ---- Malus-Entwurf ----------------------------------------------------------------------------------------------------

def test_entwurf_mit_ki(d):
    rid = reklamation()
    a = Anbieter({"passt": True, "code": "UNT", "begruendung": "Die Unterhaltsreinigung im Sanitärbereich wurde am "
                  "14.12. nicht erbracht. Die Frist von 24 Stunden ist verstrichen.", "bezug": [rid]})
    erg = gr_ki.malus_entwurf(rid, a, T)
    assert erg["ok"] and erg["code"] == "UNT" and erg["quelle"] == "KI" and "Vier-Augen" in erg["hinweis"]
    daten = a.anfragen[0][1]
    assert {k["code"] for k in daten["katalog"]} >= {"UNT", "FRIST"} and "wert" not in daten["katalog"][0]  # keine Beträge
    assert gr.vorgaenge()["malus"] == []                                          # nichts gespeichert


@pytest.mark.parametrize("falsch", [{"code": "ERFUNDEN"}, {"bezug": ["R-9999"]},
                                    {"begruendung": "Es fehlen 500 Euro und 37 Stunden Reinigung im Bad."}])
def test_entwurf_verworfen_dann_regel(d, falsch):
    rid = reklamation()
    gut = {"passt": True, "code": "UNT", "begruendung": "Nicht erbracht.", "bezug": [rid]}
    erg = gr_ki.malus_entwurf(rid, Anbieter(gut | falsch), T)
    assert not erg["ok"] and erg["quelle"] == "Regel" and erg["code"] == "UNT"       # Regel-Code laut Reklamationsart
    assert rid in erg["begruendung"] and "verworfen" in erg["hinweis"]


def test_entwurf_kein_malus(d):
    rid = reklamation()
    erg = gr_ki.malus_entwurf(rid, Anbieter({"passt": True, "code": "KEIN", "begruendung": "Die Leistung wurde "
                                             "nachgeholt.", "bezug": [rid]}), T)
    assert not erg["ok"] and "keinen Malus-Grund" in erg["hinweis"]


def test_entwurf_nur_vorgesetzte(d, monkeypatch):
    rid = reklamation()
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "nutzer")
    with pytest.raises(ValueError):
        gr_ki.malus_entwurf(rid, Anbieter({}), T)


def test_entwurf_bereich_aus(d):
    rid = reklamation()
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {"reinigung_malus": False}})
    a = Anbieter({})
    erg = gr_ki.malus_entwurf(rid, a, T)
    assert a.anfragen == [] and erg["quelle"] == "Regel" and "ausgeschaltet" in erg["hinweis"]


# ---- Musteranalyse ----------------------------------------------------------------------------------------------------

RB = {"raeume": [{"id": "GS|H7|001", "standort": "GS", "gebaeude": "Goslar Haus 7", "raum_nr": "001",
                  "bezeichnung": "WC", "raumgruppe": "SAN"},
                 {"id": "GS|H7|002", "standort": "GS", "gebaeude": "Goslar Haus 7", "raum_nr": "002",
                  "bezeichnung": "Flur", "raumgruppe": "VER"}],
      "raumgruppen": {"SAN": {"bezeichnung": "Sanitär"}, "VER": {"bezeichnung": "Verkehrsfläche"}}}


def v_daten():
    def t(i, raum, tag, kat=""):
        return {"id": f"T-{i}", "standort": "GS", "raum": raum, "erstellt": f"2026-12-{tag:02d}T09:00:00",
                "kategorie": kat}
    def r(i, raum, quelle=""):
        return {"id": f"R-{i}", "standort": "GS", "raum": raum, "erstellt": "2026-12-10T09:00:00", "art": "unterhalt",
                "quelle": quelle}
    return {"tickets": [t(1, "GS|H7|001", 14, "sanitaer"), t(2, "GS|H7|001", 14, "sanitaer"),
                        t(3, "GS|H7|001", 7, "sanitaer"), t(4, "GS|H7|002", 8)],
            "reklamationen": [r(1, "GS|H7|001", "frist"), r(2, "GS|H7|001")]}


def test_haeufungen_zaehlt():
    kz = gr_ki.haeufungen(v_daten(), RB, "2026-12", "2026-12", ["GS"])
    assert kz["Tickets gesamt"] == 4 and kz["Reklamationen gesamt"] == 2
    assert kz["Tickets · Raumgruppe Sanitär"] == 3 and kz["Tickets · Montag"] == 3      # 07. und 14.12. sind Montage
    assert kz["Fristüberschreitungen · Raumgruppe Sanitär"] == 1
    assert kz["Tickets+Reklamationen · Raum Goslar Haus 7 001 WC"] == 5
    assert kz["Tickets · Kategorie nicht eingeordnet"] == 1
    assert gr_ki.haeufungen(v_daten(), RB, "2026-11", "2026-11", ["GS"]) == {}


def test_analyse_mit_ki(d, monkeypatch):
    monkeypatch.setattr(gr, "vorgaenge", v_daten)
    monkeypatch.setattr(gr, "raumbuch", lambda: RB)
    a = Anbieter({"passt": True, "befunde": [{"titel": "Sanitär auffällig",
                                              "text": "Im Sanitärbereich gab es 3 Tickets und 1 Fristüberschreitung.",
                                              "beleg": ["Tickets · Raumgruppe Sanitär",
                                                        "Fristüberschreitungen · Raumgruppe Sanitär"]}],
                  "empfehlungen": ["Sanitär in Haus 7 öfter kontrollieren."]})
    erg = gr_ki.analyse("2026-12", "2026-12", ["GS"], a, T)
    assert erg["ok"] and erg["befunde"][0]["beleg"] == [("Tickets · Raumgruppe Sanitär", 3),
                                                       ("Fristüberschreitungen · Raumgruppe Sanitär", 1)]
    assert "Fiktiv" not in str(a.anfragen[0][1]) and "betrag" not in str(a.anfragen[0][1]).lower()


@pytest.mark.parametrize("falsch", [
    {"befunde": [{"titel": "X", "text": "Es gab 99 Tickets.", "beleg": ["Tickets gesamt"]}]},       # erfundene Zahl
    {"befunde": [{"titel": "X", "text": "Viele Tickets.", "beleg": ["Erfundene Kennzahl"]}]},        # fremder Beleg
    {"befunde": [], "empfehlungen": ["Mehr Personal einstellen, 17 Stellen."]}])
def test_analyse_verworfen(d, monkeypatch, falsch):
    monkeypatch.setattr(gr, "vorgaenge", v_daten)
    monkeypatch.setattr(gr, "raumbuch", lambda: RB)
    erg = gr_ki.analyse("2026-12", "2026-12", ["GS"], Anbieter({"passt": True, "empfehlungen": []} | falsch), T)
    assert not erg["ok"] and erg["kennzahlen"]["Tickets gesamt"] == 4               # Zahlen bleiben trotzdem da


def test_analyse_zu_wenig_und_rechte(d, monkeypatch):
    monkeypatch.setattr(gr, "vorgaenge", lambda: {"tickets": [], "reklamationen": []})
    monkeypatch.setattr(gr, "raumbuch", lambda: RB)
    a = Anbieter({})
    erg = gr_ki.analyse("2026-12", "2026-12", ["GS"], a, T)
    assert not erg["ok"] and "Zu wenige" in erg["grund"] and a.anfragen == []
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "nutzer")
    with pytest.raises(ValueError):
        gr_ki.analyse("2026-12", "2026-12", ["GS"], a, T)
