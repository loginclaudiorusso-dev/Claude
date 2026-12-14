"""4.6: Druckansicht (HTML) ohne Fenster als PDF speichern – mit dem Browser, der auf dem PC ohnehin installiert ist.

Microsoft Edge (bzw. Chrome) kann eine Seite „headless“, also unsichtbar, drucken: ``--print-to-pdf``. Das Ergebnis
sieht genau so aus wie „Drucken → Als PDF speichern“ im Browser (Seitenumbruch je Haus, Kopfzeilen …). Keine
Installation, keine Adminrechte. Edge läuft dabei mit einem eigenen, leeren Profil im Temp-Ordner – ein offenes
Edge-Fenster wird nicht berührt.

Gefunden wird der Browser in den üblichen Ordnern (Edge, dann Chrome) oder über die Umgebungsvariable
``INNTERNAT_PDF_BROWSER`` (Pfad zur .exe). Ohne Browser: ``None`` – der Aufrufer speichert dann HTML.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ENV = "INNTERNAT_PDF_BROWSER"
WARTEN_S = 90


def browser_finden() -> str | None:
    if (p := os.environ.get(ENV, "").strip().strip('"')) and Path(p).is_file():
        return p
    kandidaten = []
    for basis in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if basis:
            kandidaten += [Path(basis) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                           Path(basis) / "Google" / "Chrome" / "Application" / "chrome.exe"]
    for k in kandidaten:
        if k.is_file():
            return str(k)
    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        if p := shutil.which(name):
            return p
    return None


def befehl(browser: str, html_datei: Path, pdf_datei: Path, profil: Path) -> list[str]:
    """Aufruf für den unsichtbaren Druck. Rein."""
    b = [browser, "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
         "--disable-extensions", "--disable-sync", f"--user-data-dir={profil}",
         "--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={pdf_datei}"]
    if os.name != "nt":
        b.append("--no-sandbox")                     # nur Linux/Tests (als root) – unter Windows bleibt die Sandbox an
    return b + [html_datei.resolve().as_uri()]


def html_zu_pdf(html: str, browser: str | None = None, warten: float = WARTEN_S) -> bytes | None:
    """PDF als Bytes – oder ``None`` (kein Browser, Fehler, Zeitüberschreitung)."""
    browser = browser or browser_finden()
    if not browser:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="innternat_pdf_"))
    try:
        quelle, ziel = tmp / "liste.html", tmp / "liste.pdf"
        quelle.write_text(html, encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            subprocess.run(befehl(browser, quelle, ziel, tmp / "profil"), stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=warten, creationflags=flags, check=False)
        except (OSError, subprocess.SubprocessError):
            return None
        try:
            daten = ziel.read_bytes()
        except OSError:
            return None
        return daten if daten.startswith(b"%PDF") else None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
