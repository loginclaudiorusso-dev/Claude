"""2.4: „Treffsicherheit im Rückblick“ → „Wie gut lag die Prognose früher?“ als Tabelle in Alltagssprache."""

from pathlib import Path
from types import SimpleNamespace as NS

from modern import bestand_prognose_ui as bpu


def _r(**k):
    d = dict(horizont=1, n=17, mae=4.6, wape=0.04, treffer80=0.6, mae_vorjahr=11.1, mae_bleibt=7.0, treffer=10)
    d.update(k)
    return NS(**d)


def test_zeile_besser_und_gleich():
    assert bpu.rueckblick_zeile(_r()) == ("1 Monat voraus", "± 4,6 (4 %)", "10 von 17 Mal",
                                          "ja – Faustregel „bleibt wie heute“: ± 7,0")
    z = bpu.rueckblick_zeile(_r(horizont=6, mae=9.0, mae_bleibt=9.0, n=12, treffer=7))
    assert z[0] == "6 Monate voraus" and z[3].startswith("nein – Faustregel")


def test_wenig_daten_und_vorjahr():
    assert bpu.rueckblick_zeile(_r(mae=None))[1] == "noch zu wenig Daten"
    z = bpu.rueckblick_zeile(_r(horizont=12, n=6, treffer=3, mae_bleibt=None, mae_vorjahr=13.3))
    assert z[2] == "3 von 6 Mal (wenige Vergleiche)" and "wie vor 12 Monaten" in z[3]


def test_keine_alten_kuerzel():
    src = Path(bpu.__file__).read_text(encoding="utf-8")
    assert "Monat(e) voraus" not in src and "→ Modell besser" not in src and "Wie gut lag die Prognose früher?" in src
