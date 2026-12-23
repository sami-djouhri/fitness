"""Workout tracking service."""

from datetime import date, datetime, timezone

from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.domain import DomainError
from app.models import Exercise, PersonalRecord, Workout, WorkoutSet, PlanDay, PlanExercise
from app.schemas import WorkoutCreate, WorkoutUpdate, WorkoutSetCreate, WorkoutSetUpdate
from app.services import ortszeit
from app.services import seiten as seiten_dienst
from app.services.satzfilter import arbeitssatz


def _estimate_1rm(weight: float, reps: int) -> float:
    if reps <= 0 or weight <= 0:
        return 0
    if reps == 1:
        return weight
    return round(weight * (1 + reps / 30), 1)


def _ist_tag(wert: str) -> bool:
    try:
        date.fromisoformat(wert)
    except ValueError:
        return False
    return len(wert) == 10


def _grenze(wert: str, ende: bool):
    """Datumsgrenze fuer den Filter: ein Tag wird nach UTC umgerechnet,
    ein voller Zeitpunkt bleibt, wie er kam."""
    if not _ist_tag(wert):
        return wert
    tag = date.fromisoformat(wert)
    return ortszeit.naechster_tagesbeginn_utc(tag) if ende else ortszeit.tagesbeginn_utc(tag)


