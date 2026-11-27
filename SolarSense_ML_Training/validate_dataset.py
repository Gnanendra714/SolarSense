from pathlib import Path
from solarsense_ml.validation import load_physical_dataset, validate_anomaly_baseline, CLASSES

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"datasets"/"solarsense_labelled_training.csv"

def main():
    print("SOLARSENSE ML DATA READINESS")
    try:
        df=load_physical_dataset(DATA, require_labels=False)
        print(f"Physical rows: {len(df)}")
        print(f"Independent sessions: {df.session_id.nunique()}")
        if "label" in df:
            print("Labels:",df.label.value_counts(dropna=False).to_dict())
        try:
            validate_anomaly_baseline(df)
            print("Anomaly baseline: READY")
        except ValueError as e:
            print("Anomaly baseline: NOT READY -",e)
        try:
            labelled=load_physical_dataset(DATA, require_labels=True)
            counts=labelled.label.value_counts()
            print("Classifier labels:",counts.to_dict())
            absent=CLASSES-set(counts.index)
            if absent: print("Classifier: NOT READY - missing classes:",sorted(absent))
            else: print("Classifier: needs at least 10 rows and 2 sessions per class.")
        except ValueError as e:
            print("Classifier: NOT READY -",e)
    except Exception as e:
        print("Dataset validation failed:",e)
        return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
