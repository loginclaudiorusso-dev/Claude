"""4.15: Gästegruppen (Verteilung Gästeetage → 5. Etage → weiter, Blockieren, Namen nachpflegen per Einfügen,
CSV und Excel) und Kontaktdaten der Mieter (Prüfung, Links). Erfundene Namen."""

from datetime import date
import pytest

from modern import gruppen_kern as gg
from modern import mieter_kontakt as mko

VON, BIS = date(2027, 5, 3), date(2027, 5, 7)


@pytest.fixture
def goslar(tmp_path, monkeypatch):
    from belegung import aenderungen
    from modern import kern, standort_kern  # noqa: F401

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    standort_kern.waehlen("GS", merken_=False)
    yield tmp_path
    aenderungen.verlauf_leeren()


def k(zid, haus, etage, nummer, betten=1, gaeste=False):
    return gg.Kandidat(zid, haus, etage, nummer, betten, gaeste)


GAESTE = [k(f"G{i}", "2", "6", 600 + i, gaeste=True) for i in range(1, 6)]           # 5 Gästezimmer
FUENF = [k(f"F{i}", "2", "5", 500 + i) for i in range(1, 4)]                         # 3 Zimmer 5. OG
VIER = [k(f"V{i}", "2", "4", 400 + i) for i in range(1, 4)]
ANDERS = [k("A1", "3.1", "1", 101)]


# ---- Verteilung (rein) ------------------------------------------------------------------------------------------------

def test_passt_auf_die_gaesteetage():
    v = gg.verteilen(ANDERS + VIER + FUENF + GAESTE, 4)
    assert [z["zid"] for z in v.zimmer] == ["G1", "G2", "G3", "G4"] and v.fehlen == 0
    assert v.text() == "4 Gästeetage"


def test_ueberlauf_zuerst_in_die_5_etage():
    v = gg.verteilen(ANDERS + VIER + FUENF + GAESTE, 7)
    assert [z["zid"] for z in v.zimmer] == ["G1", "G2", "G3", "G4", "G5", "F1", "F2"]
    assert v.text() == "5 Gästeetage, 2 Haus 2 · 5. OG"


def test_5_etage_voll_dann_naechste_etage_dann_anderes_haus():
    v = gg.verteilen(ANDERS + VIER + FUENF + GAESTE, 12)
    assert [z["zid"] for z in v.zimmer][5:] == ["F1", "F2", "F3", "V1", "V2", "V3", "A1"]
    assert [z["stufe"] for z in v.zimmer][5:] == [1, 1, 1, 2, 2, 2, 3]


def test_zu_wenig_platz():
    v = gg.verteilen(GAESTE, 8)
    assert v.fehlen == 3 and "es fehlen 3 Plätze" in v.text()


def test_voll_nutzt_doppelzimmer():
    dz = [k("D1", "2", "6", 601, betten=2, gaeste=True), k("D2", "2", "6", 602, betten=2, gaeste=True)]
    assert len(gg.verteilen(dz + FUENF, 4, "voll").zimmer) == 2
    assert [z["plaetze"] for z in gg.verteilen(dz + FUENF, 3, "voll").zimmer] == [2, 1]
    assert len(gg.verteilen(dz + FUENF, 4, "einzeln").zimmer) == 4           # eine Person je Zimmer


def test_gaesteetage_voll_dann_trotzdem_nahe_dran():
    """Gästeetage belegt (nicht unter den Kandidaten): Nähe bleibt auf die Gästeetage bezogen."""
    v = gg.verteilen(ANDERS + VIER + FUENF, 4, gast=("2", 6))
    assert [z["zid"] for z in v.zimmer] == ["F1", "F2", "F3", "V1"]


def test_tierzimmer_zuletzt():
    tier = [k("T1", "2", "5", 520)]
    tier[0].tiere = True
    v = gg.verteilen(tier + FUENF + VIER, 4, gast=("2", 6))
    assert [z["zid"] for z in v.zimmer] == ["F1", "F2", "F3", "T1"]


