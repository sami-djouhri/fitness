"""Pruefung des Saganta-Backend-JWT (app/backend_auth.py), ohne Server.

Derselbe Testsatz liegt in jedem Repo mit einer Kopie von backend_auth.py
(einkaufsliste, finanzen, fitness, mealprep, medien, postfach); nur der Kopf
unterscheidet sich. Wer die Pruefung in einer Kopie aendert, zieht die anderen
nach, sonst laufen die Kopien auseinander (bis 2026-12-23 fing nur medien ein
`exp` von NaN ab, drei prueften `alg` nicht, drei warfen bei einem Inhalt, der
kein Objekt ist, einen 500 statt 401).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

import pytest
from fastapi import HTTPException

from app import backend_auth
from app.config import settings

EMPFAENGER = "fitness-api"
GEHEIMNIS = "test-backend-geheimnis-23"
pruefe = backend_auth.sub_from_bearer


@pytest.fixture(autouse=True)
def _geheimnis(monkeypatch):
    monkeypatch.setattr(settings, "SAGANTA_BACKEND_SECRET", GEHEIMNIS)


def _b64(daten: bytes) -> str:
    return base64.urlsafe_b64encode(daten).rstrip(b"=").decode()


def roh(inhalt, kopf=None, geheimnis=GEHEIMNIS) -> str:
    k = _b64(json.dumps(kopf if kopf is not None else {"alg": "HS256", "typ": "JWT"}).encode())
    i = _b64(inhalt if isinstance(inhalt, bytes) else json.dumps(inhalt).encode())
    sig = hmac.new(geheimnis.encode(), f"{k}.{i}".encode(), hashlib.sha256).digest()
    return f"Bearer {k}.{i}.{_b64(sig)}"


def token(**felder) -> str:
    inhalt = {"iss": "saganta", "aud": EMPFAENGER, "sub": "konto-1", "exp": int(time.time()) + 600}
    inhalt.update(felder)
    return roh({k: v for k, v in inhalt.items() if v is not ...})


def abgewiesen(kopf: str) -> None:
    with pytest.raises(HTTPException) as e:
        pruefe(kopf)
    assert e.value.status_code == 401


def test_gueltiges_token_liefert_das_konto():
    assert pruefe(token()) == "konto-1"


def test_empfaenger_als_liste():
    assert pruefe(token(aud=["andere-api", EMPFAENGER])) == "konto-1"


def test_ohne_eingerichtetes_geheimnis_wird_abgewiesen(monkeypatch):
    monkeypatch.setattr(settings, "SAGANTA_BACKEND_SECRET", "")
    abgewiesen(token())


def test_fremder_schluessel_und_veraenderter_inhalt():
    t = token()
    abgewiesen(roh({"iss": "saganta", "aud": EMPFAENGER, "sub": "x", "exp": int(time.time()) + 600},
                   geheimnis="anderes-geheimnis"))
    kopf, inhalt, sig = t[len("Bearer "):].split(".")
    fremd = _b64(json.dumps({"iss": "saganta", "aud": EMPFAENGER, "sub": "admin",
                             "exp": int(time.time()) + 600}).encode())
    abgewiesen(f"Bearer {kopf}.{fremd}.{sig}")


@pytest.mark.parametrize("felder", [
    {"iss": "jemand"}, {"iss": ...},
    {"aud": "andere-api"}, {"aud": ["andere-api"]}, {"aud": ...},
    {"sub": ""}, {"sub": 42}, {"sub": ...},
])
def test_falsche_ansprueche(felder):
    abgewiesen(token(**felder))


def test_ablauf_mit_uhrenspiel():
    assert pruefe(token(exp=int(time.time()) - 10)) == "konto-1"
    abgewiesen(token(exp=int(time.time()) - 120))


@pytest.mark.parametrize("exp", [..., None, "morgen", [1], float("nan"), float("inf")])
def test_unbrauchbarer_ablauf(exp):
    # NaN und Infinity sind mit jedem Vergleich falsch bzw. nie erreicht und
    # gaelten damit ewig; json.dumps schreibt sie, json.loads liest sie wieder.
    abgewiesen(token(exp=exp))


@pytest.mark.parametrize("inhalt", [b"[1, 2]", b'"text"', b"42", b"null", b"kein json"])
def test_inhalt_ist_kein_objekt(inhalt):
    abgewiesen(roh(inhalt))


@pytest.mark.parametrize("kopf", [{"alg": "none"}, {"alg": "HS512"}, {}, [1]])
def test_nur_hs256(kopf):
    abgewiesen(roh({"iss": "saganta", "aud": EMPFAENGER, "sub": "x", "exp": int(time.time()) + 600}, kopf=kopf))


@pytest.mark.parametrize("kopf", ["Bearer ", "Bearer a.b", "Bearer a.b.c.d", "Bearer !!.??.##", "Bearer ..."])
def test_unlesbare_formen(kopf):
    abgewiesen(kopf)
