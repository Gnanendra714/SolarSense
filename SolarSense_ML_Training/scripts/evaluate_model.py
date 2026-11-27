
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"

df = pd.read_csv(FILE)

print("\n--- Anomaly Distribution by Illumination ---")

summary = df.groupby(
    "illumination_group",
    observed=False
).agg(
    total_readings=("anomaly_prediction", "count"),
    anomalies=("anomaly_prediction", lambda x: (x == "anomaly").sum()),
    normal=("anomaly_prediction", lambda x: (x == "normal").sum()),
)

summary["anomaly_percentage"] = (
    summary["anomalies"] / summary["total_readings"] * 100
).round(2)

print(summary.to_string())

print("\n--- Average Sensor Values: Normal vs Anomaly ---")

comparison = df.groupby("anomaly_prediction")[
    ["voltage_v", "current_a", "power_w", "panel_temp_c", "light_lux"]
].mean().round(3)

print(comparison.to_string())

print("\n--- Anomaly Counts by Date ---")

df["date"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
).dt.date

print(
    df[df["anomaly_prediction"] == "anomaly"]
    .groupby("date")
    .size()
    .to_string()
)
