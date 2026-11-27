# Deployment readiness status

Package validation performed in the build environment:
- Both bundled model artifacts load.
- Static and temporal inference unit tests pass.
- FastAPI `/api/v1/ml/health` returns HTTP 200.
- FastAPI `/api/v1/ml/predict` returns HTTP 200 for a sample request.

The build environment used a newer scikit-learn than the model serialization version and emitted compatibility warnings. `requirements.txt` pins scikit-learn 1.5.2, the serialization version recorded by the model artifacts. Install the pinned dependencies on the target device and rerun `pytest -q` there before live deployment.

This ZIP is deployable as a standalone inference API or mountable router. It is not automatically deployed to Render or Vercel and does not persist alerts/readings to PostgreSQL. Temporal inference requires the caller to pass the previous hardware reading and timestamp.
