
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "datasets" / "solarsense_temporal_features.csv"
MODEL_FILE = BASE_DIR / "models" / "solarsense_temporal_model.joblib"
OUTPUT_FILE = BASE_DIR / "datasets" / "solarsense_temporal_predictions.csv"

print("\n--- SolarSense Temporal Anomaly Model ---")

df = pd.read_csv(INPUT_FILE)

sensor_features = [
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "log1p_light_lux"
]

temporal_features = [
    "voltage_v_change",
    "current_a_change",
    "power_w_change",
    "panel_temp_c_change",
    "light_lux_change"
]

features = sensor_features + temporal_features

# Retain only rows with complete model features
model_data = df.dropna(subset=features).copy()

X = model_data[features]

print("Original readings:", len(df))
print("Valid consecutive readings:", len(model_data))
print("Features used:", len(features))

# Build model pipeline
model = Pipeline([
    ("scaler", StandardScaler()),
    ("isolation_forest", IsolationForest(
        n_estimators=200,
        contamination=0.03,
        random_state=42
    ))
])

# Train model
model.fit(X)

# Generate predictions
model_data["anomaly_prediction"] = model.predict(X)
model_data["anomaly_score"] = model.decision_function(X)

model_data["anomaly_label"] = model_data[
    "anomaly_prediction"
].map({
    1: "normal",
    -1: "anomaly"
})

# Save model and predictions
MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(model, MODEL_FILE)
model_data.to_csv(OUTPUT_FILE, index=False)

print("\nTraining completed.")
print("Normal readings:", int((model_data["anomaly_prediction"] == 1).sum()))
print("Anomalous readings:", int((model_data["anomaly_prediction"] == -1).sum()))

print("\nModel saved:", MODEL_FILE)
print("Predictions saved:", OUTPUT_FILE)
