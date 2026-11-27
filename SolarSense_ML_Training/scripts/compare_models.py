
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

ORIGINAL = BASE_DIR / "datasets" / "solarsense_anomaly_results.csv"
TEMPORAL = BASE_DIR / "datasets" / "solarsense_temporal_predictions.csv"
OUTPUT = BASE_DIR / "datasets" / "solarsense_model_comparison.csv"

original = pd.read_csv(ORIGINAL)
temporal = pd.read_csv(TEMPORAL)

# Normalize timestamps to UTC before comparison
original["timestamp"] = pd.to_datetime(
    original["timestamp"], format="mixed", utc=True
)

temporal["timestamp"] = pd.to_datetime(
    temporal["timestamp"], format="mixed", utc=True
)

# Convert both prediction formats to consistent labels
original["original_flag"] = (
    original["anomaly_prediction"].map({
        "normal": 1,
        "anomaly": -1
    })
)

temporal["temporal_flag"] = temporal["anomaly_prediction"].astype(int)

# Merge predictions by actual timestamp
comparison = original[
    ["timestamp", "original_flag"]
].merge(
    temporal[["timestamp", "temporal_flag"]],
    on="timestamp",
    how="left"
)

def classify(row):
    if pd.isna(row["temporal_flag"]):
        return "NOT_EVALUATED_TEMPORAL"

    if row["original_flag"] == -1 and row["temporal_flag"] == -1:
        return "BOTH_MODELS"

    if row["original_flag"] == -1:
        return "ORIGINAL_ONLY"

    if row["temporal_flag"] == -1:
        return "TEMPORAL_ONLY"

    return "NORMAL_BOTH"

comparison["comparison_result"] = comparison.apply(
    classify, axis=1
)

print("\n--- SolarSense Model Comparison ---")

print("\nComparison summary:")
print(
    comparison["comparison_result"]
    .value_counts()
    .to_string()
)

print("\nAnomaly counts:")
print("Original model:", int((comparison["original_flag"] == -1).sum()))
print("Temporal model:", int((comparison["temporal_flag"] == -1).sum()))

for category in ["BOTH_MODELS", "ORIGINAL_ONLY", "TEMPORAL_ONLY"]:
    print(f"\n{category}:")
    print(
        comparison.loc[
            comparison["comparison_result"] == category,
            ["timestamp"]
        ].to_string(index=False)
    )

comparison.to_csv(OUTPUT, index=False)

print("\nSaved:", OUTPUT)
