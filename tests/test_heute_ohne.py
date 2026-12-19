"""Heute ohne: eine Koerperregion nur fuer heute ausschliessen (a4723c0e)."""

import pytest

from app.models import Exercise
from app.services import heute_ohne
from app.services.anteile import gruppenanteile
from app.services.muskulatur import GRUPPEN
from tests.test_training_jetzt import _koerpergewichts_uebungen, _plan_mit_uebungen


def test_bereiche_kennen_nur_echte_gruppen():
    for gruppen in heute_ohne.BEREICHE.values():
        for g in gruppen:
            assert g in GRUPPEN, g


def test_pruefen_lehnt_unbekanntes_ab():
    assert heute_ohne.pruefen(["ruecken", "beine", "beine"]) == ["beine", "ruecken"]
    with pytest.raises(ValueError):
        heute_ohne.pruefen(["knie"])


def test_belastet_ab_schwelle():
    gesperrt = heute_ohne.gesperrte_gruppen(["beine"])
    assert heute_ohne.belastet({"quadrizeps": 1.0}, gesperrt)
    assert not heute_ohne.belastet({"quadrizeps": 0.5, "brust": 1.0}, gesperrt)


def test_anzeige():
    assert heute_ohne.anzeige(["beine"]) == "Beine"
    assert heute_ohne.anzeige(["arme", "beine", "ruecken"]) == "Arme, Beine und Rücken"


def test_route_unbekannter_bereich_ist_422(client):
    assert client.get("/api/training/jetzt?ohne=knie").status_code == 422


def test_plan_laesst_belastende_uebungen_heute_aus(client, db_session):
    ids = _koerpergewichts_uebungen(client, 4)
    for name, haupt, neben in (("Kniebeuge Test", ["Quadrizeps"], ["Gesäß"]),
                               ("Liegestuetz Test", ["Brust"], ["Trizeps"])):
        antwort = client.post("/api/exercises", json={
            "name": name, "category": "Test", "equipment": "Körpergewicht",
            "primary_muscles": haupt, "secondary_muscles": neben})
        assert antwort.status_code == 201, antwort.text
        ids.append(antwort.json()["id"])
    _plan_mit_uebungen(client, {"Ganzkoerper": ids})
    gesperrt = heute_ohne.gesperrte_gruppen(["beine"])
    belastend = {
        i for i in ids
        if heute_ohne.belastet(gruppenanteile(db_session.get(Exercise, i)), gesperrt)
    }
    assert belastend, "Testaufbau: mindestens eine Uebung muss Beine treffen"

    ohne = client.get("/api/training/jetzt?minuten=120&ohne=beine").json()
    assert ohne["ohne"] == ["beine"]
    drin = {u["exercise_id"] for u in ohne["uebungen"]}
    assert not drin & belastend
    assert any("Heute ohne Beine" in h for h in ohne["hinweise"])

    # Nur fuer diese Anfrage: ohne Parameter ist alles wieder da.
    mit = client.get("/api/training/jetzt?minuten=120").json()
    assert belastend <= {u["exercise_id"] for u in mit["uebungen"]}
    assert mit["ohne"] == []
