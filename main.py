from datetime import date
from typing import Optional
import requests
from fastapi import FastAPI, HTTPException
from agents import Coordinator, COORDS

app = FastAPI(title="Karnataka Flood Resilience")
coordinator = Coordinator()
history = []


@app.get("/districts")
def districts():
    return [{"name": n, "lat": a, "lon": b} for n, (a, b) in COORDS.items()]


@app.get("/predict/{district}")
def predict(district: str, day: Optional[date] = None):
    if district not in COORDS or district not in coordinator.predictor.codes:
        raise HTTPException(404, "Unknown district")
    try:
        result = coordinator.run(district, day)
    except requests.RequestException:
        raise HTTPException(502, "Could not get rainfall data")
    history.append({k: result[k] for k in ("district", "date", "score", "level")})
    return result


@app.get("/history")
def get_history():
    return history[-50:]


# Keep this last so it does not hide the API routes above
from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
