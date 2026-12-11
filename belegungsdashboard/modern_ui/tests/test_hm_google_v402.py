"""4.2: Hilfsmittel-Übersicht an eine Google-Tabelle (Apps-Script als Web-App) – ohne Installation. Erfundene Daten;
der „Google“-Server ist ein lokaler Testserver, der wie Google nach dem Senden weiterleitet."""

import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from modern import hilfsmittel_kern as hk
from modern import hilfsmittel_uebersicht as hu

H = date(2026, 12, 11)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    hu._GOOGLE.update(hash="", url="", gesendet=None, fehler="")
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_skript_und_url():
    s = hu.skript_text()
    assert "doPost" in s and hu.schluessel() in s and "SCHLUESSEL_HIER" not in s
    with pytest.raises(ValueError, match="/exec"):
        hu.webapp_setzen("https://example.org/irgendwas")


def test_senden_nur_bei_aenderung(ordner):
    hk.geraet_anlegen("Stuhl Wellpoint", heute=H)
    hk.ausgeben("Stuhl Wellpoint", "Muster, Anna", heute=H, gruppe=hk.KURS)
    gesendet = []

    def post(url, daten):
        gesendet.append(daten)
        return "ok"
    assert hu.senden("https://script.google.com/macros/s/X/exec", False, post=post) == \
        "Google-Tabelle aktualisiert: 1 Geräte"
    d = gesendet[0]
    assert d["schluessel"] == hu.schluessel() and d["kopf"] == hu.KOPF and d["zeilen"][0][6] == "Muster, A."
    assert hu.senden("https://script.google.com/macros/s/X/exec", False, post=post) == ""      # unverändert
    assert "Schlüssel im Skript prüfen" in hu.senden("https://script.google.com/macros/s/X/exec", True,
                                                     post=lambda u, d: "verweigert")


def test_weiterleitung_wie_google(ordner):
    empfangen = []

    class Server(BaseHTTPRequestHandler):
        def do_POST(self):                                   # noqa: N802
            empfangen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(302)
            self.send_header("Location", "/echo")
            self.end_headers()

        def do_GET(self):                                    # noqa: N802
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        hk.geraet_anlegen("Stehpult", heute=H)
        assert hu.senden(f"http://127.0.0.1:{srv.server_port}/exec", False).startswith("Google-Tabelle aktualisiert")
        assert empfangen[0]["zeilen"][0][1] == "Stehpult"
    finally:
        srv.shutdown()
