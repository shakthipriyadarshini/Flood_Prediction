# API

The backend is FastAPI. Interactive docs are at `/docs` while the server runs.

| Endpoint | Description |
|---|---|
| `GET /districts` | All districts with latitude and longitude |
| `GET /predict/{district}` | Risk for a district. Optional `?day=YYYY-MM-DD` for a past date |
| `GET /flood-history/{district}` | Recorded flood days per year for a district (from `data/flood_history.csv`) |
| `GET /history` | The last 50 checks, saved in SQLite (`history.db`) |

## Example

`GET /predict/Kodagu?day=2022-08-05`

```json
{
  "score": 0.296,
  "level": "MEDIUM",
  "rain_7d_mm": 120.4,
  "factors": [{"factor": "Rain in the last week", "effect": 0.21}],
  "message": "Conditions resemble some past flood days. Stay alert.",
  "steps": ["Follow IMD and district updates."],
  "helplines": {"Emergency": "112", "District control room": "1077"},
  "district": "Kodagu",
  "date": "2022-08-05",
  "tested": true,
  "disclaimer": "Educational decision support, not an emergency warning system."
}
```

The values above are only an illustration of the format.

## Errors

| Code | Meaning |
|---|---|
| 404 | Unknown district |
| 422 | Bad date format |
| 502 | Rainfall service could not be reached |