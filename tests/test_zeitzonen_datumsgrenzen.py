"""Restfunde der Logik-Durchsicht vom 2026-12-08, behoben am 2026-12-09.

Jeder Test benennt den Fehler, den es vorher gab; ein roter Test hier heisst,
dass der Fehler zurueck ist.
"""
from datetime import date, datetime

from app.models import Plan, PlanDay, Workout
from app.services import ortszeit, progress


def _uebung(client, name="Kniebeuge"):
    r = client.post("/api/exercises", json={"name": name, "category": "strength", "equipment": "Langhantel"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_finished_at_mit_offset_wird_nach_utc_umgerechnet(client, db_session):
    """Vorher: 18:00+01:00 landete als 18:00 UTC in der Spalte, eine Stunde zu spaet."""
    w = client.post("/api/workouts", json={"name": "Push"}).json()
    r = client.put(f"/api/workouts/{w['id']}", json={"finished_at": "2026-12-09T18:00:00+01:00"})
    assert r.status_code == 200, r.text
    db_session.expire_all()
    assert db_session.get(Workout, w["id"]).finished_at == datetime(2026, 12, 9, 17, 0)
    assert r.json()["finished_at"].startswith("2026-12-09T17:00:00")


def test_plan_uebung_aendern_auf_unbekannte_uebung_abgelehnt(client):
    """Vorher: exercise_id im Update ungeprueft, der Fremdschluessel warf beim Commit (500)."""
    eid = _uebung(client)
    plan = client.post("/api/plans", json={"name": "Ganzkoerper"}).json()
    tag = client.post(f"/api/plans/{plan['id']}/days", json={"name": "A"}).json()
    pe = client.post(f"/api/plans/days/{tag['id']}/exercises", json={"exercise_id": eid}).json()
    r = client.put(f"/api/plans/day-exercises/{pe['id']}", json={"exercise_id": 999999})
    assert r.status_code == 422, r.text
    r = client.put(f"/api/plans/day-exercises/{pe['id']}", json={"target_sets": 4})
    assert r.status_code == 200, r.text


def test_date_to_schliesst_den_endtag_ein(client, db_session):
    """Vorher: started_at <= "2026-12-09" als Textvergleich, der Endtag fehlte."""
    db_session.add_all([
        Workout(name="Am Endtag", started_at=datetime(2026, 12, 9, 10, 0)),
        Workout(name="Nach Mitternacht", started_at=datetime(2026, 12, 9, 23, 30)),
        Workout(name="Davor", started_at=datetime(2026, 12, 8, 10, 0)),
    ])
    db_session.commit()
    r = client.get("/api/workouts", params={"date_from": "2026-12-09", "date_to": "2026-12-09"})
    assert r.status_code == 200, r.text
    assert [w["name"] for w in r.json()] == ["Am Endtag"]


def test_serie_und_wochentag_in_ortszeit(db_session, monkeypatch):
    """Vorher: Tage in UTC; ein Training um 00:30 Ortszeit zaehlte zum Vortag
    und die Serie stand bei 1 statt 2, der Wochentag des Plans hing nach."""
    monkeypatch.setattr(ortszeit, "heute", lambda: date(2026, 12, 9))
    db_session.add_all([
        Workout(name="Gestern", started_at=datetime(2026, 12, 8, 10, 0)),
        Workout(name="Heute frueh", started_at=datetime(2026, 12, 8, 23, 30)),
    ])
    plan = Plan(name="Wochenplan", is_active=True)
    db_session.add(plan)
    db_session.flush()
    db_session.add_all([
        PlanDay(plan_id=plan.id, name="Dienstag", day_of_week=1, sort_order=0),
        PlanDay(plan_id=plan.id, name="Mittwoch", day_of_week=2, sort_order=1),
    ])
    db_session.commit()

    class _StillerKalender:
        def tagestyp(self, _tag):
            return None

    svc = progress.ProgressService(db_session, kalender=_StillerKalender())
    summe = svc.dashboard_summary()
    assert summe.current_streak == 2
    assert summe.next_plan_day == "Mittwoch"
