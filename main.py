import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from agents import Coordinator, COORDS, NO_FLOOD_RECORDS

BASE = Path(__file__).parent
KEYS = ("district", "date", "score", "level")


def db(sql, args=()):
    with closing(sqlite3.connect(BASE / "history.db")) as con, con:
        return con.execute(sql, args).fetchall()


db("CREATE TABLE IF NOT EXISTS history (district TEXT, date TEXT, score REAL, level TEXT)")

# Recorded flood days per district and year (built in the notebook from the India Flood Inventory)
HISTORY_FILE = BASE / "data" / "flood_history.csv"
FLOOD_HISTORY = (pd.read_csv(HISTORY_FILE) if HISTORY_FILE.exists()
                 else pd.DataFrame(columns=["district_name", "year", "flood_days"]))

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


@app.get("/flood-history/{district}")
def flood_history(district: str):
    if district not in COORDS:
        raise HTTPException(404, "Unknown district")
    rows = FLOOD_HISTORY[FLOOD_HISTORY.district_name == district].sort_values("year")
    return {"district": district,
            "source": "India Flood Inventory v3, recorded flood days, 2009 to Sep 2023",
            "years": rows.year.astype(int).tolist(),
            "flood_days": rows.flood_days.astype(int).tolist()}


@app.get("/history")
def get_history():
    rows = db("SELECT * FROM history ORDER BY rowid DESC LIMIT 50")
    return [dict(zip(KEYS, r)) for r in reversed(rows)]


# Keep this last so it does not hide the API routes above
app.mount("/", StaticFiles(directory=BASE / "static", html=True))