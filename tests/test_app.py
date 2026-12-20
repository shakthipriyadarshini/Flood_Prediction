"""Tests for the agents and API. No internet needed."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import agents
import main

client = TestClient(main.app)


def fake_weather(last_day, mm):
    days = [last_day - timedelta(days=i) for i in range(30, -1, -1)]
    return {"dates": days, "rain": [mm] * 31}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Use made-up rain and leave the real history database untouched."""
    monkeypatch.setattr(main.coordinator.monitor, "run",
                        lambda district, day=None: fake_weather(day or date(2022, 8, 5), 10))
    monkeypatch.setattr(main, "db", lambda sql, args=(): [])


def test_monitoring_reads_rainfall(monkeypatch):
    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {"daily": {"time": ["2022-08-05"], "precipitation_sum": [12.5]}}

    monkeypatch.setattr(agents.requests, "get", lambda *a, **k: Reply())
    result = agents.MonitoringAgent().run("Kodagu")
    assert result == {"dates": [date(2022, 8, 5)], "rain": [12.5]}


@pytest.mark.parametrize("level", ["LOW", "MEDIUM", "HIGH"])
def test_advisory_has_steps_and_helplines(level):
    result = agents.AdvisoryAgent().run(level)
    assert result["steps"] and result["helplines"]["Emergency"] == "112"


def test_wet_monsoon_scores_higher_than_dry_winter():
    predictor = main.coordinator.predictor
    wet = predictor.run("Kodagu", fake_weather(date(2022, 8, 5), 40))
    dry = predictor.run("Kodagu", fake_weather(date(2022, 1, 15), 0))
    assert 0 <= dry["score"] < wet["score"] <= 1


def test_missing_rain_values_are_filled():
    result = main.coordinator.predictor.run("Kodagu", fake_weather(date(2022, 8, 5), None))
    assert 0 <= result["score"] <= 1


def test_districts_endpoint():
    response = client.get("/districts")
    assert response.status_code == 200 and len(response.json()) == 30


def test_predict_endpoint():
    response = client.get("/predict/Kodagu?day=2022-08-05")
    assert response.status_code == 200
    assert response.json()["level"] in {"LOW", "MEDIUM", "HIGH"}


def test_unknown_district():
    assert client.get("/predict/Atlantis").status_code == 404


def test_bad_date():
    assert client.get("/predict/Kodagu?day=abc").status_code == 422


def test_rainfall_service_down(monkeypatch):
    def fail(*args, **kwargs):
        raise agents.requests.ConnectionError()

    monkeypatch.setattr(main.coordinator.monitor, "run", fail)
    assert client.get("/predict/Kodagu").status_code == 502


def test_predict_includes_rain_series():
    data = client.get("/predict/Kodagu?day=2022-08-05").json()
    assert len(data["rain_series"]) == 31


def test_overview_covers_all_districts():
    rows = client.get("/overview?day=2022-08-05").json()
    assert len(rows) == 30 and all(r["level"] for r in rows)

def test_flood_history_endpoint():
    data = client.get("/flood-history/Kodagu").json()
    assert data["district"] == "Kodagu"
    assert len(data["years"]) == len(data["flood_days"]) == 15


def test_flood_history_unknown_district():
    assert client.get("/flood-history/Atlantis").status_code == 404    