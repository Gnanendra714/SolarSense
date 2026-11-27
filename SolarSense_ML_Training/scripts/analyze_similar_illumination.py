
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FILE = BASE / "datasets" / "solarsense_prepared.csv"

df = pd.read_csv(FILE)

df["timestamp"] = pd.to_datetime(
    df["timestamp"], format="mixed", utc=True
)

df = df.sort_values("timestamp").reset_index(drop=True)

# Compare consecutive readings with similar illumination.
df["previous_light"] = df["light_lux"].shift(1)
df["previous_power"] = df["power_w"].shift(1)
df["previous_current"] = df["current_a"].shift(1)
df["previous_voltage"] = df["voltage_v"].shift(1)

df["light_difference"] = (
    df["light_lux"] - df["previous_light"]
).abs()

df["power_difference"] = (
    df["power_w"] - df["previous_power"]
).abs()

df["current_difference"] = (
    df["current_a"] - df["previous_current"]
).abs()

df["voltage_difference"] = (
    df["voltage_v"] - df["previous_voltage"]
).abs()

df["time_gap"] = (
    df["timestamp"].diff().dt.total_seconds()
)

# Similar light: within 5%, with a minimum tolerance of 100 lux.
tolerance = df["previous_light"].abs() * 0.05
tolerance = tolerance.clip(lower=100)

similar = df[
    (df["light_difference"] <= tolerance) &
    (df["time_gap"] <= 30)
].copy()

similar = similar.sort_values(
    "power_difference", ascending=False
)

print("\n--- Similar Illumination Analysis ---")
print("Comparable consecutive readings:", len(similar))

columns = [
    "timestamp",
    "previous_light",
    "light_lux",
    "previous_power",
    "power_w",
    "previous_current",
    "current_a",
    "voltage_v",
    "power_difference",
    "current_difference"
]

print("\nLargest power changes under similar illumination:")
print(similar[columns].head(20).to_string(index=False))

output = BASE / "datasets" / "solarsense_similar_illumination.csv"
similar.to_csv(output, index=False)

print("\nSaved:", output)
