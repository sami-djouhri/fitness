"""Anlege-Schluessel: ein wiederholter Auftrag legt kein zweites Training und keinen zweiten Satz an.

Hintergrund: kommt ein POST beim Dienst an und reisst nur die Antwort ab,
schickte die App denselben Auftrag noch einmal. Volumen und Bestleistung
zaehlten den Satz dann doppelt.
"""

import app.api.routes_workouts as routen
from app.models import Workout, WorkoutSet


def _uebung(client):
    r = client.post("/api/exercises", json={
        "name": "Kniebeuge Schluessel", "category": "Beine", "equipment": "Langhantel",
    })
    assert r.status_code == 201
    return r.json()["id"]


def test_training_zweimal_mit_gleichem_schluessel_gibt_dasselbe(client, db_session):
    erst = client.post("/api/workouts", json={"name": "Beine", "anlege_schluessel": "w-1"})
    nochmal = client.post("/api/workouts", json={"name": "Beine", "anlege_schluessel": "w-1"})
    assert erst.status_code == 201
    assert nochmal.status_code == 200
    assert nochmal.json()["id"] == erst.json()["id"]
    assert db_session.query(Workout).count() == 1


def test_ohne_schluessel_bleibt_es_beim_alten(client, db_session):
    a = client.post("/api/workouts", json={"name": "A"})
    b = client.post("/api/workouts", json={"name": "A"})
    assert (a.status_code, b.status_code) == (201, 201)
    assert db_session.query(Workout).count() == 2


def test_satz_zweimal_mit_gleichem_schluessel_zaehlt_einmal(client, db_session):
    eid = _uebung(client)
    w = client.post("/api/workouts", json={"name": "T", "prefill": False}).json()
    rumpf = {"exercise_id": eid, "set_number": 1, "weight_kg": 100, "reps": 5, "anlege_schluessel": "s-1"}
    erst = client.post(f"/api/workouts/{w['id']}/sets", json=rumpf)
    nochmal = client.post(f"/api/workouts/{w['id']}/sets", json=rumpf)
    assert erst.status_code == 201
    assert nochmal.status_code == 200
    assert nochmal.json()["id"] == erst.json()["id"]
    assert db_session.query(WorkoutSet).count() == 1
    assert len(client.get(f"/api/workouts/{w['id']}").json()["sets"]) == 1


def test_gleicher_schluessel_fuer_anderes_training_ist_409(client, db_session):
    eid = _uebung(client)
    a = client.post("/api/workouts", json={"name": "A", "prefill": False}).json()
    b = client.post("/api/workouts", json={"name": "B", "prefill": False}).json()
    rumpf = {"exercise_id": eid, "set_number": 1, "weight_kg": 100, "reps": 5, "anlege_schluessel": "s-x"}
    assert client.post(f"/api/workouts/{a['id']}/sets", json=rumpf).status_code == 201
    r = client.post(f"/api/workouts/{b['id']}/sets", json=rumpf)
    assert r.status_code == 409
    assert client.get(f"/api/workouts/{b['id']}").json()["sets"] == []


def test_verschiedene_schluessel_legen_zwei_saetze_an(client, db_session):
    eid = _uebung(client)
    w = client.post("/api/workouts", json={"name": "T", "prefill": False}).json()
    for i, k in enumerate(("s-a", "s-b"), 1):
        r = client.post(f"/api/workouts/{w['id']}/sets", json={
            "exercise_id": eid, "set_number": i, "weight_kg": 60, "reps": 8, "anlege_schluessel": k,
        })
        assert r.status_code == 201
    assert db_session.query(WorkoutSet).count() == 2


def test_wettlauf_trifft_den_index_und_gibt_die_vorhandene_zeile(client, db_session, monkeypatch):
    """Zwei gleiche Auftraege zugleich: beide sehen beim Nachsehen noch nichts,
    der zweite scheitert am Index und bekommt die Zeile des ersten."""
    erst = client.post("/api/workouts", json={"name": "Lauf", "anlege_schluessel": "w-race"})
    assert erst.status_code == 201

    echt = routen._mit_schluessel
    aufrufe = {"n": 0}

    def erst_blind(db, modell, schluessel):
        aufrufe["n"] += 1
        return None if aufrufe["n"] == 1 else echt(db, modell, schluessel)

    monkeypatch.setattr(routen, "_mit_schluessel", erst_blind)
    zweit = client.post("/api/workouts", json={"name": "Lauf", "anlege_schluessel": "w-race"})
    assert zweit.status_code == 200
    assert zweit.json()["id"] == erst.json()["id"]
    assert db_session.query(Workout).count() == 1


def test_schluessel_zu_lang_wird_abgelehnt(client):
    r = client.post("/api/workouts", json={"name": "X", "anlege_schluessel": "k" * 65})
    assert r.status_code == 422
