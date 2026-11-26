"""Body metrics routes."""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import BodyMetric
from app.schemas import BodyMetricCreate, BodyMetricOut, BodyTrendPoint, MealprepTargetsOut
from app.services import koerper_zentral, mealprep_adapter
from app.services.body import BodyService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/body", tags=["body"])


def _out(m: BodyMetric) -> BodyMetricOut:
    return BodyMetricOut(
        id=m.id,
        date=m.date,
        weight_kg=m.weight_kg,
        body_fat_pct=m.body_fat_pct,
        waist_cm=m.waist_cm,
        notes=m.notes,
    )


@router.get("/metrics", response_model=list[BodyMetricOut])
def list_metrics(
    limit: int = Query(90, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    svc = BodyService(db)
    return [_out(m) for m in svc.list_metrics(limit=limit, offset=offset)]


def _an_zentral(gewicht_kg: float | None, koerperfett_pct: float | None, owner_sub: str) -> None:
    """Den aktuellen Wert an den zentralen Ort schreiben (shell-api).

    Laeuft im Hintergrund: eine Gewichtseingabe soll nicht warten, wenn
    shell-api hakt. Der Verlauf bleibt hier; zentral steht nur der juengste Wert.
    Eigenes Fangnetz, weil eine Ausnahme in einer Hintergrundaufgabe in
    Starlette die schon gesendete Antwort mitreisst.
    """
    felder = {}
    if gewicht_kg is not None:
        felder["gewicht_kg"] = gewicht_kg
    if koerperfett_pct is not None:
        felder["koerperfett_pct"] = koerperfett_pct
    try:
        koerper_zentral.schreiben(owner_sub, felder)
    except Exception:
        logger.warning("Koerperdaten: Weitergabe an shell-api fehlgeschlagen", exc_info=True)


@router.post("/metrics", response_model=BodyMetricOut, status_code=201)
def create_metric(
    body: BodyMetricCreate,
    hintergrund: BackgroundTasks,
    db: Session = Depends(get_db),
):
    svc = BodyService(db)
    metric = svc.create(body)
    db.commit()
    db.refresh(metric)

    # Nur die juengste Messung ist der aktuelle Wert; wer einen alten Tag
    # nachtraegt, aendert ihn nicht.
    juengste = svc.list_metrics(limit=1, offset=0)
    if juengste and juengste[0].id == metric.id:
        hintergrund.add_task(
            _an_zentral,
            metric.weight_kg,
            metric.body_fat_pct,
            db.info.get("owner_sub") or "",
        )

    return _out(metric)


@router.get("/mealprep-ziele", response_model=MealprepTargetsOut)
async def mealprep_ziele(db: Session = Depends(get_db)):
    """Kalorien- und Makroziele aus MealPrep, fuer die Anzeige neben dem Gewicht."""
    daten = await mealprep_adapter.get_targets(owner_sub=db.info.get("owner_sub") or "")
    if not daten:
        return MealprepTargetsOut(verfuegbar=False)
    return MealprepTargetsOut(
        verfuegbar=True,
        kcal=daten.get("kcal"),
        protein_g=daten.get("protein_g"),
        carbs_g=daten.get("carbs_g"),
        fat_g=daten.get("fat_g"),
        fiber_g=daten.get("fiber_g"),
    )


@router.delete("/metrics/{metric_id}", status_code=204)
def delete_metric(metric_id: int, db: Session = Depends(get_db)):
    svc = BodyService(db)
    svc.delete(metric_id)
    db.commit()


@router.get("/trend", response_model=list[BodyTrendPoint])
def get_trend(days: int = 90, db: Session = Depends(get_db)):
    svc = BodyService(db)
    return svc.get_trend(days=days)
