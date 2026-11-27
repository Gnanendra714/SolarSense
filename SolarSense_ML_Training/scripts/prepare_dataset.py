
from pathlib import Path
import pandas as pd

# Locate project and dataset
ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "datasets" / "solarsense_historical_readings.csv"
OUTPUT_FILE = ROOT / "datasets" / "solarsense_prepared.csv"

REQUIRED_COLUMNS = [
    "timestamp",
    "source",
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux",
]

NUMERIC_COLUMNS = [
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "light_lux",
]


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    missing_columns = [
        col for col in REQUIRED_COLUMNS if col not in df.columns
    ]
    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    original_count = len(df)

    # Convert sensor columns to numeric without dropping rows
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Categorize illumination
    df["illumination_group"] = pd.cut(
        df["light_lux"],
        bins=[-float("inf"), 100, 1000, float("inf")],
        labels=["dark", "low_light", "daylight"],
        right=False,
    )

    # Data-quality flags
    df["missing_required_value"] = df[REQUIRED_COLUMNS].isna().any(axis=1)

    df["negative_sensor_value"] = (
        df[NUMERIC_COLUMNS] < 0
    ).any(axis=1)

    df["zero_current_bright"] = (
        (df["current_a"] == 0) & (df["light_lux"] >= 1000)
    )

    df["near_zero_voltage_bright"] = (
        (df["voltage_v"] < 0.1) & (df["light_lux"] >= 1000)
    )

    df["power_mismatch"] = (
        (df["power_w"] - df["voltage_v"] * df["current_a"]).abs()
        > 1e-6
    )

    # Useful model feature for the wide illumination range
    df["log1p_light_lux"] = (
        df["light_lux"].clip(lower=0).apply(lambda x: __import__("math").log1p(x))
    )

    # Preserve every row; do not label anomalies as confirmed faults
    df.to_csv(OUTPUT_FILE, index=False)

    print("\n--- SolarSense Dataset Preparation ---")
    print(f"Original rows: {original_count}")
    print(f"Prepared rows: {len(df)}")
    print(f"Rows retained: {len(df) == original_count}")

    print("\nIllumination groups:")
    print(df["illumination_group"].value_counts(dropna=False))

    print("\nData-quality flag counts:")
    flags = [
        "missing_required_value",
        "negative_sensor_value",
        "zero_current_bright",
        "near_zero_voltage_bright",
        "power_mismatch",
    ]
    for flag in flags:
        print(f"{flag}: {int(df[flag].sum())}")

    print(f"\nPrepared dataset saved to:\n{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
