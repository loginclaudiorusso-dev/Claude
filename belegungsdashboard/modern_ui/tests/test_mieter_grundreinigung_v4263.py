"""4.26.3: Mieter-Apartments bekommen eine Grundreinigung nur nach dem Auszug – nicht beim Vorbereiten. Erfunden."""

from datetime import date
from types import SimpleNamespace

from modern import internat_reinigung as ir


def _r(tag, zid, haus, auszug=False, manuell="", vorbereiten=False):
    z = SimpleNamespace(id=zid, haus=haus, betten=1, gaeste=False)
    return SimpleNamespace(tag=date(2027, 3, tag), zimmer=z, manuell=manuell, vorbereiten=vorbereiten,
                           auszug=[SimpleNamespace(person="Mia Beispiel")] if auszug else [])


def test_mieter_nur_nach_auszug():
    rs = [_r(2, "M1", "9", auszug=True), _r(3, "M2", "9", vorbereiten=True), _r(4, "M3", "9", manuell="Wasserschaden"),
          _r(5, "T1", "2", vorbereiten=True)]
    zs = ir.grundreinigung_zeilen(rs, 2027, 3, {"einzel": "40", "mieter": ""}, "zimmer_tag", date(2027, 3, 15), {"9"})
    assert [(x.zimmer, x.kategorie, x.grund) for x in zs] == [
        ("M1", "mieter", "Auszug"), ("M3", "mieter", "Wasserschaden"), ("T1", "einzel", "Vorbereiten")]
