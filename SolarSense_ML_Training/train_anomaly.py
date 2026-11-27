from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
from sklearn.ensemble import IsolationForest
from solarsense_ml.validation import load_physical_dataset, validate_anomaly_baseline
from solarsense_ml.schema import FEATURE_NAMES

def main():
    ap=argparse.ArgumentParser(description="Train an unsupervised SolarSense baseline from verified normal physical readings.")
    ap.add_argument("--data", default="datasets/solarsense_labelled_training.csv")
    ap.add_argument("--output", default="models")
    ap.add_argument("--min-rows", type=int, default=100)
    ap.add_argument("--min-sessions", type=int, default=3)
    args=ap.parse_args()
    root=Path(__file__).resolve().parent
    data=Path(args.data); data=data if data.is_absolute() else root/data
    out=Path(args.output); out=out if out.is_absolute() else root/out
    out.mkdir(parents=True, exist_ok=True)
    df=load_physical_dataset(data, require_labels=False)
    validate_anomaly_baseline(df, args.min_rows, args.min_sessions)
    if "label" in df and set(df.label.dropna().astype(str).str.lower()) != {"normal"}:
        raise ValueError("Only verified normal baseline rows may be used for the normal-only anomaly model.")
    model=IsolationForest(n_estimators=300, contamination="auto", random_state=42)
    model.fit(df[FEATURE_NAMES])
    joblib.dump(model, out/"anomaly_model.joblib")
    metadata={
        "model_version":"anomaly-1.0", "feature_names":FEATURE_NAMES,
        "training_source":"physical_hardware_only", "baseline_label":"verified_normal",
        "training_rows":int(len(df)), "training_sessions":int(df.session_id.nunique()),
        "algorithm":"IsolationForest",
        "warning":"Anomaly score is a statistical deviation indicator, not a diagnosis of a specific fault."
    }
    (out/"anomaly_metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    print(json.dumps({"status":"TRAINING_COMPLETE","model":str(out/"anomaly_model.joblib"),"rows":len(df),"sessions":df.session_id.nunique()},indent=2))
if __name__=="__main__": main()
