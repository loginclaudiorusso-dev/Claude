"""4.22.1: Auswertung → Belegung zeigt zusätzlich die Zahl wie RIOS („Zimmerbelegung“ = Zimmer mit mindestens einer
Person am Tag laut Gebäudeplan) – je Standort und für alle zusammen. Erfundene Zimmer."""

from datetime import date
from types import SimpleNamespace

from modern import gebaeudeplan_pruefung as gpp

TAG = date(2026, 12, 17)


def _plan(st, zimmer, belegungen, stand=date(2026, 12, 16)):
    return SimpleNamespace(stand=stand, zimmer=[SimpleNamespace(id=f"{st}-{z}", betten=b) for z, b in zimmer],
                           belegungen=[SimpleNamespace(zimmer=f"{st}-{z}", von=date(2026, 12, 1), bis=bis, art=art,
                                                       massnahme="Kurs", grund="", name="x")
                                       for z, art, bis in belegungen])


def test_zaehlt_wie_rios(monkeypatch):
    from belegung import gebaeudeplan

    from modern import standort_kern as sk

    plaene = {
        "BP": _plan("BP", [("A 101", 1), ("A 102", 2), ("A 103", 2), ("A 104", 1)],
                    [("A 101", "belegt", date(2026, 12, 31)),
                     ("A 102", "belegt", date(2026, 12, 31)),                  # Doppelzimmer mit 1 Person: belegt
                     ("A 103", "gesperrt", date(2026, 12, 31)),
                     ("A 104", "belegt", date(2026, 12, 10))]),                # schon abgereist
        "GS": _plan("GS", [("2-101", 1), ("2-102", 1)], [("2-101", "belegt", date(2026, 12, 31))],
                    stand=date(2026, 12, 15)),
    }

    def laden():
        kurz = next(k for k, s in sk.STANDORTE.items() if sk._lokal.ordner == sk.ordner(k))
        return plaene.get(kurz), {}
    monkeypatch.setattr(gebaeudeplan, "laden", laden)
    bp = gpp.rios_zahl("BFW BP", TAG)
    assert (bp.zimmer, bp.belegt, bp.personen) == (4, 2, 2) and abs(bp.auslastung - 0.5) < 1e-9
    assert bp.stand == "16.12.2026" and bp.fehlt == []
    alle = gpp.rios_zahl("Gesamt", TAG)
    assert (alle.zimmer, alle.belegt) == (6, 3) and alle.fehlt == ["Weser-Ems"] and alle.stand == "15.12.2026"
    assert getattr(sk._lokal, "ordner", None) is None                         # Ordner wieder zurückgesetzt


def test_ohne_gebaeudeplan(monkeypatch):
    from belegung import gebaeudeplan

    monkeypatch.setattr(gebaeudeplan, "laden", lambda: (None, {}))
    z = gpp.rios_zahl("BFW WE", TAG)
    assert z.zimmer == 0 and z.auslastung is None and z.fehlt == ["Weser-Ems"]