def test_ohne_gaestezimmer_trotzdem_verteilbar():
    v = gg.verteilen(FUENF + VIER, 2)
    assert v.fehlen == 0 and len(v.zimmer) == 2


# ---- Mit dem Zimmerplan -----------------------------------------------------------------------------------------------

def test_anlegen_blockiert_und_verteilt(goslar):
    from belegung import zimmerplan as zp

    frei = gg.kandidaten(zp.laden().lage, VON, BIS)
    n_gast = sum(1 for x in frei if x.gaeste)
    text = gg.anlegen("Schulklasse 9b", VON, BIS, n_gast + 3)
    assert f"{n_gast} Gästeetage, 3 Haus 2 · 5. OG" in text
    g = gg.laden()[0]
    assert len(g.plaetze) == n_gast + 3 and g.benannt == 0
    st = zp.laden()
    reha = zp.Bedarf("y", "Reha, Bea", "GS KBM", "Reha", VON, BIS, "w")
    fuenf = [z["zid"] for z in g.zimmer if z["stufe"] == 1]
    assert all(zp.passt(st.lage, st.lage.zimmer[z], reha) is not None for z in fuenf)   # blockiert
    assert not set(fuenf) & {x.zid for x in gg.kandidaten(st.lage, VON, BIS)}            # nicht für andere Gruppen
    # ausgeschlossen: EMR-Zimmer, Tier-UG, Mieter-Haus, Flurbad
    assert all(not (z.haus == "6" or zp.nur_emr(z) or zp.nur_tier(z) or z.nur_maenner)
               for z in (st.lage.zimmer[x["zid"]] for x in g.zimmer))


def test_zu_gross_meldet_fehlende_plaetze(goslar):
    from belegung import zimmerplan as zp

    frei = len(gg.kandidaten(zp.laden().lage, VON, BIS))
    with pytest.raises(ValueError, match=f"es fehlen {gg.MAX_PERSONEN - frei + 0} Plätze" if frei < gg.MAX_PERSONEN
                       else "es fehlen"):
        if frei >= gg.MAX_PERSONEN:
            gg.anlegen("Erste", VON, BIS, gg.MAX_PERSONEN)
            gg.anlegen("Zweite", VON, BIS, frei - gg.MAX_PERSONEN + 5)
        else:
            gg.anlegen("Riesengruppe", VON, BIS, gg.MAX_PERSONEN)
    with pytest.raises(ValueError, match="Gruppennamen"):
        gg.anlegen("  ", VON, BIS, 3)
    with pytest.raises(ValueError, match="Abreise"):
        gg.anlegen("X", BIS, VON, 3)


def test_namen_einfuegen_und_regel_ausnahme(goslar):
    from belegung import zimmerplan as zp

    n_gast = sum(1 for x in gg.kandidaten(zp.laden().lage, VON, BIS) if x.gaeste)
    gg.anlegen("Chor Nord", VON, BIS, n_gast + 1)
    g = gg.laden()[0]
    text = "\n".join(f"Sänger{i}, Kim; w" for i in range(n_gast)) + "\nÜberlauf, Lea; w"
    assert f"{n_gast + 1} Namen" in gg.namen_uebernehmen(g.id, gg.namen_parsen(text))
    g = gg.laden()[0]
    letzter = g.plaetze[-1]
    assert letzter.name == "Überlauf, Lea" and letzter.zimmer.startswith("GS-2-5")
    st = zp.laden()
    zt = {z["person"]: z["zimmer"] for z in zp.zuweisungen_laden()}
    assert zt[letzter.schluessel] == letzter.zimmer
    b = next(x for x in st.bedarf if x.schluessel == letzter.schluessel)
    assert zp.passt(st.lage, st.lage.zimmer[letzter.zimmer], b, {b.schluessel}) is None    # Ausnahme für die Gruppe
    fremd = zp.Bedarf("x", "Fremd, Ali", "Gast", "Gast", VON, BIS, "m")
    assert zp.passt(st.lage, st.lage.zimmer[letzter.zimmer], fremd) is not None          # nicht für andere Gäste


