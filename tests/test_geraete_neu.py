"""Geraete, die nach der Einrichtung in den Katalog kommen (seit 2026-11-22).

Neu heisst: noch nie entschieden. Es gilt als nicht vorhanden, die App fragt
aber einmal nach. "Hab ich nicht" merkt sich nur das Gesehene.
"""

from app.models import Exercise, Nutzerprofil
from app.services import ausruestung


def _einrichten(client, geraete, gesehen=None):
    body = {"geraete": geraete}
    if gesehen is not None:
        body["geraete_gesehen"] = gesehen
    return client.put("/api/profil", json=body).json()


def test_vor_der_einrichtung_ist_nichts_neu(client):
    assert client.get("/api/profil").json()["neue_geraete"] == []


def test_alte_app_ohne_gesehen_sieht_den_ganzen_katalog(client):
    daten = _einrichten(client, ["kurzhantel"])
    assert daten["neue_geraete"] == []


def test_neues_geraet_im_katalog_wird_erkannt_und_beantwortet(client, db_session, monkeypatch):
    _einrichten(client, ["kurzhantel"])
    neu = ausruestung.Geraet("airbike", "Air Bike")
    monkeypatch.setitem(ausruestung.GERAETE, "airbike", neu)
    assert client.get("/api/profil").json()["neue_geraete"] == ["airbike"]
    # "Hab ich nicht": nur gesehen, Bestand bleibt.
    daten = client.put("/api/profil", json={"geraete_gesehen": ["airbike"]}).json()
    assert daten["neue_geraete"] == [] and daten["geraete"] == ["kurzhantel"]


def test_hab_ich_nimmt_es_in_den_bestand(client, monkeypatch):
    _einrichten(client, ["kurzhantel"])
    monkeypatch.setitem(ausruestung.GERAETE, "airbike", ausruestung.Geraet("airbike", "Air Bike"))
    daten = _einrichten(client, ["kurzhantel", "airbike"], ["airbike"])
    assert daten["neue_geraete"] == [] and "airbike" in daten["geraete"]


def test_teilweise_gesehen_laesst_den_rest_neu(client, monkeypatch, db_session):
    _einrichten(client, [], [])
    p = db_session.query(Nutzerprofil).one()
    p.geraete_gesehen = ["kurzhantel"]
    db_session.commit()
    neu = client.get("/api/profil").json()["neue_geraete"]
    assert "kurzhantel" not in neu and "langhantel" in neu


def test_machbar_zaehler_und_gruppen(client, db_session):
    for name, benoetigt in [("A", []), ("B", ["kurzhantel"]), ("C", ["beinpresse"])]:
        ex = Exercise(name=name, category="Beine", equipment="x")
        ex.benoetigt = benoetigt
        db_session.add(ex)
    db_session.commit()
    daten = _einrichten(client, ["kurzhantel"])
    assert (daten["uebungen_machbar"], daten["uebungen_gesamt"]) == (2, 3)
    gruppen = {g["id"]: g["gruppe"] for g in client.get("/api/profil/geraete").json()}
    assert gruppen["beinpresse"] == "Studio" and gruppen["kurzhantel"] == "Zu Hause"
    assert gruppen["laufband"] == "Ausdauer"


def test_eigene_uebung_traegt_ihre_geraete(client):
    antwort = client.post("/api/exercises", json={
        "name": "Eigene Ruderübung", "category": "Rücken", "equipment": "Band",
        "benoetigt": ["band", "boden", "gibtsnicht"]})
    assert antwort.status_code in (200, 201), antwort.text
    assert antwort.json()["benoetigt"] == ["band"]
