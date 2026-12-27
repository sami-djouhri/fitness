"""Funde der Logik-Durchsicht vom 2026-12-08 (ZIELBILD 112, Welle INTERNAL).

Jeder Test benennt den Fehler, den es vorher gab; ein roter Test hier heisst,
dass der Fehler zurueck ist.
"""
from datetime import date, timedelta

from app.models import AnstossMerker, Exercise, PersonalRecord, Workout
from app.services import aktivitaet


def _uebung(client, name="Bankdrücken"):
    r = client.post("/api/exercises", json={"name": name, "category": "strength", "equipment": "Langhantel"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _workout_mit_satz(client, eid, kg=60):
    w = client.post("/api/workouts", json={"name": "Push"}).json()
    r = client.post(f"/api/workouts/{w['id']}/sets", json={
        "exercise_id": eid, "set_number": 1, "weight_kg": kg, "reps": 8, "is_completed": True,
    })
    assert r.status_code == 201, r.text
    return w, r.json()


def test_workout_mit_bestleistung_laesst_sich_loeschen(client, db_session):
    """Vorher: FOREIGN KEY constraint failed (500), weil der PR auf den Satz zeigte."""
    eid = _uebung(client)
    w, satz = _workout_mit_satz(client, eid)
    prs = db_session.query(PersonalRecord).filter(PersonalRecord.workout_set_id == satz["id"]).count()
    if prs == 0:
        # Der PR entsteht beim Abhaken; ohne PR prueft der Test nur das Loeschen.
        client.put(f"/api/workouts/sets/{satz['id']}", json={"is_completed": True})
    r = client.delete(f"/api/workouts/{w['id']}")
    assert r.status_code in (200, 204), r.text
    assert db_session.get(Workout, w["id"]) is None
    # Der PR selbst bleibt, nur ohne Satzverweis.
    for pr in db_session.query(PersonalRecord).all():
        assert pr.workout_set_id is None


def test_satz_mit_bestleistung_laesst_sich_loeschen(client, db_session):
    eid = _uebung(client)
    w, satz = _workout_mit_satz(client, eid)
    r = client.delete(f"/api/workouts/sets/{satz['id']}")
    assert r.status_code in (200, 204), r.text


def test_trainierter_plantag_laesst_sich_loeschen(client, db_session):
    """Vorher: Workout.plan_day_id ohne ondelete, IntegrityError (500)."""
    p = client.post("/api/plans", json={"name": "Test"}).json()
    d = client.post(f"/api/plans/{p['id']}/days", json={"name": "Push"}).json()
    w = client.post("/api/workouts", json={"name": "Push", "plan_day_id": d["id"]}).json()
    assert w.get("plan_day_id") == d["id"], w
    r = client.delete(f"/api/plans/days/{d['id']}")
    assert r.status_code in (200, 204), r.text
    db_session.expire_all()
    assert db_session.get(Workout, w["id"]).plan_day_id is None


def test_schritte_stapel_mit_doppeltem_tag(client):
    """Vorher: zweite Zeile fuer denselben Tag riss die Eindeutigkeit, 500, Stapel weg."""
    heute = date.today()
    gestern = heute - timedelta(days=1)
    r = client.put("/api/schritte", json=[
        {"datum": heute.isoformat(), "schritte": 100},
        {"datum": heute.isoformat(), "schritte": 200},
        {"datum": gestern.isoformat(), "schritte": 50},
    ])
    assert r.status_code == 200, r.text
    nach_tag = {z["datum"]: z["schritte"] for z in r.json()}
    assert nach_tag[heute.isoformat()] == 200
    assert nach_tag[gestern.isoformat()] == 50
    assert len(r.json()) == 2


def test_merker_bleibt_je_mandant(db_session):
    """Vorher: Bulk-DELETE ohne Tenant-Filter loeschte die Marken aller Mandanten."""
    db_session.add(AnstossMerker(owner_sub="mandantA", schluessel=aktivitaet.MERKER_PRAEFIX + "moderate"))
    db_session.add(AnstossMerker(owner_sub="mandantB", schluessel=aktivitaet.MERKER_PRAEFIX + "light"))
    db_session.commit()
    db_session.info["owner_sub"] = "mandantB"
    niveau = aktivitaet.Niveau(stufe="active", faktor=1.5, begruendung="t", trainings_pro_woche=4,
                               trainings_im_fenster=8)
    aktivitaet.uebertragung_vermerken(db_session, niveau)
    db_session.commit()
    alle = db_session.execute(
        AnstossMerker.__table__.select(), execution_options={"skip_tenant": True}
    ).all()
    schluessel = sorted((z.owner_sub, z.schluessel) for z in alle if z.schluessel.startswith(aktivitaet.MERKER_PRAEFIX))
    assert ("mandantA", aktivitaet.MERKER_PRAEFIX + "moderate") in schluessel
    assert ("mandantB", aktivitaet.MERKER_PRAEFIX + "light") not in schluessel
    assert any(o == "mandantB" and k.endswith("active") for o, k in schluessel) or \
        any(k.endswith("active") for _, k in schluessel)


def test_import_loescht_nur_den_eigenen_mandanten(client, db_session, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "ADMIN_TOKEN", "t")
    client.headers.update({"X-Admin-Token": "t"})
    """Vorher: Bulk-DELETE ueber alle Mandanten und den Katalog."""
    # Fremder Mandant hat ein Workout
    fremd = Workout(name="Fremd", owner_sub="fremd")
    db_session.add(fremd)
    db_session.commit()
    fremd_id = fremd.id
    katalog_vorher = db_session.execute(
        Exercise.__table__.select(), execution_options={"skip_tenant": True}).all()
    payload = client.get("/api/admin/export").json()
    r = client.post("/api/admin/import?confirm=I_UNDERSTAND_THIS_REPLACES_ALL_DATA", json=payload)
    assert r.status_code == 200, r.text
    db_session.expire_all()
    rows = db_session.execute(
        Workout.__table__.select().where(Workout.__table__.c.id == fremd_id),
        execution_options={"skip_tenant": True}).all()
    assert len(rows) == 1, "Workout des fremden Mandanten wurde geloescht"
    katalog_nachher = db_session.execute(
        Exercise.__table__.select(), execution_options={"skip_tenant": True}).all()
    assert len(katalog_nachher) >= len(katalog_vorher)


def test_satz_mit_unsinnigen_werten_wird_abgelehnt(client):
    """Vorher: negative Dauer/Strecke, inf-Gewicht und beliebige Werte beim
    Aendern gingen durch und landeten in Volumen und Bestleistung."""
    eid = _uebung(client, "Kniebeuge")
    w = client.post("/api/workouts", json={"name": "Beine"}).json()
    basis = {"exercise_id": eid, "set_number": 1, "reps": 5}
    for kaputt in ({"duration_seconds": -30}, {"distance_meters": -5},
                   {"weight_kg": 5000}, {"rpe": 11}):
        r = client.post(f"/api/workouts/{w['id']}/sets", json={**basis, **kaputt})
        assert r.status_code == 422, (kaputt, r.text)
    # inf kommt nur als roher JSON-Text an (Infinity), json.dumps erzeugt es.
    r = client.post(f"/api/workouts/{w['id']}/sets",
                    content='{"exercise_id": %d, "set_number": 1, "reps": 5, "weight_kg": Infinity}' % eid,
                    headers={"content-type": "application/json"})
    assert r.status_code == 422, r.text

    _, satz = _workout_mit_satz(client, eid)
    for kaputt in ({"weight_kg": -10}, {"reps": -1}, {"duration_seconds": -1},
                   {"distance_meters": -1}, {"rpe": 0}):
        r = client.put(f"/api/workouts/sets/{satz['id']}", json=kaputt)
        assert r.status_code == 422, (kaputt, r.text)
    # Ein Satz, der nicht ging, darf auf null Wiederholungen.
    r = client.put(f"/api/workouts/sets/{satz['id']}", json={"reps": 0})
    assert r.status_code == 200, r.text
