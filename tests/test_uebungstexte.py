"""Jede Uebung traegt Ausfuehrung und Fehlerhinweis (app/data/uebungstexte.py)."""

from app.data import uebungskatalog as k
from app.data.uebungstexte import NACHTRAG


def test_jede_uebung_hat_ausfuehrung_und_fehler():
    ohne = [e.name for e in k.KATALOG if not e.ausfuehrung or not e.fehler]
    assert ohne == []


def test_nachtrag_nennt_nur_bekannte_uebungen():
    namen = {e.name for e in k._ROH}
    assert sorted(set(NACHTRAG) - namen) == []


def test_nachtrag_ueberschreibt_keinen_katalogtext():
    roh = {e.name: e for e in k._ROH}
    doppelt = [(name, feld) for name, texte in NACHTRAG.items() for feld in texte
               if getattr(roh[name], feld)]
    assert doppelt == []


def test_nachtrag_kennt_nur_die_zwei_felder():
    assert {f for texte in NACHTRAG.values() for f in texte} <= {"ausfuehrung", "fehler"}


def test_keine_gedankenstriche_in_den_texten():
    for texte in NACHTRAG.values():
        for t in texte.values():
            assert "\u2014" not in t and "\u2013" not in t
