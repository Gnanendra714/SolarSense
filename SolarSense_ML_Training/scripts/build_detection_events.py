
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT = BASE_DIR / "datasets" / "solarsense_model_comparison.csv"
READINGS = BASE_DIR / "datasets" / "solarsense_temporal_features.csv"

OUTPUT = BASE_DIR / "datasets" / "solarsense_detection_events.csv"

df = pd.read_csv(INPUT)
sensor_data = pd.read_csv(READINGS)

df["timestamp"] = pd.to_datetime(
    df["timestamp"], format="mixed", utc=True
)
sensor_data["timestamp"] = pd.to_datetime(
    sensor_data["timestamp"], format="mixed", utc=True
)

df = df.merge(
    sensor_data[
        ["timestamp", "voltage_v", "current_a", "power_w",
         "panel_temp_c", "light_lux", "data_gap_category"]
    ],
    on="timestamp",
    how="left"
)

df["is_anomaly"] = (
    (df["original_flag"] == -1) |
    (df["temporal_flag"] == -1)
)

df = df.sort_values("timestamp").reset_index(drop=True)

# Group anomalous readings into events.
# A new event starts after a gap greater than 30 seconds
# or when a normal reading occurs.
df["time_gap"] = df["timestamp"].diff().dt.total_seconds()

df["new_event"] = (
    df["is_anomaly"] &
    (
        ~df["is_anomaly"].shift(fill_value=False) |
        (df["time_gap"] > 30)
    )
)

df["event_id"] = df["new_event"].cumsum()
anomalies = df[df["is_anomaly"]].copy()

events = anomalies.groupby("event_id").agg(
    start_time=("timestamp", "min"),
    end_time=("timestamp", "max"),
    readings=("timestamp", "count"),
    original_detections=("original_flag", lambda x: int((x == -1).sum())),
    temporal_detections=("temporal_flag", lambda x: int((x == -1).sum())),
    min_voltage=("voltage_v", "min"),
    max_voltage=("voltage_v", "max"),
    avg_current=("current_a", "mean"),
    avg_power=("power_w", "mean"),
    max_power=("power_w", "max"),
    avg_temperature=("panel_temp_c", "mean"),
    avg_light=("light_lux", "mean")
).reset_index(drop=True)

events["duration_seconds"] = (
    events["end_time"] - events["start_time"]
).dt.total_seconds()

events.to_csv(OUTPUT, index=False)

print("\n--- SolarSense Detection Event Analysis ---")
print("Total anomalous readings:", len(anomalies))
print("Total detected events:", len(events))
print("\nEvent summary:")
print(events.to_string(index=False))
print("\nSaved:", OUTPUT)
