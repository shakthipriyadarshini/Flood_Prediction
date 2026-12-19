"""Monitoring, Prediction and Advisory agents, plus a small coordinator."""
from datetime import date, timedelta
import joblib
import numpy as np
import pandas as pd
import requests
import torch
import torch.nn as nn
from pathlib import Path
BASE = Path(__file__).parent

# Approximate district headquarters (latitude, longitude)
COORDS = {
    "Bagalkote": (16.18, 75.70), "Ballari": (15.14, 76.92), "Belagavi": (15.85, 74.50),
    "Bengaluru Rural": (13.29, 77.54), "Bengaluru Urban": (12.97, 77.59), "Bidar": (17.91, 77.52),
    "Chamarajanagara": (11.92, 76.94), "Chikkaballapura": (13.43, 77.73),
    "Chikkamagaluru": (13.32, 75.77), "Chitradurga": (14.23, 76.40),
    "Dakshina Kannada": (12.91, 74.86), "Davangere": (14.46, 75.92), "Dharwad": (15.46, 75.01),
    "Gadag": (15.43, 75.63), "Hassan": (13.01, 76.10), "Haveri": (14.79, 75.40),
    "Kalaburagi": (17.33, 76.83), "Kodagu": (12.42, 75.74), "Kolar": (13.14, 78.13),
    "Koppal": (15.35, 76.15), "Mandya": (12.52, 76.90), "Mysuru": (12.30, 76.64),
    "Raichur": (16.21, 77.36), "Ramanagara": (12.72, 77.28), "Shivamogga": (13.93, 75.57),
    "Tumakuru": (13.34, 77.10), "Udupi": (13.34, 74.75), "Uttara Kannada": (14.81, 74.13),
    "Vijayapura": (16.83, 75.71), "Yadgir": (16.77, 77.14),
}
NO_FLOOD_RECORDS = {"Bidar", "Uttara Kannada"}


class MonitoringAgent:
    """Gets the last 31 days of rainfall for a district from Open-Meteo."""

    def run(self, district, day=None):
        lat, lon = COORDS[district]
        params = {"latitude": lat, "longitude": lon,
                  "daily": "precipitation_sum", "timezone": "Asia/Kolkata"}
        if day is None:
            url = "https://api.open-meteo.com/v1/forecast"
            params.update(past_days=30, forecast_days=1)
        else:  # past date, useful for a demo
            url = "https://archive-api.open-meteo.com/v1/archive"
            params.update(start_date=(day - timedelta(days=30)).isoformat(),
                          end_date=day.isoformat())
        reply = requests.get(url, params=params, timeout=20)
        reply.raise_for_status()
        daily = reply.json()["daily"]
        return {"dates": [date.fromisoformat(d) for d in daily["time"]],
                "rain": daily["precipitation_sum"]}


class PredictionAgent:
    """Builds the same features used in training and runs the MLP."""

    GROUPS = {"Rain in the last week": ["rain", "rain_3d", "rain_7d", "max_7d"],
              "Rain over 15-30 days": ["rain_15d", "rain_30d", "anomaly_30d"],
              "Time of year": ["sin", "cos"],
              "District climate": ["annual"]}

    def __init__(self, model_path=BASE / "models" / "mlp.joblib",
                 districts_path=BASE / "data" / "districts.csv"):
        a = joblib.load(model_path)
        self.scaler, self.cols, self.clim = a["scaler"], a["features"], a["clim"]
        self.high, self.medium = a["high"], a["medium"]
        d = pd.read_csv(districts_path)
        self.codes = dict(zip(d.district_name, d.district_code))
        self.model = nn.Sequential(
            nn.Linear(len(self.cols), 32), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))
        self.model.load_state_dict(a["state"])
        self.model.eval()

    def _score(self, x):
        with torch.no_grad():
            return torch.sigmoid(self.model(torch.tensor(x, dtype=torch.float32))).item()

    def run(self, district, weather):
        clim = self.clim.loc[self.codes[district]]
        normal = [float(clim.get(d.timetuple().tm_yday, 0)) for d in weather["dates"]]
        rain = np.array([n if r is None else r for r, n in zip(weather["rain"], normal)], float)
        doy = weather["dates"][-1].timetuple().tm_yday

        f = {"rain": rain[-1], "max_7d": rain[-7:].max()}
        for n in (3, 7, 15, 30):
            f[f"rain_{n}d"] = rain[-n:].sum()
        rain_7d_mm = float(f["rain_7d"])
        f["anomaly_30d"] = f["rain_30d"] - sum(normal[-30:])
        f["annual"] = clim.sum()
        f["sin"], f["cos"] = np.sin(2 * np.pi * doy / 365), np.cos(2 * np.pi * doy / 365)
        for c in ["rain", "rain_3d", "rain_7d", "rain_15d", "rain_30d", "max_7d"]:
            f[c] = np.log1p(f[c])

        x = self.scaler.transform(pd.DataFrame([f])[self.cols])
        score = self._score(x)

        # Explanation: how much the score changes when a group is set to average
        factors = []
        for name, group in self.GROUPS.items():
            y = x.copy()
            for c in group:
                y[0, self.cols.index(c)] = 0
            factors.append({"factor": name, "effect": round(score - self._score(y), 3)})
        factors.sort(key=lambda k: abs(k["effect"]), reverse=True)

        level = "HIGH" if score >= self.high else "MEDIUM" if score >= self.medium else "LOW"
        return {"score": round(score, 3), "level": level,
                "rain_7d_mm": round(rain_7d_mm, 1), "factors": factors}


class AdvisoryAgent:
    """Turns a risk level into a message and safety steps."""

    ADVICE = {
        "LOW": ("No unusual flood signal.",
                ["Keep drains near your home clear.", "Check official forecasts in the monsoon."]),
        "MEDIUM": ("Conditions resemble some past flood days. Stay alert.",
                   ["Follow IMD and district updates.", "Charge your phone and pack documents.",
                    "Avoid river banks and low crossings."]),
        "HIGH": ("Strong flood signal. Check official warnings now.",
                 ["Move valuables and documents higher.", "Be ready to move to higher ground.",
                  "Never walk or drive through flood water.", "Follow instructions from officials."]),
    }

    def run(self, level):
        message, steps = self.ADVICE[level]
        return {"message": message, "steps": steps,
                "helplines": {"Emergency": "112", "District control room": "1077"}}


class Coordinator:
    """Calls the three agents in order."""

    def __init__(self,model_path="models/mlp.joblib", districts_path="data/districts.csv"):
        self.monitor = MonitoringAgent()
        self.predictor = PredictionAgent()
        self.advisor = AdvisoryAgent()

    def run(self, district, day=None):
        weather = self.monitor.run(district, day)
        result = self.predictor.run(district, weather)
        result.update(self.advisor.run(result["level"]))
        result.update(district=district, date=weather["dates"][-1].isoformat(),
                      tested=district not in NO_FLOOD_RECORDS,
                      disclaimer="Educational decision support, not an emergency warning system.")
        result["rain_series"] = [{"date": d.isoformat(), "mm": r}
                                 for d, r in zip(weather["dates"], weather["rain"])]
        
        return result
