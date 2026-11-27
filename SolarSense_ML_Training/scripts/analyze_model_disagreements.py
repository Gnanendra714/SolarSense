
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

COMPARISON = BASE_DIR / "datasets" / "solarsense_model_comparison.csv"
TEMPORAL = BASE_DIR / "datasets" / "solarsense_temporal_features.csv"

OUTPUT = BASE_DIR / "datasets" / "solarsense_model_disagreement_analysis.csv"

comparison = pd.read_csv(COMPARISON)
readings = pd.read_csv(TEMPORAL)

comparison["timestamp"] = pd.to_datetime(
    comparison["timestamp"], format="mixed", utc=True
)

readings["timestamp"] = pd.to_datetime(
    readings["timestamp"], format="mixed", utc=True
)

# Select events where models disagree
disagreements = comparison[
    comparison["comparison_result"].isin(
        ["ORIGINAL_ONLY", "TEMPORAL_ONLY"]
    )
]

analysis = disagreements.merge(
    readings,
    on="timestamp",
    how="left"
)

columns = [
    "timestamp",
    "comparison_result",
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux",
    "voltage_v_change",
    "current_a_change",
    "power_w_change",
    "data_gap_category"
]

print("\n--- Model Disagreement Analysis ---")
print("Total disagreement events:", len(analysis))

print("\nDisagreement summary:")
print(analysis["comparison_result"].value_counts().to_string())

print("\nSensor readings:")
print(
    analysis[columns]
    .sort_values("timestamp")
    .to_string(index=False)
)

analysis.to_csv(OUTPUT, index=False)

print("\nSaved:", OUTPUT)
