"""4.16: Wasserhygiene bei Leerstand (Spülungen je Monat) und Grundreinigung nach Auszügen unter den
Reinigungskosten – Berechnung, Einstellungen, Ablage je Standort und Abrechnung. Erfundene Daten."""

import json
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from modern import internat_reinigung as ir

D = date


# ---- Leerstand und Spültermine (rein) ---------------------------------------------------------------------------------

def test_beispiel_aus_dem_plan():
    """Leer seit 20.02., Schwelle 7, Intervall 7 → 27.02., dann 06., 13., 20., 27.03. → 4 Spülungen im März."""
    belegt = [(D(2026, 1, 1), D(2026, 2, 19))]                                 # Auszug am 19.02. (letzter Tag)
    zs = ir.wasserhygiene_zimmer("Z1", belegt, 2026, 3, 7, 7, heute=D(2026, 3, 15))
    assert len(zs) == 1 and zs[0].leer_seit == D(2026, 2, 20)
    assert zs[0].termine == [D(2026, 3, 6), D(2026, 3, 13), D(2026, 3, 20), D(2026, 3, 27)]
    assert (zs[0].ist, zs[0].prognose) == (2, 2) and zs[0].offen_ende


def test_kurzer_leerstand_keine_spuelung():
    belegt = [(D(2026, 3, 1), D(2026, 3, 10)), (D(2026, 3, 15), D(2026, 3, 31))]   # 4 Tage leer
    assert ir.wasserhygiene_zimmer("Z", belegt, 2026, 3, 7, 7, D(2026, 3, 31)) == []


def test_leerstand_endet_mit_einzug():
    belegt = [(D(2026, 3, 20), D(2026, 6, 30))]                                # leer bis 19.03.
    zs = ir.wasserhygiene_zimmer("Z", belegt, 2026, 3, 7, 7, D(2026, 3, 31))
    assert zs and max(zs[0].termine) <= D(2026, 3, 19) and not zs[0].offen_ende


def test_monatsgrenze_und_intervall():
    assert ir.spueltermine(D(2026, 1, 30), D(2026, 2, 28), 3, 3)[:3] == [D(2026, 2, 2), D(2026, 2, 5), D(2026, 2, 8)]
    zs = ir.wasserhygiene_zimmer("Z", [(D(2025, 1, 1), D(2026, 1, 29))], 2026, 2, 3, 3, D(2026, 1, 1))
    assert zs[0].termine[0] == D(2026, 2, 2) and zs[0].ist == 0                 # alles Prognose


def test_nie_belegt_zaehlt_als_leer():
    zs = ir.wasserhygiene_zimmer("Z", [], 2026, 3, 7, 7, D(2026, 3, 1))
    assert len(zs[0].termine) in (4, 5) and zs[0].leer_seit < D(2025, 3, 1)       # wöchentlich, Leerstand seit Rückblick


def test_leer_phasen():
    ph = ir.leer_phasen([(D(2026, 3, 3), D(2026, 3, 4)), (D(2026, 3, 4), D(2026, 3, 6))], D(2026, 3, 1), D(2026, 3, 10))
    assert ph == [(D(2026, 3, 1), D(2026, 3, 2)), (D(2026, 3, 7), D(2026, 3, 10))]


# ---- Grundreinigung (rein) --------------------------------------------------------------------------------------------

def zimmer(zid, betten=1, haus="2", gaeste=False):
    return SimpleNamespace(id=zid, betten=betten, haus=haus, gaeste=gaeste)


def reinigung(tag, z, *personen):
    return SimpleNamespace(tag=tag, zimmer=z, auszug=[SimpleNamespace(person=p) for p in personen])


SAETZE = {"einzel": "40.00", "doppel": "55.00", "gaeste": "45.00", "mieter": "80.00"}


