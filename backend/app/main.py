from fastapi import FastAPI
from .database import engine, Base
from .routes import telemetry, rules, alerts

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Telematics Alert Engine")

# Include routers
app.include_router(telemetry.router)
app.include_router(rules.router)
app.include_router(alerts.router)


@app.get("/")
def root():
    return {"message": "Telematics Alert Engine API"}


@app.get("/health")
def health():
    return {"status": "healthy"}