
import pandas as pd
from pathlib import Path

# File paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "datasets" / "solarsense_prepared.csv"
OUTPUT_FILE = BASE_DIR / "datasets" / "solarsense_temporal_features.csv"

print("\n--- SolarSense Temporal Feature Engineering ---")

# Load historical hardware readings
df = pd.read_csv(INPUT_FILE)

# Parse timestamps and arrange readings chronologically
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
df = df.sort_values("timestamp").reset_index(drop=True)

sensor_columns = [
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux"
]

# Calculate time between consecutive readings
df["time_gap_seconds"] = df["timestamp"].diff().dt.total_seconds()

# Identify data-collection interruptions
df["data_gap_flag"] = df["time_gap_seconds"] > 30

# Classify gap duration
def classify_gap(seconds):
    if pd.isna(seconds):
        return "first_reading"
    if seconds <= 30:
        return "normal"
    if seconds <= 60:
        return "short_gap"
    if seconds <= 300:
        return "medium_gap"
    if seconds <= 1800:
        return "long_gap"
    if seconds <= 86400:
        return "very_long_gap"
    return "extended_interruption"

df["data_gap_category"] = df["time_gap_seconds"].apply(classify_gap)

# Generate temporal features
for column in sensor_columns:
    change_column = f"{column}_change"
    rate_column = f"{column}_rate"

    df[change_column] = df[column].diff()

    df[rate_column] = (
        df[change_column] / df["time_gap_seconds"]
    )

    # Do not calculate changes across interruptions
    invalid_interval = (
        df["time_gap_seconds"].isna()
        | (df["time_gap_seconds"] > 30)
    )

    df.loc[invalid_interval, [change_column, rate_column]] = pd.NA

# Save the complete dataset
df.to_csv(OUTPUT_FILE, index=False)

# Display results
print("Total readings:", len(df))
print("Temporal features created:", len(sensor_columns) * 2)

print("\nData gap classification:")
print(df["data_gap_category"].value_counts().to_string())

print("\nTotal interruptions:", int(df["data_gap_flag"].sum()))

print("\nFeature preview:")
preview_columns = [
    "timestamp",
    "power_w",
    "power_w_change",
    "power_w_rate",
    "time_gap_seconds",
    "data_gap_flag",
    "data_gap_category"
]

print(df[preview_columns].head(15).to_string(index=False))

print("\nSaved to:", OUTPUT_FILE)
