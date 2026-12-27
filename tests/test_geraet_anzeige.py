"""Anzeige "womit" einer Uebung (services/ausruestung.anzeige).

Befund 2026-12-05: Medizinball-Slams, Dips und Klimmzuege standen in Liste und
App unter "Körpergewicht", weil ``equipment`` nur sieben Kategorien kennt.
"""

from app.services.ausruestung import anzeige, ohne_geraet


def test_koerpergewicht_mit_geraet_nennt_das_geraet():
    assert anzeige("Körpergewicht", ["medizinball", "wand"]) == "Medizinball"
    assert anzeige("Körpergewicht", ["klimmzugstange"]) == "Klimmzugstange"


def test_koerpergewicht_ohne_geraet_bleibt():
    assert anzeige("Körpergewicht", []) == "Körpergewicht"
    assert anzeige("Körpergewicht", None) == "Körpergewicht"
    assert anzeige("Körpergewicht", ["stuhl", "wand"]) == "Körpergewicht"


def test_maschine_nennt_die_maschine():
    assert anzeige("Maschine", ["laufband"]) == "Laufband"
    assert anzeige("Maschine", ["multipresse", "bank"]) == "Multipresse (Smith-Maschine), Hantelbank"


def test_feste_kategorien_bleiben():
    # Startgewicht und Scheibenrechner haengen an diesen Werten.
    assert anzeige("Langhantel", ["langhantel", "rack"]) == "Langhantel"
    assert anzeige("Kurzhantel", ["kurzhantel", "bank"]) == "Kurzhantel"


def test_ohne_geraet():
    assert ohne_geraet(None)
    assert ohne_geraet(["boden", "stuhl"])
    assert not ohne_geraet(["faszienrolle"])


def test_liste_liefert_geraet(client):
    liste = client.get("/api/exercises?limit=500").json()
    nach_name = {u["name"]: u for u in liste}
    if "Medizinball-Slams" in nach_name:
        assert nach_name["Medizinball-Slams"]["geraet"] == "Medizinball"
    assert all(u["geraet"] for u in liste)
