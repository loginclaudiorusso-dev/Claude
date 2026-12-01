"""1.25: Rechenweg der Teilnehmer-Prognose – Schritt für Schritt mit den echten Zahlen. Rein, ohne Oberfläche.

Die Teilnehmer-Prognose ist eine Simulation (``bestand_prognose``): 1000 mögliche Verläufe, je Monat der mittlere
(Median) und die Spanne. Der Rechenweg legt jede Zutat offen – mit den Werten, die das Modell aus den eigenen Daten
gemessen hat:

1. Datenbasis, 2. wer heute schon da ist und wie lange er bleibt (Kaplan-Meier-Verbleibskurve, vorzeitige
Abgangsquote, geplantes Ende), 3. fest angemeldet (künftige Tage im Pivot), 4. Übergänge aus Assessment/Vorbereitung
(Quote, Verzögerung, Zielarten, Szenario), 5. weitere Zugänge aus der Erfahrung (Saisonrate je Kalendermonat ×
Szenario × gemeinsamer Jahresfaktor, Poisson, Kappe), 6. Simulation (Median, Quantile, Mittel ≠ Median), 7. Ergebnis.
"""

from __future__ import annotations

from datetime import date

import numpy as np

from . import bestand_prognose as bp
from .rechenweg_kern import Schritt, _k, _t, _tex, _z

MONATE = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
Z80 = 1.2816


def _m(d: date) -> str:
    return f"{MONATE[d.month - 1]} {d.year}"


def _p(x: float | None) -> str:
    return "–" if x is None else f"{_z(100 * x, 0)} %"