def test_namen_zu_viele_doppelt_und_aktualisieren(goslar):
    gg.anlegen("Kleine Gruppe", VON, BIS, 2)
    g = gg.laden()[0]
    with pytest.raises(ValueError, match="nur 2 freie Plätze"):
        gg.namen_uebernehmen(g.id, gg.namen_parsen("A, B\nC, D\nE, F"))
    with pytest.raises(ValueError, match="doppelt"):
        gg.namen_uebernehmen(g.id, gg.namen_parsen("A, B\nA, B"))
    gg.namen_uebernehmen(g.id, gg.namen_parsen("Muster, Erika"))
    gg.namen_uebernehmen(g.id, gg.namen_parsen("Muster, Erika; w"))                   # gleicher Name: aktualisiert
    g = gg.laden()[0]
    assert g.benannt == 1
    from belegung import anreiseliste

    p = next(p for p in anreiseliste.laden()[0] if p.name == "Muster, Erika")
    assert p.geschlecht == "w" and p.gruppe == "Gast" and "Kleine Gruppe" in p.bemerkung
    assert "aus der Gruppe" in gg.name_entfernen(g.id, g.plaetze[0].platz)
    assert gg.laden()[0].benannt == 0
    assert not any(p.name == "Muster, Erika" for p in anreiseliste.laden()[0])


def test_aendern_behaelt_zimmer_der_namen_und_aufloesen(goslar):
    gg.anlegen("Seminar", VON, BIS, 3)
    g = gg.laden()[0]
    gg.namen_uebernehmen(g.id, gg.namen_parsen("Eins, Ada"))
    zimmer_ada = gg.laden()[0].plaetze[0].zimmer
    gg.aendern(g.id, "Seminar Süd", VON, BIS, 5)
    g = gg.laden()[0]
    assert g.name == "Seminar Süd" and len(g.plaetze) == 5 and g.plaetze[0].zimmer == zimmer_ada
    with pytest.raises(ValueError, match="Zeitraum"):
        gg.aendern(g.id, "Seminar Süd", VON, date(2027, 5, 9), 5)
    gg.namen_uebernehmen(g.id, gg.namen_parsen("Zwei, Bo"))
    with pytest.raises(ValueError, match="schon 2 Namen"):
        gg.aendern(g.id, "Seminar Süd", VON, BIS, 1)
    from modern import kontingent_kern as kk

    assert any(x.id == g.kontingent for x in kk.laden())
    assert "2 Gäste bleiben" in gg.aufloesen(g.id)
    assert gg.laden() == [] and not any(x.id == g.kontingent for x in kk.laden())


# ---- Import ----------------------------------------------------------------------------------------------------------

def test_namen_parsen_varianten():
    rows = gg.namen_parsen("Nachname\tVorname\tGeschlecht\nMuster\tErika\tw\nMax Beispiel\nRoth, Lia ; m\n\n")
    assert [(r["nachname"], r["vorname"], r["geschlecht"]) for r in rows] == [
        ("Muster", "Erika", "w"), ("Beispiel", "Max", ""), ("Roth", "Lia", "m")]


@pytest.mark.parametrize("kodierung,trenner", [("utf-8-sig", ";"), ("utf-8", ","), ("cp1252", ";"), ("cp1252", "\t")])
def test_csv_import(kodierung, trenner):
    text = trenner.join(gg.SPALTEN) + "\r\n" + trenner.join(["Müller", "Jörg", "m", "04.05.2027", "", "Rollstuhl"])
    rows = gg.datei_lesen("liste.csv", text.encode(kodierung))
    assert rows[0]["nachname"] == "Müller" and rows[0]["vorname"] == "Jörg" and rows[0]["anreise"] == "04.05.2027"
    assert rows[0]["bemerkung"] == "Rollstuhl"


