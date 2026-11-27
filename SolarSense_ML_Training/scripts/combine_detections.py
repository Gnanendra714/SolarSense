
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

ML_FILE = ROOT / "datasets" / "solarsense_anomaly_results.csv"
RULE_FILE = ROOT / "datasets" / "solarsense_rule_results.csv"
OUTPUT = ROOT / "datasets" / "solarsense_combined_results.csv"

ml = pd.read_csv(ML_FILE)
rules = pd.read_csv(RULE_FILE)

# Match records using timestamps.
df = ml.merge(
    rules[["timestamp", "rule_flag"]],
    on="timestamp",
    how="inner",
    validate="one_to_one"
)

# Use the actual ML prediction column.
df["ml_flag"] = (
    df["anomaly_prediction"]
    .astype(str)
    .str.strip()
    .str.lower()
    .eq("anomaly")
)

df["detection_category"] = "NORMAL_BOTH"

df.loc[
    df["ml_flag"] & df["rule_flag"],
    "detection_category"
] = "BOTH_DETECTORS"

df.loc[
    df["ml_flag"] & ~df["rule_flag"],
    "detection_category"
] = "ML_ONLY"

df.loc[
    ~df["ml_flag"] & df["rule_flag"],
    "detection_category"
] = "RULE_ONLY"

print("\n--- SolarSense Combined Detection Results ---")
print("Total matched readings:", len(df))

print("\nDetection summary:")
print(
    df["detection_category"]
    .value_counts()
    .to_string()
)

print("\nFlagged readings:")
print(
    df[df["detection_category"] != "NORMAL_BOTH"][
        [
            "timestamp",
            "voltage_v",
            "current_a",
            "power_w",
            "light_lux",
            "anomaly_prediction",
            "rule_flag",
            "detection_category"
        ]
    ].to_string(index=False)
)

df.to_csv(OUTPUT, index=False)

print("\nCombined results saved to:", OUTPUT)
