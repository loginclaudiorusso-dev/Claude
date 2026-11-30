"""1.81: Panel „Teilnehmer-Akte“ – Dateianhänge je Teilnehmer/in (gleiches Panel wie die Mieter-Akte)."""

from __future__ import annotations

from . import rechte_kern
from . import teilnehmer_akte as ta
from .mieter_akte_ui import akte_panel


async def panel(a, schluessel: str, name: str, zusatz: str = "") -> None:
    if not rechte_kern.darf("teilnehmer_akte"):
        a.toast("Die Teilnehmer-Akte ist für Ihr Konto nicht freigegeben – bitte den Administrator fragen.", fehler=True,
                rueck=False)
        return
    await akte_panel(
        a, f"Akte · {name}",
        f"{name}" + (f" · {zusatz}" if zusatz else "") + " – Dateien zur Person ablegen, z. B. Anmeldung, "
        "Kostenzusage, Schriftverkehr, Fotos vom Zimmer. Bitte keine Gesundheitsdaten (Atteste, Diagnosen). "
        "Nichts wird endgültig gelöscht – Entferntes liegt im Papierkorb der Akte.",
        lambda: ta.dateien(schluessel), lambda: ta.ordner(schluessel),
        lambda dname, inhalt: (ta.ablegen, schluessel, name, dname, inhalt),
        lambda dname: (ta.entfernen, schluessel, dname),
        lambda: panel(a, schluessel, name, zusatz))
