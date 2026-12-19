import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Optional
from concurrent.futures import ThreadPoolExecutor
from agents import Coordinator, COORDS, NO_FLOOD_RECORDS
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
    return [{"name": n, "lat": a, "lon": b, "tested": n not in NO_FLOOD_RECORDS}
            for n, (a, b) in COORDS.items()]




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

@app.get("/overview")
def overview(day: Optional[date] = None):
    def one(name):
        try:
            r = coordinator.run(name, day)
            return {"district": name, "level": r["level"], "score": r["score"],
                    "rain_7d_mm": r["rain_7d_mm"]}
        except requests.RequestException:
            return {"district": name, "level": None}

    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(one, COORDS))


# Keep this last so it does not hide the API routes above
app.mount("/", StaticFiles(directory=BASE / "static", html=True))