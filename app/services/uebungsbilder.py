"""Übungsbilder: welcher Bildstreifen zu welcher Übung gehört.

Die Streifen rendert ``frontend/werkzeug/uebungsbilder`` aus der 3D-Figur;
sie liegen nach dem Image-Bau unter ``app/static/uebungen`` samt
``verzeichnis.json``. Je Streifen ``rahmen`` Einzelbilder nebeneinander, jedes
``groesse`` Pixel im Quadrat, abgespielt hin und zurück in ``dauer_ms``.

Katalogübungen finden ihren Streifen über den Namen, selbst angelegte über ihr
Bewegungsmuster (ungefärbte Figur). Fehlt das Verzeichnis (Testlauf aus dem
Quellbaum), hat keine Übung ein Bild, und das ist kein Fehler.

Die Adresse trägt ``?v=`` aus Größe und Änderungszeit der Datei. Die App
speichert Bilder unter ihrer Adresse dauerhaft; ohne Stand behielte sie nach
einer neuen Figur für immer die alten Streifen.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)

ORDNER = Path(__file__).resolve().parent.parent / "static" / "uebungen"


@lru_cache(maxsize=1)
def _verzeichnis(ordner: Path = ORDNER) -> dict:
    pfad = ordner / "verzeichnis.json"
    if not pfad.is_file():
        return {}
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        log.warning("Übungsbilder: verzeichnis.json unlesbar (%s)", fehler)
        return {}
    if daten.get("format") != 1:
        log.warning("Übungsbilder: unbekanntes Format %r", daten.get("format"))
        return {}
    return daten


def _eintrag(e: dict, daten: dict, ordner: Path) -> dict | None:
    datei = ordner / e["datei"]
    try:
        st = datei.stat()
    except OSError:
        return None
    return {
        "url": f"/uebungen/{e['datei']}?v={st.st_size:x}{int(st.st_mtime):x}",
        "rahmen": daten["rahmen"],
        "groesse": daten["groesse"],
        "dauer_ms": e["dauer_ms"],
    }


def animation(name: str, muster: str | None, ordner: Path = ORDNER) -> dict | None:
    daten = _verzeichnis(ordner)
    if not daten:
        return None
    e = daten.get("uebungen", {}).get(name)
    if e is None and muster:
        e = daten.get("muster", {}).get(muster)
    return _eintrag(e, daten, ordner) if e else None


def karte(ordner: Path = ORDNER) -> dict | None:
    """Die Körperkarte für die App (frontend/werkzeug/buehne/karte.ts).

    Wie bei den Streifen tragen die Lichtbilder ``?v=`` aus Größe und Zeit,
    sonst behielte die App nach einer neuen Figur die alten.
    """
    pfad = ordner / "karte.json"
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if daten.get("format") != 1:
        return None
    for ansicht in daten.get("ansichten", {}).values():
        datei = ordner / ansicht["bild"]
        try:
            st = datei.stat()
        except OSError:
            return None
        ansicht["bild"] = f"/uebungen/{ansicht['bild']}?v={st.st_size:x}{int(st.st_mtime):x}"
    return daten
