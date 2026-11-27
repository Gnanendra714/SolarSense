
from pathlib import Path

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "datasets" / "solarsense_prepared.csv"
OUTPUT_FILE = ROOT / "datasets" / "solarsense_temporal_validation.csv"

FEATURES = [
    "voltage_v",
    "current_a",
    "power_w",
    "panel_temp_c",
    "log1p_light_lux",
]

CONTAMINATION = 0.03
TRAIN_RATIO = 0.80


def main():
    df = pd.read_csv(DATA_FILE)

    # Parse timestamps and preserve chronological order.
    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce", utc=True
    )

    df = df.dropna(subset=["timestamp"]).sort_values(
        "timestamp"
    ).reset_index(drop=True)

    # Convert model features to numeric.
    for feature in FEATURES:
        df[feature] = pd.to_numeric(
            df[feature], errors="coerce"
        )

    # Keep only records with complete model features.
    df = df.dropna(subset=FEATURES).reset_index(drop=True)

    split_index = int(len(df) * TRAIN_RATIO)

    train = df.iloc[:split_index].copy()
    test = df.iloc[split_index:].copy()

    if len(train) < 20 or len(test) < 1:
        raise ValueError("Insufficient data for temporal validation.")

    # Train exclusively on the earlier readings.
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("isolation_forest", IsolationForest(
            n_estimators=200,
            contamination=CONTAMINATION,
            random_state=42
        ))
    ])

    model.fit(train[FEATURES])

    # Evaluate on unseen later readings.
    test["anomaly_prediction"] = model.predict(test[FEATURES])
    test["anomaly_score"] = model.decision_function(test[FEATURES])

    test["anomaly_prediction"] = test[
        "anomaly_prediction"
    ].map({
        1: "normal",
        -1: "anomaly"
    })

    anomaly_count = (
        test["anomaly_prediction"] == "anomaly"
    ).sum()

    normal_count = (
        test["anomaly_prediction"] == "normal"
    ).sum()

    test.to_csv(OUTPUT_FILE, index=False)

    print("\n--- SolarSense Temporal Validation ---")
    print(f"Total valid readings: {len(df)}")
    print(f"Training readings: {len(train)}")
    print(f"Testing readings: {len(test)}")

    print("\nTraining period:")
    print(train["timestamp"].min(), "to", train["timestamp"].max())

    print("\nTesting period:")
    print(test["timestamp"].min(), "to", test["timestamp"].max())

    print("\nUnseen test predictions:")
    print(f"Normal readings: {normal_count}")
    print(f"Anomalous readings: {anomaly_count}")
    print(f"Test anomaly percentage: {anomaly_count / len(test) * 100:.2f}%")

    print("\nAnomalous test readings:")
    print(
        test[test["anomaly_prediction"] == "anomaly"][
            [
                "timestamp",
                "voltage_v",
                "current_a",
                "power_w",
                "panel_temp_c",
                "light_lux",
                "anomaly_score"
            ]
        ].to_string(index=False)
    )

    print(f"\nResults saved to:\n{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
