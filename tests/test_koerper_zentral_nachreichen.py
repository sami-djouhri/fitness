"""Nachreichen nach einem Fehler darf keine neuere zentrale Eingabe zurueckdrehen.

Vorher schrieb abgleichen nach der Pause den gemerkten Wert blind per PATCH,
bevor es den zentralen Stand las. Hatte inzwischen der Nachbardienst oder die
Shell einen neueren Wert bestaetigt, gewann der aeltere Retry.

Gleiche Datei in fitness und mealprep.
"""

from __future__ import annotations

import pytest

from app.services import koerper_zentral


class _Antwort:
    def __init__(self, daten):
        self._daten = daten

    def raise_for_status(self):
        return None

    def json(self):
        return dict(self._daten)


@pytest.fixture
def netz(monkeypatch):
    koerper_zentral._vergessen()
    uhr = {"t": 1000.0}
    zustand = {"zentral": {k: None for k in koerper_zentral.FELDER}, "oben": True, "gesendet": []}
    zustand["zentral"]["gewicht_kg"] = 80.0

    def patch(_url, json, **__):
        if not zustand["oben"]:
            raise RuntimeError("weg")
        zustand["gesendet"].append(dict(json))
        zustand["zentral"].update(json)
        return _Antwort(zustand["zentral"])

    def get(*_a, **_k):
        if not zustand["oben"]:
            raise RuntimeError("weg")
        return _Antwort(zustand["zentral"])

    monkeypatch.setattr(koerper_zentral, "_geheimnis", lambda: "test-geheimnis")
    monkeypatch.setattr(koerper_zentral, "_basis", lambda: "http://shell-api:8000")
    monkeypatch.setattr(koerper_zentral.time, "monotonic", lambda: uhr["t"])
    monkeypatch.setattr(koerper_zentral.httpx, "patch", patch)
    monkeypatch.setattr(koerper_zentral.httpx, "get", get)
    zustand["uhr"] = uhr
    yield zustand
    koerper_zentral._vergessen()


def test_aelterer_retry_ueberschreibt_neueren_zentralen_wert_nicht(netz):
    # Dienst kennt den zentralen Stand (80), dann scheitert seine Eingabe 81
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 80.0}) == {}
    netz["oben"] = False
    assert koerper_zentral.schreiben("A", {"gewicht_kg": 81.0}) is False
    netz["oben"] = True
    # Woanders (Nachbardienst oder Shell) wird 83 bestaetigt
    netz["zentral"]["gewicht_kg"] = 83.0
    netz["uhr"]["t"] += 301
    aenderung = koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0})
    assert netz["zentral"]["gewicht_kg"] == 83.0, "der aeltere Retry darf nicht gewinnen"
    assert netz["gesendet"] == []
    assert aenderung == {"gewicht_kg": 83.0}, "der neuere zentrale Wert wird lokal uebernommen"
    assert koerper_zentral._offen == {}


def test_unveraenderte_basis_wird_nachgereicht(netz):
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 80.0}) == {}
    netz["oben"] = False
    assert koerper_zentral.schreiben("A", {"gewicht_kg": 81.0, "groesse_cm": 180.0}) is False
    netz["oben"] = True
    netz["zentral"]["groesse_cm"] = 182.0  # nur die Groesse kam woanders neuer an
    netz["uhr"]["t"] += 301
    aenderung = koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0, "groesse_cm": 180.0})
    assert netz["gesendet"] == [{"gewicht_kg": 81.0}]
    assert netz["zentral"]["gewicht_kg"] == 81.0 and netz["zentral"]["groesse_cm"] == 182.0
    assert aenderung == {"groesse_cm": 182.0}
    assert koerper_zentral._offen == {}


def test_scheitert_der_frische_lesezugriff_bleibt_alles_offen(netz):
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 80.0}) == {}
    netz["oben"] = False
    koerper_zentral.schreiben("A", {"gewicht_kg": 81.0})
    netz["uhr"]["t"] += 301
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0}) == {}
    assert koerper_zentral.offene_werte("A") == {"gewicht_kg": 81.0}
    assert netz["gesendet"] == []
