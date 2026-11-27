from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PredictionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(min_length=1, max_length=80)
    reading_id: str = Field(min_length=36, max_length=36)
    reading_timestamp: datetime
    prediction_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    source: str = Field(
        default="physical_hardware_reading",
        pattern="^physical_hardware_reading$"
    )
    model_type: str = Field(min_length=1, max_length=80)
    detections: dict[str, Any]
    features: dict[str, Any]
    interpretation: Any
