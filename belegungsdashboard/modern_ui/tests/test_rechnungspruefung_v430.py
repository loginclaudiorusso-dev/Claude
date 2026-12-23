"""4.30: Rechnung der Reinigungsfirma lesen und mit der eigenen Aufstellung vergleichen. Alles erfunden."""

from decimal import Decimal

import openpyxl
import pytest

from modern import rechnung_lesen as rl
from modern import rechnungspruefung_kern as rp
from modern import reinigungskosten_kern as rk

TEXT = """
Musterfirma Sauber GmbH · Beispielweg 1 · 12345 Musterstadt
Rechnungsnummer: R-2026/118                                  Rechnungsdatum: 02.12.2026
Leistungszeitraum: 01.11.2026 - 30.11.2026
Pos.  Bezeichnung                               Menge   Einheit   Einzelpreis      Gesamt
1     Unterhaltsreinigung Liegenschaft              1   psch      4.331,16 €       4.331,16 €
2     Unterhaltsreinigung Zimmer                  100   St           3,00 €         300,00 €
3     Grundreinigung bei Auszug
      Wohnheimzimmer Haus 2                        50   St          17,375 €        868,75 €
4     Wasserhygiene Spülungen                      40   St           2,00 €          80,00 €
5     Abzug nicht erbrachte Leistung                                                -18,50 €
      Zwischensumme netto                                                         5.561,41 €
      zzgl. 19,00 % MwSt.                                                         1.056,67 €
      Rechnungsbetrag                                                             6.618,08 €
Bitte überweisen Sie den Betrag von 6.618,08 € bis zum 16.12.2026. IBAN DE00 0000 0000 0000 0000 00
"""


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    from modern import benutzer_kern as bk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path
    bk.setzen(None)


def _rechnung(text=TEXT):
    r = rl.Rechnung(art="PDF")
    rl._kopf(r, text)
    rl.zeilen_lesen(text.splitlines(), r)
    return rp.zuordnen(r)


def _auf(grund=45, satz="17.375"):
    zs = [rk.Zeile("turnus", "2026-11-01", "GS", "Haus", "T", "", 1, "", "4331.16")]
    zs += [rk.Zeile("unterhalt", "2026-11-02", "GS", "Z", f"UH{i}", "", 1, "3.00", "3.00") for i in range(100)]
    zs += [rk.Zeile("grundreinigung", "2026-11-03", "GS", "Z", f"GR{i}", "", 1, satz, str(rk.r2(Decimal(satz))))
           for i in range(grund)]
    zs += [rk.Zeile("wasserhygiene", "2026-11-03", "GS", "Z", f"WH{i}", "", 1, "2.00", "2.00") for i in range(40)]
    zs += [rk.Zeile("abzuege", "2026-11-12", "GS", "", "R-1", "", 1, "", "18.50")]
    a = rk.Aufstellung("2026-11", ["GS"], zs)
    rk._summieren(a)
    return a


def test_text_einer_rechnung_lesen():
    r = _rechnung()
    assert (r.nummer, r.datum, r.monat, r.netto, r.brutto) == ("R-2026/118", "2026-12-02", "2026-11", "5561.41", "6618.08")
    assert [(p.block, p.betrag, p.menge, p.einzel) for p in r.positionen] == [
        ("turnus", "4331.16", "1", "4331.16"), ("unterhalt", "300.00", "100", "3.00"),
        ("grundreinigung", "868.75", "50", "17.375"), ("wasserhygiene", "80.00", "40", "2.00"), ("abzuege", "-18.50", "", "")]
    assert r.positionen[2].text == "Grundreinigung bei Auszug Wohnheimzimmer Haus 2"
    assert r.positionen[0].text == "Unterhaltsreinigung Liegenschaft"
    assert rp.netto_hinweis(r.zu_dict()) == ""


def test_vergleich_nennt_den_grund():
    vs = {v.block: v for v in rp.vergleichen(_auf(), _rechnung().zu_dict()["positionen"])}
    assert [vs[b].stufe for b in ("turnus", "unterhalt", "wasserhygiene", "abzuege")] == ["ok"] * 4
    g = vs["grundreinigung"]
    assert g.stufe == "mehr" and g.text == "Menge: Rechnung 50, INNternat 45" and g.diff == Decimal("86.65")
    # gleiche Menge: nur Rundung (50 × 17,375 gegen 50 × 17,38) → stimmt
    assert all(v.stufe == "ok" for v in rp.vergleichen(_auf(50), _rechnung().zu_dict()["positionen"]))
    v = next(v for v in rp.vergleichen(_auf(50, "16.00"), _rechnung().zu_dict()["positionen"]) if v.block == "grundreinigung")
    assert v.text == "Preis: Rechnung 17,375 €, vereinbart 16,00 €"
    betreff, text = rp.rueckfrage(_rechnung().zu_dict(), rp.vergleichen(_auf(), _rechnung().zu_dict()["positionen"]))
    assert "R-2026/118" in betreff and "November 2026" in text and "Menge: Rechnung 50" in text and "Wasserhygiene" not in text


