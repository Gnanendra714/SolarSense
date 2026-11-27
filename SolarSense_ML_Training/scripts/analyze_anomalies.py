
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"

df = pd.read_csv(FILE)

anomalies = df[df["anomaly_prediction"] == "anomaly"].copy()
normal = df[df["anomaly_prediction"] == "normal"].copy()

print("\n--- Anomaly Investigation ---")

print("\n1. Anomalies with zero current:")
print(
    anomalies[
        anomalies["current_a"] == 0
    ][[
        "timestamp", "voltage_v", "current_a",
        "power_w", "light_lux"
    ]].to_string(index=False)
)

print("\n2. Anomalies with high power:")
print(
    anomalies[
        anomalies["power_w"] > 2.0
    ][[
        "timestamp", "voltage_v", "current_a",
        "power_w", "panel_temp_c", "light_lux"
    ]].to_string(index=False)
)

print("\n3. Sensor statistics by illumination group:")

stats = df.groupby(
    ["illumination_group", "anomaly_prediction"],
    observed=False
)[[
    "voltage_v", "current_a", "power_w",
    "panel_temp_c", "light_lux"
]].mean().round(3)

print(stats.to_string())

print("\n4. Anomaly score range:")
print(anomalies["anomaly_score"].describe().round(5))

print("\n5. Total normal readings:", len(normal))
print("Total anomaly readings:", len(anomalies))
