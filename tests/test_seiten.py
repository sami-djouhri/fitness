"""Links/rechts bei einseitigen Uebungen (f6f38acd)."""

from app.models import Exercise
from app.services import seiten
from app.services.volumen import VolumenService


def _einseitige(db_session, name="Bulgarische Kniebeuge Test", ist_zeit=False):
    u = Exercise(name=name, category="Beine", equipment="Kurzhantel",
                 primary_muscles_json='["Quadrizeps"]', einseitig=True,
                 ist_zeit=ist_zeit)
    db_session.add(u)
    db_session.flush()
    return u.id


def _training(client, exercise_ids=None):
    antwort = client.post("/api/workouts", json={
        "name": "Test", "exercise_ids": exercise_ids or []})
    assert antwort.status_code == 201, antwort.text
    return antwort.json()


def _satz(client, workout_id, exercise_id, seite, kg, wdh, nummer=1):
    antwort = client.post(f"/api/workouts/{workout_id}/sets", json={
        "exercise_id": exercise_id, "set_number": nummer, "weight_kg": kg,
        "reps": wdh, "seite": seite})
    assert antwort.status_code == 201, antwort.text
    return antwort.json()


def test_seite_wird_gespeichert_und_laesst_sich_aufheben(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    satz = _satz(client, w["id"], uid, "links", 20, 8)
    assert satz["seite"] == "links"
    # Ein Update ohne Feld laesst die Seite stehen, null hebt sie auf.
    assert client.put(f"/api/workouts/sets/{satz['id']}", json={"reps": 9}).json()["seite"] == "links"
    assert client.put(f"/api/workouts/sets/{satz['id']}", json={"seite": None}).json()["seite"] is None


def test_unbekannte_seite_ist_422(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    antwort = client.post(f"/api/workouts/{w['id']}/sets", json={
        "exercise_id": uid, "set_number": 1, "reps": 5, "seite": "mitte"})
    assert antwort.status_code == 422


def test_vergleich_findet_schwache_seite_und_verlauf(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    _satz(client, w["id"], uid, "links", 20, 6)
    _satz(client, w["id"], uid, "rechts", 20, 10)
    stand = client.get("/api/analyse/seiten").json()
    assert stand["tendenz"] == "links"
    [e] = stand["uebungen"]
    assert e["einheit"] == "kg"
    assert e["schwache_seite"] == "links"
    assert e["rechts"] > e["links"]
    assert e["abstand_prozent"] > seiten.GLEICH_BIS_PROZENT
    assert len(e["verlauf"]) == 1


def test_kleiner_abstand_gilt_als_gleich(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    _satz(client, w["id"], uid, "links", 100, 10)
    _satz(client, w["id"], uid, "rechts", 101, 10)
    [e] = client.get("/api/analyse/seiten").json()["uebungen"]
    assert e["schwache_seite"] is None


def test_nur_eine_seite_erfasst_ergibt_keinen_vergleich(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    _satz(client, w["id"], uid, "links", 20, 8)
    assert client.get("/api/analyse/seiten").json()["uebungen"] == []


def test_vorbefuellen_schwache_seite_zuerst_mit_ihren_wiederholungen(client, db_session):
    uid = _einseitige(db_session)
    alt = _training(client)
    _satz(client, alt["id"], uid, "rechts", 22, 12)
    _satz(client, alt["id"], uid, "links", 20, 7)

    neu = _training(client, [uid])
    saetze = [s for s in neu["sets"] if s["exercise_id"] == uid]
    assert len(saetze) == 6  # drei Saetze je Seite
    assert [s["seite"] for s in saetze[:2]] == ["links", "rechts"]
    assert [s["set_number"] for s in saetze[:2]] == [1, 1]
    links, rechts = saetze[0], saetze[1]
    assert links["weight_kg"] == 20 and links["reps"] == 7
    # Starke Seite: eigenes Gewicht, aber nicht mehr Wdh. als die schwache.
    assert rechts["weight_kg"] == 22 and rechts["reps"] == 7


def test_vorbefuellen_ohne_daten_beginnt_links(client, db_session):
    uid = _einseitige(db_session)
    neu = _training(client, [uid])
    seiten_folge = [s["seite"] for s in neu["sets"] if s["exercise_id"] == uid]
    assert seiten_folge == ["links", "rechts"] * 3


def test_zweiseitige_uebung_bleibt_ohne_seite(client, db_session):
    u = Exercise(name="Kniebeuge Test", category="Beine", equipment="Langhantel",
                 primary_muscles_json='["Quadrizeps"]')
    db_session.add(u)
    db_session.flush()
    neu = _training(client, [u.id])
    assert {s["seite"] for s in neu["sets"]} == {None}
    assert len(neu["sets"]) == 3


def test_seitenpaar_zaehlt_als_ein_satz(client, db_session):
    uid = _einseitige(db_session)
    w = _training(client)
    _satz(client, w["id"], uid, "links", 20, 8)
    _satz(client, w["id"], uid, "rechts", 20, 8)
    quads = {g.gruppe: g.direkt for g in VolumenService(db_session).woche()}
    assert quads["quadrizeps"] == 1.0


def test_zeituebung_vergleicht_sekunden(client, db_session):
    uid = _einseitige(db_session, "Seitstuetz Test", ist_zeit=True)
    w = _training(client)
    for seite, sekunden in (("links", 30), ("rechts", 45)):
        client.post(f"/api/workouts/{w['id']}/sets", json={
            "exercise_id": uid, "set_number": 1, "duration_seconds": sekunden,
            "seite": seite})
    [e] = client.get("/api/analyse/seiten").json()["uebungen"]
    assert e["einheit"] == "s" and e["schwache_seite"] == "links"
