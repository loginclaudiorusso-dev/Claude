"""4.0: Namen der Hilfsmittel-Ausgaben („Fr. Muster“, „A. Fiktiv“ …) mit der Teilnehmerliste aus dem Pivot abgleichen.
Erfundene Namen."""

from datetime import date

import pytest

from modern import hilfsmittel_kern as hk
from modern import namen_abgleich as nm
from modern import teilnehmer_kern as tk

H = date(2026, 12, 9)
PS = [tk.Person("Muster, Anna", "100001", "GS IK 2609", "2026-09-01", ""),
      tk.Person("Muster, Bernd", "100002", "GS EMR 2611", "2026-11-02", "2026-12-12"),
      tk.Person("Fiktiv, Clara", "100003", "GS RVL 2510", "2025-10-01", "2026-01-30"),
      tk.Person("Fiktiv, Clara", "100003", "GS IK 2603", "2026-03-01", ""),
      tk.Person("Beispielmann, Jona", "100004", "GS BFS 2606", "2026-06-01", "")]


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_zerlegen():
    assert nm.zerlegen("Fr. Muster") == ("muster", "")
    assert nm.zerlegen("A. Muster") == ("muster", "a")
    assert nm.zerlegen("Muster, Anna") == ("muster", "anna")
    assert nm.zerlegen("Anna Muster") == ("muster", "anna")
    assert nm.zerlegen("Herr Beispielmann") == ("beispielmann", "")


def test_kandidaten():
    namen = lambda t: [p.name for p in nm.kandidaten(t, PS, H)]  # noqa: E731
    assert sorted(namen("Fr. Muster")) == ["Muster, Anna", "Muster, Bernd"]      # zwei – Mensch entscheidet
    assert namen("A. Muster") == ["Muster, Anna"]                               # Anfangsbuchstabe
    assert namen("Hr. Beispielman") == ["Beispielmann, Jona"]                    # ein Buchstabe fehlt
    c = nm.kandidaten("Fiktiv", PS, H)
    assert len(c) == 1 and c[0].massnahme == "GS IK 2603"                       # laufende Maßnahme, einmal
    assert namen("Fr. Niemand") == []


def test_zuordnen_alle_und_kein_tn(ordner, monkeypatch):
    for art in ("Stuhl Wellpoint", "Stehpult", "Stuhl XXL", "Fußstütze"):
        hk.geraet_anlegen(art, heute=H)
    for art, name in (("Stuhl Wellpoint", "A. Muster"), ("Stehpult", "Fr. Muster"), ("Stuhl XXL", "Hr. Niemand"),
                      ("Fußstütze", "Fiktiv")):
        hk.ausgeben(art, name, heute=H, gruppe=hk.KURS)
    vs = nm.vorschlaege(H, ps=PS)
    assert [v.ausgabe.name for v in vs] == ["A. Muster", "Fiktiv", "Fr. Muster", "Hr. Niemand"]
    monkeypatch.setattr(tk, "personen", lambda d=None: PS)
    assert nm.alle_eindeutigen(H) == "2 Namen mit der Teilnehmerliste abgeglichen"
    aus = {a.art: a for a in hk.ausgaben()}
    assert aus["Stuhl Wellpoint"].name == "Muster, Anna" and aus["Stuhl Wellpoint"].tn == "100001"
    assert aus["Fußstütze"].name == "Fiktiv, Clara" and aus["Fußstütze"].name_geprueft == "tn"
    assert "Name abgeglichen: „A. Muster“ → Muster, Anna" in aus["Stuhl Wellpoint"].notiz
    p = PS[1]
    nm.zuordnen(aus["Stehpult"].id, p.name, p.tn, p.bis, p.massnahme)
    assert hk.ausgaben()[1].bis == "2026-12-12"                                  # Rückgabe = Maßnahmeende
    nm.kein_tn(aus["Stuhl XXL"].id)
    assert nm.vorschlaege(H, ps=PS) == []
    assert next(a for a in hk.ausgaben() if a.art == "Stuhl XXL").gruppe == "Mitarbeitende"
