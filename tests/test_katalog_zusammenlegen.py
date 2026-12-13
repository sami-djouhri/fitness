"""Doppel im Katalog zusammenlegen (``ZUSAMMENLEGUNGEN``, seit 2026-12-05).

Der Abgleich haengt alles vom alten Eintrag auf den bleibenden um und loescht
den alten. Was hier schiefgeht, ist stiller Datenverlust: ein Satz oder Rekord,
der mit dem alten Eintrag verschwindet, fehlt in der Statistik ohne Meldung.
"""

from datetime import datetime, timezone

import pytest

from app.data import uebungskatalog
from app.models import (
    Exercise, ExerciseSelection, PersonalRecord, Plan, PlanDay, PlanExercise,
    Workout, WorkoutSet,
)
from app.services.katalog import katalog_einspielen

ALT, NEU = "Reverse Flys", "Kurzhantel-Reverse-Flys"
JETZT = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _uebung(db, name, sub=None):
    ex = Exercise(name=name, category="Schultern", equipment="Kurzhantel", created_by_sub=sub)
    db.add(ex)
    db.flush()
    return ex


def _satz(db, workout, ex, owner="a"):
    s = WorkoutSet(owner_sub=owner, workout_id=workout.id, exercise_id=ex.id, set_number=1,
                   weight_kg=8.0, reps=12, is_completed=True)
    db.add(s)
    db.flush()
    return s


def _rekord(db, ex, wert, owner="a", art="max_weight"):
    db.add(PersonalRecord(owner_sub=owner, exercise_id=ex.id, pr_type=art, value=wert,
                          achieved_at=JETZT))
    db.flush()


@pytest.mark.bestand
def test_saetze_plan_rekorde_und_auswahl_wandern_mit(db_session):
    alt = _uebung(db_session, ALT)
    w = Workout(owner_sub="a", name="T", started_at=JETZT)
    db_session.add(w)
    plan = Plan(owner_sub="a", name="P")
    db_session.add(plan)
    db_session.flush()
    tag = PlanDay(owner_sub="a", plan_id=plan.id, name="Tag")
    db_session.add(tag)
    db_session.flush()
    db_session.add(PlanExercise(owner_sub="a", plan_day_id=tag.id, exercise_id=alt.id,
                                sort_order=0, target_sets=3))
    _satz(db_session, w, alt)
    _rekord(db_session, alt, 10.0)
    db_session.add(ExerciseSelection(owner_sub="a", exercise_id=alt.id, is_selected=False))
    db_session.commit()

    zahlen = katalog_einspielen(db_session)
    db_session.expire_all()

    assert zahlen["zusammengelegt"] == 1
    neu = db_session.query(Exercise).filter_by(name=NEU).one()
    assert db_session.query(Exercise).filter_by(name=ALT).first() is None
    assert [s.exercise_id for s in db_session.query(WorkoutSet).all()] == [neu.id]
    assert [p.exercise_id for p in db_session.query(PlanExercise).all()] == [neu.id]
    assert [(r.exercise_id, r.value) for r in db_session.query(PersonalRecord).all()] == [(neu.id, 10.0)]
    sel = db_session.query(ExerciseSelection).one()
    assert (sel.exercise_id, sel.is_selected) == (neu.id, False)


@pytest.mark.bestand
@pytest.mark.parametrize("alt_wert, neu_wert", [(12.0, 10.0), (8.0, 10.0)])
def test_bei_zwei_rekorden_bleibt_der_hoehere(db_session, alt_wert, neu_wert):
    katalog_einspielen(db_session)
    neu = db_session.query(Exercise).filter_by(name=NEU).one()
    alt = _uebung(db_session, ALT)
    _rekord(db_session, alt, alt_wert)
    _rekord(db_session, neu, neu_wert)
    _rekord(db_session, alt, 5.0, owner="b")
    db_session.commit()

    katalog_einspielen(db_session)
    db_session.expire_all()

    rekorde = {(r.owner_sub, r.exercise_id): r.value for r in db_session.query(PersonalRecord).all()}
    assert rekorde == {("a", neu.id): max(alt_wert, neu_wert), ("b", neu.id): 5.0}


@pytest.mark.bestand
def test_auswahl_des_bleibenden_eintrags_gewinnt(db_session):
    katalog_einspielen(db_session)
    neu = db_session.query(Exercise).filter_by(name=NEU).one()
    alt = _uebung(db_session, ALT)
    db_session.add(ExerciseSelection(owner_sub="a", exercise_id=alt.id, is_selected=False))
    db_session.add(ExerciseSelection(owner_sub="a", exercise_id=neu.id, is_selected=True))
    db_session.commit()

    katalog_einspielen(db_session)
    db_session.expire_all()

    sel = db_session.query(ExerciseSelection).one()
    assert (sel.exercise_id, sel.is_selected) == (neu.id, True)


def test_eigenanlage_unter_altem_namen_bleibt_unberuehrt(db_session):
    eigen = _uebung(db_session, ALT, sub="nutzer-1")
    db_session.commit()

    katalog_einspielen(db_session)

    assert db_session.get(Exercise, eigen.id).name == ALT


def test_zweiter_lauf_aendert_nichts(db_session):
    _uebung(db_session, ALT)
    db_session.commit()
    katalog_einspielen(db_session)
    assert katalog_einspielen(db_session)["zusammengelegt"] == 0


def test_tabelle_zeigt_von_aussen_in_den_katalog():
    namen = set(uebungskatalog.nach_name())
    for alt, neu in uebungskatalog.ZUSAMMENLEGUNGEN.items():
        assert alt not in namen, f"{alt} steht noch im Katalog"
        assert neu in namen, f"{neu} fehlt im Katalog"
