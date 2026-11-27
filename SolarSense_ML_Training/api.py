from fastapi import FastAPI
from backend_router import router

app = FastAPI(title="SolarSense ML Inference API", version="1.0.0")
app.include_router(router)

@app.get("/")
def root():
    return {"service": "SolarSense ML", "docs": "/docs", "health": "/api/v1/ml/health"}
