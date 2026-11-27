import numpy as np
import pandas as pd
import pytest
from solarsense_ml.schema import reading_to_features, ReadingValidationError
from solarsense_ml.validation import load_physical_dataset, validate_anomaly_baseline

def test_feature_vector_and_power():
    x=reading_to_features({"voltage_v":9,"current_a":0.5,"panel_temp_c":31,"light_lux":1000})
    assert x.shape==(1,5)
    assert x[0,4]==pytest.approx(4.5)

def test_reject_missing_and_negative():
    with pytest.raises(ReadingValidationError):
        reading_to_features({"voltage_v":9,"current_a":0.5,"panel_temp_c":31})
    with pytest.raises(ReadingValidationError):
        reading_to_features({"voltage_v":9,"current_a":-0.1,"panel_temp_c":31,"light_lux":100})

def test_simulated_data_rejected(tmp_path):
    p=tmp_path/"data.csv"
    pd.DataFrame([{"timestamp":"2026-01-01T00:00:00Z","session_id":"s1","source":"simulated",
      "voltage_v":9,"current_a":0.2,"panel_temp_c":30,"light_lux":100,"label":"normal"}]).to_csv(p,index=False)
    with pytest.raises(ValueError,match="Physical hardware data only"):
        load_physical_dataset(p,False)

def test_anomaly_minimum_data_guard():
    df=pd.DataFrame({"session_id":["s1"]*10,"label":["normal"]*10})
    with pytest.raises(ValueError,match="at least 100"):
        validate_anomaly_baseline(df)
