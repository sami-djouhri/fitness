"""Der Baustein fuer den einen Ort der Koerperdaten (shell-api)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json

import pytest

from app.services import koerper_zentral


class _Antwort:
    def __init__(self, daten):
        self._daten = daten

    def raise_for_status(self):
        return None

    def json(self):
        return self._daten


@pytest.fixture(autouse=True)
def _sauber(monkeypatch):
    koerper_zentral._vergessen()
    monkeypatch.setattr(koerper_zentral, "_geheimnis", lambda: "test-geheimnis")
    monkeypatch.setattr(koerper_zentral, "_basis", lambda: "http://shell-api:8000")
    yield
    koerper_zentral._vergessen()


def _leer():
    return {k: None for k in koerper_zentral.FELDER}


def test_token_ist_ein_gueltiges_hs256_fuer_shell_api():
    kopf, nutzlast, signatur = koerper_zentral._token("A").split(".")
    erwartet = hmac.new(b"test-geheimnis", f"{kopf}.{nutzlast}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(signatur + "==") == erwartet
    daten = json.loads(base64.urlsafe_b64decode(nutzlast + "=="))
    assert daten["sub"] == "A" and daten["aud"] == "shell-api" and daten["iss"] == "saganta"


def test_ohne_mandant_oder_geheimnis_kein_aufruf(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(koerper_zentral.httpx, "get", lambda *a, **k: aufrufe.append(a))
    assert koerper_zentral.lesen(None) is None
    monkeypatch.setattr(koerper_zentral, "_geheimnis", lambda: "")
    assert koerper_zentral.lesen("A") is None
    assert koerper_zentral.schreiben("A", {"gewicht_kg": 80}) is False
    assert aufrufe == []


def test_leere_zentrale_zeile_wird_gefuellt_nicht_geleert(monkeypatch):
    gesendet = []
    monkeypatch.setattr(koerper_zentral.httpx, "get", lambda *a, **k: _Antwort(_leer()))

    def patch(url, json=None, **_):
        gesendet.append(json)
        return _Antwort({**_leer(), **json})

    monkeypatch.setattr(koerper_zentral.httpx, "patch", patch)
    aenderung = koerper_zentral.abgleichen("A", {"groesse_cm": 180.0, "gewicht_kg": None})
    assert aenderung == {}
    assert gesendet == [{"groesse_cm": 180.0}]


def test_zentral_gewinnt(monkeypatch):
    monkeypatch.setattr(koerper_zentral.httpx, "get",
                        lambda *a, **k: _Antwort({**_leer(), "groesse_cm": 181.0, "gewicht_kg": 79.0}))
    aenderung = koerper_zentral.abgleichen("A", {"groesse_cm": 180.0, "gewicht_kg": 79.0, "geschlecht": "m"})
    assert aenderung == {"groesse_cm": 181.0}


def test_nach_fehler_pause_und_lokaler_stand_bleibt(monkeypatch):
    def kaputt(*_, **__):
        raise RuntimeError("weg")

    monkeypatch.setattr(koerper_zentral.httpx, "patch", kaputt)
    monkeypatch.setattr(koerper_zentral.httpx, "get", lambda *a, **k: _Antwort({**_leer(), "gewicht_kg": 70.0}))
    assert koerper_zentral.schreiben("A", {"gewicht_kg": 80.0}) is False
    # waehrend der Pause wird nicht gezogen, sonst ueberschriebe der alte Stand die Eingabe
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 80.0}) == {}
    assert koerper_zentral.zustand()["fehler"] >= 1
