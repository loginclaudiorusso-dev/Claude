"""3.8: Inventarliste (Excel, z. B. im Ordner „Pivot“) direkt übernehmen und bei jeder Änderung abgleichen.

Die Liste wird so geführt, wie sie im Alltag entsteht: Kurznamen („el. Tisch“, „Wellpoint ohne“, „Pezzi rot 75“),
Mengen im Namen („2 Stehpulte“), mehrere Gegenstände in einer Zeile („… / Fußstütze grau“), Nummern wie „ohne“, „%“
oder „122962+124969“, Haus „HS 7“, Zustand „+ / - / ~“, in der Spalte „Benutzer“ Personen oder „Raumzubehör“.
``bereinigen`` macht daraus einheitliche Einträge (Regeln wie bei der Aufbereitung von Hand), ``abgleichen`` legt neue
Geräte an und aktualisiert vorhandene – ohne Dubletten:

* Wiedererkannt wird ein Gerät an der Inventarnummer, sonst an Art, Haus, Raum, Variante und laufender Nummer.
* Benutzer und Zustand aus der Liste werden nur übernommen, wenn sie sich in der Liste geändert haben – so
  überschreibt ein erneutes Einlesen keine Buchung, die inzwischen per Handy oder am PC gemacht wurde.
* Geräte, die nicht mehr in der Liste stehen, werden nicht gelöscht, nur gezählt (Hinweis).
Rein bis auf ``abgleichen`` (speichert mit Rückgängig).
"""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date

from . import hilfsmittel_kern as hk

FARBEN = ("hellgrün", "grün", "rot", "gelb", "grau", "pink", "schwarz", "blau")


def _t(v) -> str:
    return " ".join(str(v).split()) if v not in (None, "") else ""


def _sitzball(n: str) -> tuple[str, str, list[str]]:
    l = n.lower().replace("pezziball", "pezzi ball")
    groesse = re.search(r"\b(55|65|75|85)\b", l)
    farbe = next((f for f in FARBEN if re.search(rf"\b{f}\b", l)), "")
    teile, frage = [], []
    if "hülle" in l:
        teile.append("mit Hülle")
    if farbe:
        teile.append(farbe)
    if re.search(r"\bgr\.", l):
        frage.append("„gr.“ = grau oder groß?")
    if groesse:
        teile.append(f"{groesse.group(1)} cm")
    elif re.search(r"\b\d\b", l):
        frage.append("Zahl im Namen – Größe oder Anzahl?")
    return "Sitzball (Pezzi)", ", ".join(teile), frage


