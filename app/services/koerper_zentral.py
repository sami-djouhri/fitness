"""Koerperdaten am einen Ort: shell-api (`GET/PATCH /api/me/koerper`).

Entscheid 24.10., Schnitt am 21.11.: Geburtsdatum, Groesse, Gewicht,
Koerperfett und Geschlecht liegen zentral in shell-api; Fitness und MealPrep
lesen von dort. Der Gewichts-**Verlauf** bleibt in Fitness (`body_metric`), das
nach einer Messung den aktuellen Wert dorthin schreibt. Die lokalen Spalten
(`nutzerprofil.koerpergroesse_cm` usw., in MealPrep `user_profile`) bleiben als
Zwischenspeicher, damit keine Berechnung umgebaut werden muss und der Dienst
ohne shell-api weiterrechnet.

Regeln, die man der Kopie nicht ansieht:

* **Zentral gewinnt.** Beim Lesen werden die lokalen Spalten auf den zentralen
  Stand gezogen (`abgleichen`). Damit eine eigene Aenderung nicht vom alten
  zentralen Stand ueberschrieben wird, schreibt jede Aenderung **sofort**
  (`schreiben`); scheitert das, wird fuer diesen Mandanten eine Weile nicht
  gezogen, und die Felder bleiben als ausstehend vorgemerkt (`_offen`).
  Ohne Merkliste gewann nach der Pause der alte zentrale Wert und drehte die
  lokale Aenderung still zurueck. Jetzt wiederholt `abgleichen` zuerst das
  Schreiben; solange das scheitert, wird nicht gezogen. Die Merkliste lebt im
  Prozess: ein Neustart in der Fehlerzeit verliert sie (dann altes Verhalten).
  Zu jedem offenen Feld steht der zuletzt bekannte zentrale Wert (Basis aus
  `_gemerkt`). Vor dem Nachreichen wird zentral gelesen; weicht der Wert von
  der Basis ab, hat inzwischen jemand anderes (der Nachbardienst, die Shell)
  neuer geschrieben: das Feld faellt aus der Merkliste, der zentrale Wert gilt.
  Vorher schrieb der Nachreicher blind und drehte so eine neuere, bestaetigte
  Eingabe zurueck. Ohne bekannte Basis (nie gelesen) entscheidet der
  Zeitpunkt: ist die zentrale Zeile nach der eigenen Aenderung geschrieben
  worden (`aktualisiert_am`), gilt der zentrale Wert.
  Das Nachreichen schickt den ETag des frischen Lesens als `If-Match`.
  Schreibt zwischen GET und PATCH jemand anderes, antwortet shell-api 412;
  das Feld bleibt vorgemerkt und wird beim naechsten Abgleich neu verglichen
  (kein Ueberschreiben, kein Verlust). Eine shell-api ohne ETag verhaelt sich
  wie vorher (Fenster zwischen GET und PATCH offen).
* **Leere zentrale Zeile wird gefuellt**, nicht geleert: der erste Dienst, der
  liest, gibt seine Werte hinein (Umzug ohne eigenes Skript).
* **Nie headerlos:** ohne Mandant oder ohne Geheimnis passiert nichts. Ein
  Aufruf ohne `sub` gaebe es nicht, aber ein Fehler hier darf nie die Daten
  eines anderen Kontos treffen.

⚠️ Byte-gleiche Kopie in `docker/mealprep/app/services/koerper_zentral.py`;
nur die Feldzuordnung steht beim Aufrufer.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import time
from datetime import datetime, timezone

import httpx

logger = logging.getLogger(__name__)

_ZEITGRENZE_S = 2.0
_MERKDAUER_S = 60.0
_PAUSE_NACH_FEHLER_S = 300.0
FELDER = ("geburtsdatum", "groesse_cm", "gewicht_kg", "koerperfett_pct", "geschlecht")

_gemerkt: dict[str, tuple[float, dict | None]] = {}
_pause_bis: dict[str, float] = {}
# sub -> feld -> (wert, basis, zeit); basis = zuletzt bekannter zentraler Wert,
# zeit = Wanduhr der eigenen Aenderung (Vergleich mit `aktualisiert_am`).
_offen: dict[str, dict[str, tuple]] = {}
# sub -> (etag, aktualisiert_am als Epoche) des zuletzt gelesenen Stands.
_stand: dict[str, tuple[str | None, float | None]] = {}
_UNBEKANNT = object()
_zaehler = {"lesen": 0, "schreiben": 0, "fehler": 0}
_letzter_fehler: str | None = None


def _einstellung(name: str, vorgabe: str) -> str:
    # Beide Dienste fuehren `app.config.settings`; die Umgebung ist der Rueckfall.
    try:
        from app.config import settings
        wert = getattr(settings, name, "") or ""
    except Exception:  # noqa: BLE001
        wert = ""
    return wert or os.environ.get(name, vorgabe)


def _basis() -> str:
    return _einstellung("SHELL_API_BASE_URL", "http://saganta-shell-api:8000").rstrip("/")


def _geheimnis() -> str:
    return _einstellung("SAGANTA_BACKEND_SECRET", "")


def zustand() -> dict:
    return {"konfiguriert": bool(_geheimnis()), **_zaehler, "letzter_fehler": _letzter_fehler,
            "ausstehend": len(_offen)}


def _b64(roh: bytes) -> str:
    return base64.urlsafe_b64encode(roh).rstrip(b"=").decode()


def _token(sub: str) -> str:
    """HS256-JWT fuer shell-api, 60 s gueltig. Gleiches Format wie die BFFs."""
    jetzt = int(time.time())
    kopf = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    nutzlast = _b64(json.dumps(
        {"iss": "saganta", "sub": sub, "aud": "shell-api", "iat": jetzt, "exp": jetzt + 60},
        separators=(",", ":"),
    ).encode())
    signatur = hmac.new(_geheimnis().encode(), f"{kopf}.{nutzlast}".encode(), hashlib.sha256).digest()
    return f"{kopf}.{nutzlast}.{_b64(signatur)}"


def _fehler(text: str, sub: str) -> None:
    global _letzter_fehler
    _zaehler["fehler"] += 1
    _letzter_fehler = text[:200]
    _pause_bis[sub] = time.monotonic() + _PAUSE_NACH_FEHLER_S
    logger.warning("Koerperdaten zentral: %s", text)


def _zeitpunkt(wert) -> float | None:
    """`aktualisiert_am` aus shell-api als Epoche; ohne Zeitzone ist es UTC."""
    if not wert:
        return None
    try:
        t = datetime.fromisoformat(str(wert).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def _merke_stand(sub: str, r) -> None:
    kopf = getattr(r, "headers", None) or {}
    _stand[sub] = (kopf.get("etag"), _zeitpunkt(r.json().get("aktualisiert_am")))


def lesen(sub: str | None) -> dict | None:
    """Zentraler Stand oder None (kein Mandant, kein Geheimnis, nicht erreichbar)."""
    if not sub or not _geheimnis():
        return None
    if time.monotonic() < _pause_bis.get(sub, 0):
        return None
    gemerkt = _gemerkt.get(sub)
    if gemerkt and time.monotonic() - gemerkt[0] < _MERKDAUER_S:
        return gemerkt[1]
    try:
        r = httpx.get(f"{_basis()}/api/me/koerper",
                      headers={"Authorization": f"Bearer {_token(sub)}"}, timeout=_ZEITGRENZE_S)
        r.raise_for_status()
        daten = {k: r.json().get(k) for k in FELDER}
        _merke_stand(sub, r)
        _zaehler["lesen"] += 1
    except Exception as e:  # noqa: BLE001 -- ohne shell-api rechnet der Dienst lokal weiter
        _fehler(f"lesen: {e}", sub)
        return None
    _gemerkt[sub] = (time.monotonic(), daten)
    return daten


def schreiben(sub: str | None, felder: dict, wenn_stand: str | None = None) -> bool:
    """Nur die genannten Felder setzen (PATCH). False, wenn es nicht ankam.

    Mit `wenn_stand` (ETag) nur, solange zentral niemand dazwischen schrieb;
    sonst False ohne Pause, und die Felder bleiben vorgemerkt."""
    felder = {k: v for k, v in felder.items() if k in FELDER}
    if not sub or not _geheimnis() or not felder:
        return False
    kopf = {"Authorization": f"Bearer {_token(sub)}"}
    if wenn_stand:
        kopf["If-Match"] = wenn_stand
    try:
        r = httpx.patch(f"{_basis()}/api/me/koerper", json=felder, headers=kopf, timeout=_ZEITGRENZE_S)
        if wenn_stand and getattr(r, "status_code", 200) == 412:
            _gemerkt.pop(sub, None)
            logger.info("Koerperdaten zentral: inzwischen geaendert, Nachreichen wartet auf neuen Vergleich")
            return False
        r.raise_for_status()
        _zaehler["schreiben"] += 1
    except Exception as e:  # noqa: BLE001
        _fehler(f"schreiben: {e}", sub)
        _vormerken(sub, felder)
        return False
    _gemerkt[sub] = (time.monotonic(), {k: r.json().get(k) for k in FELDER})
    _merke_stand(sub, r)
    _pause_bis.pop(sub, None)
    rest = {k: v for k, v in _offen.pop(sub, {}).items() if k not in felder}
    if rest:
        _offen[sub] = rest
    return True


def _vormerken(sub: str, felder: dict) -> None:
    gemerkt = _gemerkt.get(sub)
    basis = gemerkt[1] if gemerkt and gemerkt[1] is not None else None
    ziel = _offen.setdefault(sub, {})
    for k, v in felder.items():
        ziel[k] = (v, basis.get(k) if basis is not None else _UNBEKANNT, time.time())


def offene_werte(sub: str) -> dict:
    """Ausstehende Felder ohne Basis (fuer Tests und Diagnose)."""
    return {k: e[0] for k, e in _offen.get(sub, {}).items()}


def _nachreichen(sub: str) -> bool:
    """Ausstehende eigene Aenderung nachreichen, ausser jemand war neuer.

    False, solange nicht gezogen werden darf (Pause, shell-api weg, Schreiben
    scheitert).
    """
    if time.monotonic() < _pause_bis.get(sub, 0):
        return False
    # Frisch lesen, nicht aus dem Zwischenspeicher: der Vergleich mit der
    # Basis braucht den Stand von jetzt.
    _gemerkt.pop(sub, None)
    zentral = lesen(sub)
    if zentral is None:
        return False
    etag, geaendert = _stand.get(sub, (None, None))
    leer = all(zentral.get(k) is None for k in FELDER)
    offen = _offen.get(sub, {})
    senden = {}
    for k, (wert, basis, zeit) in list(offen.items()):
        if basis is _UNBEKANNT:
            # Ohne Basis nur nachreichen, wenn zentral seit der eigenen
            # Aenderung nichts geschrieben wurde (oder noch nie etwas stand).
            frei = leer or (geaendert is not None and geaendert <= zeit)
        else:
            frei = zentral.get(k) == basis
        if frei:
            senden[k] = wert
        else:
            offen.pop(k)
    if not offen:
        _offen.pop(sub, None)
    return not senden or schreiben(sub, senden, wenn_stand=etag)


def abgleichen(sub: str | None, lokal: dict) -> dict:
    """Gibt die Felder zurueck, die lokal zu aendern sind (zentral gewinnt).

    `lokal` nennt die eigenen Werte in zentraler Benennung. Ist die zentrale
    Zeile ganz leer, werden die eigenen Werte hineingeschrieben und nichts
    geaendert.
    """
    if sub in _offen:
        # Erst die ausstehende eigene Aenderung nachreichen; ein Ziehen vorher
        # haette sie mit dem alten zentralen Wert ueberschrieben.
        if not _nachreichen(sub):
            return {}
    zentral = lesen(sub)
    if zentral is None:
        return {}
    if all(zentral.get(k) is None for k in FELDER):
        vorhanden = {k: v for k, v in lokal.items() if v is not None}
        if vorhanden:
            schreiben(sub, vorhanden)
        return {}
    return {k: zentral[k] for k in lokal if zentral.get(k) is not None and zentral[k] != lokal[k]}


def _vergessen() -> None:
    """Fuer Tests."""
    _gemerkt.clear()
    _pause_bis.clear()
    _offen.clear()
    _stand.clear()
