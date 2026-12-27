"""Nachreichen ohne bekannte Basis und bei Paralleländerung zwischen GET und PATCH.

Die Ergaenzung zu test_koerper_zentral_nachreichen: shell-api liefert ETag und
`aktualisiert_am`, das Nachreichen schickt If-Match. Gleiche Datei in fitness
und mealprep, nur erfundene Werte.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.services import koerper_zentral


class _Antwort:
    def __init__(self, daten, etag, status_code=200):
        self._daten = daten
        self.headers = {"etag": etag}
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return dict(self._daten)


@pytest.fixture
def netz(monkeypatch):
    koerper_zentral._vergessen()
    uhr = {"t": 1000.0, "wand": 1_800_000_000.0}
    z = {"zentral": {k: None for k in koerper_zentral.FELDER}, "version": 0, "oben": True,
         "gesendet": [], "vor_patch": None, "uhr": uhr}

    def fremd_schreiben(felder):
        uhr["wand"] += 1
        z["zentral"].update(felder)
        z["version"] += 1
        z["zentral"]["aktualisiert_am"] = datetime.fromtimestamp(uhr["wand"], timezone.utc) \
            .replace(tzinfo=None).isoformat()

    z["fremd"] = fremd_schreiben

    def etag():
        return f'"v{z["version"]}"'

    def patch(_url, json, headers, **__):
        if not z["oben"]:
            raise RuntimeError("weg")
        if z["vor_patch"]:
            z.pop("vor_patch")(None)
            z["vor_patch"] = None
        bedingung = headers.get("If-Match")
        if bedingung is not None and bedingung != etag():
            return _Antwort(z["zentral"], etag(), 412)
        z["gesendet"].append(dict(json))
        fremd_schreiben(json)
        return _Antwort(z["zentral"], etag())

    def get(*_a, **_k):
        if not z["oben"]:
            raise RuntimeError("weg")
        return _Antwort(z["zentral"], etag())

    monkeypatch.setattr(koerper_zentral, "_geheimnis", lambda: "test-geheimnis")
    monkeypatch.setattr(koerper_zentral, "_basis", lambda: "http://shell-api:8000")
    monkeypatch.setattr(koerper_zentral.time, "monotonic", lambda: uhr["t"])
    monkeypatch.setattr(koerper_zentral.time, "time", lambda: uhr["wand"])
    monkeypatch.setattr(koerper_zentral.httpx, "patch", patch)
    monkeypatch.setattr(koerper_zentral.httpx, "get", get)
    fremd_schreiben({"gewicht_kg": 80.0})
    z["gesendet"].clear()
    yield z
    koerper_zentral._vergessen()


def _nie_gelesen_dann_scheitert(netz, wert):
    netz["oben"] = False
    netz["uhr"]["wand"] += 10
    assert koerper_zentral.schreiben("A", {"gewicht_kg": wert}) is False
    netz["oben"] = True
    netz["uhr"]["t"] += 301


def test_ohne_basis_kein_blindes_ueberschreiben(netz):
    _nie_gelesen_dann_scheitert(netz, 81.0)
    netz["fremd"]({"gewicht_kg": 83.0})  # nach der eigenen Aenderung woanders bestaetigt
    aenderung = koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0})
    assert netz["gesendet"] == [], "ohne Basis darf der Retry den neueren Wert nicht ueberschreiben"
    assert netz["zentral"]["gewicht_kg"] == 83.0
    assert aenderung == {"gewicht_kg": 83.0}
    assert koerper_zentral._offen == {}


def test_ohne_basis_aber_zentral_aelter_wird_nachgereicht(netz):
    _nie_gelesen_dann_scheitert(netz, 81.0)
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0}) == {}
    assert netz["gesendet"] == [{"gewicht_kg": 81.0}]
    assert koerper_zentral._offen == {}


def test_parallelaenderung_zwischen_get_und_patch(netz):
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 80.0}) == {}
    netz["oben"] = False
    assert koerper_zentral.schreiben("A", {"gewicht_kg": 81.0}) is False
    netz["oben"] = True
    netz["uhr"]["t"] += 301
    # Der Nachreicher liest 80 (= Basis), dann schreibt jemand 83, dann kommt sein PATCH.
    netz["vor_patch"] = lambda _: netz["fremd"]({"gewicht_kg": 83.0})
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0}) == {}
    assert netz["zentral"]["gewicht_kg"] == 83.0, "der aeltere Retry darf nicht gewinnen"
    assert netz["gesendet"] == []
    assert koerper_zentral.offene_werte("A") == {"gewicht_kg": 81.0}, "nichts geht verloren"
    # Naechster Abgleich vergleicht neu: 83 ist nicht die Basis, zentral gewinnt.
    assert koerper_zentral.abgleichen("A", {"gewicht_kg": 81.0}) == {"gewicht_kg": 83.0}
    assert netz["gesendet"] == [] and koerper_zentral._offen == {}
