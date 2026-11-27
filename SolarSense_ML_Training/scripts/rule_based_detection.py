
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "datasets" / "solarsense_prepared.csv"
OUTPUT = ROOT / "datasets" / "solarsense_rule_results.csv"

df = pd.read_csv(INPUT)

# Flag zero current under bright illumination.
df["bright_zero_current"] = (
    (df["light_lux"] >= 1000) &
    (df["current_a"] == 0)
)

# Flag near-zero voltage under bright illumination.
df["bright_near_zero_voltage"] = (
    (df["light_lux"] >= 1000) &
    (df["voltage_v"] < 0.1)
)

# Check mathematical consistency of power.
df["power_inconsistency"] = (
    (df["power_w"] - df["voltage_v"] * df["current_a"]).abs()
    > 1e-6
)

# Create a transparent investigation flag.
df["rule_flag"] = (
    df["bright_zero_current"] |
    df["bright_near_zero_voltage"] |
    df["power_inconsistency"]
)

print("\n--- SolarSense Rule-Based Detection ---")
print("Total readings:", len(df))
print("Bright zero-current:", int(df["bright_zero_current"].sum()))
print("Bright near-zero voltage:", int(df["bright_near_zero_voltage"].sum()))
print("Power inconsistencies:", int(df["power_inconsistency"].sum()))
print("Total flagged readings:", int(df["rule_flag"].sum()))

print("\nFlagged readings:")
print(
    df[df["rule_flag"]][[
        "timestamp",
        "voltage_v",
        "current_a",
        "power_w",
        "light_lux",
        "rule_flag"
    ]].to_string(index=False)
)

df.to_csv(OUTPUT, index=False)

print("\nSaved to:", OUTPUT)