class WorkoutService:
    def __init__(self, db: Session):
        self.db = db

    def list_all(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Workout]:
        q = self.db.query(Workout)
        if date_from:
            q = q.filter(Workout.started_at >= _grenze(date_from, ende=False))
        if date_to:
            if _ist_tag(date_to):
                q = q.filter(Workout.started_at < _grenze(date_to, ende=True))
            else:
                q = q.filter(Workout.started_at <= date_to)
        return q.order_by(Workout.started_at.desc()).offset(skip).limit(limit).all()

    def get(self, workout_id: int) -> Workout:
        workout = (
            self.db.query(Workout)
            .options(joinedload(Workout.sets).joinedload(WorkoutSet.exercise))
            .filter(Workout.id == workout_id)
            .first()
        )
        if not workout:
            raise DomainError("Workout nicht gefunden", {"workout_id": workout_id})
        return workout

    def create(self, data: WorkoutCreate) -> Workout:
        name = data.name
        day = None
        if data.plan_day_id:
            day = self.db.get(PlanDay, data.plan_day_id)
            if not day:
                raise DomainError("Trainingstag nicht gefunden", {"plan_day_id": data.plan_day_id})
            if name == "Workout":
                name = day.name

        workout = Workout(
            plan_day_id=data.plan_day_id,
            name=name,
            notes=data.notes,
            fatigue_level=data.fatigue_level,
            sleep_quality=data.sleep_quality,
            motivation=data.motivation,
            pre_notes=data.pre_notes,
            anlege_schluessel=data.anlege_schluessel,
        )
        self.db.add(workout)

        if data.prefill:
            self.db.flush()  # workout.id fuer die Saetze
            if data.uebungen:
                self._prefill_from_uebungen(workout, data.uebungen)
            elif data.exercise_ids:
                self._prefill_from_exercises(workout, data.exercise_ids)
            elif day is not None:
                self._prefill_from_plan_day(workout, data.plan_day_id)

        return workout

    # --- Vorbefuellen ---

    # Saetze je Uebung, wenn keine Plan-Vorgabe existiert (freies Training aus
    # einer Empfehlung). Entspricht dem Standardwert von PlanExercise.target_sets.
    STANDARD_SAETZE = 3

    def _prefill_from_plan_day(self, workout: Workout, plan_day_id: int) -> None:
        """Uebertraegt die Uebungen des Trainingstages in leere Arbeitssaetze.

        Bis 2026-09 uebernahm ``create`` nur den Namen des Tages. Der gepflegte
        Plan half im Gym damit nicht: man startete "Push" und musste jede der
        geplanten Uebungen von Hand aus dem Katalog suchen.
        """
        for pe in self.get_plan_day_exercises(plan_day_id):
            self._saetze_vorbefuellen(
                workout, pe.exercise, max(1, pe.target_sets),
                wdh_ersatz=pe.target_reps_min,
            )

    def _prefill_from_exercises(self, workout: Workout, exercise_ids: list[int]) -> None:
        """Vorbefuellen aus einer Uebungsliste ohne Plan (Dashboard-Empfehlung)."""
        gesehen: set[int] = set()
        for exercise_id in exercise_ids:
            if exercise_id in gesehen:
                continue
            if not self.db.get(Exercise, exercise_id):
                raise DomainError("Übung nicht gefunden", {"exercise_id": exercise_id})
            gesehen.add(exercise_id)
            self._saetze_vorbefuellen(
                workout, self.db.get(Exercise, exercise_id), self.STANDARD_SAETZE)

    def _prefill_from_uebungen(self, workout: Workout, uebungen: list) -> None:
        """Vorbefuellen aus einer fertig zugeschnittenen Einheit.

        Unterschied zu ``_prefill_from_exercises``: Satzzahl, Wiederholungen
        und Gewicht kommen vom Aufrufer, statt aus ``STANDARD_SAETZE`` und den
        letzten Werten. Genau das macht aus dem Startknopf eine Zusicherung:
        was die Auskunft anzeigt, steht hinterher in der Sitzung.

        Fehlt ein Wert, gilt weiter der letzte Satz dieser Uebung. Ein leeres
        Feld ist damit "nicht gesagt" und nicht "auf null setzen".
        """
        gesehen: set[int] = set()
        for vorgabe in uebungen:
            if vorgabe.exercise_id in gesehen:
                continue
            if not self.db.get(Exercise, vorgabe.exercise_id):
                raise DomainError(
                    "Übung nicht gefunden", {"exercise_id": vorgabe.exercise_id}
                )
            gesehen.add(vorgabe.exercise_id)
            self._saetze_vorbefuellen(
                workout, self.db.get(Exercise, vorgabe.exercise_id),
                max(1, vorgabe.saetze),
                gewicht=vorgabe.gewicht_kg, wdh=vorgabe.wdh,
            )

    def _saetze_vorbefuellen(
        self, workout: Workout, uebung: Exercise | None, anzahl: int, *,
        gewicht: float | None = None, wdh: int | None = None,
        wdh_ersatz: int | None = None,
    ) -> None:
        """Legt ``anzahl`` geplante Saetze an; bei einseitigen je Seite einen.

        Fehlende Vorgaben kommen aus dem letzten Arbeitssatz (bei einseitigen
        Uebungen aus dem letzten Satz derselben Seite), dann aus ``wdh_ersatz``.

        Einseitig (seit 2026-12-22): je Satznummer zwei Zeilen, die schwache
        Seite zuerst (seiten.reihenfolge). Die starke Seite bekommt die
        Wiederholungen der schwachen als Vorgabe: wer ausgleichen will, macht
        auf der starken Seite nicht mehr, als die schwache geschafft hat.
        Sonst waechst der Abstand mit jedem Training weiter.
        """
        if uebung is None:
            return
        if not uebung.einseitig:
            seiten_werte = [(None, self._letzte_werte(uebung.id))]
        else:
            erste, zweite = seiten_dienst.reihenfolge(self.db, uebung.id)
            schwach = self._letzte_werte(uebung.id, erste)
            stark = self._letzte_werte(uebung.id, zweite)
            seiten_werte = [
                (erste, schwach),
                (zweite, (stark[0], schwach[1] if schwach[1] is not None else stark[1])),
            ]
        for nummer in range(1, anzahl + 1):
            for seite, letzte in seiten_werte:
                self.db.add(WorkoutSet(
                    workout_id=workout.id,
                    exercise_id=uebung.id,
                    set_number=nummer,
                    weight_kg=gewicht if gewicht is not None else letzte[0],
                    reps=wdh if wdh is not None else (letzte[1] or wdh_ersatz),
                    set_type="normal",
                    is_warmup=False,
                    is_completed=False,
                    seite=seite,
                ))
                # Die Kennung legt die Reihenfolge im Paar fest (order_by),
                # also je Zeile einzeln schreiben.
                self.db.flush()

    def _letzte_werte(
        self, exercise_id: int, seite: str | None = None,
    ) -> tuple[float | None, int | None]:
        """Gewicht und Wiederholungen des letzten Arbeitssatzes dieser Uebung.

        Mit ``seite`` der letzte Satz dieser Seite; gibt es keinen, der letzte
        ueberhaupt (Uebergang von Saetzen ohne Seite).
        """
        if seite is not None:
            satz = (
                self.db.query(WorkoutSet)
                .join(Workout, WorkoutSet.workout_id == Workout.id)
                .filter(WorkoutSet.exercise_id == exercise_id,
                        WorkoutSet.seite == seite, *arbeitssatz())
                .order_by(desc(Workout.started_at), desc(WorkoutSet.set_number))
                .first()
            )
            if satz:
                return satz.weight_kg, satz.reps
        eintrag = self.get_last_weights([exercise_id])[0]
        return eintrag["weight_kg"], eintrag["reps"]

    def plan_targets(self, workout: Workout) -> list[PlanExercise]:
        """Plan-Vorgaben zur Session, leer bei freiem Training."""
        if not workout.plan_day_id:
            return []
        return self.get_plan_day_exercises(workout.plan_day_id)

    def update(self, workout_id: int, data: WorkoutUpdate) -> Workout:
        workout = self.get(workout_id)
        if data.name is not None:
            workout.name = data.name
        if data.finished_at is not None:
            workout.finished_at = data.finished_at
        if data.notes is not None:
            workout.notes = data.notes
        if data.rating is not None:
            workout.rating = data.rating
        for feld in ("fatigue_level", "sleep_quality", "motivation", "pre_notes"):
            wert = getattr(data, feld)
            if wert is not None:
                setattr(workout, feld, wert)
        return workout

    def finish(self, workout_id: int) -> Workout:
        workout = self.get(workout_id)
        workout.finished_at = datetime.now(timezone.utc)
        return workout

    def _prs_loesen(self, set_ids: list[int]) -> None:
        # PersonalRecord.workout_set_id hat kein ondelete; jeder abgehakte Satz
        # mit Gewicht legt einen PR an, also scheiterte praktisch jedes Loeschen
        # eines echten Workouts mit FOREIGN KEY constraint failed (500).
        if not set_ids:
            return
        for pr in self.db.query(PersonalRecord).filter(PersonalRecord.workout_set_id.in_(set_ids)).all():
            pr.workout_set_id = None

    def delete(self, workout_id: int) -> None:
        workout = self.get(workout_id)
        self._prs_loesen([s.id for s in workout.sets])
        self.db.delete(workout)

    # --- Sets ---

    def add_set(self, workout_id: int, data: WorkoutSetCreate) -> WorkoutSet:
        self.get(workout_id)  # ensure exists
        exercise = self.db.get(Exercise, data.exercise_id)
        if not exercise:
            raise DomainError("Übung nicht gefunden", {"exercise_id": data.exercise_id})

        # Sync is_warmup and set_type
        set_type = data.set_type
        if data.is_warmup and set_type == "normal":
            set_type = "warmup"
        is_warmup = data.is_warmup or set_type == "warmup"

        ws = WorkoutSet(
            workout_id=workout_id,
            exercise_id=data.exercise_id,
            set_number=data.set_number,
            weight_kg=data.weight_kg,
            reps=data.reps,
            duration_seconds=data.duration_seconds,
            distance_meters=data.distance_meters,
            rpe=data.rpe,
            is_warmup=is_warmup,
            set_type=set_type,
            group_id=data.group_id,
            notes=data.notes,
            is_completed=data.is_completed,
            completed_at=datetime.now(timezone.utc) if data.is_completed else None,
            anlege_schluessel=data.anlege_schluessel,
            seite=data.seite,
        )
        self.db.add(ws)
        self.db.flush()

        # Check PRs
        self._check_prs(ws)

        return ws

    def update_set(self, set_id: int, data: WorkoutSetUpdate) -> WorkoutSet:
        ws = self.db.get(WorkoutSet, set_id)
        if not ws:
            raise DomainError("Satz nicht gefunden", {"set_id": set_id})
        if data.is_completed is not None and data.is_completed != ws.is_completed:
            ws.is_completed = data.is_completed
            ws.completed_at = datetime.now(timezone.utc) if data.is_completed else None
        for field in ("weight_kg", "reps", "duration_seconds", "distance_meters",
                      "rpe", "is_warmup", "set_type", "notes"):
            val = getattr(data, field)
            if val is not None:
                setattr(ws, field, val)
        if "group_id" in data.model_fields_set:
            ws.group_id = data.group_id
        if "seite" in data.model_fields_set:
            ws.seite = data.seite

        # Sync is_warmup <-> set_type
        if data.set_type is not None:
            ws.is_warmup = data.set_type == "warmup"
        elif data.is_warmup is not None:
            if data.is_warmup and ws.set_type == "normal":
                ws.set_type = "warmup"
            elif not data.is_warmup and ws.set_type == "warmup":
                ws.set_type = "normal"

        self.db.flush()
        self._check_prs(ws)

        return ws

    def delete_set(self, set_id: int) -> None:
        ws = self.db.get(WorkoutSet, set_id)
        if not ws:
            raise DomainError("Satz nicht gefunden", {"set_id": set_id})
        self._prs_loesen([ws.id])
        self.db.delete(ws)

    def get_plan_day_exercises(self, plan_day_id: int) -> list[PlanExercise]:
        return (
            self.db.query(PlanExercise)
            .options(joinedload(PlanExercise.exercise))
            .filter(PlanExercise.plan_day_id == plan_day_id)
            .order_by(PlanExercise.sort_order)
            .all()
        )

    # --- PR checking ---

    def _check_prs(self, ws: WorkoutSet) -> list[PersonalRecord]:
        """Check if a set establishes new personal records."""
        if not ws.is_completed or ws.is_warmup or ws.set_type == "warmup":
            return []

        new_prs: list[PersonalRecord] = []
        weight = ws.weight_kg or 0
        reps = ws.reps or 0
        now = datetime.now(timezone.utc)

        checks: list[tuple[str, float]] = []

        if weight > 0 and reps > 0:
            e1rm = _estimate_1rm(weight, reps)
            checks.append(("1rm", e1rm))
            checks.append(("max_volume", round(weight * reps, 1)))

        if weight > 0:
            checks.append(("max_weight", weight))

        if reps > 0:
            checks.append(("max_reps", float(reps)))

        for pr_type, value in checks:
            existing = (
                self.db.query(PersonalRecord)
                .filter(
                    PersonalRecord.exercise_id == ws.exercise_id,
                    PersonalRecord.pr_type == pr_type,
                )
                .first()
            )
            if existing:
                if value > existing.value:
                    existing.value = value
                    existing.achieved_at = now
                    existing.workout_set_id = ws.id
                    new_prs.append(existing)
            else:
                pr = PersonalRecord(
                    exercise_id=ws.exercise_id,
                    pr_type=pr_type,
                    value=value,
                    achieved_at=now,
                    workout_set_id=ws.id,
                )
                self.db.add(pr)
                new_prs.append(pr)

        return new_prs

    # --- Exercise history ---

    def exercise_history(self, exercise_id: int, limit: int = 5) -> list[dict]:
        """Return last N workout sessions for a given exercise."""
        # Find distinct workout_ids for this exercise, most recent first
        workout_ids = (
            self.db.query(WorkoutSet.workout_id)
            .filter(WorkoutSet.exercise_id == exercise_id, *arbeitssatz())
            .join(Workout, WorkoutSet.workout_id == Workout.id)
            .order_by(desc(Workout.started_at))
            .distinct()
            .limit(limit)
            .all()
        )
        workout_ids = [wid for (wid,) in workout_ids]
        if not workout_ids:
            return []

        # Fetch workouts with sets for this exercise
        workouts = (
            self.db.query(Workout)
            .filter(Workout.id.in_(workout_ids))
            .order_by(desc(Workout.started_at))
            .all()
        )

        result = []
        for w in workouts:
            sets = (
                self.db.query(WorkoutSet)
                .options(joinedload(WorkoutSet.exercise))
                .filter(
                    WorkoutSet.workout_id == w.id,
                    WorkoutSet.exercise_id == exercise_id,
                    *arbeitssatz(),
                )
                .order_by(WorkoutSet.set_number)
                .all()
            )
            d = w.started_at
            if isinstance(d, datetime):
                d = d.date()
            result.append({
                "date": d,
                "workout_id": w.id,
                "workout_name": w.name,
                "sets": sets,
            })
        return result

    # --- Suggestions ---

    def get_overload_suggestion(self, exercise_id: int) -> dict:
        """Suggest progressive overload based on last session."""
        history = self.exercise_history(exercise_id, limit=1)
        exercise = self.db.get(Exercise, exercise_id)
        ex_name = exercise.name if exercise else ""

        if not history:
            return {
                "exercise_id": exercise_id,
                "exercise_name": ex_name,
                "reason": "Noch keine Daten vorhanden",
            }

        last_sets = history[0]["sets"]
        working_sets = [
            s for s in last_sets
            if s.is_completed and not s.is_warmup and s.set_type != "warmup"
        ]
        if not working_sets:
            return {
                "exercise_id": exercise_id,
                "exercise_name": ex_name,
                "reason": "Keine Arbeitssätze gefunden",
            }

        last_weight = working_sets[-1].weight_kg
        last_reps = working_sets[-1].reps

        # Check if all sets hit target reps (assume 12 as default max)
        all_hit_target = all(
            (s.reps or 0) >= 12 for s in working_sets
            if s.weight_kg and s.weight_kg == last_weight
        )

        if all_hit_target and last_weight:
            return {
                "exercise_id": exercise_id,
                "exercise_name": ex_name,
                "suggested_weight_kg": round(last_weight + 2.5, 1),
                "suggested_reps": last_reps,
                "last_weight_kg": last_weight,
                "last_reps": last_reps,
                "reason": "Alle Ziel-Reps erreicht → Gewicht erhöhen",
            }
        else:
            return {
                "exercise_id": exercise_id,
                "exercise_name": ex_name,
                "suggested_weight_kg": last_weight,
                "suggested_reps": last_reps,
                "last_weight_kg": last_weight,
                "last_reps": last_reps,
                "reason": "Gleiche Gewichte beibehalten",
            }

    def get_last_weights(self, exercise_ids: list[int]) -> list[dict]:
        """Return last used weight/reps for each exercise."""
        result = []
        for ex_id in exercise_ids:
            last_set = (
                self.db.query(WorkoutSet)
                .join(Workout, WorkoutSet.workout_id == Workout.id)
                .filter(
                    WorkoutSet.exercise_id == ex_id,
                    *arbeitssatz(),
                )
                .order_by(desc(Workout.started_at), desc(WorkoutSet.set_number))
                .first()
            )
            if last_set:
                result.append({
                    "exercise_id": ex_id,
                    "weight_kg": last_set.weight_kg,
                    "reps": last_set.reps,
                    "set_type": last_set.set_type,
                })
            else:
                result.append({
                    "exercise_id": ex_id,
                    "weight_kg": None,
                    "reps": None,
                    "set_type": "normal",
                })
        return result
