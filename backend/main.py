from app.machine_learning.inference.api import router as ml_router

app.include_router(ml_router)