def einordnen(name: str) -> tuple[str, str, int, list[str]]:
    """Name aus der Liste → (Art, Variante, Anzahl, Fragen). Unbekanntes bleibt, wie es heißt. Rein."""
    n = _t(name)
    anzahl = 1
    if (m := re.match(r"^(\d)\s+(\D.*)$", n)) and not re.fullmatch(r"\d+\s+(in\s+)?(" + "|".join(FARBEN) + ")", n.lower()):
        anzahl, n = int(m.group(1)), m.group(2)
    l = n.lower()
    if not n:
        return "Unklar", "", anzahl, ["Gegenstand fehlt"]
    for praefix, art in (("stuhl wellpoint", "Stuhl Wellpoint"), ("wellpoint", "Stuhl Wellpoint"),
                         ("stuhl interstuhl", "Stuhl Interstuhl"), ("interstuhl", "Stuhl Interstuhl")):
        if l.startswith(praefix):
            rest = n[len(praefix):].strip(" /")
            frage = [f"„{rest}“ – mit/ohne was (Armlehnen?)"] if rest.lower() in ("mit", "ohne", "ohne b") else []
            return art, rest, anzahl, frage
    if l.startswith(("xxl", "stuhl xxl")):
        return "Stuhl XXL", ("mit Kopfstütze" if "kopf" in l else ""), anzahl, []
    if l in ("value", "stuhl value"):
        return "Stuhl Value", "", anzahl, []
    if "arthrodese" in l:
        return "Arthrodesenstuhl", "", anzahl, []
    if l.startswith(("el. tisch", "elektr", "tisch elektrisch")):
        return "Tisch elektrisch höhenverstellbar", "", anzahl, []
    if l.startswith(("einst. tisch", "man. verst", "tisch manuell")):
        zwei = "2/2" in l
        return "Tisch manuell höhenverstellbar", "", (2 if zwei else anzahl), (
            ["„2/2 Stück“ – zwei Tische unter einer Nummer?"] if zwei else [])
    if l.startswith("stehpult"):
        rest = re.sub(r"^e\b", "", n[len("stehpult"):].strip()).strip()
        r = rest.lower().replace("+", "mit").strip()
        if r in ("mit rollen", "mit  rollen"):
            return "Stehpult", "mit Rollen", anzahl, []
        if r == "ohne rollen":
            return "Stehpult", "ohne Rollen", anzahl, []
        return "Stehpult", rest, anzahl, ([f"„{rest}“ – was bedeutet das?"] if rest else [])
    if "stehhilfe" in l:
        return "Stehhilfe", "", anzahl, []
    if "sitzrolle" in l:
        return "Sitzrolle", "", anzahl, []
    if "fußstütze" in l or "fussstütze" in l:
        return "Fußstütze", ("grau" if "grau" in l else "Kunststoff, schwarz" if "schwarz" in l else ""), anzahl, []
    if "pezzi" in l or "sitzball" in l or re.fullmatch(r"(55|65|75|85)?\s*(in\s+)?(" + "|".join(FARBEN) + ")", l):
        art, var, frage = _sitzball(n)
        if not ("pezzi" in l or "sitzball" in l):
            frage.append("vermutlich Sitzball (nur Farbe/Größe angegeben)")
        return art, var, anzahl, frage
    if "sitzkissen" in l:
        farbe = next((f for f in FARBEN if f in l), "")
        return "Sitzkissen", farbe, anzahl, (["„?“ in der Liste"] if "?" in l else [])
    if "maus" in l:
        return "Maus ergonomisch", ("rechts" if re.search(r"\bre\.?$|rechts", l) else
                                    "links" if re.search(r"\bli\.?$|links", l) else ""), anzahl, []
    if "tastatur" in l:
        return "Tastatur ergonomisch", "", anzahl, []
    if re.fullmatch(r"[\w\s./-]*\d[\w\s./-]*", l) and len(re.findall(r"[a-zäöü]{3,}", l)) == 0:
        return "Unklar", "", anzahl, [f"„{n}“ – unbekannter Gegenstand"]
    return hk.einheitlich(n) or n, "", anzahl, []          # z. B. Rollator, Duschhocker


def nummern(v) -> tuple[list[str], str]:
    n = _t(v)
    if n.endswith(".0") and n[:-2].isdigit():
        n = n[:-2]
    if not n:
        return [""], ""
    if n.lower() in ("ohne", "%", "-", "–", "keine", "k.a."):
        return [""], f"Inventar-Nr. laut Liste: „{n}“"
    if "+" in n:
        return [x.strip() for x in n.split("+") if x.strip()], f"zwei Nummern in einer Zeile ({n})"
    return [n], ""


def haus_norm(v) -> str:
    return re.sub(r"^(hs|haus)\.?\s*", "", _t(v), flags=re.I)


def zustand_norm(v, notiz: str = "") -> tuple[str, list[str]]:
    """„+“/„ok“ → in Ordnung, „-“ → Mängel, „~“ → eingeschränkt; „defekt“ in der Anmerkung → Mängel. Rein."""
    z = _t(v).lower()
    defekt = bool(re.search(r"\bdef|defekt|kaputt", (notiz or "").lower()))
    if z in ("+", "ok", "gut", "in ordnung"):
        return ("Mängel", ["Zustand „+“, aber Anmerkung „defekt“"]) if defekt else ("in Ordnung", [])
    if z in ("-", "mängel", "defekt", "schlecht"):
        return "Mängel", []
    if z in ("~", "eingeschränkt", "mittel"):
        return "eingeschränkt", []
    if not z or z == "nicht geprüft":
        return ("Mängel", []) if defekt else ("nicht geprüft", [])
    return "nicht geprüft", [f"Zustand „{_t(v)}“ unklar"]


