
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "datasets"

rule_ml = pd.read_csv(DATA / "solarsense_combined_results.csv")
temporal = pd.read_csv(DATA / "solarsense_temporal_predictions.csv")

rule_ml["timestamp"] = pd.to_datetime(
    rule_ml["timestamp"], format="mixed", utc=True
)
temporal["timestamp"] = pd.to_datetime(
    temporal["timestamp"], format="mixed", utc=True
)

temporal["temporal_flag"] = pd.to_numeric(
    temporal["anomaly_prediction"], errors="coerce"
)

df = rule_ml.merge(
    temporal[["timestamp", "temporal_flag"]],
    on="timestamp",
    how="left"
)

df["rule_flag"] = df["rule_flag"].fillna(False).astype(bool)
df["ml_flag"] = df["ml_flag"].fillna(False).astype(bool)
df["temporal_flagged"] = df["temporal_flag"].eq(-1)

df["hybrid_flag"] = (
    df["rule_flag"] |
    df["ml_flag"] |
    df["temporal_flagged"]
)

def classify(row):
    if row["rule_flag"] and row["ml_flag"] and row["temporal_flagged"]:
        return "ALL_THREE"
    if row["rule_flag"] and row["ml_flag"]:
        return "RULE_AND_ML"
    if row["rule_flag"] and row["temporal_flagged"]:
        return "RULE_AND_TEMPORAL"
    if row["ml_flag"] and row["temporal_flagged"]:
        return "ML_AND_TEMPORAL"
    if row["rule_flag"]:
        return "RULE_ONLY"
    if row["ml_flag"]:
        return "ML_ONLY"
    if row["temporal_flagged"]:
        return "TEMPORAL_ONLY"
    return "NORMAL"

df["hybrid_category"] = df.apply(classify, axis=1)

output = DATA / "solarsense_hybrid_detection_results.csv"
df.to_csv(output, index=False)

print("\n--- SolarSense Hybrid Detection ---")
print("Total readings:", len(df))
print("Temporal predictions available:", df["temporal_flag"].notna().sum())
print("Temporal predictions missing:", df["temporal_flag"].isna().sum())
print("\nDetection categories:")
print(df["hybrid_category"].value_counts().to_string())
print("\nTotal hybrid flagged:", int(df["hybrid_flag"].sum()))
print("\nSaved:", output)
