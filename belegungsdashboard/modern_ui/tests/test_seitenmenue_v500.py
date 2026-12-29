"""5.0: Seitenleiste – höchstens sechs Punkte, eine Tab-Ebene, je Rolle gefiltert, nichts geht verloren."""

from modern import benutzer_kern as bk
from modern import menueband as mb
from modern import rechte_kern as rk
from modern import seitenmenue as sm
from modern import themes


def _konto(rolle, rechte=None):
    return bk.Konto("kim", "Kim Probe", rolle, ["GS"], rechte=rechte)


def test_hoechstens_sechs_punkte_und_eindeutig():
    assert [p.text for p in sm.HAUPT] == ["Dashboard", "Belegung & Gäste", "Reinigung & Tickets", "Reinigungskosten",
                                          "Assistent", "Einstellungen"]
    tabs = [t.key for ps in (sm.HAUPT, *(p.punkte for p in sm.PROGRAMME)) for p in ps for t in p.tabs]
    assert len(tabs) == len(set(tabs)) and all(len(p.tabs) <= 5 for p in sm.HAUPT)
    ziele = [(x.ziel[1], x.ziel[2]) for ps in (sm.HAUPT, *(p.punkte for p in sm.PROGRAMME)) for p in ps for t in p.tabs
             for x in t.ansichten if x.ziel[0] == "seite"]
    assert len(ziele) == len(set(ziele))                              # jede Ansicht hat genau einen Ort


def test_nichts_geht_verloren():
    """Jede Ansicht, die das Menüband erreicht, ist auch im neuen Menü erreichbar."""
    alt = set()
    for r in mb.REITER if hasattr(mb, "REITER") else mb.reiter({}, True, {}):
        if r.kontext:
            continue
        for g in r.gruppen:
            for p in g.punkte:
                for z in (p, *p.menue):
                    if z.ziel and z.ziel[0] == "seite":
                        alt.add(sm.GEHOERT_ZU.get((z.ziel[1], z.ziel[2]), (z.ziel[1], z.ziel[2])))
    neu = sm.alle_ziele()
    seiten = {s for s, _a in neu}
    fehlt = {z for z in alt if z not in neu and not (z[1] is None and z[0] in seiten)}
    assert not fehlt, fehlt


def test_je_rolle():
    nutzer = {p.key: [t.key for t in p.tabs] for p in sm.menue(_konto("mitarbeiter"))}
    assert list(nutzer) == ["dashboard", "belegung", "reinigung", "assistent", "einstellungen"]
    ein = next(p for p in sm.menue(_konto("mitarbeiter")) if p.key == "einstellungen")
    assert [x.text for t in ein.tabs for x in t.ansichten] == ["Daten einlesen"]                          # 5.2
    assert "malus" not in nutzer["reinigung"]
    vorg = {p.key: [t.key for t in p.tabs] for p in sm.menue(_konto("vorgesetzt"))}
    assert "kosten" in vorg and "malus" in vorg["reinigung"] and "benutzer" not in vorg.get("einstellungen", [])
    admin = {p.key: [t.key for t in p.tabs] for p in sm.menue(_konto("admin"))}
    assert len(admin) == 6 and admin["einstellungen"] == ["allgemein", "preise", "daten", "benutzer"]


def test_kosten_seite_ist_auch_ohne_menue_gesperrt():
    assert not rk.seite_erlaubt("reinigung", "kosten", _konto("mitarbeiter")) and rk.seite_erlaubt("reinigung", "liste", _konto("mitarbeiter"))
    assert not rk.seite_erlaubt("einstellungen", "preise", _konto("mitarbeiter"))


def test_ort():
    prog, p, t, x = sm.ort("gebaeudereinigung", "reklamationen", _konto("admin"))
    assert (prog, p.key, t.key, x.text) == ("", "reinigung", "tickets", "Reklamationen")
    assert sm.ort("auswertung", "prognose", _konto("admin"))[0] == "planung"
    assert sm.ort("zimmer", "karten", _konto("admin"))[2].key == "zimmer"
    assert sm.ort("heute", None, _konto("admin"))[1].key == "dashboard"


def test_alte_ansicht_bleibt_waehlbar():
    assert "nav-neu" in themes.klassen({}) and "nav-neu" not in themes.klassen({"navigation": "band"})
    assert themes.bereinigen({"navigation": "quatsch"})["navigation"] == "neu"


def test_nur_gebaeudereinigung():
    """Konto ohne den Bereich Internat: kein leeres Dashboard, keine Personenlisten – nur, was es öffnen darf."""
    k = _konto("mitarbeiter", ["gr_nutzer", "strategisch"])
    assert {t.key for p in sm.menue(k) for t in p.tabs} == {"zimmer", "tickets"} and sm.ort("heute", None, k)[1] is None


def test_beide_menues_erreichen_dasselbe():
    """5.1: Die Menüleiste oben ist eine dauerhafte Auswahl – sie erreicht jede Ansicht des Menüs links und führt zurück."""
    from modern import menueband_ui as mbu

    oben = {(z[1], z[2]) for z in mb.alle_ziele(mbu._ansichten())} | {(p[3], p[4]) for p in mb.PROGRAMME}
    im_kopf = {("steuerung", k) for k in ("cockpit", "vorhaben", "zeitplan", "finanzen", "grundlagen")}      # Umschalter der Seite
    fehlt = {z for z in sm.alle_ziele() if z[0] != "aktion"} - oben - im_kopf
    assert not {z for z in fehlt if not (z[1] is None and z[0] in {s for s, _a in oben})}, fehlt
    zurueck = mb.A("neue_ansicht")
    assert zurueck in [p.ziel for p in mb.DATEI] and all(zurueck in [p.ziel for p in ps] for k, ps in mb.MODUL_DATEI.items())
