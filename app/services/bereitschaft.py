"""Was der Bereitschafts-Check im laufenden Training ausloest.

Stufe 1 (Entscheid 28.11.2026, Aufgabe 2460a528): solange weniger als
``CHECKS_BIS_DAEMPFEN`` Trainings einen Check tragen, aendert schlechte
Bereitschaft am Training nichts. Sie zeigt nur einen Hinweis. Erst danach darf
sie Saetze wegnehmen (nie hinzufuegen), und ``volumen.frische()`` bleibt die
Hauptquelle. Stufe 2 ist nicht gebaut.

Skalen wie in ``BereitschaftZeile.tsx``:
- ``fatigue_level`` 1 Frisch .. 5 Erschoepft (hoeher ist schlechter)
- ``sleep_quality`` 1 Schlecht .. 5 Sehr gut (niedriger ist schlechter)
- ``motivation`` zaehlt hier nicht: wenig Lust sagt nichts ueber die Erholung.
"""

from __future__ import annotations

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models import Workout

CHECKS_BIS_DAEMPFEN = 15

MUEDE_AB = 4  # Muede, Erschoepft
SCHLAF_SCHLECHT_BIS = 2  # Schlecht, Maessig


def trainings_mit_check(db: Session) -> int:
    """Trainings mit mindestens einem der drei Check-Werte (nur das eigene Konto)."""
    return (
        db.query(func.count(Workout.id))
        .filter(
            or_(
                Workout.fatigue_level.is_not(None),
                Workout.sleep_quality.is_not(None),
                Workout.motivation.is_not(None),
            )
        )
        .scalar()
        or 0
    )


def hinweis(
    fatigue_level: int | None,
    sleep_quality: int | None,
    anzahl_checks: int,
) -> str | None:
    """Ein Satz fuer das laufende Training, oder None, wenn alles gut ist."""
    muede = fatigue_level is not None and fatigue_level >= MUEDE_AB
    schlaf = sleep_quality is not None and sleep_quality <= SCHLAF_SCHLECHT_BIS
    if not (muede or schlaf):
        return None
    if muede and schlaf:
        grund = "Müde und schlecht geschlafen"
    elif muede:
        grund = "Müde"
    else:
        grund = "Schlecht geschlafen"
    satz = f"{grund}: heute reicht je Übung ein Satz weniger."
    if anzahl_checks >= CHECKS_BIS_DAEMPFEN:
        # Stufe 2 (Saetze wegnehmen) ist nicht gebaut: kein Satz, der sie verspricht.
        return satz
    return (
        f"{satz} Die Sätze bleiben, wie sie sind, bis {CHECKS_BIS_DAEMPFEN} "
        f"Trainings einen Check haben (bisher {anzahl_checks})."
    )


def hinweis_fuer(db: Session, w: Workout) -> str | None:
    """Hinweis zu einem Training; nur fuer laufende, ein beendetes ist vorbei."""
    if w.finished_at is not None:
        return None
    if w.fatigue_level is None and w.sleep_quality is None:
        return None
    return hinweis(w.fatigue_level, w.sleep_quality, trainings_mit_check(db))
