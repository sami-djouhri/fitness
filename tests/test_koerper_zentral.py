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


class _Uhr:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_nach_der_pause_wird_nachgereicht_statt_zurueckgedreht(monkeypatch):
    """Vorher: nach 301 s gewann der alte zentrale Wert, die Eingabe war still weg."""
    uhr = _Uhr()
    monkeypatch.setattr(koerper_zentral.time, "monotonic", uhr)
    # shell-api nennt immer `aktualisiert_am`; hier vor der eigenen Eingabe
    zentral = {**_leer(), "gewicht_kg": 80.0, "aktualisiert_am": "2020-01-01T00:00:00"}
    netz = {"oben": False}
    gesendet = []

    def patch(_url, json, **__):
        if not netz["oben"]:
            raise RuntimeError("weg")
        gesendet.append(json)
        zentral.update(json)
        return _Antwort(dict(zentral))

    monkeypatch.setattr(koerper_zentral.httpx, "patch", patch)
    monkeypatch.setattr(koerper_zentral.httpx, "get", lambda *a, **k: _Antwort(dict(zentral)))

    assert koerper_zentral.schreiben("A", {"gewicht_kg": 75.0}) is False
    uhr.t += 301
    # Noch kaputt: es wird nicht gezogen, die 75 bleibt lokal
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 75.0}) == {}
    uhr.t += 301
    netz["oben"] = True
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 75.0}) == {}
    assert gesendet == [{"gewicht_kg": 75.0}] and zentral["gewicht_kg"] == 75.0
    assert koerper_zentral._offen == {}
    # Danach gilt wieder: zentral gewinnt (Aenderung von woanders)
    zentral["gewicht_kg"] = 74.0
    uhr.t += 61
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 75.0}) == {"gewicht_kg": 74.0}


def test_spaetere_eigene_eingabe_ersetzt_die_ausstehende(monkeypatch):
    def kaputt(*_, **__):
        raise RuntimeError("weg")

    monkeypatch.setattr(koerper_zentral.httpx, "patch", kaputt)
    koerper_zentral.schreiben("A", {"gewicht_kg": 75.0, "groesse_cm": 180.0})
    koerper_zentral.schreiben("A", {"gewicht_kg": 76.0})
    assert koerper_zentral.offene_werte("A") == {"gewicht_kg": 76.0, "groesse_cm": 180.0}
    assert koerper_zentral.zustand()["ausstehend"] == 1
