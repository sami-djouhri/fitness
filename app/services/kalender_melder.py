"""Trainingszeit an den Kalender melden: aus einem beendeten Training wird gemessene Zeit.

Gegenrichtung zu ``kalender_adapter.trainingsminuten``: dort fragt die App, wie viel
Zeit der Kalender reserviert hat, hier sagt sie, wie viel tatsaechlich trainiert
wurde. Der Kalender rechnet das auf das Wochenziel an, dessen Quelle `fitness`
ist (``HabitQuelle`` dort, nicht hier).

Die App PUSHT, der Kalender fragt nie. Ein Rueckruf vom Kalender zur
Fitness-App wuerde einen Kreis schliessen (der Kalender fragt die Fitness-App
schon nach ``/api/training/jetzt``), und der zeigt sich erst unter Last als
Zeitueberschreitung.

Gemeldet wird der STAND der letzten Tage, nicht das eine Training. Jede
Meldung traegt die beendeten Trainings der letzten ``TAGE`` Tage unter der
Kennung ``training-<id>``, der Kalender aktualisiert die Zeile. War er beim
letzten Training nicht erreichbar, holt das naechste Training die Meldung nach;
ein geaendertes oder geloeschtes Ende wird beim naechsten Mal richtig.

Nur Trainings des Owners (``DEFAULT_OWNER_SUB``). Der Kalender hat einen
Bediener, und sein Eingang ordnet headerlos dem Owner zu; ein zweites Konto
wuerde sonst dessen Wochenziel fuellen.

Ohne ``KALENDER_ZEIT_TOKEN`` ist der Melder aus. Der Kalender lehnt ohne Token
ohnehin ab, und ein Aufruf, der sicher scheitert, waere nur Rauschen im Log.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from app.config import settings
from app.models import Workout

log = logging.getLogger("fitness.kalender_melder")

#: So weit zurueck wird bei jedem Training der Stand gemeldet.
TAGE = 7
#: Laenger zaehlt kein Training. Wer das Beenden vergisst und es am naechsten
#: Morgen nachholt, soll keine fuenfzehn Stunden Sport auf dem Ziel haben.
HOECHSTENS = timedelta(hours=3)


def aktiv() -> bool:
    return bool(settings.KALENDER_ZEIT_TOKEN and settings.DEFAULT_OWNER_SUB)


def _utc(wert: datetime) -> datetime:
    # SQLite wirft die Zone beim Speichern weg; geschrieben wird hier in UTC.
    return wert.replace(tzinfo=timezone.utc) if wert.tzinfo is None else wert


def ende_des_trainings(workout: Workout) -> datetime | None:
    """Wann das Training wirklich aufhoerte.

    Der letzte abgehakte Satz, wenn es einen gibt, sonst das Beenden. Der
    Satz zaehlt vor dem Beenden: viele beenden erst nach dem Duschen oder am
    Abend, der letzte Satz ist das Ende der Bewegung. Gekappt auf ``HOECHSTENS``.
    """
    if workout.finished_at is None:
        return None
    beginn = _utc(workout.started_at)
    ende = _utc(workout.finished_at)
    saetze = [_utc(s.completed_at) for s in workout.sets if s.completed_at is not None]
    if saetze:
        ende = min(ende, max(saetze))
    if ende <= beginn:
        return None
    return min(ende, beginn + HOECHSTENS)


def eintrag(workout: Workout) -> dict | None:
    """Die Meldung fuer ein Training, oder None. Reine Rechnung ohne Netz."""
    ende = ende_des_trainings(workout)
    if ende is None:
        return None
    return {
        "quelle": "fitness",
        "extern_id": f"training-{workout.id}",
        "start": _utc(workout.started_at).isoformat(),
        "ende": ende.isoformat(),
        "art": "training",
        "taetigkeit": "",
        "titel": "Training",
        # Ein Eigenmelder liefert keine Zufallstreffer: der Kalender nimmt dann
        # schon eine Minute statt zehn als Sitzung.
        "genau": True,
    }


def stand(db, jetzt: datetime | None = None) -> list[dict]:
    """Die Meldungen der letzten ``TAGE`` Tage fuer den Owner."""
    jetzt = jetzt or datetime.now(timezone.utc)
    grenze = (jetzt - timedelta(days=TAGE)).replace(tzinfo=None)
    abfrage = select(Workout).where(
        Workout.owner_sub == settings.DEFAULT_OWNER_SUB,
        Workout.finished_at.is_not(None),
        Workout.started_at >= grenze,
    )
    eintraege = [eintrag(w) for w in db.execute(abfrage).scalars()]
    return [e for e in eintraege if e is not None]


def senden(eintraege: list[dict]) -> bool:
    """Schickt den Stand. Faellt der Kalender aus, bleibt das Training unberuehrt."""
    if not aktiv() or not eintraege:
        return False
    url = settings.KALENDER_BASE_URL.rstrip("/") + "/api/zeit/ingest"
    try:
        with httpx.Client(timeout=settings.KALENDER_TIMEOUT_SEC) as klient:
            antwort = klient.post(url, json={"eintraege": eintraege},
                                  headers={"X-Zeit-Token": settings.KALENDER_ZEIT_TOKEN})
        antwort.raise_for_status()
        return True
    except httpx.HTTPError as fehler:
        log.warning("Trainingszeit an den Kalender: %s %s", type(fehler).__name__, fehler)
        return False
