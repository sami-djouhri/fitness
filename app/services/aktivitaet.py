"""Aktivitaetsniveau aus dem tatsaechlichen Training ableiten.

Die Luecke, die diese Datei schliesst: MealPrep rechnet den Tagesbedarf als
``TDEE = BMR x Aktivitaetsfaktor`` (``app/services/profile.py`` dort). Der
Faktor kommt aus einem Auswahlfeld, das von Hand gesetzt wird und auf
"moderate" vorbelegt ist. Er weiss also nichts davon, ob tatsaechlich
trainiert wurde, obwohl die Fitness-App genau das misst.

Damit war die Kette Training -> Bedarf -> Gerichte -> Einkaufsliste an ihrer
ersten Stelle offen: wer vier Mal pro Woche schwer trainiert, bekam dieselben
Kalorien vorgeschlagen wie jemand, der die App nur eingerichtet hat.

Die Zuordnung unten trifft keine eigene Erfindung, sondern die Stufen, die
MealPrep ohnehin benutzt (Harris-Benedict-Faktoren). Uebersetzt wird nur die
gemessene Haeufigkeit in deren Sprache.

Gezaehlt werden nur Trainings mit mindestens einem **abgehakten** Satz. Ein
geplantes, nie absolviertes Training darf den Kalorienbedarf nicht erhoehen,
sonst isst man mehr, weil man vorhatte zu trainieren.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Workout, WorkoutSet
from app.services.satzfilter import arbeitssatz

# Zeitraum der Messung. Vier Wochen daempfen einzelne starke oder schwache
# Wochen, ohne dass eine echte Aenderung ein Vierteljahr braucht.
FENSTER_TAGE = 28

MINDEST_TRAININGS = 4

# Stufen von MealPrep (dort ACTIVITY_MULTIPLIERS) mit dem Faktor, den sie
# bedeuten, und der Haeufigkeit, ab der sie gelten. Obergrenze exklusiv.
STUFEN = [
    ("sedentary", 1.2, 0.5, "kaum Training"),
    ("light", 1.375, 2.5, "1 bis 2 Trainings pro Woche"),
    ("moderate", 1.55, 5.0, "3 bis 4 Trainings pro Woche"),
    ("active", 1.725, 6.5, "5 bis 6 Trainings pro Woche"),
    ("very_active", 1.9, float("inf"), "fast taeglich Training"),
]


SCHRITT_STUFEN = [
    ("sedentary", 5000),
    ("light", 7500),
    ("moderate", 10000),
    ("active", 12500),
    ("very_active", float("inf")),
]
# Was MealPrep ohne Messung annimmt; darunter senken Schritte allein nichts.
VORGABE_OHNE_MESSUNG = "moderate"
# Ab so vielen erfassten Tagen im Fenster ist der Schritt-Schnitt belastbar.
MINDEST_SCHRITT_TAGE = 14


def _schritt_stufe(schnitt: float) -> str:
    for stufe, obergrenze in SCHRITT_STUFEN:
        if schnitt < obergrenze:
            return stufe
    return SCHRITT_STUFEN[-1][0]


def _rang(stufe: str) -> int:
    return [s[0] for s in STUFEN].index(stufe)


@dataclass
class Niveau:
    stufe: str
    faktor: float
    begruendung: str
    trainings_pro_woche: float
    trainings_im_fenster: int
    fenster_tage: int = FENSTER_TAGE
    # Genug erfasst, um daraus einen Kalorienbedarf abzuleiten?
    belastbar: bool = False
    #: Schnitt der Schritte je Tag im Fenster, None ohne genug erfasste Tage.
    schritte_schnitt: int | None = None
    #: Ob die Schritte die Stufe angehoben haben.
    durch_schritte: bool = False


def _stufe_fuer(pro_woche: float) -> tuple[str, float, str]:
    for stufe, faktor, obergrenze, text in STUFEN:
        if pro_woche < obergrenze:
            return stufe, faktor, text
    letzte = STUFEN[-1]
    return letzte[0], letzte[1], letzte[3]


def ableiten(db: Session) -> Niveau:
    """Aktivitaetsniveau des Mandanten dieser Session."""
    seit = datetime.now(timezone.utc) - timedelta(days=FENSTER_TAGE)

    # Ein Training zaehlt, wenn es mindestens einen gezaehlten Satz hat.
    # Ueber den Verbund statt ueber die Workout-Tabelle allein: sonst zaehlen
    # leere und rein geplante Sessions mit.
    anzahl = (
        db.query(func.count(func.distinct(Workout.id)))
        .join(WorkoutSet, WorkoutSet.workout_id == Workout.id)
        .filter(Workout.started_at >= seit, *arbeitssatz())
        .scalar()
    ) or 0

    pro_woche = round(anzahl / (FENSTER_TAGE / 7), 2)
    stufe, faktor, text = _stufe_fuer(pro_woche)
    belastbar = anzahl >= MINDEST_TRAININGS

    if belastbar:
        begruendung = (
            f"{pro_woche} Trainings pro Woche im Schnitt der letzten "
            f"{FENSTER_TAGE} Tage ({text})"
        )
    else:
        begruendung = (
            f"Erst {anzahl} von {MINDEST_TRAININGS} Trainings erfasst. "
            "Solange wird der Kalorienbedarf nicht aus dem Training abgeleitet."
        )

    # Schritte aus Health Connect (Tabelle tagesschritte), gleiches Fenster.
    from app.models import Tagesschritte
    ab = (datetime.now(timezone.utc) - timedelta(days=FENSTER_TAGE)).date()
    werte = [s for (s,) in db.query(Tagesschritte.schritte).filter(Tagesschritte.datum >= ab).all()]
    schnitt = round(sum(werte) / len(werte)) if len(werte) >= MINDEST_SCHRITT_TAGE else None
    durch_schritte = False
    if schnitt is not None and not belastbar and _rang(_schritt_stufe(schnitt)) < _rang(VORGABE_OHNE_MESSUNG):
        begruendung += (f" Schritte {schnitt} am Tag im Schnitt; allein senken sie den Bedarf nicht, "
                        "erst ab 7500 am Tag zählen sie ohne Training.")
        schnitt_wirkt = False
    else:
        schnitt_wirkt = schnitt is not None
    if schnitt_wirkt:
        aus_schritten = _schritt_stufe(schnitt)
        if not belastbar or _rang(aus_schritten) > _rang(stufe):
            durch_schritte = True
            stufe = aus_schritten
            faktor = next(f for s, f, _o, _t in STUFEN if s == stufe)
            teil = f"{schnitt} Schritte am Tag im Schnitt"
            begruendung = (teil if not belastbar else f"{begruendung}; die Schritte heben das an ({teil})")
        else:
            begruendung += f"; Schritte {schnitt} am Tag im Schnitt (ändern nichts)"
        belastbar = True

    return Niveau(
        stufe=stufe,
        faktor=faktor,
        begruendung=begruendung,
        trainings_pro_woche=pro_woche,
        trainings_im_fenster=anzahl,
        belastbar=belastbar,
        schritte_schnitt=schnitt,
        durch_schritte=durch_schritte,
    )


# --- Uebertragung nach MealPrep ---

# Schluessel im Gedaechtnis (anstoss_merker wird mitbenutzt): haelt fest,
# welche Stufe zuletzt uebertragen wurde. Ohne das schreibt jeder Lauf in ein
# fremdes Profil, auch wenn sich nichts geaendert hat.
MERKER_PRAEFIX = "aktivitaet:"


def uebertragen_faellig(db: Session, niveau: Niveau) -> bool:
    """Stufe geaendert UND belastbar gemessen?

    Ohne die Belastbarkeit wuerde ein frisch eingerichtetes System das Profil
    des Nachbardienstes verschlechtern, statt es zu verbessern.
    """
    from app.models import AnstossMerker

    if not niveau.belastbar:
        return False

    schluessel = MERKER_PRAEFIX + niveau.stufe
    schon = (
        db.query(AnstossMerker)
        .filter(AnstossMerker.schluessel == schluessel)
        .first()
    )
    return schon is None


def uebertragung_vermerken(db: Session, niveau: Niveau) -> None:
    """Neue Stufe vermerken und die alten Stufen-Marken entfernen."""
    from app.models import AnstossMerker

    # Kein Bulk-DELETE: der Tenant-Filter gilt nur fuer SELECT, so verschwanden
    # die Marken aller Mandanten.
    sub = db.info.get("owner_sub") or settings.DEFAULT_OWNER_SUB
    for alt in db.query(AnstossMerker).filter(
        AnstossMerker.owner_sub == sub,
        AnstossMerker.schluessel.like(MERKER_PRAEFIX + "%"),
    ).all():
        db.delete(alt)
    db.flush()
    db.add(AnstossMerker(owner_sub=sub, schluessel=MERKER_PRAEFIX + niveau.stufe))


def _sitzung() -> Session:
    """Eigene Session fuer die Hintergrundaufgabe (die der Anfrage ist dann zu).

    Als Funktion, damit die Tests sie auf ihre Speicher-DB umlenken koennen.
    """
    from app.db import SessionLocal

    return SessionLocal()


def an_mealprep(niveau: Niveau, owner_sub: str) -> bool:
    """Stufe an MealPrep schicken. Laeuft im Hintergrund, eigene Schleife.

    Mit eigenem Fangnetz: eine Ausnahme in einer Hintergrundaufgabe reisst
    in Starlette die Antwort mit, die der Nutzer gerade bekommen hat. Die
    eigene Erfassung darf nicht daran haengen, dass der Nachbardienst
    antwortet.

    Vermerkt wird erst nach erfolgreichem Senden, in eigener Session. Vorher
    stand die Marke schon vor dem Versand fest: scheiterte er, galt die Stufe
    trotzdem als uebertragen, kein spaeterer Abschluss sendete sie erneut, und
    die Fortschrittsseite meldete ``an_mealprep_uebertragen``.
    """
    import asyncio
    import logging

    from app.services import mealprep_adapter

    log = logging.getLogger(__name__)
    try:
        ok = asyncio.run(mealprep_adapter.update_activity_level(
            niveau.stufe, owner_sub=owner_sub,
        ))
    except Exception:
        log.warning("MealPrep: Aktivitaetsniveau nicht uebertragen", exc_info=True)
        return False
    if not ok:
        log.warning("MealPrep: Aktivitaetsniveau nicht uebertragen (abgelehnt)")
        return False
    try:
        db = _sitzung()
        try:
            db.info["owner_sub"] = owner_sub or settings.DEFAULT_OWNER_SUB
            uebertragung_vermerken(db, niveau)
            db.commit()
        finally:
            db.close()
    except Exception:
        # Gesendet ist gesendet; ohne Marke wird beim naechsten Abschluss nur
        # dieselbe Stufe noch einmal geschrieben.
        log.warning("MealPrep: Uebertragung nicht vermerkt", exc_info=True)
    return True
