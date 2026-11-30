"""1.82: Formeln in LaTeX schreiben, als MathML anzeigen – eigener kleiner Übersetzer, rein Python, offline.

Edge/Chromium zeigt MathML von selbst an (keine Bibliothek, kein Internet). Unterstützt wird der Teil von LaTeX, den die
Rechenwege brauchen:

* Gruppen ``{…}``, Hoch-/Tiefstellung ``^`` ``_`` (auch beides), ``\\frac``, ``\\sqrt``, ``\\hat``, ``\\bar``,
  ``\\tilde``, ``\\overline``, ``\\text``, ``\\mathrm``, ``\\operatorname``, ``\\mathbb``, ``\\left``/``\\right``
* ``\\sum`` / ``\\prod`` mit Grenzen darunter/darüber, griechische Buchstaben, Relationen und Pfeile, Abstände
  ``\\,`` ``\\;`` ``\\quad`` ``\\qquad``
* Zahlen mit Dezimalkomma („0,192“) bleiben eine Zahl.

``mathml(tex, block=True)`` liefert ``<math>…</math>``; unbekannte Befehle erscheinen als Text (nie ein Absturz).
"""

from __future__ import annotations

import re
from html import escape

GRIECHISCH = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε", "zeta": "ζ", "eta": "η",
    "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
    "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "ϕ", "varphi": "φ", "chi": "χ",
    "psi": "ψ", "omega": "ω", "ell": "ℓ",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ",
    "Psi": "Ψ", "Omega": "Ω",
}
OPERATOREN = {
    "cdot": "·", "times": "×", "div": "÷", "pm": "±", "mp": "∓", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥",
    "ne": "≠", "neq": "≠", "approx": "≈", "sim": "∼", "equiv": "≡", "propto": "∝", "in": "∈", "notin": "∉",
    "leftarrow": "←", "rightarrow": "→", "to": "→", "gets": "←", "Rightarrow": "⇒", "Leftarrow": "⇐",
    "mapsto": "↦", "mid": "∣", "ldots": "…", "dots": "…", "cdots": "⋯", "lfloor": "⌊", "rfloor": "⌋",
    "lceil": "⌈", "rceil": "⌉", "langle": "⟨", "rangle": "⟩", "cup": "∪", "cap": "∩", "subset": "⊂",
    "forall": "∀", "exists": "∃", "perp": "⊥", "partial": "∂", "infty": "∞", "lvert": "|", "rvert": "|", "vert": "|",
    "{": "{", "}": "}", "%": "%", "#": "#", "&": "&", "_": "_",
}
FUNKTIONEN = {"min", "max", "exp", "ln", "log", "Pr", "sup", "inf", "arg", "median", "argmin", "argmax", "sgn"}
GROSSE = {"sum": "∑", "prod": "∏", "int": "∫"}
AKZENTE = {"hat": "ˆ", "bar": "¯", "tilde": "˜", "overline": "¯", "dot": "˙", "vec": "→"}
ABSTAND = {",": "0.17em", ":": "0.22em", ";": "0.28em", "quad": "1em", "qquad": "2em", " ": "0.25em", "!": "0em"}
DOPPEL = {"E": "𝔼", "P": "ℙ", "N": "ℕ", "R": "ℝ", "Z": "ℤ", "1": "𝟙"}

_TOKEN = re.compile(r"\\([A-Za-z]+|.)|(\d+(?:[.,]\d+)?)|(\s+)|(.)", re.S)


def _tokens(tex: str) -> list[tuple[str, str]]:
    erg = []
    for m in _TOKEN.finditer(tex or ""):
        if m.group(1) is not None:
            erg.append(("cmd", m.group(1)))
        elif m.group(2) is not None:
            erg.append(("num", m.group(2)))
        elif m.group(3) is not None:
            continue
        else:
            erg.append(("chr", m.group(4)))
    return erg


