
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"

df = pd.read_csv(FILE)

df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce", utc=True
)

df = df.sort_values("timestamp").reset_index(drop=True)

df["is_anomaly"] = (
    df["anomaly_prediction"] == "anomaly"
)

# Start a new sequence if the timestamp gap exceeds 30 seconds
df["time_gap"] = df["timestamp"].diff().dt.total_seconds()

df["new_group"] = (
    (~df["is_anomaly"]) |
    (df["time_gap"] > 30) |
    (df["time_gap"].isna())
)

df["sequence_id"] = df["new_group"].cumsum()

sequences = (
    df[df["is_anomaly"]]
    .groupby("sequence_id")
    .agg(
        start_time=("timestamp", "min"),
        end_time=("timestamp", "max"),
        readings=("timestamp", "count"),
        avg_power=("power_w", "mean"),
        avg_current=("current_a", "mean"),
        avg_temperature=("panel_temp_c", "mean"),
        avg_light=("light_lux", "mean"),
    )
    .reset_index(drop=True)
)

sequences["duration_seconds"] = (
    sequences["end_time"] - sequences["start_time"]
).dt.total_seconds()

print("\n--- SolarSense Anomaly Sequences ---")
print(f"Total anomaly sequences: {len(sequences)}")

if not sequences.empty:
    print(sequences.round(3).to_string(index=False))

print("\n--- Sequence Summary ---")
if not sequences.empty:
    print("Single-reading sequences:",
          int((sequences["readings"] == 1).sum()))
    print("Multi-reading sequences:",
          int((sequences["readings"] > 1).sum()))

OUTPUT = ROOT / "datasets" / "solarsense_anomaly_sequences.csv"
sequences.to_csv(OUTPUT, index=False)

print(f"\nSaved sequence analysis to: {OUTPUT}")
