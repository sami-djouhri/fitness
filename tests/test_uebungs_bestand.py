"""Der Uebungskatalog kommt aus dem Bestand wissen-fitness (seit 2026-12-05).

Prueft den Leser (``services/uebungs_bestand.py``) gegen den echten Bestand und
gegen kaputte Kopien: mit Befund ist der Katalog leer, und der Abgleich fasst
die Datenbank nicht an (fail-closed).
"""

import shutil
from pathlib import Path

import pytest

from app.data import uebungskatalog as k
from app.services.uebungs_bestand import lesen

pytestmark = pytest.mark.bestand


def test_bestand_ohne_befund():
    assert k.BEFUNDE == []
    assert len(k.KATALOG) >= 314


def test_jede_uebung_hat_ausfuehrung_und_fehler():
    ohne = [e.name for e in k.KATALOG if not e.ausfuehrung or not e.fehler]
    assert ohne == []


def test_keine_gedankenstriche_im_ganzen_katalog():
    for e in k.KATALOG:
        for t in (e.name, e.ausfuehrung, e.fehler):
            assert "\u2014" not in t and "\u2013" not in t, e.name


@pytest.fixture
def kopie(tmp_path) -> Path:
    ziel = tmp_path / "bestand"
    shutil.copytree(k.BESTAND_PFAD, ziel)
    return ziel


def test_kopie_liest_wie_das_original(kopie):
    b = lesen(kopie, k.Katalogeintrag)
    assert b.befunde == []
    assert {e.name: e for e in b.eintraege} == k.nach_name()


@pytest.mark.parametrize("kaputt, erwartet", [
    (lambda t: t.replace("## Typischer Fehler", "## Fehler"), "Typischer Fehler"),
    (lambda t: t.replace('kategorie: "Brust"', 'kategorie: "Bauch"'), "kategorie"),
    (lambda t: t.replace('"brust_mitte": 1.0', '"brustmitte": 1.0'), "Muskel"),
    (lambda t: t.replace('"brust_mitte": 1.0', '"brust_mitte": 1.5'), "Anteil"),
    (lambda t: t.replace('benoetigt: ["stuhl"]', 'benoetigt: ["sofa"]'), "Geraet"),
    (lambda t: t.replace("grunduebung: true", "grunduebung: ja"), "JSON"),
    (lambda t: t.replace("stufe: 2", "stufe: 2\nfarbe: \"rot\""), "unbekannte Eigenschaft"),
])
def test_eine_kaputte_notiz_leert_den_ganzen_katalog(kopie, kaputt, erwartet):
    datei = kopie / "uebungen" / "Liegestütze erhöht.md"
    datei.write_text(kaputt(datei.read_text(encoding="utf-8")), encoding="utf-8")
    b = lesen(kopie, k.Katalogeintrag)
    assert b.eintraege == []
    assert any(erwartet in f for f in b.befunde), b.befunde


def test_leerer_ordner_ist_ein_befund(tmp_path):
    b = lesen(tmp_path, k.Katalogeintrag)
    assert b.eintraege == [] and b.befunde


def test_zusammenlegung_auf_unbekannt_ist_ein_befund(kopie):
    p = kopie / "katalog.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        '"Reverse Flys": "Kurzhantel-Reverse-Flys"', '"Reverse Flys": "Gibt es nicht"'), encoding="utf-8")
    assert lesen(kopie, k.Katalogeintrag).befunde


def test_abgleich_fasst_bei_befund_nichts_an(db_session, monkeypatch):
    from app.models import Exercise
    from app.services import katalog
    vorher = db_session.query(Exercise).execution_options(skip_tenant=True).count()
    monkeypatch.setattr(k, "BEFUNDE", ["kaputt"])
    zahlen = katalog.katalog_einspielen(db_session)
    assert zahlen["befunde"] == 1 and zahlen["angelegt"] == 0
    assert db_session.query(Exercise).execution_options(skip_tenant=True).count() == vorher


def test_mindestkopf_wird_zugelassen_und_aendert_nichts(kopie):
    """Der Mindestkopf (schema, id, titel, pruefstatus, quellen) aus
    wissen-fitness/werkzeug/mindestkopf_setzen.py bricht den Leser nicht."""
    vorher = {e.name: e for e in lesen(kopie, k.Katalogeintrag).eintraege}
    for datei in (kopie / "uebungen").glob("*.md"):
        text = datei.read_text(encoding="utf-8")
        if "\nschema: " in text:
            continue
        zusatz = ('schema: "fitness-uebung-v1"\nid: "x-' + str(abs(hash(datei.stem))) + '"\n'
                  'titel: "egal"\npruefstatus: "entwurf"\nquellen: []\n')
        datei.write_text(text.replace("typ: uebung\n", "typ: uebung\n" + zusatz, 1), encoding="utf-8")
    b = lesen(kopie, k.Katalogeintrag)
    assert b.befunde == []
    assert {e.name: e for e in b.eintraege} == vorher
