"""Links gegen rechts bei einseitigen Uebungen (seit 2026-12-22).

Grundlage sind Saetze mit ``seite``. Je Uebung wird die beste Leistung je
Seite im Zeitfenster verglichen; dazu ein Verlauf je Trainingstag, an dem
beide Seiten erfasst sind, damit sichtbar wird, ob der Abstand kleiner wird.

Leistung je Satz
----------------
- Zeituebung (Plank, Hang): Sekunden.
- Mit Gewicht: geschaetztes 1RM nach Epley, wie bei den Bestleistungen.
- Ohne Gewicht: Wiederholungen.

Gemischte Saetze (einmal mit, einmal ohne Gewicht) liefern keine
vergleichbare Zahl. Je Uebung wird deshalb nur die Masseinheit verglichen, die
beide Seiten haben, mit Vorrang fuer das 1RM.

Schwache Seite
--------------
Unter ``GLEICH_BIS_PROZENT`` Abstand gelten beide Seiten als gleich; das ist
Messrauschen (ein Wiederholungsunterschied bei 15 Wdh. sind schon 6 %, beim 1RM
aber nur rund 3 %). Fuer die Reihenfolge beim Vorbefuellen zaehlt zuerst die
Uebung selbst, dann die Mehrheit ueber alle Uebungen, zuletzt links.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import Exercise, Workout, WorkoutSet
from app.services.satzfilter import arbeitssatz

SEITEN = ("links", "rechts")
GLEICH_BIS_PROZENT = 3.0
STANDARD_WOCHEN = 12


def _gegenseite(seite: str) -> str:
    return "rechts" if seite == "links" else "links"


def leistung(satz: WorkoutSet, uebung: Exercise) -> tuple[str, float] | None:
    """Masseinheit und Wert eines Satzes, oder None ohne verwertbare Zahl."""
    if uebung.ist_zeit:
        if satz.duration_seconds:
            return "s", float(satz.duration_seconds)
        return None
    reps = satz.reps or 0
    if reps <= 0:
        return None
    if satz.weight_kg and satz.weight_kg > 0:
        return "kg", round(float(satz.weight_kg) * (1 + reps / 30.0), 1)
    return "wdh", float(reps)


def _tag(workout: Workout) -> date:
    d = workout.started_at
    return d.date() if isinstance(d, datetime) else d


def vergleich(db: Session, wochen: int = STANDARD_WOCHEN,
              exercise_id: int | None = None) -> list[dict]:
    """Je Uebung mit Seitensaetzen: Bestwert je Seite, Abstand, Verlauf."""
    seit = datetime.now(timezone.utc) - timedelta(weeks=wochen)
    q = (
        db.query(WorkoutSet, Workout, Exercise)
        .join(Workout, WorkoutSet.workout_id == Workout.id)
        .join(Exercise, WorkoutSet.exercise_id == Exercise.id)
        .filter(*arbeitssatz(), WorkoutSet.seite.isnot(None),
                Workout.started_at >= seit)
    )
    if exercise_id is not None:
        q = q.filter(WorkoutSet.exercise_id == exercise_id)

    # uebung -> einheit -> seite -> tag -> bester Wert
    roh: dict[int, dict[str, dict[str, dict[date, float]]]] = {}
    uebungen: dict[int, Exercise] = {}
    for satz, workout, uebung in q.all():
        wert = leistung(satz, uebung)
        if wert is None or satz.seite not in SEITEN:
            continue
        einheit, zahl = wert
        uebungen[uebung.id] = uebung
        je_tag = roh.setdefault(uebung.id, {}).setdefault(einheit, {}).setdefault(
            satz.seite, {})
        tag = _tag(workout)
        je_tag[tag] = max(je_tag.get(tag, 0.0), zahl)

    ergebnis: list[dict] = []
    for uid, je_einheit in roh.items():
        beide = [e for e in ("s", "kg", "wdh")
                 if e in je_einheit and all(s in je_einheit[e] for s in SEITEN)]
        if not beide:
            continue
        einheit = beide[0]
        links, rechts = je_einheit[einheit]["links"], je_einheit[einheit]["rechts"]
        best = {"links": max(links.values()), "rechts": max(rechts.values())}
        stark = max(best.values())
        abstand = round((stark - min(best.values())) / stark * 100, 1) if stark else 0.0
        schwach = None
        if abstand >= GLEICH_BIS_PROZENT:
            schwach = "links" if best["links"] < best["rechts"] else "rechts"
        verlauf = [
            {"datum": tag.isoformat(), "links": links[tag], "rechts": rechts[tag]}
            for tag in sorted(set(links) & set(rechts))
        ]
        ergebnis.append({
            "exercise_id": uid,
            "name": uebungen[uid].name,
            "einheit": einheit,
            "links": best["links"],
            "rechts": best["rechts"],
            "abstand_prozent": abstand,
            "schwache_seite": schwach,
            "verlauf": verlauf,
        })
    ergebnis.sort(key=lambda e: (-e["abstand_prozent"], e["name"]))
    return ergebnis


def tendenz(eintraege: list[dict]) -> str | None:
    """Welche Seite ueber alle Uebungen oefter die schwache ist, sonst None."""
    zaehler = {s: 0 for s in SEITEN}
    for e in eintraege:
        if e["schwache_seite"]:
            zaehler[e["schwache_seite"]] += 1
    if zaehler["links"] == zaehler["rechts"]:
        return None
    return "links" if zaehler["links"] > zaehler["rechts"] else "rechts"


def reihenfolge(db: Session, exercise_id: int,
                alle: list[dict] | None = None) -> tuple[str, str]:
    """Schwache Seite zuerst: erst die Uebung, dann die Tendenz, sonst links."""
    alle = vergleich(db) if alle is None else alle
    for e in alle:
        if e["exercise_id"] == exercise_id and e["schwache_seite"]:
            return e["schwache_seite"], _gegenseite(e["schwache_seite"])
    t = tendenz(alle) or "links"
    return t, _gegenseite(t)


def zusammenfassung(db: Session, wochen: int = STANDARD_WOCHEN) -> dict:
    eintraege = vergleich(db, wochen)
    return {
        "wochen": wochen,
        "gleich_bis_prozent": GLEICH_BIS_PROZENT,
        "tendenz": tendenz(eintraege),
        "uebungen": eintraege,
    }
