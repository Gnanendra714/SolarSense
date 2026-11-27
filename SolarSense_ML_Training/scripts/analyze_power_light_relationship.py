
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

FILE = BASE / "datasets" / "solarsense_temporal_features.csv"

df = pd.read_csv(FILE)

columns = [
    "light_lux_change",
    "power_w_change",
    "voltage_v_change",
    "current_a_change"
]

df[columns] = df[columns].apply(
    pd.to_numeric, errors="coerce"
)

valid = df.dropna(subset=columns).copy()

print("\n--- Power and Illumination Relationship ---")

print(
    valid[columns].corr().round(4).to_string()
)

print("\n--- Large Illumination Changes ---")

valid["absolute_light_change"] = (
    valid["light_lux_change"].abs()
)

valid["absolute_power_change"] = (
    valid["power_w_change"].abs()
)

large_changes = valid[
    valid["absolute_light_change"] >= 5000
].sort_values(
    "absolute_light_change",
    ascending=False
)

print(
    large_changes[
        [
            "timestamp",
            "light_lux_change",
            "power_w_change",
            "voltage_v_change",
            "current_a_change"
        ]
    ].head(20).to_string(index=False)
)

print("\nTotal valid consecutive readings:", len(valid))
print("Large illumination changes:", len(large_changes))
