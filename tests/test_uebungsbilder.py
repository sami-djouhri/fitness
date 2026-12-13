"""Übungsbilder: Zuordnung Übung zu Bildstreifen und Vollständigkeit.

Der zweite Teil fängt, was sonst niemand sieht: eine neue Katalogübung ohne
neu gerenderten Streifen fällt in der Oberfläche still auf das Bild ihres
Musters zurück (ungefärbt), und das sieht nicht wie ein Fehler aus.
"""

import json
import os
from pathlib import Path

import pytest

from app.data.uebungskatalog import KATALOG
from app.services import uebungsbilder

OEFFENTLICH = Path(__file__).resolve().parent.parent / "frontend" / "public" / "uebungen"


def _verzeichnis(ordner: Path, **kw) -> None:
    daten = {"format": 1, "groesse": 256, "rahmen": 16,
             "uebungen": {"Kniebeuge": {"datei": "beugen_knie-abc.webp", "dauer_ms": 2400}},
             "muster": {"beugen_knie": {"datei": "beugen_knie.webp", "dauer_ms": 2400}}}
    daten.update(kw)
    (ordner / "verzeichnis.json").write_text(json.dumps(daten), encoding="utf-8")


@pytest.fixture(autouse=True)
def _frisch():
    uebungsbilder._verzeichnis.cache_clear()
    yield
    uebungsbilder._verzeichnis.cache_clear()


def test_katalogübung_findet_ihren_streifen(tmp_path):
    _verzeichnis(tmp_path)
    (tmp_path / "beugen_knie-abc.webp").write_bytes(b"x" * 10)
    os.utime(tmp_path / "beugen_knie-abc.webp", (1_700_000_000, 1_700_000_000))
    a = uebungsbilder.animation("Kniebeuge", "beugen_knie", tmp_path)
    assert a == {"url": f"/uebungen/beugen_knie-abc.webp?v=a{1_700_000_000:x}",
                 "rahmen": 16, "groesse": 256, "dauer_ms": 2400}


def test_eigene_übung_fällt_auf_ihr_muster_zurück(tmp_path):
    _verzeichnis(tmp_path)
    (tmp_path / "beugen_knie.webp").write_bytes(b"x")
    a = uebungsbilder.animation("Meine Kniebeuge", "beugen_knie", tmp_path)
    assert a is not None and a["url"].startswith("/uebungen/beugen_knie.webp?v=")


def test_ohne_datei_kein_bild(tmp_path):
    """Steht im Verzeichnis, liegt aber nicht da: lieber kein Bild als ein 404."""
    _verzeichnis(tmp_path)
    assert uebungsbilder.animation("Kniebeuge", "beugen_knie", tmp_path) is None


def test_ohne_verzeichnis_und_bei_fremdem_format_kein_bild(tmp_path):
    assert uebungsbilder.animation("Kniebeuge", "beugen_knie", tmp_path) is None
    _verzeichnis(tmp_path, format=2)
    (tmp_path / "beugen_knie-abc.webp").write_bytes(b"x")
    uebungsbilder._verzeichnis.cache_clear()
    assert uebungsbilder.animation("Kniebeuge", "beugen_knie", tmp_path) is None


def test_jede_katalogübung_hat_einen_gerenderten_streifen():
    pfad = OEFFENTLICH / "verzeichnis.json"
    if not pfad.is_file():
        pytest.skip("frontend/public/uebungen nicht im Testbild")
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    fehlt = [e.name for e in KATALOG if e.name not in daten["uebungen"]]
    assert not fehlt, f"Ohne Streifen (auftrag.py + rendern.mjs laufen lassen): {fehlt}"
    ohne_datei = sorted({e["datei"] for e in daten["uebungen"].values()
                         if not (OEFFENTLICH / e["datei"]).is_file()})
    assert not ohne_datei, f"Im Verzeichnis, aber nicht gerendert: {ohne_datei}"


def test_karte_trägt_den_stand_der_lichtbilder(tmp_path):
    (tmp_path / "karte.json").write_text(json.dumps({
        "format": 1, "breite": 360, "hoehe": 720,
        "ansichten": {"vorne": {"bild": "karte-vorne.webp", "muskeln": {}, "haut": []}}}),
        encoding="utf-8")
    assert uebungsbilder.karte(tmp_path) is None, "ohne Lichtbild keine Karte"
    (tmp_path / "karte-vorne.webp").write_bytes(b"x")
    k = uebungsbilder.karte(tmp_path)
    assert k["ansichten"]["vorne"]["bild"].startswith("/uebungen/karte-vorne.webp?v=")


def test_jede_eigene_bewegung_gehört_zu_einer_katalogübung():
    # Ein Tippfehler im Namen fiele sonst nie auf: die Übung zeigte still
    # wieder das Muster, die Liegestütze also wieder das Bankdrücken.
    from app.data.uebungskatalog import BEWEGUNG_JE_UEBUNG, nach_name
    namen = nach_name()
    assert not [n for n in BEWEGUNG_JE_UEBUNG if n not in namen]


@pytest.mark.bestand
def test_liegestütze_liegt_nicht_auf_dem_rücken():
    from app.data.uebungskatalog import bewegung, nach_name
    n = nach_name()
    assert n["Liegestütze"].muster == "druecken_horizontal"
    assert bewegung(n["Liegestütze"]) == "liegestuetz"
    assert bewegung(n["Bankdrücken"]) == "druecken_horizontal"