class _Parser:
    def __init__(self, tex: str):
        self.t = _tokens(tex)
        self.i = 0

    def _peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def _next(self):
        tok = self._peek()
        self.i += 1
        return tok

    def liste(self, ende: str | None = None) -> str:
        teile = []
        while self.i < len(self.t):
            art, w = self._peek()
            if art == "chr" and w == "}" and ende == "}":
                self.i += 1
                break
            if art == "cmd" and w == "right" and ende == "right":
                break
            teile.append(self.mit_skripten())
        return "".join(teile)

    def argument(self) -> str:
        art, w = self._peek()
        if art == "chr" and w == "{":
            self.i += 1
            return f"<mrow>{self.liste('}')}</mrow>"
        return self.atom()

    def mit_skripten(self) -> str:
        start = self.i
        art, w = self._peek()
        gross = art == "cmd" and w in GROSSE
        basis = self.atom()
        unten = oben = None
        for _ in range(2):
            a2, w2 = self._peek()
            if a2 == "chr" and w2 == "_" and unten is None:
                self.i += 1
                unten = self.argument()
            elif a2 == "chr" and w2 == "^" and oben is None:
                self.i += 1
                oben = self.argument()
            elif a2 == "chr" and w2 == "'" and oben is None:
                self.i += 1
                oben = "<mo>′</mo>"
        if self.i == start:
            self.i += 1
            return ""
        if unten is None and oben is None:
            return basis
        if gross:
            if unten is not None and oben is not None:
                return f"<munderover>{basis}{unten}{oben}</munderover>"
            return f"<munder>{basis}{unten}</munder>" if unten is not None else f"<mover>{basis}{oben}</mover>"
        if unten is not None and oben is not None:
            return f"<msubsup>{basis}{unten}{oben}</msubsup>"
        return f"<msub>{basis}{unten}</msub>" if unten is not None else f"<msup>{basis}{oben}</msup>"

    def atom(self) -> str:
        art, w = self._next()
        if art is None:
            return ""
        if art == "num":
            return f"<mn>{escape(w)}</mn>"
        if art == "chr":
            if w == "{":
                return f"<mrow>{self.liste('}')}</mrow>"
            if w.isalpha():
                return f"<mi>{escape(w)}</mi>"
            if w in "^_}":
                return ""
            return f"<mo>{escape({'-': '−', '*': '·'}.get(w, w))}</mo>"
        # Befehle
        if w in GRIECHISCH:
            z = GRIECHISCH[w]
            return f'<mi mathvariant="normal">{z}</mi>' if z.isupper() else f"<mi>{z}</mi>"
        if w in GROSSE:
            return f'<mo movablelimits="false" largeop="true">{GROSSE[w]}</mo>'
        if w in OPERATOREN:
            z = OPERATOREN[w]
            return f"<mi>{z}</mi>" if w == "infty" else f"<mo>{escape(z)}</mo>"
        if w in FUNKTIONEN:
            return f'<mi mathvariant="normal">{w}</mi><mo>&#x2061;</mo>'
        if w in ABSTAND:
            return f'<mspace width="{ABSTAND[w]}"/>'
        if w == "frac":
            z = self.argument()
            n = self.argument()
            return f"<mfrac>{z}{n}</mfrac>"
        if w == "sqrt":
            return f"<msqrt>{self.argument()}</msqrt>"
        if w in AKZENTE:
            return f'<mover accent="true">{self.argument()}<mo stretchy="{"true" if w == "overline" else "false"}">{AKZENTE[w]}</mo></mover>'
        if w == "text":
            return f"<mtext>{escape(self._roh_gruppe_text())}</mtext>"
        if w in ("mathrm", "operatorname"):
            return f'<mi mathvariant="normal">{escape(self._roh_gruppe_text())}</mi>'
        if w == "mathbf":
            return f'<mi mathvariant="bold">{escape(self._roh_gruppe_text())}</mi>'
        if w == "mathbb":
            t = self._roh_gruppe_text()
            return f"<mi>{''.join(DOPPEL.get(c, c) for c in t)}</mi>"
        if w == "left":
            a2, w2 = self._next()
            auf = OPERATOREN.get(w2, w2) if a2 == "cmd" else w2
            innen = self.liste("right")
            schluss = ""
            if self._peek() == ("cmd", "right"):
                self.i += 1
                a3, w3 = self._next()
                schluss = OPERATOREN.get(w3, w3) if a3 == "cmd" else w3
            auf_mo = f'<mo fence="true">{escape(auf)}</mo>' if auf and auf != "." else ""
            zu_mo = f'<mo fence="true">{escape(schluss)}</mo>' if schluss and schluss != "." else ""
            return f"<mrow>{auf_mo}{innen}{zu_mo}</mrow>"
        if w == "right":
            self._next()
            return ""
        return f"<mtext>\\{escape(w)}</mtext>"

    def _roh_gruppe_text(self) -> str:
        """Inhalt von {…} als Text (\\text-Inhalte sind vorab geschützt, Leerzeichen bleiben erhalten)."""
        art, w = self._peek()
        if not (art == "chr" and w == "{"):
            self.i += 1
            return w or ""
        self.i += 1
        tiefe, teile = 1, []
        while self.i < len(self.t):
            art, w = self._next()
            if art == "chr" and w == "{":
                tiefe += 1
                continue
            if art == "chr" and w == "}":
                tiefe -= 1
                if not tiefe:
                    break
                continue
            teile.append(OPERATOREN.get(w, GRIECHISCH.get(w, w)) if art == "cmd" else w)
        return "".join(teile)


def _texte_schuetzen(tex: str) -> tuple[str, list[str]]:
    """\\text{…} vorab herausnehmen – dort zählen Leerzeichen (der Tokenizer wirft sie sonst weg)."""
    texte: list[str] = []

    def ersetzen(m: re.Match) -> str:
        texte.append(m.group(2))
        return f"\\{m.group(1)}{{\x00{len(texte) - 1}\x00}}"
    return re.sub(r"\\(text|mathrm|operatorname)\{([^{}]*)\}", ersetzen, tex), texte


def mathml(tex: str, block: bool = True) -> str:
    """LaTeX → ``<math>``-Element (als Text). Fehler werden nie geworfen – im Zweifel steht der Text da."""
    try:
        geschuetzt, texte = _texte_schuetzen(tex or "")
        p = _Parser(geschuetzt)
        innen = p.liste()
        # Leerzeichen am Rand von Text gingen in MathML verloren („noch da am t“) → geschützte Leerzeichen
        innen = re.sub("\x00(\\d+)\x00", lambda m: escape(re.sub(r"^ | $", "\u00a0", texte[int(m.group(1))])), innen)
    except Exception:                                    # noqa: BLE001 – Formel ist Zusatz, nie ein Absturz
        innen = f"<mtext>{escape(tex or '')}</mtext>"
    anzeige = ' display="block" displaystyle="true"' if block else ""
    return f'<math xmlns="http://www.w3.org/1998/Math/MathML"{anzeige}><mrow>{innen}</mrow></math>'
