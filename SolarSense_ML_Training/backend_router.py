from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from solarsense_ml.service import SolarSenseMLService, ReadingError

router = APIRouter(prefix="/api/v1/ml", tags=["SolarSense ML"])
MODEL_DIR = Path(__file__).resolve().parent / "models"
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
def ml_health():
    return ml_service.health()

@router.post("/predict")
def ml_predict(payload: PredictionRequest):
    if not ml_service.ready:
        raise HTTPException(status_code=503, detail=ml_service.health())
    try:
        return ml_service.predict(
            payload.reading.model_dump(),
            payload.previous_reading.model_dump() if payload.previous_reading else None
        )
    except ReadingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
