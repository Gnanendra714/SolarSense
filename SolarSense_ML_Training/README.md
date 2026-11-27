# SolarSense ML — deployment package

This package contains the **existing trained SolarSense anomaly models** and a small inference API for the Raspberry Pi 4 / FastAPI backend.

## Included implementation

- Static Isolation Forest: `models/solarsense_anomaly_model.joblib`
- Temporal Isolation Forest: `models/solarsense_temporal_model.joblib`
- Rule checks for bright zero-current and bright near-zero-voltage readings
- Hybrid result combining rule, static ML and temporal ML signals
- FastAPI endpoints:
  - `GET /api/v1/ml/health`
  - `POST /api/v1/ml/predict`
- Original hardware dataset and analysis outputs
- Training and analysis scripts, tests, Dockerfile

## Important model limitations

The two bundled models were trained on the supplied 741 hardware readings, using Isolation Forest with a configured contamination of 3%. The anomaly predictions are **not ground-truth fault labels**, and the package does not claim accuracy, precision, recall, or confirmed fault diagnosis. The historical dataset has no verified fault labels.

The temporal model needs a previous reading and both timestamps. It only evaluates a temporal transition when the time gap is greater than zero and at most 30 seconds. If no previous reading is supplied, the temporal detector reports `not_evaluated`. A missing temporal prediction is not equivalent to normal.

The rule `bright_zero_current` is a warning only: zero current can be normal if the panel is unloaded or disconnected. Verify the load and wiring before treating it as a fault.

**Model compatibility:** the bundled joblib files were serialized with scikit-learn 1.5.2. The requirements pin that version. Do not upgrade scikit-learn without retraining/exporting and retesting the models. Use Python 3.11 on Raspberry Pi OS 64-bit for the simplest compatible install.

## Option A — run the inference API on Raspberry Pi 4

Copy and unzip this project on the Pi, then:

```bash
cd SolarSense_ML_Training
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -q
uvicorn api:app --host 0.0.0.0 --port 8000
```

Check health:

```bash
curl http://127.0.0.1:8000/api/v1/ml/health
```

Swagger UI: `http://<PI-IP>:8000/docs`

## Prediction request

`POST /api/v1/ml/predict`

```json
{
  "reading": {
    "timestamp": "2026-11-27T10:00:10+05:30",
    "voltage_v": 8.85,
    "current_a": 0.25,
    "panel_temp_c": 30.2,
    "light_lux": 12000
  },
  "previous_reading": {
    "timestamp": "2026-11-27T10:00:00+05:30",
    "voltage_v": 8.84,
    "current_a": 0.249,
    "panel_temp_c": 30.1,
    "light_lux": 11900
  }
}
```

`previous_reading` is optional. Supply the immediately preceding valid hardware reading to enable temporal detection. Persist or retain that previous reading in the calling device agent/backend; this API is stateless and does not maintain device history itself.

The response contains `detections.rule_based`, `detections.static_isolation_forest`, `detections.temporal_isolation_forest`, and `detections.hybrid`. A model anomaly is a statistical deviation, not a named fault diagnosis.

## Option B — mount the router in the existing FastAPI backend

Copy these items into your backend as one package, for example:

```text
backend/
  ml_training_bridge/
    backend_router.py
    solarsense_ml/
    models/
      solarsense_anomaly_model.joblib
      solarsense_temporal_model.joblib
```

Change the router import to the package path and mount it once in your existing FastAPI app:

```python
from ml_training_bridge.backend_router import router as ml_router
app.include_router(ml_router)
```

Install the compatible requirements in the backend environment. Do not create duplicate `/api/v1/ml/*` endpoints if they already exist. Keep the model files alongside the service package at `ml_training_bridge/models/`.

## Docker

```bash
docker build -t solarsense-ml .
docker run --rm -p 8000:8000 solarsense-ml
```

## Retraining

The existing scripts are retained for reproducibility. From the project root:

```bash
python scripts/prepare_dataset.py
python scripts/train_model.py
python scripts/create_temporal_features.py
python scripts/train_temporal_model.py
```

Retraining on the same 741 rows does not create independent validation. Collect additional physical readings across multiple days, loads and illumination conditions. Label controlled tests independently before claiming fault-detection performance.

## What this ZIP does not do automatically

- It does not change your deployed Render backend.
- It does not modify your Vercel frontend.
- It does not write predictions to PostgreSQL or create alerts.
- It does not automatically obtain previous readings; the caller must supply one for temporal inference.
- It does not diagnose dust, shading, degradation or electrical faults as named classes.

Deployment is complete only after the target Pi/backend environment installs the pinned dependencies, passes tests, and successfully returns predictions using live sensor readings.
