"""Nutzerprofil und Ausruestung."""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.domain import DomainError
from app.schemas import (
    GeraetOut, ProfilOut, ProfilUpdate, VorlageOut, AusruestungslueckeOut,
)
from app.models import Exercise
from app.services.ausruestung import GERAETE, GRUPPE, IMMER_VORHANDEN, VORLAGEN, machbar
from app.services.empfehlung import EmpfehlungsService
from app.services.profil import ProfilService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/profil", tags=["profil"])


def _out(svc: ProfilService) -> ProfilOut:
    profil = svc.holen()
    bestand = svc.geraete()
    uebungen = svc.db.query(Exercise).all()
    return ProfilOut(
        uebungen_machbar=sum(1 for e in uebungen if machbar(e.benoetigt, bestand)),
        uebungen_gesamt=len(uebungen),
        geraete=profil.geraete,
        eingerichtet=profil.eingerichtet,
        neue_geraete=svc.neue_geraete(),
        erfahrung=profil.erfahrung,
        ziel=profil.ziel,
        trainingstage_pro_woche=profil.trainingstage_pro_woche,
        gewichtsschritt_kg=profil.gewichtsschritt_kg,
        kurzhantel_max_kg=profil.kurzhantel_max_kg,
        koerpergewicht_kg=svc.koerpergewicht(),
        koerpergroesse_cm=profil.koerpergroesse_cm,
        geburtsjahr=profil.geburtsjahr,
        geschlecht=profil.geschlecht,
        einschraenkungen=profil.einschraenkungen,
        zielbereich_wdh=list(svc.zielbereich()),
    )


@router.get("", response_model=ProfilOut)
def profil_lesen(db: Session = Depends(get_db)):
    svc = ProfilService(db)
    antwort = _out(svc)
    db.commit()   # legt das Profil beim ersten Zugriff an
    return antwort


@router.put("", response_model=ProfilOut)
def profil_schreiben(
    body: ProfilUpdate,
    db: Session = Depends(get_db),
):
    # Groesse, Gewicht und Geschlecht schreibt `aktualisieren` sofort an den
    # zentralen Ort (shell-api), MealPrep liest sie dort.
    svc = ProfilService(db)
    daten = body.model_dump(exclude_unset=True)
    svc.aktualisieren(daten)
    antwort = _out(svc)
    db.commit()

    return antwort


@router.get("/geraete", response_model=list[GeraetOut])
def geraeteliste():
    """Alle Geraete, die man auswaehlen kann.

    Die Selbstverstaendlichkeiten (Boden, Wand, Stuhl) sind nicht dabei: ueber
    die fuehrt niemand Buch, und eine Einrichtung mit dreissig Haken macht
    niemand zu Ende.
    """
    return [
        GeraetOut(
            id=g.id, name=g.name, gruppe=GRUPPE.get(g.id, ""),
            ersatz=list(g.ersatz),
            ersatz_namen=[GERAETE[e].name for e in g.ersatz if e in GERAETE],
            hinweis=g.hinweis,
        )
        for g in GERAETE.values()
        if g.id not in IMMER_VORHANDEN
    ]


@router.get("/vorlagen", response_model=list[VorlageOut])
def vorlagenliste():
    return [
        VorlageOut(
            id=schluessel,
            name=v["name"],
            beschreibung=v["beschreibung"],
            geraete=list(v["geraete"]),
        )
        for schluessel, v in VORLAGEN.items()
    ]


@router.post("/vorlage/{schluessel}", response_model=ProfilOut)
def vorlage_anwenden(schluessel: str, db: Session = Depends(get_db)):
    svc = ProfilService(db)
    try:
        svc.vorlage_anwenden(schluessel)
    except KeyError:
        raise DomainError("Vorlage nicht gefunden", {"vorlage": schluessel})
    antwort = _out(svc)
    db.commit()
    return antwort


@router.get("/luecken", response_model=list[AusruestungslueckeOut])
def ausruestungsluecken(db: Session = Depends(get_db)):
    """Uebungen, die allein an fehlender Ausruestung scheitern.

    Beantwortet die Frage, die sich beim Einrichten stellt: was brachte mir
    ein bestimmtes Geraet? Die Antwort steht sonst nirgends, weil eine
    gefilterte Liste die Ausgeschlossenen nicht zeigt.
    """
    svc = EmpfehlungsService(db)
    return [AusruestungslueckeOut(**e) for e in svc.nicht_machbar()]
