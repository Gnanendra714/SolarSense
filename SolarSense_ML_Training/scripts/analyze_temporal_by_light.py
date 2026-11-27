
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "datasets"

hybrid = pd.read_csv(
    DATA / "solarsense_hybrid_detection_results.csv"
)

features = pd.read_csv(
    DATA / "solarsense_temporal_features.csv"
)

hybrid["timestamp"] = pd.to_datetime(
    hybrid["timestamp"], format="mixed", utc=True
)

features["timestamp"] = pd.to_datetime(
    features["timestamp"], format="mixed", utc=True
)

# Add temporal change features to hybrid results
df = hybrid.merge(
    features[
        ["timestamp", "power_w_change", "light_lux_change"]
    ],
    on="timestamp",
    how="left"
)

df["temporal_flagged"] = (
    df["temporal_flagged"].astype(bool)
)

anomalies = df[df["temporal_flagged"]].copy()

print("\n--- Temporal Anomalies by Illumination ---")

summary = anomalies.groupby("illumination_group").agg(
    readings=("timestamp", "count"),
    avg_power=("power_w", "mean"),
    avg_light=("light_lux", "mean"),
    avg_power_change=("power_w_change", "mean"),
    avg_light_change=("light_lux_change", "mean")
).round(4)

print(summary.to_string())

print("\n--- Individual Temporal Anomalies ---")

columns = [
    "timestamp",
    "voltage_v",
    "current_a",
    "power_w",
    "light_lux",
    "power_w_change",
    "light_lux_change"
]

print(
    anomalies[columns].to_string(index=False)
)

output = DATA / "solarsense_temporal_light_analysis.csv"
anomalies.to_csv(output, index=False)

print("\nTotal temporal anomalies:", len(anomalies))
print("Saved:", output)
