from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             ConfusionMatrixDisplay, f1_score, precision_score, recall_score)
from sklearn.model_selection import GroupShuffleSplit
from solarsense_ml.validation import load_physical_dataset, CLASSES
from solarsense_ml.schema import FEATURE_NAMES

def main():
    ap = argparse.ArgumentParser(description="Train SolarSense supervised fault classifier using labelled physical readings.")
    ap.add_argument("--data", default="datasets/solarsense_labelled_training.csv")
    ap.add_argument("--output", default="models")
    ap.add_argument("--test-size", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    root = Path(__file__).resolve().parent
    data = Path(args.data); data = data if data.is_absolute() else root/data
    out = Path(args.output); out = out if out.is_absolute() else root/out
    out.mkdir(parents=True, exist_ok=True)

    df = load_physical_dataset(data, require_labels=True)
    counts = df.label.value_counts()
    missing = CLASSES - set(counts.index)
    if missing:
        raise ValueError(f"All four fault classes are required. Missing: {sorted(missing)}")
    if counts.min() < 10:
        raise ValueError("Collect at least 10 labelled samples per class before training.")
    for label in CLASSES:
        n = df.loc[df.label == label, "session_id"].nunique()
        if n < 2:
            raise ValueError(f"Class {label!r} needs at least 2 independent physical sessions; found {n}.")

    X, y, groups = df[FEATURE_NAMES], df["label"], df["session_id"].astype(str)
    splitter = GroupShuffleSplit(n_splits=200, test_size=args.test_size, random_state=args.seed)
    split = None
    for train_idx, test_idx in splitter.split(X, y, groups):
        if set(y.iloc[train_idx]) == CLASSES and set(y.iloc[test_idx]) == CLASSES:
            split = (train_idx, test_idx); break
    if split is None:
        raise ValueError("Unable to create session-independent train/test sets containing every class. Collect more sessions.")
    train_idx, test_idx = split
    model = RandomForestClassifier(
        n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
        random_state=args.seed, n_jobs=-1
    )
    model.fit(X.iloc[train_idx], y.iloc[train_idx])
    pred = model.predict(X.iloc[test_idx])
    labels = sorted(CLASSES)
    metrics = {
        "dataset_rows": int(len(df)), "train_rows": int(len(train_idx)), "test_rows": int(len(test_idx)),
        "split_method": "grouped_by_session",
        "test_sessions": sorted(set(groups.iloc[test_idx])),
        "accuracy": float(accuracy_score(y.iloc[test_idx], pred)),
        "macro_precision": float(precision_score(y.iloc[test_idx], pred, labels=labels, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y.iloc[test_idx], pred, labels=labels, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y.iloc[test_idx], pred, labels=labels, average="macro", zero_division=0)),
        "classification_report": classification_report(y.iloc[test_idx], pred, labels=labels, output_dict=True, zero_division=0),
        "class_counts": {str(k): int(v) for k,v in counts.items()},
        "feature_importance": {k: float(v) for k,v in zip(FEATURE_NAMES, model.feature_importances_)},
        "warning": "Evaluation only represents the supplied labelled physical sessions; it is not a guarantee of field accuracy."
    }
    joblib.dump(model, out/"classifier.joblib")
    (out/"classifier_metadata.json").write_text(json.dumps({
        "model_version":"classifier-1.0", "feature_names":FEATURE_NAMES,
        "classes":labels, "training_source":"physical_hardware_only",
        "split_method":"grouped_by_session"
    }, indent=2), encoding="utf-8")
    (out/"classifier_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    cm = confusion_matrix(y.iloc[test_idx], pred, labels=labels)
    disp = ConfusionMatrixDisplay(cm, display_labels=labels)
    fig, ax = plt.subplots(figsize=(8,6)); disp.plot(ax=ax, xticks_rotation=25, colorbar=False)
    fig.tight_layout(); fig.savefig(out/"classifier_confusion_matrix.png", dpi=160); plt.close(fig)
    print(json.dumps({"status":"TRAINING_COMPLETE", "metrics":{k:metrics[k] for k in ["accuracy","macro_f1","split_method"]}, "output":str(out)}, indent=2))

if __name__ == "__main__": main()
