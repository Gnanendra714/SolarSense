
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"
OUTPUT_FILE = ROOT / "datasets" / "solarsense_sequence_context.csv"

df = pd.read_csv(DATA_FILE)

df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce", utc=True
)

df = df.sort_values("timestamp").reset_index(drop=True)

anomaly_indices = df.index[
    df["anomaly_prediction"] == "anomaly"
].tolist()

context_indices = set()

for index in anomaly_indices:
    for offset in range(-2, 3):
        candidate = index + offset
        if 0 <= candidate < len(df):
            context_indices.add(candidate)

context = df.loc[sorted(context_indices)].copy()

context["record_type"] = context[
    "anomaly_prediction"
].map({
    "anomaly": "ANOMALY",
    "normal": "NORMAL"
})

columns = [
    "timestamp",
    "record_type",
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux",
]

print("\n--- Anomaly Sequence Context ---")
print(context[columns].to_string(index=False))

context.to_csv(OUTPUT_FILE, index=False)

print(f"\nContext saved to: {OUTPUT_FILE}")
