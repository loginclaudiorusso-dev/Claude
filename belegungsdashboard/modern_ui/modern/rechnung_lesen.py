"""4.30: Rechnung der Reinigungsfirma lesen – E-Rechnung (XRechnung/ZUGFeRD), PDF mit Text oder Excel. Rein bis auf das
Öffnen der Datei; speichert nichts. Was nicht erkannt wird, steht in ``hinweise`` und lässt sich von Hand ergänzen."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

MONATE = ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november",
          "dezember"]


@dataclass
class Position:
    text: str
    betrag: str                    # netto, mit Vorzeichen („-15.00“ = Abzug)
    menge: str = ""
    einzel: str = ""
    block: str = ""                # Schlüssel aus rechnungspruefung_kern.WAHL


@dataclass
class Rechnung:
    nummer: str = ""
    datum: str = ""                # JJJJ-MM-TT
    monat: str = ""                # JJJJ-MM (Leistung)
    netto: str = ""
    brutto: str = ""
    art: str = ""                  # E-Rechnung | PDF | Excel
    positionen: list[Position] = field(default_factory=list)
    hinweise: list[str] = field(default_factory=list)

    def zu_dict(self) -> dict:
        return asdict(self)


_BETRAG = re.compile(r"(?<![\w.,])(-\s?|–\s?)?((?:\d{1,3}(?:\.\d{3})+|\d+),\d{2,4})(-(?=\s|$))?(?![\d.,]*\d)")
_ZAHL = re.compile(r"(?<![\w.,/-])(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)(?![\w./]*\d)")
_KEIN_GELD = re.compile(r"^\s*(%|m²|m2|qm|std|stunden|h\b)", re.I)
_SUMME = re.compile(r"\b(zwischensumme|summe|übertrag|uebertrag|netto\w*|brutto\w*|mwst|ust|umsatzsteuer|mehrwertsteuer|"
                    r"gesamt(?:betrag|summe|preis)?|rechnungsbetrag|endbetrag|zahlbetrag|zu zahlen|zahlbar|skonto|steuer\w*)\b",
                    re.I)
_POS_NR = re.compile(r"^\s*(?:Pos\.?\s*)?\d{1,3}(?:\.\d{1,3})*[.)]?\s+(?=[^\W\d])")
_NETTO = re.compile(r"\b(netto\w*|summe netto|zwischensumme|gesamt netto)\b", re.I)
_BRUTTO = re.compile(r"\b(brutto\w*|rechnungsbetrag|endbetrag|zahlbetrag|gesamtbetrag|zu zahlen|zahlbar)\b", re.I)


def dez(s) -> Decimal | None:
    """„1.234,50“, „-15,00“, „15,00-“, 1234.5 → Decimal."""
    if s is None or s == "":
        return None
    if isinstance(s, (int, float, Decimal)):
        return Decimal(str(s))
    t = str(s).replace("€", "").replace("EUR", "").replace("–", "-").replace(" ", "").replace("\u00a0", "")
    minus = t.startswith("-") or t.endswith("-")
    t = t.strip("-+")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        d = Decimal(t)
    except InvalidOperation:
        return None
    return -d if minus else d


def _gedruckt(s: str) -> Decimal | None:
    """Zahl aus dem Rechnungstext: „1.473“ ist dort eintausend…, nicht 1,473."""
    return dez(s if "," in s else s.replace(".", ""))


def _text(d: Decimal | None, stellen: int = 2) -> str:
    if d is None:
        return ""
    s = f"{d:.4f}".rstrip("0") if stellen > 2 else f"{d:.2f}"
    ganz, _, rest = s.partition(".")
    return f"{ganz}.{rest.ljust(2, '0')}" if stellen > 2 else s


def _menge_einzel(zahlen: list[Decimal], gesamt: Decimal) -> tuple[str, str]:
    """Menge und Einzelpreis: das Paar aufeinanderfolgender Zahlen, dessen Produkt die Summe ergibt."""
    for i in range(len(zahlen) - 1, 0, -1):
        for j in range(i - 1, -1, -1):
            m, e = zahlen[j], zahlen[i]
            if m > 0 and e > 0 and abs(m * e - abs(gesamt)) <= max(Decimal("0.011"), Decimal("0.0051") * m):
                return _text(m, 4).removesuffix(".00"), _text(e, 4)
    return "", ""


def _kopf(r: Rechnung, text: str) -> None:
    if m := re.search(r"(?:Rechnungs?[-\s]*(?:Nr\b|Nummer)|Beleg[-\s]*Nr)\.?\s*:?\s*([A-Z0-9][\w/.-]*\d[\w/-]*)", text, re.I):
        r.nummer = m[1]
    for muster in (r"(?:Rechnungs|Beleg)datum\s*:?\s*(\d{1,2}\.\d{1,2}\.\d{4})", r"\bDatum\s*:?\s*(\d{1,2}\.\d{1,2}\.\d{4})",
                   r",\s*(?:den\s+)?(\d{1,2}\.\d{1,2}\.\d{4})"):
        if m := re.search(muster, text, re.I):
            try:
                r.datum = datetime.strptime(m[1], "%d.%m.%Y").date().isoformat()
                break
            except ValueError:
                pass
    r.monat = monat_aus(text)


def monat_aus(text: str) -> str:
    """Leistungsmonat: „Leistungszeitraum 01.11.2026 – 30.11.2026“, „November 2026“, „Monat 11/2026“."""
    leist = re.search(r"(?:Leistungs\w*|Abrechnungs\w*|Zeitraum|Monat)\b[^\n]{0,80}", text, re.I)
    for t, nah in ([(leist[0], True)] if leist else []) + [(text, False)]:
        if nah and (m := re.search(r"\b\d{1,2}\.(\d{1,2})\.(20\d\d)", t)) and 1 <= int(m[1]) <= 12:
            return f"{m[2]}-{int(m[1]):02d}"
        if m := re.search(rf"\b({'|'.join(MONATE)})\s+(20\d\d)\b", t, re.I):
            return f"{m[2]}-{MONATE.index(m[1].lower()) + 1:02d}"
        if m := re.search(r"(?<![\d./])(0?[1-9]|1[0-2])\s?/\s?(20\d\d)\b", t):
            return f"{m[2]}-{int(m[1]):02d}"
    return ""


def zeilen_lesen(zeilen: list[str], r: Rechnung) -> None:
    """Positionen und Summen aus Textzeilen. Eine Position ist eine Zeile mit Betrag am Ende und einem Text davor (oder
    in der Zeile darüber); Summen-, Steuer- und Zahlungszeilen zählen nicht."""
    davor, summen_da = "", False
    for roh in zeilen:
        z = re.sub(r"[ \t\u00a0]+", " ", roh).strip()
        treffer = [m for m in _BETRAG.finditer(z) if not _KEIN_GELD.match(z[m.end():])]
        if not treffer:
            if re.search(r"[A-Za-zÄÖÜäöü]{3}", z) and not re.search(r"IBAN|BIC|Steuer-?Nr|USt-?Id|\bSeite\b", z, re.I):
                davor = z
            continue
        letzter = treffer[-1]
        gesamt = dez((letzter[1] or "") + letzter[2] + (letzter[3] or ""))
        vor = z[:letzter.start()]
        rest = z[letzter.end():].strip(" €*").removeprefix("EUR").strip()
        if _SUMME.search(vor) and not re.search(r"\breinigung|zimmer|spülung", vor, re.I):
            if re.search(r"\b(mwst|ust|umsatzsteuer|mehrwertsteuer|steuer)\b", vor, re.I) and not _BRUTTO.search(vor):
                pass
            elif _BRUTTO.search(vor):
                r.brutto = _text(gesamt)
            elif _NETTO.search(vor):
                r.netto = _text(gesamt)
            summen_da = summen_da or bool(_NETTO.search(vor) or _BRUTTO.search(vor))
            davor = ""
            continue
        if summen_da or gesamt is None or len(rest) > 25:                 # Fließtext bzw. Fußzeile nach den Summen
            continue
        zahlen = [d for m in _ZAHL.finditer(vor) if (d := _gedruckt(m[1])) is not None]
        menge, einzel = _menge_einzel(zahlen, gesamt)
        text = _POS_NR.sub("", vor)
        erste = _ZAHL.search(text)
        if menge:                                      # Text endet vor der Menge
            for m in _ZAHL.finditer(text):
                if _gedruckt(m[1]) == Decimal(menge):
                    erste = m
            kurz = text[:erste.start()] if erste else text
            nach = text[erste.end():] if erste else ""
            text = kurz if re.search(r"[A-Za-zÄÖÜäöü]{4}", kurz) else re.sub(r"[\d.,€]+|EUR", " ", nach)
        else:
            text = _BETRAG.sub("", text)
        text = re.sub(r"\s+", " ", text).strip(" -–:|€*x×")
        oben = _POS_NR.sub("", davor)
        if oben != davor or not re.search(r"[A-Za-zÄÖÜäöü]{4}", text):      # „3 Grundreinigung …“ steht eine Zeile höher
            davor = oben
            text = " ".join(x for x in (davor, text) if x).strip()
        if not text:
            text = "Position ohne Text"
        r.positionen.append(Position(text[:160], _text(gesamt), menge, einzel))
        davor = ""


# ---- E-Rechnung ------------------------------------------------------------------------------------------------------

def _n(e) -> str:
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def _kind(e, *weg: str):
    """Erstes Element auf dem Weg direkter Kinder (Namensräume egal)."""
    for w in weg:
        e = next((k for k in e if _n(k) == w), None) if e is not None else None
    return e


def _wert(e, *weg: str) -> str:
    k = _kind(e, *weg)
    return (k.text or "").strip() if k is not None else ""


def _tag(s: str) -> str:
    s = s.strip()[:10]
    for f in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(s[:8] if f == "%Y%m%d" else s, f).date().isoformat()
        except ValueError:
            pass
    return ""


def xml_lesen(inhalt: bytes) -> Rechnung:
    """XRechnung (UBL oder CII) bzw. das XML aus einer ZUGFeRD-PDF."""
    import xml.etree.ElementTree as ET

    if b"<!ENTITY" in inhalt[:20000] or b"<!DOCTYPE" in inhalt[:20000]:
        raise ValueError("Diese XML-Datei ist keine E-Rechnung.")
    try:
        w = ET.fromstring(inhalt)
    except ET.ParseError as exc:
        raise ValueError("Die XML-Datei ist nicht lesbar.") from exc
    r = Rechnung(art="E-Rechnung")
    D = lambda s: Decimal(s) if s else Decimal(0)    # noqa: E731
    pos: list[tuple[str, str, str, Decimal]] = []
    if _n(w) == "CrossIndustryInvoice":
        kopf, tx = _kind(w, "ExchangedDocument"), _kind(w, "SupplyChainTradeTransaction")
        ab = _kind(tx, "ApplicableHeaderTradeSettlement")
        r.nummer, r.datum = _wert(kopf, "ID"), _tag(_wert(kopf, "IssueDateTime", "DateTimeString"))
        von = _tag(_wert(ab, "BillingSpecifiedPeriod", "StartDateTime", "DateTimeString")) or _tag(_wert(
            tx, "ApplicableHeaderTradeDelivery", "ActualDeliverySupplyChainEvent", "OccurrenceDateTime", "DateTimeString"))
        storno = _wert(kopf, "TypeCode") == "381"
        for x in (k for k in tx if _n(k) == "IncludedSupplyChainTradeLineItem"):
            pos.append((_wert(x, "SpecifiedTradeProduct", "Name"),
                        _wert(x, "SpecifiedLineTradeDelivery", "BilledQuantity"),
                        _wert(x, "SpecifiedLineTradeAgreement", "NetPriceProductTradePrice", "ChargeAmount"),
                        D(_wert(x, "SpecifiedLineTradeSettlement", "SpecifiedTradeSettlementLineMonetarySummation",
                                "LineTotalAmount"))))
        for x in (k for k in ab if _n(k) == "SpecifiedTradeAllowanceCharge"):
            b = D(_wert(x, "ActualAmount"))
            zu = _wert(x, "ChargeIndicator", "Indicator") == "true"
            pos.append((_wert(x, "Reason") or ("Zuschlag" if zu else "Abzug"), "", "", b if zu else -b))
        s = _kind(ab, "SpecifiedTradeSettlementHeaderMonetarySummation")
        netto, brutto = _wert(s, "TaxBasisTotalAmount"), _wert(s, "GrandTotalAmount")
    elif _n(w) in ("Invoice", "CreditNote"):
        storno = _n(w) == "CreditNote"
        r.nummer, r.datum = _wert(w, "ID"), _tag(_wert(w, "IssueDate"))
        von = _tag(_wert(w, "InvoicePeriod", "StartDate")) or _tag(_wert(w, "Delivery", "ActualDeliveryDate"))
        for x in (k for k in w if _n(k) in ("InvoiceLine", "CreditNoteLine")):
            pos.append((_wert(x, "Item", "Name"), _wert(x, "InvoicedQuantity") or _wert(x, "CreditedQuantity"),
                        _wert(x, "Price", "PriceAmount"), D(_wert(x, "LineExtensionAmount"))))
        for x in (k for k in w if _n(k) == "AllowanceCharge"):
            b, zu = D(_wert(x, "Amount")), _wert(x, "ChargeIndicator") == "true"
            pos.append((_wert(x, "AllowanceChargeReason") or ("Zuschlag" if zu else "Abzug"), "", "", b if zu else -b))
        netto, brutto = (_wert(w, "LegalMonetaryTotal", k) for k in ("TaxExclusiveAmount", "TaxInclusiveAmount"))
    else:
        raise ValueError("Diese XML-Datei ist keine E-Rechnung (XRechnung/ZUGFeRD).")
    v = -1 if storno else 1
    r.monat = von[:7]
    r.netto, r.brutto = (_text(v * D(x)) if x else "" for x in (netto, brutto))
    r.positionen = [Position(t or "Position ohne Text", _text(v * b), _text(D(m), 4).removesuffix(".00") if m else "",
                             _text(D(e), 4) if e else "") for t, m, e, b in pos]
    if storno:
        r.hinweise.append("Das ist eine Gutschrift/Storno – alle Beträge zählen negativ.")
    return r


# ---- Dateien ---------------------------------------------------------------------------------------------------------

def _pdf(pfad: Path) -> Rechnung:
    from pypdf import PdfReader

    try:
        leser = PdfReader(str(pfad))
        anhaenge = dict(leser.attachments)
    except Exception as exc:                           # noqa: BLE001 – pypdf wirft vieles
        raise ValueError("Die PDF-Datei ist nicht lesbar.") from exc
    for name, inhalte in anhaenge.items():
        if name.lower().endswith(".xml"):
            try:
                return xml_lesen(inhalte[0] if isinstance(inhalte, list) else inhalte)
            except ValueError:
                pass
    r = Rechnung(art="PDF")
    try:
        text = "\n".join(s.extract_text(extraction_mode="layout") or "" for s in leser.pages)
    except Exception:                                  # noqa: BLE001
        text = "\n".join(s.extract_text() or "" for s in leser.pages)
    if len(re.findall(r"[A-Za-z]{3,}", text)) < 5:
        r.hinweise.append("Die PDF enthält keinen Text (vermutlich ein Scan) – bitte die Positionen von Hand eintragen.")
        return r
    _kopf(r, text)
    zeilen_lesen(text.splitlines(), r)
    return r


def _zelle(v, letzte: bool) -> str:
    if v is None or isinstance(v, bool):
        return ""
    if isinstance(v, (datetime, date)):
        return f"{v:%d.%m.%Y}"
    if isinstance(v, (int, float)):
        d = Decimal(str(round(v, 4)))
        t = _text(d, 4)
        return (t if letzte else t.removesuffix(".00")).replace(".", ",")
    return " ".join(str(v).split())


def _excel(pfad: Path) -> Rechnung:
    import openpyxl

    try:
        wb = openpyxl.load_workbook(pfad, read_only=True, data_only=True)
    except Exception as exc:                           # noqa: BLE001
        raise ValueError("Die Excel-Datei ist nicht lesbar.") from exc
    try:
        for ws in wb.worksheets:
            zeilen = []
            for z in ws.iter_rows(max_row=5000, values_only=True):
                zahl = [i for i, v in enumerate(z) if isinstance(v, (int, float)) and not isinstance(v, bool)]
                zeilen.append(" ".join(t for i, v in enumerate(z) if (t := _zelle(v, bool(zahl) and i == zahl[-1]))))
            r = Rechnung(art="Excel")
            _kopf(r, "\n".join(zeilen))
            zeilen_lesen(zeilen, r)
            if r.positionen:
                return r
    finally:
        wb.close()
    return Rechnung(art="Excel", hinweise=["Keine Positionen erkannt – bitte von Hand eintragen."])


def lesen(pfad) -> Rechnung:
    pfad = Path(pfad)
    endung = pfad.suffix.lower()
    if endung == ".xml":
        r = xml_lesen(pfad.read_bytes())
    elif endung == ".pdf":
        r = _pdf(pfad)
    elif endung in (".xlsx", ".xlsm"):
        r = _excel(pfad)
    else:
        raise ValueError("Bitte eine PDF-, XML- (E-Rechnung) oder Excel-Datei wählen.")
    if not r.positionen and not r.hinweise:
        r.hinweise.append("Keine Positionen erkannt – bitte von Hand eintragen.")
    return r