def rechenweg(md: bp.Modell, e: bp.Ergebnis, art: str | None, k: int, faktor_prozent: float = 0.0) -> list[Schritt]:
    """Alle Schritte für den Messtag ``k`` (1 = erster Monat nach dem Stichtag) und eine Art bzw. alle (None/„Alle“)."""
    if not 1 <= k < len(e.monate):
        return []
    alle = art in (None, "", "Alle")
    arten = list(md.arten) if alle else [art]
    if not alle and art not in md.arten:
        return []
    z = e.zeile(None if alle else art)
    tag = e.monate[k]
    name = "alle Maßnahmen" if alle else bp.kurzname(art)
    faktor = max(0.0, 1 + faktor_prozent / 100)
    fs = [f for f in md.faelle if f.art in arten]
    laufend = [f for f in fs if f.laufend and f.ein <= md.letzter]
    erg: list[Schritt] = []

    # 1 Datenbasis
    erg.append(Schritt(
        "Datenbasis",
        "Aufenthalte aus dem Maßnahmen-Pivot (je Person und Kurs: Eintritt, Ende, geplantes Ende) bis zum Stichtag",
        f"{name}: {len(fs)} Aufenthalte · heute {len(laufend)} in der Maßnahme · Stichtag {md.letzter:%d.%m.%Y} · "
        f"gerechnet für den {tag:%d.%m.%Y} ({k} Monat(e) voraus)",
        [f"Weitere Zugänge werden aus den letzten {bp.JAHRE_HISTORIE} Jahren gemessen."],
        kurz="Woher die Zahlen kommen",
        einfach=f"Grundlage sind {len(fs)} Aufenthalte aus dem Maßnahmen-Pivot ({name}). Heute sind {len(laufend)} "
                f"Personen in der Maßnahme. Gerechnet wird für den {tag:%d.%m.%Y}, also {k} Monat(e) voraus."))
    _tex(erg[-1], [r"X_k = B_k + A_k + U_k + Z_k"],
         [rf"N = {len(fs)} \;,\; n_0 = {len(laufend)} \;,\; k = {k}"],
         [(r"X_k", "Teilnehmende am Messtag des Monats k"), (r"B_k", "von heute schon da"),
          (r"A_k", "fest angemeldet"), (r"U_k", "Übergänge aus Assessment/Vorbereitung"),
          (r"Z_k", "weitere Zugänge aus der Erfahrung"), (r"N", "Aufenthalte im Pivot"), (r"n_0", "heute in der Maßnahme"),
          (r"k", "Monate voraus")])

    # 2 Bestand heute → am Messtag
    b_mittel = float(e.zerlegung[0, z, k])
    plan_ende = sum(1 for f in laufend if f.geplant and f.geplant < tag)
    det = []
    for a in arten[:6] if alle else arten:
        kv = md.kurven.get(a)
        if kv is None:
            continue
        q = bp.abgangsquote(md, a)
        s30, s90, s180 = (float(kv.verbleib(t)) for t in (30, 90, 180))
        det.append(f"{bp.kurzname(a)}: Verbleibskurve aus {kv.n} Aufenthalten ({md.kurve_quelle.get(a, '')}, "
                   f"{kv.ereignisse} vorzeitige Abgänge) · noch da nach 30/90/180 Tagen: {_p(s30)} / {_p(s90)} / {_p(s180)}"
                   + (f" · vorzeitige Abgangsquote bis 30 Tage vor dem Soll-Ende ({md.soll.get(a)} Tage): {_p(q)}"
                      if q is not None else ""))
    if alle and len(arten) > 6:
        det.append(f"… und {len(arten) - 6} weitere Arten, je mit eigener Kurve.")
    erg.append(Schritt(
        "Wer heute da ist – und wie lange er bleibt",
        "Kaplan-Meier: S(t) = Π (1 − dᵢ ÷ nᵢ) über alle Tage tᵢ ≤ t mit vorzeitigem Abgang (dᵢ Abgänge, nᵢ noch "
        "beobachtet); laufende Fälle zählen bis heute mit (zensiert). Je Person wird ein vorzeitiges Ende aus der "
        "Kurve gezogen – es gilt das frühere aus geplantem Ende (Pivot, sonst Solldauer) und gezogenem Abgang.",
        f"{len(laufend)} heute da → am {tag:%d.%m.} im Mittel noch {_z(b_mittel)} da"
        + (f" · {plan_ende} enden vorher planmäßig (Pivot)" if plan_ende else ""),
        det, kurz="Wer heute schon da ist",
        einfach=f"Von den {len(laufend)} Personen, die heute da sind, sind am {tag:%d.%m.} voraussichtlich noch rund "
                f"{_z(b_mittel, 0)} da. Die anderen sind dann planmäßig fertig"
                + (f" ({plan_ende} laut Pivot)" if plan_ende else "") + " oder haben vorzeitig aufgehört – wie oft das "
                "passiert, misst das Programm aus den früheren Aufenthalten."))
    _tex(erg[-1],
         [r"\hat{S}(t) = \prod_{i:\, t_i \le t} \left(1 - \frac{d_i}{n_i}\right)",
          r"P\left(\text{noch da am } t_k \mid \text{da seit } u\right) = \frac{\hat{S}(u + t_k - \tau)}{\hat{S}(u)} \cdot \mathbb{1}\left[t_k < E^{\mathrm{plan}}\right]",
          r"\mathbb{E}[B_k] = \sum_{p=1}^{n_0} P_p\left(\text{noch da am } t_k\right)"],
         [rf"n_0 = {len(laufend)} \;\Rightarrow\; \mathbb{{E}}[B_{{{k}}}] = {_t(b_mittel)}"],
         [(r"\hat{S}(t)", "Verbleibskurve (Kaplan-Meier): Anteil, der nach t Tagen noch da ist"),
          (r"t_i", "Tag mit vorzeitigen Abgängen"), (r"d_i", "Abgänge an diesem Tag"), (r"n_i", "an diesem Tag noch Beobachtete"),
          (r"\tau", "Stichtag"), (r"u", "bisherige Dauer der Person"), (r"E^{\mathrm{plan}}", "geplantes Ende"),
          (r"\mathbb{1}[\cdot]", "1, wenn die Bedingung stimmt, sonst 0"), (r"\mathbb{E}", "Erwartungswert (Mittel)")])

    # 3 fest angemeldet
    kuenftig = [f for f in fs if f.ein > md.letzter]
    bis = [f for f in kuenftig if f.ein <= tag]
    bek = float(e.zerlegung[1, z, k])
    erg.append(Schritt(
        "Fest angemeldet",
        "Künftige Eintritte mit geplanten Tagen im Maßnahmen-Pivot – mit derselben Verbleibskurve wie oben",
        f"{len(kuenftig)} angemeldet, davon {len(bis)} mit Beginn bis {tag:%d.%m.} → am Messtag im Mittel {_z(bek)} da",
        [", ".join(f"{f.ein:%d.%m.}" for f in sorted(bis, key=lambda f: f.ein)[:12])
         + (" …" if len(bis) > 12 else "")] if bis else [], kurz="Wer schon angemeldet ist",
        einfach=f"{len(kuenftig)} Personen sind fest angemeldet, {len(bis)} davon fangen bis zum {tag:%d.%m.} an. "
                f"Am Messtag sind davon im Mittel rund {_z(bek, 0)} da (auch Angemeldete hören manchmal früher auf)."))
    _tex(erg[-1], [r"\mathbb{E}[A_k] = \sum_{p:\, e_p \le t_k} \hat{S}\left(t_k - e_p\right)"],
         [rf"\lvert \{{p : e_p \le t_k\}} \rvert = {len(bis)} \;\Rightarrow\; \mathbb{{E}}[A_{{{k}}}] = {_t(bek)}"],
         [(r"e_p", "geplanter Eintritt der angemeldeten Person p"), (r"\hat{S}", "Verbleibskurve wie oben")])

    # 4 Übergänge aus Vorstufen
    pip = float(e.zerlegung[2, z, k])
    det = []
    for von, u in md.uebergaenge.items():
        if u.quote is None:
            continue
        ziel_n = sum(u.ziele.values()) or 1
        anteil = 1.0 if alle else u.ziele.get(art, 0) / ziel_n
        if not alle and not anteil:
            continue
        offen = sum(1 for i, f in enumerate(md.faelle) if f.gruppe == von and i not in md.folge and f.ein <= md.letzter
                    and (md.letzter - f.ein).days <= bp.UEBERGANG_TAGE)
        q = min(0.98, u.quote * faktor)
        v = u.verzoegerung
        det.append(f"{von} → {'weiter' if alle else bp.kurzname(art)}: Quote {_z(u.quote, 2)} (aus {u.basis} Fällen mit "
                   f"abgelaufenem Jahr){f' × Szenario {faktor:.2f}' if faktor != 1 else ''} = {_z(q, 2)}"
                   + ("" if alle else f" · davon in diese Art {_p(anteil)}")
                   + (f" · Wartezeit Median {int(np.median(v))} Tage (10–90 %: {int(np.percentile(v, 10))}–"
                      f"{int(np.percentile(v, 90))})" if len(v) else "")
                   + f" · offen (noch ohne Folge): {offen} → erwartet ≈ {offen} × {_z(q, 2)}"
                   + ("" if alle else f" × {_z(anteil, 2)}") + f" = {_z(offen * q * anteil)} (gesamter Horizont)")
    if not alle and art in getattr(md, "startmonate", {}):
        det.append("Startwellen: " + ", ".join(MONATE[m - 1] for m in md.startmonate[art])
                   + " – Wechsler kommen zum nächsten Starttermin.")
    erg.append(Schritt(
        "Übergänge aus Assessment und Vorbereitung",
        "Quote = Anteil der Vorstufen-Fälle, die binnen 365 Tagen in die nächste Stufe wechselten · für Fälle, die "
        "schon eine Weile warten: p = q·(1 − F(gewartet)) ÷ (1 − q·F(gewartet)), F = Verteilung der Wartezeit",
        f"am Messtag im Mittel {_z(pip)} aus der Pipeline da", det, kurz="Wer aus Assessment oder Vorbereitung nachkommt",
        einfach=f"Wer ein Assessment oder eine Vorbereitung macht, wechselt oft danach in eine Hauptmaßnahme. Wie oft "
                f"und nach wie vielen Tagen, misst das Programm aus der Vergangenheit. Am Messtag kommen so im Mittel "
                f"rund {_z(pip, 0)} Personen dazu."))
    _tex(erg[-1],
         [r"q = \frac{\#\{\text{Wechsel binnen 365 Tagen}\}}{\#\{\text{Vorstufen-Fälle mit abgelaufenem Jahr}\}}",
          r"p(w) = \frac{q\left(1 - F(w)\right)}{1 - q\, F(w)}",
          r"\mathbb{E}[U_k] = \sum_{v} p(w_v) \cdot \pi_{a} \cdot \hat{S}\left(t_k - e_v\right)"],
         [rf"\mathbb{{E}}[U_{{{k}}}] = {_t(pip)}"],
         [(r"q", "Übergangsquote der Vorstufe"), (r"F(w)", "Anteil, der nach w Tagen Wartezeit schon gewechselt hat"),
          (r"w", "bisherige Wartezeit"), (r"p(w)", "Wechselwahrscheinlichkeit nach w Tagen Warten"),
          (r"\pi_a", "Anteil, der in die Maßnahme a wechselt"), (r"e_v", "Eintritt nach Wechsel (mit Verzögerung)")])

    # 5 weitere Zugänge (Erfahrung)
    ueb = float(e.zerlegung[3, z, k])
    raten = np.sum([md.raten[a] for a in arten], axis=0) if arten else np.zeros(12)
    mon = [e.monate[i] for i in range(1, k + 1)]
    lam = [float(raten[m.month - 1]) * faktor for m in mon]
    lo_j, hi_j = np.exp(-bp.JAHR_STREUUNG ** 2 / 2 - Z80 * bp.JAHR_STREUUNG), np.exp(-bp.JAHR_STREUUNG ** 2 / 2 + Z80 * bp.JAHR_STREUUNG)
    det = ["Rate je Kalendermonat (Ø je Jahr, ohne Wechsler aus Vorstufen): "
           + ", ".join(f"{MONATE[m.month - 1]} {_z(r_)}" for m, r_ in zip(mon, lam))]
    kap = {a: md.kappe[a] for a in arten if a in md.kappe}
    if kap:
        det.append("Kappe je Startmonat (Kursgröße): " + ", ".join(f"{bp.kurzname(a)} {n}" for a, n in kap.items())
                   + " – darüber gilt es als „Nachfrage über Kapazität“.")
    erg.append(Schritt(
        "Weitere Zugänge aus der Erfahrung",
        "Zugänge im Monat ~ Poisson(λ × Szenario × Jahresfaktor) − schon fest angemeldete Eintritte des Monats · "
        f"λ = Ø der letzten {bp.JAHRE_HISTORIE} Jahre im selben Kalendermonat · Jahresfaktor lognormal, σ = "
        f"{_z(bp.JAHR_STREUUNG, 2)} (Mittel 1) – in einem Lauf für alle Arten gleich: gute und schwache Jahre",
        f"Σλ bis {tag:%d.%m.} = {_z(sum(lam))} Zugänge · Jahresfaktor in 8 von 10 Läufen {_z(lo_j, 2)}–{_z(hi_j, 2)} → "
        f"am Messtag im Mittel noch {_z(ueb)} da (abzüglich vorzeitiger und regulärer Abgänge)", det,
        kurz="Wer sich noch anmelden wird",
        einfach=f"Auch wer heute noch nicht angemeldet ist, kommt erfahrungsgemäß noch dazu. Aus den letzten "
                f"{bp.JAHRE_HISTORIE} Jahren erwartet das Programm bis zum {tag:%d.%m.} rund {_z(sum(lam), 0)} neue "
                f"Zugänge; davon sind am Messtag im Mittel noch rund {_z(ueb, 0)} da."))
    _tex(erg[-1],
         [r"Z_m \sim \mathrm{Poisson}\left(\lambda_{m} \cdot f \cdot J\right) - A_m, \qquad "
          r"\lambda_m = \frac{1}{Y} \sum_{y=1}^{Y} z_{y,m}",
          r"J \sim \mathrm{LogNormal}\left(-\frac{\sigma^{2}}{2},\; \sigma^{2}\right), \qquad \mathbb{E}[J] = 1"],
         [rf"\sum_{{m=1}}^{{{k}}} \lambda_m \cdot f = {_t(sum(lam))} \;,\; \sigma = {_t(bp.JAHR_STREUUNG, 2)} \;,\; "
          rf"f = {_t(faktor, 2)}",
          rf"J \in \left[{_t(lo_j, 2)},\; {_t(hi_j, 2)}\right] \text{{ in 80 % der Läufe}}",
          rf"\mathbb{{E}}[Z_{{{k}}}] = {_t(ueb)}"],
         [(r"Z_m", "neue Zugänge im Monat m"), (r"\lambda_m", "mittlere Zugänge im Kalendermonat (Erfahrung)"),
          (r"Y", f"Jahre der Erfahrung ({bp.JAHRE_HISTORIE})"), (r"z_{y,m}", "Zugänge im Jahr y, Monat m"),
          (r"f", "Szenario-Faktor (1 = normal)"), (r"J", "Jahresfaktor: gutes oder schwaches Jahr, für alle Arten gleich"),
          (r"\sigma", "Streuung des Jahresfaktors"), (r"\sim", "ist zufällig verteilt nach"),
          (r"\mathrm{Poisson}", "Verteilung von Zählwerten (zufällige Anzahl)"), (r"A_m", "schon fest Angemeldete im Monat")])

    # 6 Simulation
    med, p10, p90 = float(e.median[z, k]), float(e.p10[z, k]), float(e.p90[z, k])
    p025 = float(e.p025[z, k]) if e.p025 is not None else None
    p975 = float(e.p975[z, k]) if e.p975 is not None else None
    mittel = float(e.zerlegung[:, z, k].sum())
    erg.append(Schritt(
        "Simulation",
        f"{bp.DURCHLAEUFE} Verläufe mit festem Startwert (wiederholbar): jede Zutat wird je Lauf zufällig gezogen und am "
        "Messtag gezählt (anwesend, wenn Eintritt ≤ Tag < Ende) · Planwert = Median, Spanne = 10./90. bzw. 2,5./97,5. "
        "Perzentil",
        f"Mittel = {_z(b_mittel)} + {_z(bek)} + {_z(pip)} + {_z(ueb)} = {_z(mittel)} · Median = {_z(med, 0)} · "
        f"80 %: {_z(p10, 0)}–{_z(p90, 0)}" + (f" · 95 %: {_z(p025, 0)}–{_z(p975, 0)}" if p025 is not None else ""),
        ["Mittel und Median weichen leicht ab, weil die Verteilung schief ist (Zugänge können nicht unter 0 fallen, "
         "nach oben schon). Der Planwert ist der Median: die Hälfte der Läufe liegt darunter, die Hälfte darüber."],
        kurz="Viele mögliche Zukünfte durchspielen",
        einfach=f"Niemand weiß genau, wer früher aufhört oder sich noch anmeldet. Deshalb spielt das Programm "
                f"{bp.DURCHLAEUFE} mögliche Verläufe durch. Der mittlere Verlauf ergibt {_z(med, 0)} Teilnehmende; "
                f"in 8 von 10 Verläufen sind es zwischen {_z(p10, 0)} und {_z(p90, 0)}."))
    _tex(erg[-1],
         [r"X_k^{(r)} = B_k^{(r)} + A_k^{(r)} + U_k^{(r)} + Z_k^{(r)}, \qquad r = 1, \ldots, R",
          r"\hat{x}_k = \operatorname{median}_{r} X_k^{(r)}, \qquad I_{80} = \left[Q_{0,10},\; Q_{0,90}\right], "
          r"\quad I_{95} = \left[Q_{0,025},\; Q_{0,975}\right]"],
         [rf"\bar{{X}}_{{{k}}} = {_t(b_mittel)} + {_t(bek)} + {_t(pip)} + {_t(ueb)} = {_t(mittel)}",
          rf"\hat{{x}}_{{{k}}} = {_t(med, 0)} \;,\; I_{{80}} = \left[{_t(p10, 0)},\; {_t(p90, 0)}\right]"
          + (rf" \;,\; I_{{95}} = \left[{_t(p025, 0)},\; {_t(p975, 0)}\right]" if p025 is not None else "")],
         [(r"r", "Nummer des durchgespielten Verlaufs"), (r"R", f"Anzahl Verläufe ({bp.DURCHLAEUFE})"),
          (r"\hat{x}_k", "Planwert (Median)"), (r"\bar{X}", "Mittelwert über alle Verläufe"),
          (r"Q_q", "q-Quantil der Verläufe"), (r"I_{80}, I_{95}", "Spanne mit 80 % bzw. 95 %")])

    # 7 Ergebnis
    sicher = b_mittel + bek
    erg.append(Schritt(
        "Ergebnis",
        "Planwert = Median · „bekannt“ = schon da + fest angemeldet (Mittel)",
        f"{name}, {_m(tag)}: Planwert {_z(med, 0)} · davon bekannt {_z(sicher, 0)} · erwartet dazu "
        f"{_k(max(0.0, med - sicher), 0)}", kurz="Ergebnis",
        einfach=f"Planen Sie für {name} im {_m(tag)} mit rund {_z(med, 0)} Teilnehmenden. Rund {_z(sicher, 0)} davon "
                f"sind schon da oder fest angemeldet, mit etwa {_z(max(0.0, med - sicher), 0)} weiteren ist zu rechnen. "
                f"Sehr wahrscheinlich liegt die Zahl zwischen {_z(p10, 0)} und {_z(p90, 0)}."))
    _tex(erg[-1], [r"\hat{x}_k = \operatorname{median}_r X_k^{(r)}, \qquad \text{bekannt} = \mathbb{E}[B_k] + \mathbb{E}[A_k]",
                   r"\mathbb{E}[B_k] \approx \bar{B}_k = \frac{1}{R} \sum_{r=1}^{R} B_k^{(r)}, \qquad "
                   r"\mathbb{E}[A_k] \approx \frac{1}{R} \sum_{r=1}^{R} A_k^{(r)}"],
         [rf"\hat{{x}}_{{{k}}} = {_t(med, 0)} \;,\; \text{{bekannt}} = {_t(b_mittel, 0)} + {_t(bek, 0)} = {_t(sicher, 0)} "
          rf"\;,\; \hat{{x}} - \text{{bekannt}} = {_t(max(0.0, med - sicher), 0)}"],
         [(r"\hat{x}_k", "Planwert (Median: die Hälfte der Verläufe liegt darunter, die Hälfte darüber)"),
          (r"\mathbb{E}[\cdot]", "Erwartungswert – hier der Mittelwert über alle R durchgespielten Verläufe, keine Summe"),
          (r"B_k^{(r)}, A_k^{(r)}", "schon da bzw. fest angemeldet am Messtag im Verlauf r"), (r"R", f"Anzahl Verläufe ({bp.DURCHLAEUFE})"),
          (r"\mathbb{E}[B_k] + \mathbb{E}[A_k]", "schon da + fest angemeldet (Mittel)")])
    return erg