def test_grundreinigung_zaehlweise_und_kategorien():
    rs = [reinigung(D(2026, 3, 5), zimmer("E1"), "a"),
          reinigung(D(2026, 3, 6), zimmer("D1", 2), "b", "c"),                  # Doppelzimmer: beide am selben Tag
          reinigung(D(2026, 3, 7), zimmer("G1", gaeste=True), "d"),
          reinigung(D(2026, 3, 8), zimmer("M1", haus="6"), "mv:1"),
          reinigung(D(2026, 3, 9), zimmer("K1"), "kontingent:g1:1"),           # Blockierung ist kein Auszug
          reinigung(D(2026, 4, 1), zimmer("E2"), "e"),                          # anderer Monat
          reinigung(D(2026, 3, 10), zimmer("E3"))]                              # nur Vorbereiten, kein Auszug
    z = ir.grundreinigung_zeilen(rs, 2026, 3, SAETZE, "zimmer_tag", D(2026, 3, 6), {"6"})
    assert [(x.zimmer, x.kategorie, x.anzahl, x.betrag, x.ist) for x in z] == [
        ("E1", "einzel", 1, "40.00", True), ("D1", "doppel", 1, "55.00", True), ("G1", "gaeste", 1, "45.00", False),
        ("M1", "mieter", 1, "80.00", False)]
    p = ir.grundreinigung_zeilen(rs, 2026, 3, SAETZE, "person", D(2026, 3, 6), {"6"})
    assert [x.anzahl for x in p] == [1, 2, 1, 1] and p[1].betrag == "110.00"


def test_grundreinigung_satz_fehlt():
    z = ir.grundreinigung_zeilen([reinigung(D(2026, 3, 5), zimmer("E1"), "a")], 2026, 3, {"einzel": ""},
                                 "zimmer_tag", D(2026, 3, 1), set())
    assert z[0].satz == "" and z[0].betrag == ""


# ---- Einstellungen ----------------------------------------------------------------------------------------------------

def test_normieren():
    assert ir.wh_norm({"schwelle_tage": "3", "intervall_tage": 3, "preis": "4,5"})["preis"] == "4.50"
    assert ir.gr_norm({"saetze": {"einzel": "1.234,50"}})["saetze"]["einzel"] == "1234.50"
    for kaputt in ({"schwelle_tage": 0}, {"intervall_tage": 91}, {"preis": "abc"}, {"preis": "-1"}):
        with pytest.raises(ValueError):
            ir.wh_norm(kaputt)
    with pytest.raises(ValueError):
        ir.gr_norm({"zaehlweise": "falsch"})
    wh, gg, abr = ir.einstellungen({"wasserhygiene": {"schwelle_tage": "x"}, "grundreinigung": {"zaehlweise": "?"}})
    assert wh == ir.STANDARD_WH and gg["zaehlweise"] == "zimmer_tag" and abr is True


# ---- Mit dem Zimmerplan, Ablage und Abrechnung ------------------------------------------------------------------------

