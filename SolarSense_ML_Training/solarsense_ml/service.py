from __future__ import annotations
from pathlib import Path
import math
import joblib
import numpy as np
import pandas as pd

class ReadingError(ValueError):
    pass

class SolarSenseMLService:
    """Inference wrapper for the supplied SolarSense Isolation Forest artifacts."""
    STATIC_FEATURES = ["voltage_v", "current_a", "power_w", "panel_temp_c", "log1p_light_lux"]
    TEMPORAL_FEATURES = STATIC_FEATURES + [
        "voltage_v_change", "current_a_change", "power_w_change",
        "panel_temp_c_change", "light_lux_change"
    ]

    def __init__(self, model_dir: str | Path):
        self.model_dir = Path(model_dir)
        self.static_model = None
        self.temporal_model = None
        self.load_errors = {}
        self._load()

    def _load(self):
        static_path = self.model_dir / "solarsense_anomaly_model.joblib"
        temporal_path = self.model_dir / "solarsense_temporal_model.joblib"
        if static_path.exists():
            try:
                artifact = joblib.load(static_path)
                model = artifact["model"] if isinstance(artifact, dict) else artifact
                features = artifact.get("features", self.STATIC_FEATURES) if isinstance(artifact, dict) else self.STATIC_FEATURES
                if list(features) != self.STATIC_FEATURES:
                    raise ValueError(f"Static model feature mismatch: {features}")
                self.static_model = model
            except Exception as exc:
                self.load_errors["static_model"] = f"{type(exc).__name__}: {exc}"
        if temporal_path.exists():
            try:
                model = joblib.load(temporal_path)
                model_features = list(getattr(model, "feature_names_in_", []))
                if model_features and model_features != self.TEMPORAL_FEATURES:
                    raise ValueError(f"Temporal model feature mismatch: {model_features}")
                self.temporal_model = model
            except Exception as exc:
                self.load_errors["temporal_model"] = f"{type(exc).__name__}: {exc}"

    @property
    def ready(self):
        return self.static_model is not None or self.temporal_model is not None

    @staticmethod
    def _validate(reading: dict, name="reading"):
        required = ("voltage_v", "current_a", "panel_temp_c", "light_lux")
        values = {}
        for key in required:
            if key not in reading or reading[key] is None:
                raise ReadingError(f"{name}.{key} is required")
            try:
                value = float(reading[key])
            except (TypeError, ValueError):
                raise ReadingError(f"{name}.{key} must be numeric") from None
            if not math.isfinite(value):
                raise ReadingError(f"{name}.{key} must be finite")
            values[key] = value
        if values["voltage_v"] < 0 or values["current_a"] < 0 or values["light_lux"] < 0:
            raise ReadingError("Voltage, current and light intensity must be non-negative")
        values["power_w"] = values["voltage_v"] * values["current_a"]
        values["log1p_light_lux"] = math.log1p(values["light_lux"])
        return values

    @staticmethod
    def _timestamp(value):
        if value is None:
            return None
        ts = pd.to_datetime(value, utc=True, errors="coerce")
        if pd.isna(ts):
            raise ReadingError("timestamp must be a valid ISO-8601 timestamp")
        return ts

    def health(self):
        return {
            "ready": self.ready,
            "static_anomaly_model_ready": self.static_model is not None,
            "temporal_anomaly_model_ready": self.temporal_model is not None,
            "load_errors": self.load_errors,
            "model_type": "IsolationForest",
            "model_scope": "statistical anomaly detection; not a fault classifier",
        }

    def predict(self, reading: dict, previous_reading: dict | None = None):
        current = self._validate(reading)
        static_prediction = None
        if self.static_model is not None:
            x = pd.DataFrame([[current[k] for k in self.STATIC_FEATURES]], columns=self.STATIC_FEATURES, dtype=float)
            pred = int(self.static_model.predict(x)[0])
            score = float(self.static_model.decision_function(x)[0])
            static_prediction = {"status": "anomaly" if pred == -1 else "normal", "prediction": pred, "decision_score": score}

        rule_flags = []
        if current["light_lux"] >= 1000 and current["current_a"] == 0:
            rule_flags.append("bright_zero_current")
        if current["light_lux"] >= 1000 and current["voltage_v"] < 0.1:
            rule_flags.append("bright_near_zero_voltage")

        temporal_result = {"status": "not_evaluated", "reason": "previous_reading_required"}
        if self.temporal_model is not None and previous_reading is not None:
            prev = self._validate(previous_reading, "previous_reading")
            now_ts = self._timestamp(reading.get("timestamp"))
            prev_ts = self._timestamp(previous_reading.get("timestamp"))
            if now_ts is None or prev_ts is None:
                temporal_result = {"status": "not_evaluated", "reason": "both_timestamps_required"}
            else:
                gap = float((now_ts - prev_ts).total_seconds())
                if gap <= 0:
                    raise ReadingError("timestamp must be later than previous_reading.timestamp")
                if gap > 30:
                    temporal_result = {"status": "not_evaluated", "reason": "sampling_gap_exceeds_30_seconds", "time_gap_seconds": gap}
                else:
                    deltas = [current[k] - prev[k] for k in
                              ("voltage_v", "current_a", "power_w", "panel_temp_c", "light_lux")]
                    values = [current[k] for k in self.STATIC_FEATURES] + deltas
                    x = pd.DataFrame([values], columns=self.TEMPORAL_FEATURES, dtype=float)
                    pred = int(self.temporal_model.predict(x)[0])
                    score = float(self.temporal_model.decision_function(x)[0])
                    temporal_result = {
                        "status": "anomaly" if pred == -1 else "normal",
                        "prediction": pred,
                        "decision_score": score,
                        "time_gap_seconds": gap,
                    }

        static_flag = static_prediction is not None and static_prediction["status"] == "anomaly"
        temporal_flag = temporal_result["status"] == "anomaly"
        rule_flag = bool(rule_flags)
        flagged = static_flag or temporal_flag or rule_flag
        category = (
            "ALL_THREE" if static_flag and temporal_flag and rule_flag else
            "STATIC_AND_TEMPORAL" if static_flag and temporal_flag else
            "RULE_AND_STATIC" if rule_flag and static_flag else
            "RULE_AND_TEMPORAL" if rule_flag and temporal_flag else
            "RULE_ONLY" if rule_flag else
            "STATIC_ML_ONLY" if static_flag else
            "TEMPORAL_ML_ONLY" if temporal_flag else
            "NORMAL"
        )
        return {
            "source": "physical_hardware_reading",
            "features": {k: float(current[k]) for k in self.STATIC_FEATURES},
            "detections": {
                "rule_based": {"flagged": rule_flag, "flags": rule_flags},
                "static_isolation_forest": static_prediction or {"status": "unavailable"},
                "temporal_isolation_forest": temporal_result,
                "hybrid": {"flagged": flagged, "category": category},
            },
            "interpretation": "An anomaly is a statistical or rule-based warning, not a confirmed panel fault. Check load state, wiring, sensor readings and operating conditions before diagnosis.",
        }
