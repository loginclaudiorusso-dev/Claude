"""5.0: Kennzahlen für die Unternehmensleitung – sechs Zahlen und ein 6-Monats-Verlauf, ohne Tagesgeschäft und Namen.

* **Belegungsquote** = belegte Zimmernächte ÷ nutzbare Zimmernächte. Gesperrte Zimmer (Renovierung …) zählen nicht mit,
  im laufenden Monat auch unbewohnbare nicht. Ein Doppelzimmer mit einer Person ist belegt.
* **Erlöse** netto aus ``tarife_kern`` (Preisliste, Mieten). **Reinigungskosten** netto aus
  ``reinigungskosten_kern.aufstellung``: der Betrag nach Abzügen und freigegebenem Malus.
* Monate, in denen noch nicht aufgezeichnet wurde (Historie bzw. Planleistungen), haben keine Daten – nie 0.
* Läuft der Zeitraum noch, gibt es für Beträge keinen Trend (ein halber Monat gegen einen ganzen wäre falsch)."""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

SPANNEN = {"monat": "Monat", "quartal": "Quartal", "jahr": "Jahr"}
RECHT = "leitung"


@dataclass
class Monat:
    """Ein Monat über alle gewählten Standorte. ``None`` = keine Daten."""
    monat: str
    tage: int = 0                                      # Nächte, die schon vorbei sind
    nutzbar: int | None = None                         # Zimmernächte
    internat: int = 0
    gaeste: int = 0
    erloes: Decimal | None = None
    ohne_preis: int = 0                                # Nächte ohne gültigen Preis
    ust_unklar: bool = False
    kosten: dict | None = None                         # {laufend, grund, wasser, sonder, abzuege, malus} mit Vorzeichen
    malus_faelle: int = 0
    fehlt: set[str] = field(default_factory=set)       # Standorte ohne Belegungsdaten
    kosten_fehlt: set[str] = field(default_factory=set)

    @property
    def quote(self) -> float | None:
        return 100 * (self.internat + self.gaeste) / self.nutzbar if self.nutzbar else None

    @property
    def kosten_summe(self) -> Decimal | None:
        return None if self.kosten is None else sum(self.kosten.values(), Decimal(0))


@dataclass
class Kennzahlen:
    """Der Zeitraum als Ganzes – dieselben Felder, aufsummiert; Zimmerzahlen als Durchschnitt je Nacht."""
    von: str
    bis: str
    laeuft: bool
    quote: float | None = None
    belegt: int | None = None
    nutzbar: int | None = None
    internat: int = 0
    gaeste: int = 0
    erloes: Decimal | None = None
    ohne_preis: int = 0
    ust_unklar: bool = False
    kosten: dict | None = None
    malus_faelle: int = 0
    fehlt: set[str] = field(default_factory=set)
    kosten_fehlt: set[str] = field(default_factory=set)
    ohne_daten: int = 0                                # Monate ohne Belegungsdaten

    @property
    def kosten_summe(self) -> Decimal | None:
        return None if self.kosten is None else sum(self.kosten.values(), Decimal(0))

    @property
    def ergebnis(self) -> Decimal | None:
        return None if self.erloes is None or self.kosten_summe is None else self.erloes - self.kosten_summe

    @property
    def kostenquote(self) -> float | None:
        return None if not self.erloes or self.kosten_summe is None else float(100 * self.kosten_summe / self.erloes)


KOSTEN = ("laufend", "grund", "wasser", "sonder", "abzuege", "malus")


# ---- Rein ------------------------------------------------------------------------------------------------------------

def zimmernaechte(aufenthalte, betten: dict[str, int], gesperrt: dict[str, list[tuple[date, date]]], zimmer: list[str],
                  von: date, bis: date, heute: date) -> tuple[int, int, int, int]:
    """(Nächte, nutzbar, Internat, Gäste) für [von, bis) – nur vergangene Nächte. ``gesperrt`` je Zimmer (von, bis
    einschließlich). Wer trotz Sperre dort wohnt, zählt als belegt und das Zimmer als nutzbar."""
    from .tarife_kern import _naechte

    ende = min(bis, heute)
    n = (ende - von).days
    if n <= 0:
        return 0, 0, 0, 0
    gruppe = {a.schluessel: a.gruppe for a in aufenthalte}
    aktiv = set(zimmer)
    wo = {a.schluessel: a.zimmer for a in aufenthalte}
    belegt: dict[tuple[str, date], bool] = {}
    for s, naechte in _naechte(aufenthalte, betten, von, ende).items():
        if wo[s] in aktiv:
            for t in naechte:
                belegt[(wo[s], t)] = belegt.get((wo[s], t), True) and gruppe[s] == "Gast"
    nutzbar = 0
    for z in zimmer:
        frei = n
        for i in range(n):
            t = von + timedelta(days=i)
            if (z, t) not in belegt and any(a <= t <= b for a, b in gesperrt.get(z, ())):
                frei -= 1
        nutzbar += frei
    gaeste = sum(belegt.values())
    return n, nutzbar, len(belegt) - gaeste, gaeste