def test_vorlage_ist_lesbar():
    rows = gg.datei_lesen("vorlage.csv", gg.vorlage_csv())
    assert [r["nachname"] for r in rows] == ["Muster", "Beispiel"]


def test_excel_import(tmp_path):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["Name", "Geschlecht", "Anreise"])
    ws.append(["Muster, Erika", "weiblich", date(2027, 5, 4)])
    ws.append([None, None, None])
    p = tmp_path / "gruppe.xlsx"
    wb.save(p)
    rows = gg.datei_lesen(p)
    assert len(rows) == 1 and rows[0]["nachname"] == "Muster" and rows[0]["vorname"] == "Erika"
    assert gg._geschlecht(rows[0]["geschlecht"]) == "w" and gg._datum(rows[0]["anreise"]) == date(2027, 5, 4)


def test_import_fehler_mit_zeilennummer(goslar):
    with pytest.raises(ValueError, match="Nachname"):
        gg.tabelle_lesen([["Vorname"], ["Erika"]])
    with pytest.raises(ValueError, match="nicht lesbar|ungültig|Excel"):
        gg.datei_lesen("liste.pdf", b"%PDF")
    gg.anlegen("Datumstest", VON, BIS, 2)
    g = gg.laden()[0]
    zeilen = gg.tabelle_lesen([list(gg.SPALTEN), ["A", "B", "x", "", "", ""], ["C", "D", "", "01.01.2027", "", ""]])
    with pytest.raises(ValueError) as e:
        gg.namen_uebernehmen(g.id, zeilen)
    assert "Zeile 2" in str(e.value) and "Zeile 3" in str(e.value)


# ---- Mieter-Kontakt --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gut", ["erika.muster@beispiel.de", "a+b@sub.beispiel.org", "  x@y.de  ", ""])
def test_email_gueltig(gut):
    assert mko.email_pruefen(gut) == gut.strip()


@pytest.mark.parametrize("schlecht", ["erika", "a@b", "a@@b.de", "a b@c.de", "a@b..de", "a@b.d", "@b.de"])
def test_email_ungueltig(schlecht):
    with pytest.raises(ValueError, match="E-Mail"):
        mko.email_pruefen(schlecht)


@pytest.mark.parametrize("nr,link", [("05321 123456", "tel:+495321123456"), ("+49 (0)5321-12 34 56", None),
                                     ("0049 5321 123456", "tel:+495321123456"), ("0151/2345678", "tel:+491512345678")])
def test_telefon_gueltig_und_link(nr, link):
    assert mko.telefon_pruefen(nr) == " ".join(nr.split())
    if link:
        assert mko.tel_link(nr) == link


@pytest.mark.parametrize("schlecht", ["12345", "0532a1234", "05321+123", "1" * 21, "abc"])
def test_telefon_ungueltig(schlecht):
    with pytest.raises(ValueError, match="Telefonnummer"):
        mko.telefon_pruefen(schlecht)


def test_links_leer():
    assert mko.tel_link("") == "" and mko.mail_link("") == "" and mko.mail_link("a@b.de") == "mailto:a@b.de"


def test_telefon_speichern_und_umbenennen(goslar):
    mko.telefon_setzen("26-001", "05321 1234")
    assert mko.telefon("26-001") == "05321 1234"
    mko.umbenennen("26-001", "26-002")
    assert mko.telefon("26-001") == "" and mko.telefon("26-002") == "05321 1234"
    mko.telefon_setzen("26-002", "")
    assert mko.alle() == {}


def test_vertrag_prueft_kontakt(goslar, monkeypatch):
    from modern import mieter_kern as mk

    monkeypatch.setattr(mk, "_recht", lambda: None)
    with pytest.raises(ValueError, match="E-Mail"):
        mk._neuer_vertrag({"nr": "26-001", "von": VON, "email": "kaputt", "telefon": ""})
    with pytest.raises(ValueError, match="Telefonnummer"):
        mk._neuer_vertrag({"nr": "26-001", "von": VON, "email": "", "telefon": "abc"})