@dataclass
class Eintrag:
    nr: str
    art: str
    variante: str
    haus: str
    raum: str
    zustand: str               # in Ordnung | Mängel | eingeschränkt | nicht geprüft
    benutzer: str              # Person (leer = keine)
    notiz: str
    original: str
    zeile: int
    fragen: list = field(default_factory=list)
    schluessel: str = ""       # Wiedererkennung ohne Inventarnummer

    @property
    def ort(self) -> str:
        return " · ".join(x for x in ((f"Haus {self.haus}" if self.haus else ""), (f"Raum {self.raum}" if self.raum else ""))
                          if x)


def bereinigen(zeilen: list[dict]) -> list[Eintrag]:
    """Zeilen aus ``hk.liste_lesen`` → einheitliche Einträge (eine je Stück). Rein."""
    erg: list[Eintrag] = []
    for i, z in enumerate(zeilen, 1):
        roh = _t(z.get("art"))
        teile = [roh]
        if " / " in roh and not re.match(r"(?i)^wellpoint\s*/\s*ohne$", roh):
            teile = [x.strip() for x in roh.split(" / ") if x.strip()]
        nrs, nr_hinweis = nummern(z.get("nr"))
        haus, raum = haus_norm(z.get("haus")), _t(z.get("raum"))
        notiz = _t(z.get("notiz"))
        zst, z_fragen = zustand_norm(z.get("zustand"), notiz)
        b = _t(z.get("benutzer"))
        person = hk.benutzer_aus(b)
        if person and (person.startswith(">") or re.search(r"(?i)tisch|reihe", person)):
            notiz, person = "; ".join(x for x in (notiz, f"Liste: {person}") if x), ""
        elif b and not person and b.lower() not in ("raumzubehör", "raumausstattung", "raumnutzung", "raum"):
            notiz = "; ".join(x for x in (notiz, f"Liste: {b}") if x)
        for k, teil in enumerate(teile):
            art, var, anzahl, fragen = einordnen(teil if not re.match(r"(?i)^wellpoint\s*/\s*ohne$", teil) else "Wellpoint ohne")
            if _t(z.get("bezeichnung")) and not var:
                var = _t(z.get("bezeichnung"))
            anzahl = anzahl if anzahl > 1 else max(1, int(z.get("anzahl") or 1)) if not nrs[0] else 1
            fr = list(fragen) + z_fragen + ([nr_hinweis] if nr_hinweis and k == 0 else [])
            if len(teile) > 1:
                fr.append(f"Zeile enthielt mehrere Gegenstände („{roh}“) – aufgeteilt")
            for nr in (nrs if k == 0 else [""]):
                for _s in range(anzahl if not nr else 1):
                    erg.append(Eintrag(nr, art, var, haus, raum, zst, person, notiz, roh, i, list(fr)))
    # doppelte Nummern: erste behalten, weitere ohne Nummer
    je: dict[str, list[Eintrag]] = defaultdict(list)
    for e in erg:
        if e.nr:
            je[e.nr].append(e)
    for nr, es in je.items():
        if len(es) > 1:
            for k, e in enumerate(es):
                e.fragen.append(f"Inventar-Nr. {nr} steht {len(es)}× in der Liste")
                if k:
                    e.notiz = "; ".join(x for x in (e.notiz, f"Inventar-Nr. laut Liste: {nr} (doppelt)") if x)
                    e.nr = ""
    zaehler: dict[str, int] = defaultdict(int)
    for e in erg:
        if not e.nr:
            basis = "|".join((e.art, e.haus, e.raum, e.variante)).lower()
            zaehler[basis] += 1
            e.schluessel = f"{basis}#{zaehler[basis]}"
    return erg


