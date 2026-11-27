from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.session import get_db
from app.models.tables import Reading, MLPrediction
from app.schemas.prediction import PredictionIn
from app.api.deps import require_device_key

router = APIRouter(prefix="/api/v1/ml", tags=["SolarSense ML"])


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def prediction_dict(row: MLPrediction) -> dict[str, Any]:
    result = dict(row.payload)
    result.update({
        "id": row.id,
        "device_id": row.device_id,
        "reading_id": row.reading_id,
        "reading_timestamp": as_utc(row.reading_timestamp).isoformat(),
        "prediction_timestamp": as_utc(row.prediction_timestamp).isoformat(),
        "model_type": row.model_type,
        "source": row.source,
    })
    return result


@router.get("/health")
def ml_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "SolarSense prediction storage",
        "inference_location": "Raspberry Pi",
        "storage": "connected",
    }


@router.post("/predictions", dependencies=[Depends(require_device_key)])
def save_prediction(payload: PredictionIn, db: Session = Depends(get_db)):
    # A prediction must belong to a sensor reading already stored by the backend.
    reading = db.scalar(
        select(Reading).where(
            Reading.device_id == payload.device_id,
            Reading.reading_id == payload.reading_id,
        )
    )

    if reading is None:
        raise HTTPException(
            status_code=409,
            detail="The corresponding sensor reading has not been received yet.",
        )

    if reading.source != "hardware":
        raise HTTPException(
            status_code=409,
            detail="ML predictions can only be stored for physical hardware readings.",
        )

    existing = db.scalar(
        select(MLPrediction).where(
            MLPrediction.device_id == payload.device_id,
            MLPrediction.reading_id == payload.reading_id,
        )
    )

    if existing is not None:
        return {
            "saved": False,
            "status": "duplicate",
            "prediction": prediction_dict(existing),
        }

    data = payload.model_dump(mode="json")

    row = MLPrediction(
        device_id=payload.device_id,
        reading_id=payload.reading_id,
        reading_timestamp=as_utc(payload.reading_timestamp),
        prediction_timestamp=as_utc(payload.prediction_timestamp),
        model_type=payload.model_type,
        source=payload.source,
        payload={
            "detections": data["detections"],
            "features": data["features"],
            "interpretation": data["interpretation"],
        },
    )

    db.add(row)

    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(MLPrediction).where(
                MLPrediction.device_id == payload.device_id,
                MLPrediction.reading_id == payload.reading_id,
            )
        )
        if existing is not None:
            return {
                "saved": False,
                "status": "duplicate",
                "prediction": prediction_dict(existing),
            }
        raise HTTPException(status_code=500, detail="Could not save prediction.")

    return {
        "saved": True,
        "status": "accepted",
        "prediction": prediction_dict(row),
    }


@router.get("/latest-prediction")
def latest_prediction(
    device_id: str = Query("solar-panel-01", min_length=1, max_length=80),
    db: Session = Depends(get_db),
):
    row = db.scalar(
        select(MLPrediction)
        .where(MLPrediction.device_id == device_id)
        .order_by(desc(MLPrediction.prediction_timestamp), desc(MLPrediction.id))
        .limit(1)
    )

    if row is None:
        return {
            "available": False,
            "device_id": device_id,
            "prediction": None,
            "message": "No Raspberry Pi predictions have been received yet.",
        }

    return {
        "available": True,
        "prediction": prediction_dict(row),
    }


@router.get("/predictions")
def prediction_history(
    device_id: str = Query("solar-panel-01", min_length=1, max_length=80),
    limit: int = Query(100, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = select(MLPrediction).where(MLPrediction.device_id == device_id)

    total = len(db.scalars(query).all())

    rows = db.scalars(
        query.order_by(
            desc(MLPrediction.prediction_timestamp),
            desc(MLPrediction.id),
        )
        .offset(offset)
        .limit(limit)
    ).all()

    return {
        "device_id": device_id,
        "items": [prediction_dict(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