def test_unterhalt_in_einer_summe_offen_und_fremd():
    a = _auf(0)
    a.offen["grundreinigung"], a.fehlt["sonder"] = "34.75", 2
    vs = {v.block: v for v in rp.vergleichen(a, [
        {"text": "Unterhaltsreinigung lt. Vertrag", "betrag": "4631,16", "block": rp.UH_ALLE},
        {"text": "Fahrtkosten", "betrag": "50.00", "block": ""}])}
    assert vs[rp.UH_ALLE].stufe == "ok" and "turnus" not in vs
    assert "noch offen: 34,75 €" in vs["grundreinigung"].text and "2 Leistungen ohne Kostensatz" in vs["sonder"].text
    assert vs[""].stufe == "fremd" and vs["wasserhygiene"].stufe == "weniger" and "steht nicht" in vs["wasserhygiene"].text


def test_abzug_ohne_minus_und_vorschlaege():
    r = _rechnung(TEXT.replace("-18,50", "18,50"))
    assert r.positionen[-1].betrag == "-18.50"
    assert rp.block_vorschlag("Unterhaltsreinigung November") == rp.UH_ALLE
    p = _rechnung("1 Unterhaltsreinigung Zimmer 1.473 St 3,00 € 4.419,00 €").positionen[0]
    assert (p.text, p.menge, p.einzel) == ("Unterhaltsreinigung Zimmer", "1473", "3.00")
    assert rp.block_vorschlag("Fahrtkostenpauschale") == ""
    assert rp.block_vorschlag("Glasreinigung Fenster") == "sonder" and rp.block_vorschlag("Fahrtkosten") == ""
    assert rp.block_vorschlag("Fahrtkosten Dezember 2026", {"fahrtkosten": "sonder"}) == "sonder"


@pytest.mark.parametrize("text,monat", [("Rechnung für November 2026", "2026-11"), ("Leistungsmonat 9/2026", "2026-09"),
                                        ("Abrechnungszeitraum 01.02.2027 bis 28.02.2027", "2027-02"), ("vom 03.12.2026", "")])
def test_monat(text, monat):
    assert rl.monat_aus(text) == monat


CII = """<rsm:CrossIndustryInvoice xmlns:rsm="r" xmlns:ram="a" xmlns:udt="u">
<rsm:ExchangedDocument><ram:ID>X-7</ram:ID><ram:TypeCode>380</ram:TypeCode><ram:IssueDateTime>
<udt:DateTimeString format="102">20261202</udt:DateTimeString></ram:IssueDateTime></rsm:ExchangedDocument>
<rsm:SupplyChainTradeTransaction><ram:IncludedSupplyChainTradeLineItem>
<ram:SpecifiedTradeProduct><ram:Name>Grundreinigung Zimmer</ram:Name></ram:SpecifiedTradeProduct>
<ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>17.375</ram:ChargeAmount>
</ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement>
<ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="H87">50</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery>
<ram:SpecifiedLineTradeSettlement><ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>868.75
</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation></ram:SpecifiedLineTradeSettlement>
</ram:IncludedSupplyChainTradeLineItem><ram:ApplicableHeaderTradeSettlement><ram:BillingSpecifiedPeriod>
<ram:StartDateTime><udt:DateTimeString format="102">20261101</udt:DateTimeString></ram:StartDateTime>
</ram:BillingSpecifiedPeriod><ram:SpecifiedTradeAllowanceCharge><ram:ChargeIndicator><udt:Indicator>false</udt:Indicator>
</ram:ChargeIndicator><ram:ActualAmount>18.50</ram:ActualAmount><ram:Reason>Abzug Flur</ram:Reason>
</ram:SpecifiedTradeAllowanceCharge><ram:SpecifiedTradeSettlementHeaderMonetarySummation>
<ram:TaxBasisTotalAmount>850.25</ram:TaxBasisTotalAmount><ram:GrandTotalAmount>1011.80</ram:GrandTotalAmount>
</ram:SpecifiedTradeSettlementHeaderMonetarySummation></ram:ApplicableHeaderTradeSettlement>
</rsm:SupplyChainTradeTransaction></rsm:CrossIndustryInvoice>"""

UBL = """<Invoice xmlns="i" xmlns:c="c" xmlns:a="a"><c:ID>U-3</c:ID><c:IssueDate>2026-12-02</c:IssueDate>
<a:InvoicePeriod><c:StartDate>2026-11-01</c:StartDate></a:InvoicePeriod>
<a:LegalMonetaryTotal><c:TaxExclusiveAmount>80.00</c:TaxExclusiveAmount><c:TaxInclusiveAmount>95.20</c:TaxInclusiveAmount>
</a:LegalMonetaryTotal><a:InvoiceLine><c:InvoicedQuantity>40</c:InvoicedQuantity><c:LineExtensionAmount>80.00
</c:LineExtensionAmount><a:Item><c:Name>Wasserhygiene</c:Name></a:Item><a:Price><c:PriceAmount>2.00</c:PriceAmount></a:Price>
</a:InvoiceLine></Invoice>"""