@pytest.fixture
def goslar(tmp_path, monkeypatch):
    from belegung import aenderungen
    from modern import kern, netz_kern, standort_kern  # noqa: F401

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setattr(netz_kern, "basis", lambda: tmp_path)
    aenderungen.verlauf_leeren()
    standort_kern.waehlen("GS", merken_=False)
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_berechnen_mit_zimmerplan(goslar):
    from belegung import zimmerplan as zp
    from belegung.gebaeudeplan import Belegung

    st = zp.laden()
    lage = st.lage
    z_dz = next(z for z in lage.zimmer.values() if z.aktiv and z.betten > 1 and not z.nur_maenner)
    z_flur = next((z for z in lage.zimmer.values() if z.aktiv and z.nur_maenner), None)
    z_sperr = next(z for z in lage.zimmer.values() if z.aktiv and z.betten == 1 and not z.nur_maenner)
    for zid in lage.belegungen:
        lage.belegungen[zid] = []
    lage.belegungen[z_dz.id] = [Belegung(z_dz.id, D(2026, 1, 1), D(2026, 12, 31), "belegt", name="Halb, Anna")]
    lage.belegungen[z_sperr.id] = [Belegung(z_sperr.id, D(2026, 1, 1), D(2026, 12, 31), "gesperrt", grund="Renovierung")]
    m = ir.berechnen(st, 2026, 3, D(2026, 3, 31), {"wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7}})
    gespuelt = {w["zimmer"] for w in m.wh}
    assert z_dz.id not in gespuelt                                    # Doppelzimmer halb belegt → nicht leer
    assert z_sperr.id in gespuelt                                     # Sperrung zählt als leer
    if z_flur is not None:
        assert z_flur.id not in gespuelt                              # Bad über den Flur ausgenommen
        m2 = ir.berechnen(st, 2026, 3, D(2026, 3, 31), {"wasserhygiene": {"flurbad_ausnehmen": False}})
        assert z_flur.id in {w["zimmer"] for w in m2.wh}
    assert m.wh_anzahl == sum(len(w["termine"]) for w in m.wh) and m.wh_betrag == ""
    m3 = ir.berechnen(st, 2026, 3, D(2026, 3, 31), {"wasserhygiene": {"preis": "5"}})
    assert Decimal(m3.wh_betrag) == 5 * m3.wh_anzahl


def test_ablage_und_abrechnung(goslar, monkeypatch):
    from modern import gebaeudereinigung_kern as gr

    heute = date.today()
    ir.ablegen(heute)
    p = goslar / ir.ABLAGE.format(kurz="GS")
    d = json.loads(p.read_text(encoding="utf-8"))
    monat = f"{heute:%Y-%m}"
    assert monat in d["monate"] and len(d["monate"]) == 3
    # Werte für die Abrechnung vorgeben
    d["monate"][monat].update(wh_anzahl=4, wh_betrag="20.00", gr_betrag="110.00", gr_fehlt=[])
    p.write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(gr, "einstellungen", lambda: {**gr.STANDARD, "internat_abrechnung": True})
    ab = gr.abrechnung(heute.year, heute.month, ["GS"], rb={"raeume": [], "raumgruppen": {}}, v=gr.vorgaenge())
    z = ab["zeilen"][0]
    assert ab["internat"] and z["wasserhygiene"] == Decimal("20.00") and z["grundreinigung"] == Decimal("110.00")
    assert z["netto"] == Decimal("130.00") and ab["summe"]["grundreinigung"] == Decimal("110.00")
    # abgeschaltet
    aus = gr.abrechnung(heute.year, heute.month, ["GS"], rb={"raeume": [], "raumgruppen": {}}, v=gr.vorgaenge(),
                        einst={**gr.STANDARD, "internat_abrechnung": False})
    assert not aus["internat"] and "wasserhygiene" not in aus["zeilen"][0]
    # fehlender Satz → Hinweis
    d["monate"][monat].update(gr_fehlt=["doppel"], wh_betrag="")
    p.write_text(json.dumps(d), encoding="utf-8")
    s = ir.summen(["GS", "BP"], monat)
    assert "BP" not in s and "Satz fehlt: Doppelzimmer" in s["GS"]["hinweis"] and "Preis je Spülung" in s["GS"]["hinweis"]


def test_einstellungen_speichern(goslar, monkeypatch):
    from modern import gebaeudereinigung_kern as gr
    from modern import gr_zugriff as gz

    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    gr.einstellungen_speichern({"wasserhygiene": {"schwelle_tage": 3, "intervall_tage": 3, "preis": "2,50"},
                                "grundreinigung": {"saetze": {"einzel": "40"}}, "internat_abrechnung": False})
    wh, gg, abr = ir.einstellungen()
    assert wh["schwelle_tage"] == 3 and wh["preis"] == "2.50" and gg["saetze"]["einzel"] == "40.00" and abr is False
    with pytest.raises(ValueError):
        gr.einstellungen_speichern({"wasserhygiene": {"schwelle_tage": 0}})


def test_einstellungen_nur_admin(goslar, monkeypatch):
    from modern import gebaeudereinigung_kern as gr
    from modern import gr_zugriff as gz

    monkeypatch.setattr(gz, "rolle", lambda konto=None: "vorgesetzt")
    with pytest.raises(ValueError):
        gr.einstellungen_speichern({"internat_abrechnung": False})


def test_monate_um():
    assert ir.monate_um(D(2026, 1, 15)) == [(2025, 12), (2026, 1), (2026, 2)]
    assert ir.monate_um(D(2026, 12, 1)) == [(2026, 11), (2026, 12), (2027, 1)]
