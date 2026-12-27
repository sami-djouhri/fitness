"""Pydantic In/Out schemas."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, PlainSerializer


def _als_utc(d: datetime) -> str:
    """Zeitstempel mit Zeitzone ausliefern.

    SQLite speichert die Zeitpunkte ohne Zonenangabe. Pydantic gab sie
    genauso weiter ("2026-09-12T13:06:04"), und die Werte sind UTC. Ein
    Browser liest eine ISO-Zeit ohne Offset aber als ORTSZEIT: der
    Trainings-Timer stand damit im Sommer von der ersten Sekunde an zwei
    Stunden zu hoch, gemessen 2:04:32 bei einer Session, die gerade angelegt
    worden war. Im Code faellt das nicht auf, weil beide Seiten fuer sich
    richtig rechnen.
    """
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.isoformat()


# Ausgabe-Zeitpunkt: immer mit Zonenangabe. Eingaben bleiben ``datetime``,
# dort nimmt Pydantic beides an.
UtcDatetime = Annotated[datetime, PlainSerializer(_als_utc, return_type=str)]


def _nach_utc_naiv(d: datetime) -> datetime:
    """Eingabe mit Offset nach UTC ohne Zone umrechnen.

    SQLite wirft die Zone beim Speichern weg, ohne umzurechnen: aus
    "10:00+01:00" wurde 10:00 UTC, also eine Stunde zu spaet. Gespeichert
    wird ueberall UTC ohne Zone, eine Eingabe ohne Offset gilt als UTC.
    """
    if d.tzinfo is not None:
        d = d.astimezone(timezone.utc).replace(tzinfo=None)
    return d


UtcEingabe = Annotated[datetime, AfterValidator(_nach_utc_naiv)]


# ---------------------------------------------------------------------------
# Exercise
# ---------------------------------------------------------------------------


# Seite eines Satzes bei einseitigen Uebungen.
Seite = Literal["links", "rechts"]

class ExerciseCreate(BaseModel):
    name: str = Field(..., max_length=200)
    category: str
    equipment: str
    primary_muscles: list[str] = []
    secondary_muscles: list[str] = []
    is_compound: bool = False
    notes: str | None = Field(None, max_length=500)
    # Geraete-Kennungen (services/ausruestung.py), ohne die die Uebung nicht
    # geht. Leer heisst Koerpergewicht, also ueberall machbar.
    benoetigt: list[str] = []


class ExerciseUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    category: str | None = None
    equipment: str | None = None
    primary_muscles: list[str] | None = None
    secondary_muscles: list[str] | None = None
    is_compound: bool | None = None
    notes: str | None = Field(None, max_length=500)


class ExerciseSelectUpdate(BaseModel):
    is_selected: bool


class UebungsbildOut(BaseModel):
    url: str
    rahmen: int
    groesse: int
    dauer_ms: int


class ExerciseOut(BaseModel):
    id: int
    name: str
    category: str
    equipment: str
    primary_muscles: list[str]
    secondary_muscles: list[str] = []
    is_compound: bool
    is_selected: bool = True
    notes: str | None
    # Selbst angelegt (aenderbar) oder Teil des gemeinsamen Katalogs.
    is_eigene: bool = False

    # --- seit 2026-09 ---
    # Muskelkennung auf Anteil. Traegt die Feinauswahl im Koerpermodell und
    # die Volumenrechnung.
    muskel_anteile: dict[str, float] = {}
    benoetigt: list[str] = []
    muster: str | None = None
    bewegung: str | None = None
    kg_anteil: float = 0.0
    griff: str | None = None
    reihe: str | None = None
    stufe: int = 0
    einseitig: bool = False
    ist_zeit: bool = False
    wdh_min: int = 8
    wdh_max: int = 12
    pause_s: int = 90
    ausfuehrung: str | None = None
    fehler: str | None = None
    # Kann der aktuelle Nutzer sie mit seiner Ausruestung machen? Wird je
    # Anfrage berechnet und nicht gespeichert.
    machbar: bool = True
    fehlt_namen: list[str] = []
    geraet: str = ""
    # Bildstreifen der 3D-Figur, siehe services/uebungsbilder.py. None, wenn
    # es (noch) keinen gibt.
    animation: UebungsbildOut | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

class PlanExerciseCreate(BaseModel):
    exercise_id: int
    sort_order: int = 0
    target_sets: int = Field(3, ge=1, le=50)
    target_reps_min: int = Field(8, ge=0, le=500)
    target_reps_max: int = Field(12, ge=0, le=500)
    target_rpe: float | None = None
    rest_seconds: int = Field(90, ge=0, le=600)
    notes: str | None = Field(None, max_length=500)


class PlanExerciseUpdate(BaseModel):
    exercise_id: int | None = None
    sort_order: int | None = None
    target_sets: int | None = Field(None, ge=1, le=50)
    target_reps_min: int | None = Field(None, ge=0, le=500)
    target_reps_max: int | None = Field(None, ge=0, le=500)
    target_rpe: float | None = None
    rest_seconds: int | None = Field(None, ge=0, le=600)
    notes: str | None = Field(None, max_length=500)


class PlanExerciseOut(BaseModel):
    id: int
    exercise_id: int
    exercise_name: str = ""
    sort_order: int
    target_sets: int
    target_reps_min: int
    target_reps_max: int
    target_rpe: float | None
    rest_seconds: int
    notes: str | None

    model_config = {"from_attributes": True}


class PlanDayCreate(BaseModel):
    name: str
    day_of_week: int | None = None
    sort_order: int = 0


class PlanDayUpdate(BaseModel):
    name: str | None = None
    day_of_week: int | None = None
    sort_order: int | None = None


class PlanDayOut(BaseModel):
    id: int
    name: str
    day_of_week: int | None
    sort_order: int
    exercises: list[PlanExerciseOut] = []

    model_config = {"from_attributes": True}


class PlanCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: str | None = Field(None, max_length=500)
    is_active: bool = False


class PlanUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=500)
    is_active: bool | None = None


class PlanOut(BaseModel):
    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: UtcDatetime
    days: list[PlanDayOut] = []

    model_config = {"from_attributes": True}


class PlanListOut(BaseModel):
    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: UtcDatetime
    day_count: int = 0

    model_config = {"from_attributes": True}


class PlanvorlageOut(BaseModel):
    id: str
    name: str
    beschreibung: str
    tage_pro_woche: int
    # Deckt sich mit den eingestellten Trainingstagen des Nutzers.
    passt: bool = False


# ---------------------------------------------------------------------------
# Workout
# ---------------------------------------------------------------------------

SET_TYPES = {"normal", "warmup", "dropset", "failure", "rest_pause"}


class AktivitaetsniveauOut(BaseModel):
    """Aktivitaetsniveau, abgeleitet aus dem tatsaechlichen Training.

    MealPrep rechnet den Tagesbedarf mit genau diesem Faktor. Vorher stand
    dort ein von Hand gesetztes Auswahlfeld, das nichts vom Training wusste.
    """

    stufe: str
    faktor: float
    begruendung: str
    trainings_pro_woche: float
    trainings_im_fenster: int
    fenster_tage: int
    an_mealprep_uebertragen: bool = False
    #: Schritte je Tag im Schnitt (Health Connect), None ohne genug Tage.
    schritte_schnitt: int | None = None
    durch_schritte: bool = False
    # Genug erfasst, um daraus einen Kalorienbedarf abzuleiten. False heisst:
    # die Stufe unten ist eine Rechnung, aber keine Aussage.
    belastbar: bool = False


class MealprepTargetsOut(BaseModel):
    """Tagesziele aus MealPrep. ``verfuegbar`` false heisst: Dienst nicht
    erreichbar oder nicht eingerichtet. Die Fitness-App zeigt dann nichts an,
    statt eine Null zu behaupten."""

    verfuegbar: bool
    kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    fiber_g: float | None = None


class WorkoutSetCreate(BaseModel):
    exercise_id: int
    set_number: int = Field(..., ge=1)
    # Obergrenzen und kein inf/nan: ein Tippfehler oder ein kaputter
    # Offline-Stapel soll nicht als Rekord in Volumen und Bestleistung landen.
    weight_kg: float | None = Field(None, ge=0, le=1000, allow_inf_nan=False)
    reps: int | None = Field(None, ge=1, le=1000)
    duration_seconds: int | None = Field(None, ge=0, le=86400)
    distance_meters: float | None = Field(None, ge=0, le=1_000_000, allow_inf_nan=False)
    rpe: float | None = Field(None, ge=1, le=10, allow_inf_nan=False)
    is_warmup: bool = False
    set_type: str = "normal"
    group_id: str | None = None
    notes: str | None = Field(None, max_length=500)
    # Vorbelegung True: wer einen Satz von Hand eintraegt, hat ihn gemacht.
    # Auf False legt das Vorbefuellen aus dem Trainingstag geplante Saetze an.
    is_completed: bool = True
    # Kennung des Anlege-Auftrags (eine je Anlegen, beim Wiederholen dieselbe).
    anlege_schluessel: str | None = Field(None, min_length=1, max_length=64)
    # Nur bei einseitigen Uebungen; None heisst beidseitig.
    seite: Seite | None = None


class WorkoutSetUpdate(BaseModel):
    # Dieselben Grenzen wie beim Anlegen. Ausnahme reps=0: ein Satz, der
    # nicht ging, darf nachtraeglich auf null gesetzt werden (die Web-Ansicht
    # schickt dann 0), die App wuerde ein 422 sonst still verwerfen.
    weight_kg: float | None = Field(None, ge=0, le=1000, allow_inf_nan=False)
    reps: int | None = Field(None, ge=0, le=1000)
    duration_seconds: int | None = Field(None, ge=0, le=86400)
    distance_meters: float | None = Field(None, ge=0, le=1_000_000, allow_inf_nan=False)
    rpe: float | None = Field(None, ge=1, le=10, allow_inf_nan=False)
    is_warmup: bool | None = None
    set_type: str | None = None
    group_id: str | None = None
    notes: str | None = Field(None, max_length=500)
    is_completed: bool | None = None
    # Mitgeschicktes null hebt die Seite auf, ein fehlendes Feld laesst sie.
    seite: Seite | None = None


class WorkoutSetOut(BaseModel):
    id: int
    exercise_id: int
    exercise_name: str = ""
    set_number: int
    weight_kg: float | None
    reps: int | None
    duration_seconds: int | None
    distance_meters: float | None
    rpe: float | None
    is_warmup: bool
    set_type: str = "normal"
    group_id: str | None = None
    notes: str | None
    is_completed: bool = True
    completed_at: UtcDatetime | None = None
    seite: str | None = None

    model_config = {"from_attributes": True}


class StartUebung(BaseModel):
    """Eine Uebung so, wie die Auskunft sie zugeschnitten hat.

    Traegt Saetze, Wiederholungen und Gewicht mit, nicht nur die Kennung.
    ``/api/training/jetzt`` kuerzt die Saetze auf die verfuegbare Zeit und
    setzt den Vorschlag aus der Progression; kaeme davon nur ``exercise_id``
    an, stuenden in der Sitzung drei Standardsaetze mit den letzten Werten,
    also etwas anderes als auf dem Knopf darueber stand.
    """

    exercise_id: int
    saetze: int = Field(3, ge=1, le=20)
    wdh: int | None = Field(None, ge=1, le=200)
    gewicht_kg: float | None = Field(None, ge=0, le=1000)


class WorkoutCreate(BaseModel):
    plan_day_id: int | None = None
    name: str = Field("Workout", max_length=200)
    notes: str | None = Field(None, max_length=500)
    fatigue_level: int | None = Field(None, ge=1, le=5)
    sleep_quality: int | None = Field(None, ge=1, le=5)
    motivation: int | None = Field(None, ge=1, le=5)
    pre_notes: str | None = Field(None, max_length=500)
    exercise_ids: list[int] | None = None
    # Wie ``exercise_ids``, aber mit dem Zuschnitt. Fuer Aufrufer, die eine
    # fertige Einheit anzeigen und genau diese starten wollen.
    uebungen: list[StartUebung] | None = None
    # Vorbefuellen abschaltbar, damit ein Trainingstag auch als reine
    # Namensvorlage startbar bleibt.
    prefill: bool = True
    # Kennung des Anlege-Auftrags (eine je Anlegen, beim Wiederholen dieselbe).
    anlege_schluessel: str | None = Field(None, min_length=1, max_length=64)


class WorkoutUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    finished_at: UtcEingabe | None = None
    notes: str | None = Field(None, max_length=500)
    rating: int | None = Field(None, ge=1, le=5)
    fatigue_level: int | None = Field(None, ge=1, le=5)
    sleep_quality: int | None = Field(None, ge=1, le=5)
    motivation: int | None = Field(None, ge=1, le=5)
    pre_notes: str | None = Field(None, max_length=500)


class PlanTargetOut(BaseModel):
    """Vorgaben des Trainingstages zu einer Uebung, waehrend der Session.

    Ohne diese Werte kennt das Frontend die gepflegten Ziel-Wiederholungen und
    Pausenzeiten nicht und zeigte fuer jede Uebung dieselben 90 Sekunden.
    """

    exercise_id: int
    exercise_name: str = ""
    target_sets: int
    target_reps_min: int
    target_reps_max: int
    target_rpe: float | None = None
    rest_seconds: int
    notes: str | None = None


class WorkoutOut(BaseModel):
    id: int
    plan_day_id: int | None
    plan_day_name: str | None = None
    name: str
    started_at: UtcDatetime
    finished_at: UtcDatetime | None
    notes: str | None
    rating: int | None
    fatigue_level: int | None = None
    sleep_quality: int | None = None
    motivation: int | None = None
    pre_notes: str | None = None
    # Stufe 1 der Readiness (services/bereitschaft.py): nur ein Satz, die
    # Saetze bleiben unveraendert.
    bereitschaft_hinweis: str | None = None
    sets: list[WorkoutSetOut] = []
    plan_targets: list[PlanTargetOut] = []

    model_config = {"from_attributes": True}


class WorkoutListOut(BaseModel):
    id: int
    name: str
    started_at: UtcDatetime
    finished_at: UtcDatetime | None
    rating: int | None
    set_count: int = 0

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------

class BodyMetricCreate(BaseModel):
    date: date
    weight_kg: float
    body_fat_pct: float | None = None
    waist_cm: float | None = None
    notes: str | None = None


class BodyMetricOut(BaseModel):
    id: int
    date: date
    weight_kg: float
    body_fat_pct: float | None
    waist_cm: float | None
    notes: str | None

    model_config = {"from_attributes": True}


class BodyTrendPoint(BaseModel):
    date: date
    weight_kg: float
    moving_avg: float | None = None


# ---------------------------------------------------------------------------
# Progress
# ---------------------------------------------------------------------------

class ExerciseProgressPoint(BaseModel):
    date: date
    estimated_1rm: float | None = None
    best_set_weight: float | None = None
    best_set_reps: int | None = None
    total_volume: float = 0


class VolumeSummary(BaseModel):
    week_start: date
    total_volume: float
    total_sets: int
    workouts: int


class DashboardSummary(BaseModel):
    workouts_7d: int
    workouts_30d: int
    total_volume_7d: float
    current_streak: int
    last_workout: UtcDatetime | None = None
    # Name und Kennung des Tages, der als naechstes ansteht. Der Name stand
    # schon immer im Schema und wurde nie gefuellt; mit der Kennung kann das
    # Dashboard den Tag direkt starten.
    next_plan_day: str | None = None
    next_plan_day_id: int | None = None
    tagestyp: str | None = None
    tagestyp_hinweis: str | None = None
    # An einem Feiertag oder im Urlaub bleibt derselbe Trainingstag stehen,
    # gilt aber nicht als selbstverstaendlich. Der Plan wird bewusst nicht
    # ausgetauscht: eine App, die ihn hinter dem Ruecken des Nutzers umbaut,
    # ist schwerer zu durchschauen als eine, die eine Zeile dazu sagt.
    vorschlag_optional: bool = False


# ---------------------------------------------------------------------------
# Muscle Freshness & Recommendations
# ---------------------------------------------------------------------------

class MuscleGroupFreshness(BaseModel):
    region: str
    label: str
    days_since_trained: int | None = None
    color: str
    total_volume_last: float = 0
    exercises_available: int = 0


class MuscleFreshnessResponse(BaseModel):
    regions: list[MuscleGroupFreshness]
    workouts_this_week: int = 0
    current_streak: int = 0


class ExerciseRecommendation(BaseModel):
    exercise_id: int
    exercise_name: str
    category: str
    primary_muscles: list[str]
    is_compound: bool
    reason: str
    priority_score: float


class RecommendationsResponse(BaseModel):
    recommendations: list[ExerciseRecommendation]
    muscle_balance: dict[str, float]


# ---------------------------------------------------------------------------
# Personal Records
# ---------------------------------------------------------------------------

class PersonalRecordOut(BaseModel):
    id: int
    exercise_id: int
    exercise_name: str = ""
    pr_type: str
    value: float
    achieved_at: UtcDatetime
    workout_set_id: int | None

    model_config = {"from_attributes": True}


class PRCheckResult(BaseModel):
    new_prs: list[PersonalRecordOut] = []


# ---------------------------------------------------------------------------
# Exercise History
# ---------------------------------------------------------------------------

class ExerciseHistorySession(BaseModel):
    date: date
    workout_id: int
    workout_name: str
    sets: list[WorkoutSetOut]


# ---------------------------------------------------------------------------
# Workout Suggestions
# ---------------------------------------------------------------------------

class OverloadSuggestion(BaseModel):
    exercise_id: int
    exercise_name: str
    suggested_weight_kg: float | None = None
    suggested_reps: int | None = None
    last_weight_kg: float | None = None
    last_reps: int | None = None
    reason: str = ""


class LastWeightEntry(BaseModel):
    exercise_id: int
    weight_kg: float | None = None
    reps: int | None = None
    set_type: str = "normal"


# ---------------------------------------------------------------------------
# Volume per Muscle Group
# ---------------------------------------------------------------------------

class MuscleVolumeWeek(BaseModel):
    region: str
    label: str
    sets: int
    volume: float


class MuscleVolumeResponse(BaseModel):
    weeks: list[dict]  # list of {week_start, muscles: list[MuscleVolumeWeek]}


# ---------------------------------------------------------------------------
# Calendar Heatmap
# ---------------------------------------------------------------------------

class CalendarDay(BaseModel):
    date: date
    workouts: int
    sets: int


# ---------------------------------------------------------------------------
# Strength Standards
# ---------------------------------------------------------------------------

class StrengthLevelOut(BaseModel):
    exercise_id: int
    exercise_name: str
    current_1rm: float | None = None
    body_weight: float | None = None
    ratio: float | None = None
    level: str = "unbekannt"
    levels: dict[str, float] = {}


# ---------------------------------------------------------------------------
# Readiness Analytics
# ---------------------------------------------------------------------------

class ReadinessDayAverage(BaseModel):
    date: date
    avg_fatigue: float
    avg_sleep: float
    avg_motivation: float
    workout_count: int


class ReadinessCorrelation(BaseModel):
    high_avg_volume: float | None = None
    low_avg_volume: float | None = None
    high_workout_count: int = 0
    low_workout_count: int = 0


class ReadinessAnalyticsResponse(BaseModel):
    daily_averages: list[ReadinessDayAverage]
    sleep_correlation: ReadinessCorrelation
    fatigue_correlation: ReadinessCorrelation
    workouts_with_readiness: int
    workouts_without_readiness: int


# ---------------------------------------------------------------------------
# Nutzerprofil und Ausruestung
# ---------------------------------------------------------------------------

class ProfilUpdate(BaseModel):
    geraete: list[str] | None = None
    # Geraete, ueber die entschieden ist (kommt dazu, nie weg). Fehlt das Feld
    # bei gesetzten ``geraete``, gilt der ganze Katalog als gesehen (alte Apps).
    geraete_gesehen: list[str] | None = None
    erfahrung: str | None = None
    ziel: str | None = None
    trainingstage_pro_woche: int | None = Field(None, ge=1, le=7)
    gewichtsschritt_kg: float | None = Field(None, gt=0, le=25)
    kurzhantel_max_kg: float | None = Field(None, ge=0, le=200)
    koerpergewicht_kg: float | None = Field(None, gt=20, le=350)
    koerpergroesse_cm: float | None = Field(None, gt=80, le=250)
    geburtsjahr: int | None = Field(None, ge=1900, le=2030)
    geschlecht: str | None = None
    einschraenkungen: list[str] | None = None


class ProfilOut(BaseModel):
    geraete: list[str]
    eingerichtet: bool
    #: Katalog-Geraete, ueber die noch nie entschieden wurde (nur nach der Einrichtung).
    neue_geraete: list[str] = []
    #: Wie viele Uebungen im Katalog mit dem Bestand gehen, und wie viele es gibt.
    uebungen_machbar: int = 0
    uebungen_gesamt: int = 0
    erfahrung: str
    ziel: str
    trainingstage_pro_woche: int
    gewichtsschritt_kg: float
    kurzhantel_max_kg: float | None
    koerpergewicht_kg: float | None
    koerpergroesse_cm: float | None
    geburtsjahr: int | None
    geschlecht: str
    einschraenkungen: list[str]
    zielbereich_wdh: list[int]


class GeraetOut(BaseModel):
    id: str
    name: str
    #: Zu Hause | Studio | Ausdauer, fuer die Gliederung der Auswahl.
    gruppe: str = ""
    ersatz: list[str] = []
    ersatz_namen: list[str] = []
    hinweis: str = ""


class VorlageOut(BaseModel):
    id: str
    name: str
    beschreibung: str
    geraete: list[str]


class AusruestungslueckeOut(BaseModel):
    exercise_id: int
    name: str
    fehlt: list[str]
    fehlt_namen: list[str]
    mit_ersatz: bool
    ersatz_namen: list[str]


# ---------------------------------------------------------------------------
# Muskel-Registry
# ---------------------------------------------------------------------------

class MuskelgruppeOut(BaseModel):
    id: str
    name: str
    region: str
    ppl: str
    mv: int
    mev: int
    mav_min: int
    mav_max: int
    mrv: int
    erholung_stunden: int


class MuskelOut(BaseModel):
    id: str
    name: str
    fachname: str
    gruppe: str
    ansicht: str
    funktion: str = ""


class RegistryOut(BaseModel):
    regionen: list[dict]
    gruppen: list[MuskelgruppeOut]
    muskeln: list[MuskelOut]


# ---------------------------------------------------------------------------
# Volumen, Frische, Empfehlung
# ---------------------------------------------------------------------------

class GruppenwocheOut(BaseModel):
    gruppe: str
    name: str
    region: str
    direkt: float
    gewichtet: float
    volumen_kg: float
    bewertung: str
    mv: int
    mev: int
    mav_min: int
    mav_max: int
    mrv: int
    hinweis: str


class GruppenfrischeOut(BaseModel):
    gruppe: str
    name: str
    region: str
    stunden_seit: float | None
    frische: float
    bereit_in_stunden: float
    letzte_saetze: float


class MuskelstandOut(BaseModel):
    saetze: float
    volumen_kg: float
    tage_seit: int | None


class UebungsvorschlagOut(BaseModel):
    exercise_id: int
    name: str
    kategorie: str
    equipment: str
    geraet: str = ""
    gruppe: str
    gruppenname: str
    grunduebung: bool
    anteil: float
    punkte: float
    begruendung: str
    gewicht_kg: float | None = None
    wdh: int | None = None
    saetze: int = 3
    pause_s: int = 90


class GruppenempfehlungOut(BaseModel):
    gruppe: str
    name: str
    region: str
    punkte: float
    bedarf: float
    frische: float
    begruendung: str
    uebungen: list[UebungsvorschlagOut] = []


class EinheitsvorschlagOut(BaseModel):
    dauer_minuten: int
    geplante_minuten: int
    gruppen: list[str]
    uebungen: list[UebungsvorschlagOut] = []


class JetztUebungOut(BaseModel):
    exercise_id: int
    name: str
    kategorie: str
    equipment: str
    geraet: str = ""
    gruppenname: str
    saetze: int
    pause_s: int
    wdh: int | None = None
    gewicht_kg: float | None = None
    gewicht_quelle: str = "gemessen"
    begruendung: str = ""
    gekuerzt_von: int | None = None
    ergaenzt: bool = False


class TrainingJetztOut(BaseModel):
    """Was jetzt trainiert wird, in der Zeit, die da ist.

    ``minuten_quelle`` gehoert in die Antwort und nicht in ein Protokoll:
    ``kalender`` heisst gemessen, ``vorgabe`` heisst geraten. Ohne die
    Unterscheidung sieht eine Vorgabe von 45 Minuten genauso aus wie ein
    echter Trainingsblock, und die Oberflaeche kann nicht sagen, worauf der
    Zuschnitt beruht.
    """

    minuten: int
    minuten_quelle: str
    quelle: str
    titel: str
    begruendung: str
    geplante_minuten: int
    uebungen: list[JetztUebungOut] = []
    gruppen: list[str] = []
    plantag: str | None = None
    plantag_id: int | None = None
    # Was erklaert (belastete Gruppen, Ergaenzungen, Tagestyp). Verlangt nichts.
    hinweise: list[str] = []
    # Was eine Handlung verlangt, derzeit allein die fehlende Ausruestung.
    # Getrennt, damit die Oberflaeche die Warnbehandlung nicht ueber
    # Erklaerungen giesst und damit die echte Warnung entwertet.
    warnungen: list[str] = []
    # Heute ausgelassene Bereiche (beine, ruecken, schulter, arme).
    ohne: list[str] = []
    # Uebungen des Plantags, die mangels Ausruestung gerade nicht gehen.
    # Zusaetzlich zum Hinweistext als Liste, damit die Oberflaeche daran einen
    # Weg aufhaengen kann, statt Fliesstext zu zerlegen.
    fehlende_ausruestung: list[str] = []


class ProgressionsvorschlagOut(BaseModel):
    exercise_id: int
    exercise_name: str
    gewicht_kg: float | None = None
    wdh: int | None = None
    letztes_gewicht_kg: float | None = None
    letzte_wdh: int | None = None
    art: str
    begruendung: str
    zielbereich: list[int]
    e1rm: float | None = None
    e1rm_unsicher: bool = False
    plateau_seit: int = 0
    #: Siehe ``JetztUebungOut.gewicht_quelle``.
    gewicht_quelle: str = "gemessen"
    aufwaermsaetze: list[dict] = []


# ---------------------------------------------------------------------------
# Schritte
# ---------------------------------------------------------------------------

class SchritteEintrag(BaseModel):
    datum: date
    schritte: int = Field(..., ge=0, le=200000)
    distanz_m: float | None = Field(None, ge=0)
    aktive_kcal: float | None = Field(None, ge=0)
    quelle: str = "manuell"


class SchritteOut(BaseModel):
    datum: date
    schritte: int
    distanz_m: float | None = None
    aktive_kcal: float | None = None
    quelle: str = "manuell"

    model_config = {"from_attributes": True}


class SchritteUebersichtOut(BaseModel):
    tage: list[SchritteOut]
    heute: int | None = None
    schnitt: int | None = None
    aktive_tage: int = 0
    erfasste_tage: int = 0


class MassdefinitionOut(BaseModel):
    id: str
    name: str
    anleitung: str
    seite: str
    bereich: str


class MassStand(BaseModel):
    wert_cm: float
    datum: date
    # Der Wert davor, fuer die Veraenderung; None beim ersten Messen.
    vorher_cm: float | None = None
    vorher_datum: date | None = None


class KoerpermasseOut(BaseModel):
    allgemein: str
    definitionen: list[MassdefinitionOut]
    aktuell: dict[str, MassStand]
    figur: dict[str, float] = {}


class MessdurchgangIn(BaseModel):
    datum: date
    # Kennung -> Umfang in cm; fehlende Masse bleiben unberuehrt.
    werte: dict[str, float]


class MasspunktOut(BaseModel):
    datum: date
    wert_cm: float



class SeitenpunktOut(BaseModel):
    datum: date
    links: float
    rechts: float


class SeitenuebungOut(BaseModel):
    exercise_id: int
    name: str
    # "kg" = geschaetztes 1RM, "wdh" = Wiederholungen, "s" = Sekunden
    einheit: str
    links: float
    rechts: float
    abstand_prozent: float
    # None = gleich (Abstand unter gleich_bis_prozent)
    schwache_seite: Seite | None = None
    verlauf: list[SeitenpunktOut] = []


class SeitenOut(BaseModel):
    wochen: int
    gleich_bis_prozent: float
    tendenz: Seite | None = None
    uebungen: list[SeitenuebungOut]
