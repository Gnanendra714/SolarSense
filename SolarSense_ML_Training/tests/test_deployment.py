from pathlib import Path
import pytest
from solarsense_ml.service import SolarSenseMLService, ReadingError

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

@pytest.fixture(scope="module")
def service():
    return SolarSenseMLService(MODELS)

def sample(ts="2026-11-27T10:00:00+05:30", v=8.85, i=0.25, lux=12000):
    return {"timestamp": ts, "voltage_v": v, "current_a": i,
            "panel_temp_c": 30.2, "light_lux": lux}

def test_bundled_models_load(service):
    assert service.ready
    health = service.health()
    assert health["static_anomaly_model_ready"]
    assert health["temporal_anomaly_model_ready"]

def test_static_prediction_returns_hybrid_contract(service):
    result = service.predict(sample())
    assert result["source"] == "physical_hardware_reading"
    assert "hybrid" in result["detections"]
    assert result["detections"]["temporal_isolation_forest"]["status"] == "not_evaluated"

def test_temporal_prediction_with_previous_reading(service):
    previous = sample("2026-11-27T09:59:50+05:30")
    current = sample("2026-11-27T10:00:00+05:30", v=8.7, i=0.2, lux=11800)
    result = service.predict(current, previous)
    assert result["detections"]["temporal_isolation_forest"]["status"] in {"normal", "anomaly"}

def test_long_gap_skips_temporal_model(service):
    previous = sample("2026-11-27T09:59:00+05:30")
    result = service.predict(sample("2026-11-27T10:00:00+05:30"), previous)
    assert result["detections"]["temporal_isolation_forest"]["reason"] == "sampling_gap_exceeds_30_seconds"

def test_invalid_reading_rejected(service):
    with pytest.raises(ReadingError):
        service.predict({"voltage_v": -1, "current_a": 0, "panel_temp_c": 30, "light_lux": 100})
