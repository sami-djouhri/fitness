"""Readiness Stufe 1: schlechte Bereitschaft zeigt einen Hinweis, aendert nichts.

Entscheid 28.11.2026 (Aufgabe 2460a528): bis 15 Trainings mit Check nur ein
Hinweis; Saetze wegnehmen ist Stufe 2 und nicht gebaut.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.tenant as tenant
from app.db import Base
from app.models import Workout
from app.services import bereitschaft


def test_gute_bereitschaft_gibt_keinen_hinweis():
    assert bereitschaft.hinweis(1, 5, 3) is None
    assert bereitschaft.hinweis(3, 3, 3) is None, "Normal und OK sind kein Grund"
    assert bereitschaft.hinweis(None, None, 3) is None


def test_muede_oder_schlechter_schlaf_gibt_einen_hinweis_mit_stand():
    h = bereitschaft.hinweis(4, None, 3)
    assert h.startswith("Müde:")
    assert "(bisher 3)" in h and "bis 15 Trainings" in h
    assert bereitschaft.hinweis(None, 2, 0).startswith("Schlecht geschlafen:")
    assert bereitschaft.hinweis(5, 1, 7).startswith("Müde und schlecht geschlafen:")


def test_ab_der_grenze_kein_versprechen_einer_daempfung():
    h = bereitschaft.hinweis(5, 1, 15)
    assert h == "Müde und schlecht geschlafen: heute reicht je Übung ein Satz weniger."


def test_wenig_lust_allein_ist_kein_grund():
    """Die Motivation geht nicht ein, die Funktion nimmt sie gar nicht an."""
    assert bereitschaft.hinweis(2, 4, 3) is None


def test_api_liefert_den_hinweis_und_laesst_die_saetze_wie_sie_sind(client):
    w = client.post("/api/workouts", json={"name": "Probe"}).json()
    assert w["bereitschaft_hinweis"] is None
    r = client.put(f"/api/workouts/{w['id']}", json={"sleep_quality": 1})
    assert r.status_code == 200
    h = r.json()["bereitschaft_hinweis"]
    assert h.startswith("Schlecht geschlafen:")
    assert "(bisher 1)" in h, "das Training selbst zaehlt mit, sobald es einen Wert hat"
    assert client.get(f"/api/workouts/{w['id']}").json()["bereitschaft_hinweis"] == h
    r = client.put(f"/api/workouts/{w['id']}", json={"sleep_quality": 4})
    assert r.json()["bereitschaft_hinweis"] is None


def test_nur_motivation_zaehlt_als_check_aber_gibt_keinen_hinweis(client):
    a = client.post("/api/workouts", json={"name": "A"}).json()
    client.put(f"/api/workouts/{a['id']}", json={"motivation": 1})
    b = client.post("/api/workouts", json={"name": "B", "fatigue_level": 5}).json()
    assert "(bisher 2)" in b["bereitschaft_hinweis"]
    assert client.get(f"/api/workouts/{a['id']}").json()["bereitschaft_hinweis"] is None


def test_beendetes_training_zeigt_keinen_hinweis(client):
    w = client.post("/api/workouts", json={"name": "Fertig", "fatigue_level": 5}).json()
    assert w["bereitschaft_hinweis"]
    r = client.post(f"/api/workouts/{w['id']}/finish")
    assert r.status_code == 200
    assert r.json()["bereitschaft_hinweis"] is None


def test_zaehlung_sieht_nur_das_eigene_konto():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    Sess = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    event.listen(Sess, "do_orm_execute", tenant._apply_tenant_scope)
    event.listen(Sess, "before_flush", tenant._stamp_tenant)

    fremd = Sess()
    fremd.info["owner_sub"] = "konto-b"
    for _ in range(4):
        fremd.add(Workout(name="fremd", fatigue_level=5))
    fremd.commit()
    fremd.close()

    eigen = Sess()
    eigen.info["owner_sub"] = "konto-a"
    eigen.add(Workout(name="eigen", sleep_quality=1))
    eigen.commit()
    try:
        assert bereitschaft.trainings_mit_check(eigen) == 1
    finally:
        eigen.close()