def zusammen(ms: list[Monat], heute: date) -> Kennzahlen:
    """Monate zu einem Zeitraum."""
    k = Kennzahlen(ms[0].monat, ms[-1].monat, any(m.monat >= f"{heute:%Y-%m}" for m in ms))
    da = [m for m in ms if m.nutzbar]
    k.ohne_daten = sum(1 for m in ms if not m.nutzbar and m.monat <= f"{heute:%Y-%m}")
    if da:
        naechte = sum(m.tage for m in da)
        nutz, inn, gast = (sum(x) for x in zip(*((m.nutzbar, m.internat, m.gaeste) for m in da), strict=True))
        k.quote = 100 * (inn + gast) / nutz
        k.nutzbar, k.internat, k.gaeste = round(nutz / naechte), round(inn / naechte), round(gast / naechte)
        k.belegt = k.internat + k.gaeste
    er = [m for m in ms if m.erloes is not None]
    if er:
        k.erloes = sum((m.erloes for m in er), Decimal(0))
    ko = [m for m in ms if m.kosten is not None]
    if ko:
        k.kosten = {x: sum((m.kosten.get(x, Decimal(0)) for m in ko), Decimal(0)) for x in KOSTEN}
        k.malus_faelle = sum(m.malus_faelle for m in ko)
    for m in ms:
        k.fehlt |= m.fehlt
        k.kosten_fehlt |= m.kosten_fehlt
        k.ohne_preis += m.ohne_preis
        k.ust_unklar |= m.ust_unklar
    return k


def trend_punkte(jetzt: Kennzahlen, vorher: Kennzahlen) -> float | None:
    """Belegungsquote gegen den Vorzeitraum in Prozentpunkten."""
    return None if jetzt.quote is None or vorher.quote is None else round(jetzt.quote - vorher.quote, 1)


def trend_prozent(jetzt: Kennzahlen, vorher: Kennzahlen) -> float | None:
    """Erlöse gegen den Vorzeitraum in Prozent – nur für abgeschlossene, vollständige Zeiträume."""
    if jetzt.laeuft or jetzt.erloes is None or not vorher.erloes or jetzt.ohne_daten or vorher.ohne_daten \
            or jetzt.ohne_preis or vorher.ohne_preis:
        return None
    return round(float(100 * (jetzt.erloes - vorher.erloes) / vorher.erloes), 1)


def monate_von(spanne: str, monat: str) -> list[str]:
    from .reinigungskosten_bericht import monate
    from .reinigungskosten_ui import zeitraum

    return monate(*zeitraum(spanne, monat))


def davor(monate: list[str], anzahl: int) -> list[str]:
    """Die ``anzahl`` Monate vor dem ersten."""
    n = int(monate[0][:4]) * 12 + int(monate[0][5:7]) - 1
    return [f"{x // 12}-{x % 12 + 1:02d}" for x in range(n - anzahl, n)]


# ---- Daten der Standorte ---------------------------------------------------------------------------------------------

