"""4.4: Etikett ohne „Noch nicht erfasst“, Nachdruck einzelner Nummern, Nummernkreis je Standort. Erfundene Daten."""

from modern import hilfsmittel_handy as hh
from modern import hilfsmittel_kern as hk
from modern import standort_kern as sk

LINK = "https://docs.google.com/forms/d/e/X/viewform?usp=pp_url&entry.1=NR&entry.2=CODE"


def test_etikett_ohne_platzhalter():
    neu = hk.Geraet("a", "HM-0001", hh.NEU_ART)
    stuhl = hk.Geraet("b", "HM-0002", "Stuhl Wellpoint", haus="11", raum="309")
    html = hh.etiketten_html(LINK, [neu, stuhl], "geheim")
    assert hh.NEU_ART not in html and "Stuhl Wellpoint" in html and "Bitte nicht entfernen" in html


def test_nachdruck_nummern():
    gs = [hk.Geraet("a", "HM-0012", "X"), hk.Geraet("b", "HM-0015", "Y")]
    gefunden, fehlt = hh.nummern_aus("HM-0012; 15, hm-99", gs)
    assert [g.nr for g in gefunden] == ["HM-0012", "HM-0015"] and fehlt == ["hm-99"]


def test_nummernkreis_je_standort(monkeypatch):
    monkeypatch.setitem(sk._zustand, "aktiv", "GS")
    assert hk._nr(7) == "HM-0007"
    monkeypatch.setitem(sk._zustand, "aktiv", "WE")
    assert hk._nr(7) == "HM-WE-0007"
    assert hk._naechste_nr({"geraete": [{"nr": "HM-WE-0003"}, {"nr": "HM-0009"}]}) == 4
    gefunden, _f = hh.nummern_aus("3", [hk.Geraet("a", "HM-WE-0003", "X")])
    assert [g.nr for g in gefunden] == ["HM-WE-0003"]
