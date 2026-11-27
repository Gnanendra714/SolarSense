
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.tables import Reading, DeviceState
from app.api.deps import require_device_key

from app.machine_learning.solarsense_ml.service import (
    SolarSenseMLService,
    ReadingError,
)

router = APIRouter(prefix="/api/v1/ml", tags=["SolarSense ML"])

MODEL_DIR = Path(__file__).resolve().parents[1] / "models"
ml_service = SolarSenseMLService(MODEL_DIR)


class SensorReading(BaseModel):
    model_config = ConfigDict(extra="ignore")

    timestamp: str | None = None
    voltage_v: float = Field(ge=0)
    current_a: float = Field(ge=0)
    panel_temp_c: float
    light_lux: float = Field(ge=0)


class PredictionRequest(BaseModel):
    reading: SensorReading
    previous_reading: SensorReading | None = None


@router.get("/health")
def ml_health() -> dict[str, Any]:
    return ml_service.health()


@router.post("/predict", dependencies=[Depends(require_device_key)])
def predict_reading(payload: PredictionRequest) -> dict[str, Any]:
    if not ml_service.ready:
        raise HTTPException(
            status_code=503,
            detail=ml_service.health(),
        )

    try:
        return ml_service.predict(
            payload.reading.model_dump(),
            (
                payload.previous_reading.model_dump()
                if payload.previous_reading
                else None
            ),
        )
    except ReadingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/latest-prediction")
def predict_latest(
    device_id: str = Query(
        "solar-panel-01",
        min_length=1,
        max_length=80,
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:

    if not ml_service.ready:
        raise HTTPException(
            status_code=503,
            detail=ml_service.health(),
        )

    # Get the newest reading, regardless of source.
    # Simulated data must never be silently treated as physical data.
    reading = db.scalar(
        select(Reading)
        .where(Reading.device_id == device_id)
        .order_by(desc(Reading.timestamp))
        .limit(1)
    )

    if reading is None:
        raise HTTPException(
            status_code=404,
            detail="No readings are available for this device.",
        )

    if reading.source != "hardware":
        raise HTTPException(
            status_code=409,
            detail=(
                f"Inference is disabled for {reading.source} readings. "
                "A physical hardware reading is required."
            ),
        )

    # Require a recent, healthy device heartbeat.
    state = db.get(DeviceState, device_id)
    now = datetime.now(timezone.utc)

    if state is None or state.last_seen is None:
        raise HTTPException(
            status_code=409,
            detail="A current device heartbeat is required before inference.",
        )

    last_seen = state.last_seen
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)

    if (
        (now - last_seen).total_seconds() > 120
        or state.status != "healthy"
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Device heartbeat is stale or device health is degraded; "
                "inference is disabled."
            ),
        )

    if not (
        state.ina219_ok
        and state.ds18b20_ok
        and state.bh1750_ok
    ):
        raise HTTPException(
            status_code=409,
            detail="One or more required sensors are unhealthy; inference is disabled.",
        )

    # Retrieve the previous physical reading for temporal analysis.
    previous = db.scalar(
        select(Reading)
        .where(
            Reading.device_id == device_id,
            Reading.source == "hardware",
            Reading.timestamp < reading.timestamp,
        )
        .order_by(desc(Reading.timestamp))
        .limit(1)
    )

    current_input = {
        "timestamp": reading.timestamp.isoformat(),
        "voltage_v": reading.voltage_v,
        "current_a": reading.current_a,
        "panel_temp_c": reading.panel_temp_c,
        "light_lux": reading.light_lux,
    }

    previous_input = None
    if previous is not None:
        previous_input = {
            "timestamp": previous.timestamp.isoformat(),
            "voltage_v": previous.voltage_v,
            "current_a": previous.current_a,
            "panel_temp_c": previous.panel_temp_c,
            "light_lux": previous.light_lux,
        }

    try:
        result = ml_service.predict(
            current_input,
            previous_input,
        )
    except ReadingError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return {
        "device_id": device_id,
        "reading_timestamp": reading.timestamp.isoformat(),
        "reading_source": reading.source,
        "prediction_timestamp": now.isoformat(),
        "source": "physical_hardware_reading",
        "model_type": "IsolationForest",
        "detections": result["detections"],
        "features": result["features"],
        "interpretation": result["interpretation"],
    }
