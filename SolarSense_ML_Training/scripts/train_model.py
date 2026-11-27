
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "datasets" / "solarsense_prepared.csv"
MODEL_FILE = ROOT / "models" / "solarsense_anomaly_model.joblib"

FEATURES = [
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "log1p_light_lux",
]

def main():
    df = pd.read_csv(DATA_FILE)

    # Use complete numeric sensor records for training
    training_data = df[FEATURES].apply(
        pd.to_numeric, errors="coerce"
    ).dropna()

    if len(training_data) < 20:
        raise ValueError("Not enough valid readings to train the model.")

    # Isolation Forest learns patterns without requiring fault labels
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("isolation_forest", IsolationForest(
            n_estimators=200,
            contamination=0.03,
            random_state=42
        ))
    ])

    model.fit(training_data)

    # Predict anomalies on the training dataset
    predictions = model.predict(training_data)
    anomaly_count = int((predictions == -1).sum())
    normal_count = int((predictions == 1).sum())

    # Save trained model and metadata
    artifact = {
        "model": model,
        "features": FEATURES,
        "training_rows": len(training_data),
        "contamination": 0.03,
    }

    joblib.dump(artifact, MODEL_FILE)

    print("\n--- SolarSense ML Training Results ---")
    print(f"Training readings: {len(training_data)}")
    print(f"Normal patterns: {normal_count}")
    print(f"Anomalous patterns: {anomaly_count}")
    print(f"Anomaly percentage: {anomaly_count / len(training_data) * 100:.2f}%")
    print(f"\nModel saved to: {MODEL_FILE}")

if __name__ == "__main__":
    main()
