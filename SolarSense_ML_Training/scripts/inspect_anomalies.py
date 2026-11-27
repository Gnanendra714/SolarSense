
from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "datasets" / "solarsense_prepared.csv"
MODEL_FILE = ROOT / "models" / "solarsense_anomaly_model.joblib"
OUTPUT_FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"

df = pd.read_csv(DATA_FILE)
artifact = joblib.load(MODEL_FILE)

model = artifact["model"]
features = artifact["features"]

X = df[features].apply(pd.to_numeric, errors="coerce")
valid = X.notna().all(axis=1)

df["anomaly_prediction"] = "not_evaluated"
df["anomaly_score"] = float("nan")

df.loc[valid, "anomaly_prediction"] = [
    "anomaly" if p == -1 else "normal"
    for p in model.predict(X.loc[valid])
]

df.loc[valid, "anomaly_score"] = model.decision_function(X.loc[valid])

anomalies = df[df["anomaly_prediction"] == "anomaly"].copy()

df.to_csv(OUTPUT_FILE, index=False)

print("\n--- SolarSense Anomaly Inspection ---")
print(f"Total readings: {len(df)}")
print(f"Anomalies: {len(anomalies)}")

columns = [
    "timestamp",
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux",
    "illumination_group",
    "anomaly_score",
]

print("\nDetected unusual readings:")
print(anomalies[columns].to_string(index=False))

print(f"\nFull results saved to: {OUTPUT_FILE}")
