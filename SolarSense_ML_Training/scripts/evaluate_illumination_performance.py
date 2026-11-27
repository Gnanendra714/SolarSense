
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"

df = pd.read_csv(FILE)

df["anomaly_flag"] = (
    df["anomaly_prediction"].str.lower() == "anomaly"
)

summary = (
    df.groupby("illumination_group", observed=False)
    .agg(
        total_readings=("anomaly_flag", "size"),
        anomalies=("anomaly_flag", "sum"),
        average_voltage=("voltage_v", "mean"),
        average_current=("current_a", "mean"),
        average_power=("power_w", "mean"),
        average_light=("light_lux", "mean"),
    )
)

summary["normal_readings"] = (
    summary["total_readings"] - summary["anomalies"]
)

summary["anomaly_percentage"] = (
    summary["anomalies"] /
    summary["total_readings"] * 100
)

print("\n--- SolarSense Illumination-Based Evaluation ---")
print(summary.round(3).to_string())

print("\n--- Daylight Anomalies ---")

daylight_anomalies = df[
    (df["illumination_group"] == "daylight") &
    (df["anomaly_flag"])
]

print(
    daylight_anomalies[
        [
            "timestamp",
            "voltage_v",
            "current_a",
            "power_w",
            "panel_temp_c",
            "light_lux",
            "anomaly_score",
        ]
    ].to_string(index=False)
)
