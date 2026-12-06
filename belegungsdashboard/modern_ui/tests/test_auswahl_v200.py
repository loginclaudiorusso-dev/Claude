"""2.0: „Abgleich“ (Anreisen) und „Details“ (Steuerung) bündeln je mehrere Ansichten – Klick öffnet eine Auswahl
mit Erklärung (kein versteckter Ausklapp-Pfeil); Suche, Erreichbarkeit und Hervorhebung kennen die Auswahl."""

from modern import befehle_kern as bk
from modern import menueband as mb
from modern import menueband_ui as mbu


def _punkt(key, text):
    r = {r.key: r for r in mb.reiter(mbu._ansichten())}[key]
    return next(p for g in r.gruppen for p in g.punkte if p.text == text)


def test_abgleich_und_details():
    ab = _punkt("anreisen", "Abgleich")
    assert ab.ziel == mb.A("abgleich") and not ab.menue
    assert [q.text for q in ab.auswahl] == ["Datenabgleich", "Zimmer: RIOS ↔ INNternat", "Gleiche Person?"]
    de = next(p for p in mb._teilnehmer_punkte() if p.text == "Details")      # 2.7: ausgeblendet, Code bleibt
    assert [q.ziel[3]["mn_ansicht"] for q in de.auswahl] == ["rechnung", "bestand"]
    # Hervorhebung: „Details“ ist an, wenn die Berechnung offen ist
    assert mb.aktiv(de, "auswertung", lambda s: "rechnung" if s == "mn_ansicht" else "massnahmen")
    assert mb.reiter_von("anreisen", mbu._ansichten(), "eintragen") == "anreisen"


def test_suche_findet_die_auswahl():
    kat = bk.katalog(mbu._ansichten())
    assert bk.suchen("Datenabgleich", kat)[0].ziel[:3] == ("seite", "anreisen", "eintragen")
    assert any(b.ziel == mb.A("rios_abgleich") for b in bk.suchen("RIOS", kat))
    assert any(b.ziel[:3] == ("seite", "auswertung", "massnahmen") for b in bk.suchen("Maßnahmenprognose", kat))   # 2.7