def _belegung(kurz: str, monate: list[str], heute: date) -> dict[str, Monat]:
    """Belegung und Erlöse eines Standorts aus seinem eigenen Ordner; ohne Gebäudeplan leer."""
    from belegung import zimmerplan as zp

    from . import standort_kern as sk
    from . import tarife_kern as tk

    vorher = getattr(sk._lokal, "ordner", None)
    sk._lokal.ordner = sk.ordner(kurz)
    try:
        if not sk.ordner(kurz).is_dir():
            return {}
        stand = zp.laden()
        if stand.plan is None:
            return {}
        auf, betten = tk.aufenthalte_laden(stand)
        roh = tk._roh()
        raten, plus, aus = tk.raten(roh), set(tk.plus_zimmer(roh)), tk.ausnahmen(roh)
    finally:
        sk._lokal.ordner = vorher
    if not auf:
        return {}
    for a in auf:                                      # Ausnahme einer Gästegruppe gilt für jedes ihrer Zimmer
        g = "|".join(a.schluessel.split("|")[:2])
        if g.startswith("gruppe|") and g in aus:
            aus[a.schluessel] = aus[g]
    zimmer = [z.id for z in stand.zimmer if z.aktiv]
    sperren: dict[str, list[tuple[date, date]]] = {}
    for zid, bs in stand.lage.belegungen.items():
        for b in bs:
            if b.art == "gesperrt" and "miet" not in (b.grund or "").lower():
                sperren.setdefault(zid, []).append((b.von, b.bis))
    for zid in stand.lage.unbewohnbar:
        sperren.setdefault(zid, []).append((heute.replace(day=1), heute))
    seit = min((a.bis for a in auf if a.bis <= heute), default=heute)      # vorher ist niemand als ausgezogen bekannt
    erg = {}
    for m in monate:
        j, mo = int(m[:4]), int(m[5:7])
        von, bis = date(j, mo, 1), date(j, mo, monthrange(j, mo)[1]) + timedelta(days=1)
        if von >= heute or von < seit.replace(day=1):
            continue
        x = Monat(m)
        x.tage, x.nutzbar, x.internat, x.gaeste = zimmernaechte(auf, betten, sperren, zimmer, von, bis, heute)
        e = tk.rechnen(auf, betten, raten, von, bis, heute, aus, plus)
        x.erloes = e.netto if e.posten else None
        x.ohne_preis, x.ust_unklar = sum(p.naechte for p in e.ohne_preis), e.ust_unklar
        erg[m] = x
    return erg


def _kosten(monat: str, standorte: list[str], heute: date) -> tuple[dict | None, int, set[str]]:
    from . import reinigung_austausch as ra
    from . import reinigungskosten_kern as rk

    da = [st for st in standorte if monat in ((ra.lesen(ra.PLAN.format(st=st), ra.pruefen_plan).daten or {}).get("monate")
                                              or [])]
    if not da:
        return None, 0, set(standorte)
    a = rk.aufstellung(monat, da, heute)
    s = {b: rk.D(a.summen.get(b)) for b in rk.BLOECKE}
    return ({"laufend": s["turnus"] + s["unterhalt"], "grund": s["grundreinigung"], "wasser": s["wasserhygiene"],
             "sonder": s["sonder"], "abzuege": -s["abzuege"], "malus": -s["malus"]},
            sum(1 for z in a.zeilen if z.block == "malus" and z.status in ("gezaehlt", "nachtrag")),
            set(standorte) - set(da))


def laden(monate: list[str], standorte: list[str], heute: date) -> dict[str, Monat]:
    erg = {m: Monat(m) for m in monate}
    for st in standorte:
        je = _belegung(st, monate, heute)
        for m in monate:
            x, y = erg[m], je.get(m)
            if m > f"{heute:%Y-%m}":
                continue
            if y is None:
                x.fehlt.add(st)
                continue
            x.tage = max(x.tage, y.tage)
            x.nutzbar = (x.nutzbar or 0) + y.nutzbar
            x.internat += y.internat
            x.gaeste += y.gaeste
            x.erloes = y.erloes if x.erloes is None else x.erloes + (y.erloes or 0)
            x.ohne_preis += y.ohne_preis
            x.ust_unklar |= y.ust_unklar
    for m in monate:
        if m <= f"{heute:%Y-%m}":
            erg[m].kosten, erg[m].malus_faelle, erg[m].kosten_fehlt = _kosten(m, standorte, heute)
    return erg


@dataclass
class Bericht:
    jetzt: Kennzahlen
    vorher: Kennzahlen
    verlauf: list[Monat]


def bericht(spanne: str, monat: str, standorte: list[str], heute: date | None = None) -> Bericht:
    """Alles für die Ansicht. Nur mit dem Recht der Unternehmensleitung."""
    from . import rechte_kern

    rechte_kern.pruefen(RECHT)
    from . import standort_schutz

    for st in standorte:                               # 5.2
        standort_schutz.pruefen(st)
    heute = heute or date.today()
    ms = monate_von(spanne, monat)
    vor = davor(ms, len(ms))
    jetzt_m = f"{heute:%Y-%m}"
    ende = min(ms[-1], jetzt_m)
    sechs = [*davor([ende], 5), ende]
    alle = laden(sorted({*ms, *vor, *sechs}), standorte, heute)
    return Bericht(zusammen([alle[m] for m in ms], heute), zusammen([alle[m] for m in vor], heute), [alle[m] for m in sechs])
