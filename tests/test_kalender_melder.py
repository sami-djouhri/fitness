"""Trainingszeit an den Kalender (app/services/kalender_melder.py)."""

from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import Workout, WorkoutSet
from app.services import kalender_melder

OWNER = "owner-test"
BEGINN = datetime(2026, 11, 20, 17, 0)


def _training(saetze_nach_min=(), beendet_nach_min=60, owner=OWNER, wid=7):
    w = Workout(id=wid, owner_sub=owner, name="Push", started_at=BEGINN)
    w.finished_at = BEGINN + timedelta(minutes=beendet_nach_min) if beendet_nach_min is not None else None
    w.sets = [WorkoutSet(set_number=i + 1, exercise_id=1, completed_at=BEGINN + timedelta(minutes=m))
              for i, m in enumerate(saetze_nach_min)]
    return w


def test_ende_ist_der_letzte_satz_nicht_das_beenden():
    w = _training(saetze_nach_min=(10, 35, 48), beendet_nach_min=140)
    assert kalender_melder.ende_des_trainings(w) == (BEGINN + timedelta(minutes=48)).replace(tzinfo=timezone.utc)


def test_ohne_saetze_zaehlt_das_beenden():
    w = _training(beendet_nach_min=40)
    assert kalender_melder.ende_des_trainings(w) == (BEGINN + timedelta(minutes=40)).replace(tzinfo=timezone.utc)


def test_vergessenes_beenden_wird_gekappt():
    w = _training(beendet_nach_min=15 * 60)
    ende = kalender_melder.ende_des_trainings(w)
    assert ende - BEGINN.replace(tzinfo=timezone.utc) == kalender_melder.HOECHSTENS


def test_laufendes_training_meldet_nichts():
    assert kalender_melder.eintrag(_training(beendet_nach_min=None)) is None


def test_eintrag_traegt_stabile_kennung_und_zone():
    e = kalender_melder.eintrag(_training(saetze_nach_min=(30,)))
    assert e["quelle"] == "fitness"
    assert e["extern_id"] == "training-7"
    assert e["art"] == "training"
    assert e["genau"] is True
    # Zonenangabe, sonst laese der Kalender UTC als Berliner Wanduhr.
    assert e["start"].endswith("+00:00") and e["ende"].endswith("+00:00")
    # Kein Name des Trainings: der Kalender braucht die Zeit, nicht den Inhalt.
    assert "Push" not in str(e)


def test_aus_ohne_token(monkeypatch):
    monkeypatch.setattr(settings, "KALENDER_ZEIT_TOKEN", "")
    monkeypatch.setattr(settings, "DEFAULT_OWNER_SUB", OWNER)
    assert kalender_melder.aktiv() is False
    assert kalender_melder.senden([{"x": 1}]) is False


def test_stand_nur_owner_und_nur_letzte_tage(db_session, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_OWNER_SUB", OWNER)
    jetzt = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    db_session.add_all([
        _training(wid=1),                               # zaehlt
        _training(wid=2, owner="fremd"),                # anderes Konto
        _training(wid=3, beendet_nach_min=None),        # laeuft noch
    ])
    alt = _training(wid=4)
    alt.started_at = BEGINN - timedelta(days=10)
    alt.finished_at = alt.started_at + timedelta(minutes=30)
    db_session.add(alt)
    db_session.flush()
    kennungen = [e["extern_id"] for e in kalender_melder.stand(db_session, jetzt)]
    assert kennungen == ["training-1"]


def test_beenden_meldet_im_hintergrund(client, db_session, monkeypatch):
    gesendet = []
    monkeypatch.setattr(settings, "KALENDER_ZEIT_TOKEN", "t")
    monkeypatch.setattr(kalender_melder, "senden", lambda eintraege: gesendet.append(eintraege))
    monkeypatch.setattr(settings, "DEFAULT_OWNER_SUB", OWNER)
    w = client.post("/api/workouts", json={"name": "Test"}).json()
    # Die Testsitzung traegt keinen Mandantenstempel, der Besitzer wird gesetzt.
    db_session.get(Workout, w["id"]).owner_sub = OWNER
    db_session.flush()
    assert client.post(f"/api/workouts/{w['id']}/finish").status_code == 200
    assert len(gesendet) == 1


def test_beenden_eines_fremden_kontos_meldet_nicht(client, db_session, monkeypatch):
    gesendet = []
    monkeypatch.setattr(settings, "KALENDER_ZEIT_TOKEN", "t")
    monkeypatch.setattr(settings, "DEFAULT_OWNER_SUB", "jemand-anders")
    monkeypatch.setattr(kalender_melder, "senden", lambda eintraege: gesendet.append(eintraege))
    w = client.post("/api/workouts", json={"name": "Test"}).json()
    assert client.post(f"/api/workouts/{w['id']}/finish").status_code == 200
    assert gesendet == []
