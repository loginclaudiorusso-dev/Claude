"""4.30: Rechnung der Reinigungsfirma prüfen – Positionen den Blöcken der Reinigungskosten zuordnen und mit der eigenen
Aufstellung (``reinigungskosten_kern.aufstellung``) vergleichen.

Gespeichert im gemeinsamen Ordner: ``importe/gr_rechnungen.json`` {rechnungen: [...], zuordnung: {Text: Block}}, die
Originale unter ``Reinigungsrechnungen/``. Mehrere Rechnungen für denselben Monat und Standort zählen zusammen. Alle
Beträge netto (wie die Vertragspreise). Ändern: Recht „gr_vorgesetzt“. Es wird nie etwas an die Firma verschickt."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from . import reinigungskosten_kern as rk
from .rechnung_lesen import Rechnung, dez

DATEI = "importe/gr_rechnungen.json"
ORIGINALE = "Reinigungsrechnungen"
UH_ALLE = "uh_alle"                # „Unterhaltsreinigung“ in einer Summe: Liegenschaft und Zimmer zusammen
OHNE = ""                          # nicht zugeordnet
KURZ = {"turnus": "Unterhaltsreinigung Liegenschaft", "unterhalt": "Unterhaltsreinigung Zimmer",
        UH_ALLE: "Unterhaltsreinigung gesamt (Liegenschaft + Zimmer)", "grundreinigung": "Grundreinigung",
        "wasserhygiene": "Wasserhygiene", "sonder": "Sonderreinigung / Zusatz", "abzuege": "Abzug / Gutschrift",
        "malus": "Malus"}
WAHL = {**KURZ, OHNE: "– nicht zugeordnet –"}
STATUS = {"offen": "in Prüfung", "ok": "in Ordnung", "reklamiert": "reklamiert"}
_REGELN = (("malus", r"malus|vertragsstrafe"), ("abzuege", r"abzug|abzüg|gutschrift|minderung|nicht erbracht|entfallen"),
           ("wasserhygiene", r"wasserhyg|spülung|spuelung|legionell"),
           ("grundreinigung", r"grundreinigung|auszug|vor einzug|endreinigung|betten beziehen|service-?zimmer"),
           ("sonder", r"sonder|zusatz|glas|fenster|küche|teppich|regie|stundenlohn"),
           ("unterhalt", r"(unterhalt|reinigung).*(zimmer|apartment)|zimmerreinigung"),
           ("turnus", r"liegenschaft|raumbuch|turnus|ohne zimmer|gemeinschaft|verkehrsfl"),
           (UH_ALLE, r"unterhalt|\bpauschal|monatlich"))


def _norm(text: str) -> str:
    t = re.sub(r"\d+|januar|februar|märz|april|mai|juni|juli|august|september|oktober|november|dezember", " ", text.lower())
    return " ".join(re.sub(r"[^a-zäöüß ]", " ", t).split())


def block_vorschlag(text: str, gelernt: dict | None = None) -> str:
    """Erst die Zuordnung vom letzten Mal, sonst nach Stichwort. Rein."""
    if (b := (gelernt or {}).get(_norm(text))) in KURZ:
        return b
    return next((b for b, m in _REGELN if re.search(m, text, re.I)), OHNE)


def zuordnen(r: Rechnung, gelernt: dict | None = None) -> Rechnung:
    """Blöcke vorschlagen. Abzüge, die ohne Minus gedruckt sind, bekommen eins, wenn dann das Netto stimmt. Rein."""
    for p in r.positionen:
        p.block = p.block or block_vorschlag(p.text, gelernt)
    netto = dez(r.netto.replace(".", ",")) if r.netto else None
    minus = [p for p in r.positionen if p.block in rk.MINUS and Decimal(p.betrag) > 0]
    summe = sum((Decimal(p.betrag) for p in r.positionen), Decimal(0))
    if netto is not None and minus and summe != netto \
            and summe - 2 * sum((Decimal(p.betrag) for p in minus), Decimal(0)) == netto:
        for p in minus:
            p.betrag = f"-{p.betrag}"
    return r


# ---- Vergleich (rein) ------------------------------------------------------------------------------------------------

@dataclass
class Vergleich:
    block: str
    titel: str
    soll: Decimal                  # INNternat, mit Vorzeichen (Abzüge negativ)
    ist: Decimal                   # Rechnung
    stufe: str                     # ok | mehr | weniger | fremd
    text: str = ""

    @property
    def diff(self) -> Decimal:
        return self.ist - self.soll


def _zahl(x) -> str:
    return f"{Decimal(str(x)).normalize():f}".replace(".", ",")


def _eur(x) -> str:
    from .gebaeudereinigung_kern import eur

    d = Decimal(str(x))
    if d != d.quantize(Decimal("0.01")):               # Sätze mit bis zu 4 Nachkommastellen
        return f"{_zahl(d)} €"
    return eur(x)


def _betrag(p: dict) -> Decimal:
    return dez(str(p.get("betrag") or "").replace(".", ",") if "," not in str(p.get("betrag") or "")
               else p.get("betrag")) or Decimal(0)


def vergleichen(auf: rk.Aufstellung, positionen: list[dict]) -> list[Vergleich]:
    """Je Block: was INNternat gerechnet hat gegen die Rechnung, mit Grund (Menge, Preis, noch offen, Satz fehlt).
    Rundung zählt nicht als Abweichung (1 € bzw. ein halber Cent je Leistung). Rein."""
    zusammen = any(p.get("block") == UH_ALLE for p in positionen)
    gruppen = [(UH_ALLE, ("turnus", "unterhalt", UH_ALLE))] if zusammen else [("turnus", ("turnus",)),
                                                                              ("unterhalt", ("unterhalt",))]
    gruppen += [(b, (b,)) for b in ("grundreinigung", "wasserhygiene", "sonder", "abzuege", "malus")]
    erg = []
    for b, teile in gruppen:
        zs = [z for z in auf.zeilen if z.block in teile and z.status in ("gezaehlt", "nachtrag") and z.betrag]
        ps = [p for p in positionen if p.get("block") in teile]
        soll = sum((rk.D(z.betrag) for z in zs), Decimal(0)) * (-1 if b in rk.MINUS else 1)
        ist = sum((_betrag(p) for p in ps), Decimal(0))
        if not ps and not zs and not any(auf.fehlt.get(t) or rk.D(auf.offen.get(t)) for t in teile):
            continue
        menge = sum(z.menge for z in zs)
        grenze = max(Decimal(1), Decimal("0.005") * menge)
        diff = ist - soll
        gruende = []
        if abs(diff) > grenze:
            mengen = [dez(str(p.get("menge") or "").replace(".", ",")) for p in ps]
            if b in ("unterhalt", "grundreinigung", "wasserhygiene") and ps and all(m is not None for m in mengen) \
                    and sum(mengen) != menge:
                gruende.append(f"Menge: Rechnung {_zahl(sum(mengen))}, INNternat {menge}")
            saetze = {rk.D(z.satz) for z in zs if z.satz}
            preise = {e for p in ps if (e := dez(str(p.get("einzel") or "").replace(".", ","))) is not None}
            if len(saetze) == 1 and len(preise) == 1 and abs(max(saetze) - max(preise)) > Decimal("0.005"):
                gruende.append(f"Preis: Rechnung {_eur(max(preise))}, vereinbart {_eur(max(saetze))}")
            if not ps:
                gruende.append("steht nicht auf der Rechnung")
        if offen := sum((rk.D(auf.offen.get(t)) for t in teile), Decimal(0)):
            gruende.append(f"bei uns noch offen: {_eur(offen)} (nicht bestätigt/abgenommen)")
        if fehlt := sum(auf.fehlt.get(t, 0) for t in teile):
            gruende.append(f"{fehlt} Leistungen ohne Kostensatz – unser Betrag ist zu niedrig")
        erg.append(Vergleich(b, KURZ[b], soll, ist, "ok" if abs(diff) <= grenze else "mehr" if diff > 0 else "weniger",
                             "; ".join(gruende)))
    if fremd := [p for p in positionen if p.get("block") not in KURZ]:
        erg.append(Vergleich(OHNE, "Nicht zugeordnet", Decimal(0), sum((_betrag(p) for p in fremd), Decimal(0)), "fremd",
                             "bitte oben zuordnen"))
    return erg


def summe(vs: list[Vergleich]) -> tuple[Decimal, Decimal]:
    return sum((v.soll for v in vs), Decimal(0)), sum((v.ist for v in vs), Decimal(0))


def netto_hinweis(r: dict) -> str:
    """Stimmen die gelesenen Positionen mit dem Netto der Rechnung? "" = ja oder unbekannt. Rein."""
    if not r.get("netto"):
        return "Der Nettobetrag der Rechnung wurde nicht erkannt – bitte die Positionen mit der Rechnung vergleichen."
    n, s = _betrag({"betrag": r["netto"]}), sum((_betrag(p) for p in r["positionen"]), Decimal(0))
    return "" if n == s else (f"Die Positionen ergeben {_eur(s)}, auf der Rechnung steht {_eur(n)} netto – es fehlt eine "
                              "Position oder eine wurde falsch gelesen.")


def rueckfrage(r: dict, vs: list[Vergleich]) -> tuple[str, str]:
    """Betreff und Text einer Rückfrage an die Firma – nur Abweichungen, keine Namen. Rein."""
    from .reinigungskosten_ui import MONATE

    mon = f"{MONATE[int(r['monat'][5:7]) - 1]} {r['monat'][:4]}"
    nr = f"Rechnung {r['nummer']}" if r.get("nummer") else "Ihre Rechnung"
    zeilen = []
    for v in vs:
        if v.stufe not in ("mehr", "weniger"):
            continue
        g = "; ".join(x for x in v.text.split("; ") if x.startswith(("Menge", "Preis"))).replace("INNternat", "unsere Zählung")
        zeilen.append(f"- {v.titel}: berechnet {_eur(v.ist)}, nach unseren Unterlagen {_eur(v.soll)} "
                      f"(Differenz {_eur(v.diff)})" + (f". {g}" if g else ""))
    for p in r["positionen"]:
        if p.get("block") not in KURZ:
            zeilen.append(f"- {p['text']}: {_eur(_betrag(p))} – diese Position können wir nicht zuordnen.")
    return (f"Rückfrage zu {nr if r.get('nummer') else 'Rechnung'} ({mon})",
            f"Guten Tag,\n\nbei der Prüfung von {nr} für {mon} sind uns Abweichungen aufgefallen (Beträge netto):\n\n"
            + "\n".join(zeilen) + "\n\nBitte prüfen Sie die Positionen und senden Sie uns eine Aufstellung oder eine "
            "korrigierte Rechnung.\n\nMit freundlichen Grüßen\n")


# ---- Ablage ----------------------------------------------------------------------------------------------------------

def _basis() -> Path:
    from . import netz_kern

    return netz_kern.basis()


def laden() -> dict:
    p = _basis() / DATEI
    if not p.exists():
        return {"rechnungen": [], "zuordnung": {}}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("Die Datei der Rechnungen ist gerade nicht lesbar – bitte gleich noch einmal.") from exc
    return {"rechnungen": d.get("rechnungen") or [], "zuordnung": d.get("zuordnung") or {}}


def fuer(monat: str, standorte: list[str], ohne: str = "") -> list[dict]:
    """Gespeicherte Rechnungen für genau diese Auswahl."""
    return [r for r in laden()["rechnungen"] if r["monat"] == monat and set(r["standorte"]) == set(standorte)
            and r["id"] != ohne]


def einlesen(pfad, monat: str, standorte: list[str]) -> dict:
    """Entwurf aus einer Datei (noch nicht gespeichert). Ohne erkannten Monat gilt der angezeigte."""
    from .rechnung_lesen import lesen

    r = zuordnen(lesen(pfad), laden()["zuordnung"]).zu_dict()
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", r["monat"]):
        r["monat"] = monat
        r["hinweise"].append("Der Leistungsmonat wurde nicht erkannt – es gilt der angezeigte Monat.")
    return r | {"id": "", "standorte": list(standorte), "status": "offen", "notiz": "", "datei": "", "quelle": str(pfad)}


def speichern(r: dict, status: str) -> str:
    """Prüfen und ablegen (neu oder geändert). Merkt sich die Zuordnung für die nächste Rechnung."""
    from . import gr_zugriff as gz
    from . import netz_kern
    from . import reinigung_austausch as ra

    gz.pruefen("vorgesetzt", "Rechnungen prüfen")
    if status not in STATUS:
        raise ValueError("Unbekannter Status.")
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", r.get("monat") or "") or not r.get("standorte"):
        raise ValueError("Monat und Standort fehlen.")
    pos = []
    for p in r.get("positionen") or []:
        if dez(p.get("betrag")) is None:
            raise ValueError(f"„{p.get('text') or 'Position'}“: Bitte einen Betrag eintragen.")
        pos.append({"text": " ".join(str(p.get("text") or "").split())[:160] or "Position ohne Text",
                    "betrag": f"{_betrag(p):.2f}", "menge": str(p.get("menge") or ""), "einzel": str(p.get("einzel") or ""),
                    "block": p.get("block") if p.get("block") in KURZ else OHNE})
    if not pos:
        raise ValueError("Die Rechnung hat keine Positionen.")
    if status == "ok" and any(not p["block"] for p in pos):
        raise ValueError("Bitte zuerst alle Positionen zuordnen.")
    nummer = " ".join(str(r.get("nummer") or "").split())
    with netz_kern.sperre():
        d = laden()
        doppelt = next((x for x in d["rechnungen"] if nummer and x["nummer"].lower() == nummer.lower()
                        and x["id"] != r.get("id")), None)
        if doppelt:
            raise ValueError(f"Die Rechnung {nummer} ist schon erfasst (Leistungsmonat {doppelt['monat'][5:7]}/"
                             f"{doppelt['monat'][:4]}, {STATUS[doppelt['status']]}) – doppelt berechnet?")
        soll, ist = summe(vergleichen(rk.aufstellung(r["monat"], r["standorte"]), [
            p for x in d["rechnungen"] if x["id"] != r.get("id") and x["monat"] == r["monat"]
            and set(x["standorte"]) == set(r["standorte"]) for p in x["positionen"]] + pos))
        rid = r.get("id") or f"RE-{max([int(x['id'][3:]) for x in d['rechnungen']] or [0]) + 1:04d}"
        datei = r.get("datei") or ""
        if (q := r.get("quelle")) and Path(q).is_file():
            ziel = _basis() / ORIGINALE / f"{r['monat']}_{rid}{Path(q).suffix.lower()}"
            ziel.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(q, ziel)
            datei = f"{ORIGINALE}/{ziel.name}"
        neu = {k: r.get(k) or "" for k in ("datum", "monat", "netto", "brutto", "art", "notiz")} | {
            "id": rid, "nummer": nummer, "standorte": list(r["standorte"]), "positionen": pos, "status": status,
            "datei": datei, "am": datetime.now().isoformat(timespec="seconds"), "von": netz_kern.wer(),
            "soll": f"{soll:.2f}", "ist": f"{ist:.2f}"}
        d["rechnungen"] = sorted([x for x in d["rechnungen"] if x["id"] != rid] + [neu], key=lambda x: x["id"])
        d["zuordnung"].update({n: p["block"] for p in pos if p["block"] and (n := _norm(p["text"]))})
        ra._atomar(_basis() / DATEI, d)
    return f"Rechnung {nummer or rid} gespeichert – {STATUS[status]}"


def loeschen(rid: str) -> str:
    """Aus der Liste nehmen – das Original im Ordner bleibt liegen."""
    from . import gr_zugriff as gz
    from . import netz_kern
    from . import reinigung_austausch as ra

    gz.pruefen("vorgesetzt", "Rechnungen prüfen")
    with netz_kern.sperre():
        d = laden()
        r = next((x for x in d["rechnungen"] if x["id"] == rid), None)
        if r is None:
            raise ValueError("Diese Rechnung gibt es nicht (mehr).")
        d["rechnungen"].remove(r)
        ra._atomar(_basis() / DATEI, d)
    return f"Rechnung {r['nummer'] or rid} aus der Prüfung entfernt"


for _f in (speichern, loeschen):
    _f.recht, _f.ohne_rueckgaengig = "gr_vorgesetzt", True
