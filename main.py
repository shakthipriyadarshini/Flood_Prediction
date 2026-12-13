import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Optional

import requests
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from agents import Coordinator, COORDS

BASE = Path(__file__).parent
KEYS = ("district", "date", "score", "level")


def db(sql, args=()):
    with closing(sqlite3.connect(BASE / "history.db")) as con, con:
        return con.execute(sql, args).fetchall()


db("CREATE TABLE IF NOT EXISTS history (district TEXT, date TEXT, score REAL, level TEXT)")

app = FastAPI(title="Karnataka Flood Resilience")
coordinator = Coordinator()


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
    db("INSERT INTO history VALUES (?,?,?,?)", [result[k] for k in KEYS])
    return result


@app.get("/history")
def get_history():
    rows = db("SELECT * FROM history ORDER BY rowid DESC LIMIT 50")
    return [dict(zip(KEYS, r)) for r in reversed(rows)]


# Keep this last so it does not hide the API routes above
app.mount("/", StaticFiles(directory=BASE / "static", html=True))