def test_e_rechnung_auch_in_der_pdf(tmp_path):
    from pypdf import PdfWriter

    r = rl.xml_lesen(CII.encode())
    assert (r.nummer, r.datum, r.monat, r.netto, r.brutto) == ("X-7", "2026-12-02", "2026-11", "850.25", "1011.80")
    assert [(p.text, p.betrag, p.menge, p.einzel) for p in r.positionen] == [
        ("Grundreinigung Zimmer", "868.75", "50", "17.375"), ("Abzug Flur", "-18.50", "", "")]
    u = rl.xml_lesen(UBL.encode())
    assert (u.nummer, u.monat, u.netto, u.positionen[0].menge, u.positionen[0].betrag) == ("U-3", "2026-11", "80.00", "40", "80.00")
    g = rl.xml_lesen(UBL.replace("InvoiceLine", "CreditNoteLine").replace("<Invoice ", "<CreditNote ").replace(
        "</Invoice>", "</CreditNote>").encode())
    assert g.netto == "-80.00" and g.positionen[0].betrag == "-80.00"
    w = PdfWriter()
    w.add_blank_page(200, 200)
    w.write(tmp_path / "scan.pdf")
    assert "Scan" in rl.lesen(tmp_path / "scan.pdf").hinweise[0]
    w.add_attachment("factur-x.xml", CII.encode())
    w.write(tmp_path / "z.pdf")
    assert rl.lesen(tmp_path / "z.pdf").nummer == "X-7"
    for falsch in (b"<html/>", b"kaputt", b"<!DOCTYPE x [<!ENTITY a 'b'>]><Invoice/>"):
        with pytest.raises(ValueError):
            rl.xml_lesen(falsch)
    with pytest.raises(ValueError, match="PDF-, XML-"):
        rl.lesen(tmp_path / "x.docx")


def test_excel(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    for z in (["Rechnung Nr. E-12", None, None, None], ["Leistungsmonat 11/2026"], ["Leistung", "Anzahl", "Preis", "Summe"],
              ["Grundreinigung", 50, 17.375, 868.75], ["Liegenschaft pauschal", None, None, 1000],
              ["Summe netto", None, None, 1868.75]):
        ws.append(z)
    wb.save(tmp_path / "r.xlsx")
    r = rl.lesen(tmp_path / "r.xlsx")
    assert (r.nummer, r.monat, r.netto) == ("E-12", "2026-11", "1868.75")
    assert [(p.text, p.betrag, p.menge) for p in r.positionen] == [("Grundreinigung", "868.75", "50"),
                                                                  ("Liegenschaft pauschal", "1000.00", "")]


def test_speichern_doppelt_und_lernen(ordner, monkeypatch):
    monkeypatch.setattr(rk, "aufstellung", lambda m, st, heute=None: _auf())
    q = ordner / "rechnung.pdf"
    q.write_bytes(b"%PDF-")
    monkeypatch.setattr(rl, "lesen", lambda p: _rechnung())
    r = rp.einlesen(q, "2026-12", ["GS"])
    assert r["monat"] == "2026-11"
    r["positionen"].append({"text": "Fahrtkosten November", "betrag": "50,00", "menge": "", "einzel": "", "block": ""})
    with pytest.raises(ValueError, match="alle Positionen zuordnen"):
        rp.speichern(r, "ok")
    r["positionen"][-1]["block"] = "sonder"
    assert "reklamiert" in rp.speichern(r, "reklamiert")
    (g,) = rp.fuer("2026-11", ["GS"])
    assert g["id"] == "RE-0001" and g["positionen"][-1]["betrag"] == "50.00" and "quelle" not in g
    assert Decimal(g["ist"]) - Decimal(g["soll"]) == Decimal("136.65")
    from modern import netz_kern

    assert (netz_kern.basis() / g["datei"]).read_bytes() == b"%PDF-"
    with pytest.raises(ValueError, match="schon erfasst"):
        rp.speichern(rp.einlesen(q, "2026-12", ["GS"]), "offen")
    assert rp.block_vorschlag("Fahrtkosten Dezember", rp.laden()["zuordnung"]) == "sonder"
    assert "in Ordnung" in rp.speichern(g | {"notiz": "geklärt"}, "ok") and len(rp.laden()["rechnungen"]) == 1
    assert rp.fuer("2026-11", ["GS", "BP"]) == []
    rp.loeschen("RE-0001")
    assert rp.laden()["rechnungen"] == [] and (netz_kern.basis() / g["datei"]).exists()


def test_nur_vorgesetzte(ordner, monkeypatch):
    from modern import benutzer_kern as bk

    bk.setzen(bk.Konto("x", "Ohne Recht", "mitarbeiter", ["GS"], rechte=["operativ"]))
    with pytest.raises(ValueError):
        rp.speichern({"monat": "2026-11", "standorte": ["GS"], "positionen": []}, "ok")
