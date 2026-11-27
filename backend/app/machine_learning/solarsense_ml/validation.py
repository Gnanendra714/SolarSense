from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED = ["timestamp", "session_id", "source", "voltage_v", "current_a",
            "panel_temp_c", "light_lux", "label"]
NUMERIC = ["voltage_v", "current_a", "panel_temp_c", "light_lux"]
CLASSES = {"normal", "partial_shading", "dust_accumulation", "electrical_fault"}

def load_physical_dataset(path: str | Path, require_labels: bool = True) -> pd.DataFrame:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df.copy()
    df["source"] = df["source"].astype("string").str.strip().str.lower()
    sources = set(df["source"].dropna().tolist())
    if sources != {"hardware"}:
        raise ValueError(
            "Physical hardware data only: source must be 'hardware' for every row. "
            f"Found: {sorted(sources)}. Simulated and legacy data are not accepted."
        )
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df["session_id"] = df["session_id"].astype("string").str.strip()
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["timestamp", "session_id"] + NUMERIC)
    if df.empty:
        raise ValueError("No valid physical rows remain.")
    if (df["session_id"] == "").any():
        raise ValueError("session_id cannot be empty.")
    if (df[["voltage_v", "current_a", "light_lux"]] < 0).any().any():
        raise ValueError("Voltage, current and light intensity must be non-negative.")
    if not np.isfinite(df[NUMERIC].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite numeric values found.")
    df["power_w"] = df["voltage_v"] * df["current_a"]
    if require_labels:
        df["label"] = df["label"].astype("string").str.strip().str.lower()
        df = df.dropna(subset=["label"])
        unknown = set(df["label"].unique()) - CLASSES
        if unknown:
            raise ValueError(f"Unsupported labels: {sorted(unknown)}")
        if df.empty:
            raise ValueError("No labelled rows found.")
    return df.sort_values("timestamp").reset_index(drop=True)

def validate_anomaly_baseline(df: pd.DataFrame, min_rows: int = 100, min_sessions: int = 3):
    if len(df) < min_rows:
        raise ValueError(f"Anomaly baseline requires at least {min_rows} physical readings; found {len(df)}.")
    sessions = df["session_id"].nunique()
    if sessions < min_sessions:
        raise ValueError(f"Anomaly baseline requires at least {min_sessions} independent sessions; found {sessions}.")
    labels = set(df["label"].dropna().astype(str).str.lower()) if "label" in df else set()
    if labels and labels != {"normal"}:
        raise ValueError("Anomaly baseline must contain only readings verified as normal.")
