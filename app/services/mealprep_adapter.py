"""Kopplung an MealPrep.

Seit 2026-11-21 gehen Koerperdaten hier NICHT mehr durch: Groesse, Gewicht
und Koerperfett liegen in shell-api (`koerper_zentral.py`), MealPrep liest sie
dort. Uebrig sind das Aktivitaetsniveau und die Tagesziele.

Zwei Dinge waren hier bis 2026-09 falsch, und beide blieben unbemerkt, weil
das Modul **keinen einzigen Aufrufer** hatte. Die elf Tests daneben waren
gruen, weil sie die Adresse selbst vorgeben.

1. **Die Pfade zeigten ins Leere.** Gerufen wurde ``/api/profile``,
   ``/api/profile/metrics`` und ``/api/profile/targets``. MealPrep montiert
   diesen Router ohne ``/api``, er hoert auf ``/profile`` (gemessen am
   laufenden Dienst ueber dessen openapi.json). Jeder Aufruf waere auf einen
   404 gelaufen.
2. **Der Mandant fehlte.** MealPrep leitet ihn aus ``X-Saganta-Sub`` ab. Ohne
   den Header gilt der interne Weg, und die Koerperdaten des einen Nutzers
   waeren im Konto eines anderen gelandet. In einem Mehrpersonen-Betrieb ist
   das der schlimmere der beiden Fehler.

Die Nachsicht des Moduls ("graceful degradation") hat den ersten Fehler
verdeckt: ein fehlgeschlagener Aufruf schreibt eine Zeile ins Protokoll und
gibt False zurueck, und niemand liest mit. Deshalb zaehlen die Funktionen
ihre Fehlschlaege jetzt mit, und ``letzter_fehler`` steht im Zustandsbericht
des Dienstes.
"""

from __future__ import annotations

import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

_TIMEOUT = 5.0

# Beobachtbarkeit statt stiller Nachsicht: wer wissen will, ob die Kopplung
# traegt, liest /health (app/main.py).
_zaehler = {"versuche": 0, "fehler": 0}
_letzter_fehler: str | None = None


def zustand() -> dict:
    """Zaehlstand der Kopplung fuer den Zustandsbericht."""
    return {
        "konfiguriert": bool(_base_url()),
        "versuche": _zaehler["versuche"],
        "fehler": _zaehler["fehler"],
        "letzter_fehler": _letzter_fehler,
    }


def _merken(fehler: str | None) -> None:
    global _letzter_fehler
    _zaehler["versuche"] += 1
    if fehler:
        _zaehler["fehler"] += 1
        _letzter_fehler = fehler


def _base_url() -> str | None:
    url = settings.MEALPREP_BASE_URL.rstrip("/") if settings.MEALPREP_BASE_URL else ""
    return url or None


def _kopfzeilen(owner_sub: str | None) -> dict[str, str]:
    """Mandanten-Kopfzeilen fuer den Aufruf von Dienst zu Dienst.

    Die Signatur haengt an einem Geheimnis, das MealPrep kennt. Fehlt sie,
    nimmt MealPrep den Header in der Beobachtungsphase noch an und schreibt
    eine Warnung; schaltet MealPrep scharf, braucht es
    ``MEALPREP_TENANT_SECRET``.
    """
    if not owner_sub:
        return {}
    kopf = {"X-Saganta-Sub": owner_sub}
    geheimnis = settings.MEALPREP_TENANT_SECRET
    if geheimnis:
        import hashlib
        import hmac
        kopf["X-Saganta-Sub-Sig"] = hmac.new(
            geheimnis.encode(), owner_sub.encode(), hashlib.sha256
        ).hexdigest()
    return kopf


async def update_activity_level(level: str, owner_sub: str | None = None) -> bool:
    """Aktivitaetsniveau ins MealPrep-Profil schreiben."""
    base = _base_url()
    if not base:
        return False
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.put(
                f"{base}/profile",
                json={"activity_level": level},
                headers=_kopfzeilen(owner_sub),
            )
            r.raise_for_status()
            _merken(None)
            return True
    except Exception as fehler:
        _merken(f"activity_level: {fehler}")
        logger.warning("MealPrep: Konnte Activity-Level nicht aktualisieren", exc_info=True)
        return False


async def get_targets(owner_sub: str | None = None) -> dict | None:
    """Kalorien- und Makroziele aus MealPrep holen."""
    base = _base_url()
    if not base:
        return None
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(
                f"{base}/profile/targets",
                headers=_kopfzeilen(owner_sub),
            )
            r.raise_for_status()
            _merken(None)
            return r.json()
    except Exception as fehler:
        _merken(f"targets: {fehler}")
        logger.warning("MealPrep: Konnte Zielwerte nicht abrufen", exc_info=True)
        return None