def abgleichen(zeilen: list[dict], quelle: str = "", heute: date | None = None) -> str:
    """Liste übernehmen bzw. abgleichen (siehe Modultext). Mit Rückgängig."""
    heute = heute or date.today()
    es = bereinigen(zeilen)
    info = {"neu": 0, "akt": 0, "aus": 0, "zurueck": 0, "fragen": 0, "fehlt": 0}

    def aktion():
        d = hk.laden()
        je_nr = {g.get("nr"): g for g in d["geraete"] if g.get("nr")}
        je_s = {g.get("liste"): g for g in d["geraete"] if g.get("liste")}
        gesehen: set[str] = set()
        n = hk._naechste_nr(d)
        for e in es:
            g = je_nr.get(e.nr) if e.nr else je_s.get(e.schluessel)
            if g is None:
                nr = e.nr or hk._nr(n)
                if not e.nr:
                    n += 1
                g = asdict(hk.Geraet(uuid.uuid4().hex[:10], nr, e.art, angelegt=heute.isoformat()))
                d["geraete"].append(g)
                je_nr[nr] = g
                info["neu"] += 1
            else:
                info["akt"] += 1
            gesehen.add(g["id"])
            fragen = ("Zu klären: " + "; ".join(e.fragen)) if e.fragen else ""
            info["fragen"] += bool(e.fragen)
            g.update({"art": e.art, "bezeichnung": e.variante, "haus": e.haus, "raum": e.raum,
                      "ort": e.ort or g.get("ort", ""), "liste": "" if e.nr else e.schluessel,
                      "notiz": "; ".join(x for x in (e.notiz, fragen) if x) or g.get("notiz", "")})
            erstmals = not g.get("aus_liste")
            # Zustand: nur, wenn er sich in der Liste geändert hat (sonst gilt, was inzwischen gebucht wurde)
            if erstmals or g.get("liste_zustand") != e.zustand:
                if g.get("zustand") != "ausgesondert":
                    if e.zustand == "Mängel":
                        g["zustand"] = "defekt"
                    elif g.get("zustand") == "defekt" and g.get("liste_zustand") == "Mängel":
                        g["zustand"] = "verfuegbar"                     # laut Liste wieder in Ordnung
                g["liste_zustand"] = e.zustand
            # Benutzer: nur, wenn er sich in der Liste geändert hat
            if erstmals or g.get("liste_benutzer") != e.benutzer:
                offen = next((a for a in d["ausgaben"] if a.get("geraet") == g["id"] and not a.get("zurueck")), None)
                if offen is not None and hk._norm(offen.get("name", "")) != hk._norm(e.benutzer):
                    offen["zurueck"], offen["rueck_zustand"] = heute.isoformat(), "verfuegbar"
                    offen["notiz"] = "; ".join(x for x in (offen.get("notiz", ""), "laut Inventarliste nicht mehr dort") if x)
                    info["zurueck"] += 1
                    offen = None
                if e.benutzer and offen is None:
                    d["ausgaben"].append(asdict(hk.Ausgabe(uuid.uuid4().hex[:10], e.art, e.benutzer, "", heute.isoformat(),
                                                           "", "", f"laut Inventarliste · {e.ort}".rstrip(" ·"),
                                                           g["id"], hk.KURS)))
                    info["aus"] += 1
                g["liste_benutzer"] = e.benutzer
            g["aus_liste"] = True
        info["fehlt"] = sum(1 for g in d["geraete"] if g.get("aus_liste") and g["id"] not in gesehen
                            and g.get("zustand") != "ausgesondert")
        d["handy"]["inventar_quelle"] = quelle
        hk._speichern(d)
    hk._schritt("Inventarliste abgeglichen", aktion)
    teile = [f"{info['neu']} neu", f"{info['akt']} aktualisiert"]
    if info["aus"]:
        teile.append(f"{info['aus']} am Arbeitsplatz ausgegeben")
    if info["zurueck"]:
        teile.append(f"{info['zurueck']} laut Liste zurück")
    if info["fehlt"]:
        teile.append(f"{info['fehlt']} stehen nicht mehr in der Liste (nicht gelöscht)")
    if info["fragen"]:
        teile.append(f"{info['fragen']} mit Rückfrage (in der Notiz „Zu klären“)")
    return "Inventarliste: " + ", ".join(teile)


def ist_inventarliste(roh: list[list]) -> bool:
    """Kopfzeile mit Inventarnummer und Gegenstand (Möbel/Hilfsmittel/Gegenstand …) in den ersten 15 Zeilen."""
    for z in roh[:15]:
        k = [_t(x).lower() for x in z]
        if any(re.search(r"inv(entar)?[ .-]*n", x) for x in k) and any(
                re.search(r"möbel|moebel|hilfsmittel|gegenstand|artikel|gerät", x) for x in k):
            return True
    return False
