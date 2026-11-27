from __future__ import annotations
import math
import numpy as np

FEATURE_NAMES = ["voltage_v", "current_a", "panel_temp_c", "light_lux", "power_w"]
REQUIRED_READING_FIELDS = ["voltage_v", "current_a", "panel_temp_c", "light_lux"]

class ReadingValidationError(ValueError):
    pass

def reading_to_features(reading: dict) -> np.ndarray:
    values = {}
    for key in REQUIRED_READING_FIELDS:
        if key not in reading or reading[key] is None:
            raise ReadingValidationError(f"Missing required field: {key}")
        try:
            value = float(reading[key])
        except (TypeError, ValueError):
            raise ReadingValidationError(f"{key} must be numeric") from None
        if not math.isfinite(value):
            raise ReadingValidationError(f"{key} must be finite")
        values[key] = value
    if values["voltage_v"] < 0 or values["current_a"] < 0 or values["light_lux"] < 0:
        raise ReadingValidationError("Voltage, current and light intensity cannot be negative")
    power = values["voltage_v"] * values["current_a"]
    return np.asarray([[
        values["voltage_v"], values["current_a"], values["panel_temp_c"],
        values["light_lux"], power
    ]], dtype=float)
