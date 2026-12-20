# Karnataka District Flood Risk

District-wise flood risk (Low, Medium or High) for Karnataka, predicted by an MLP neural network from recent rainfall and shown on an interactive dashboard with safety advice.

> **Educational project. This is not an official warning system.** Always follow IMD and district authorities.

![Dashboard](docs/dashboard.png)

## What it does

1. You pick a district (or click it on the map) and optionally a past date.
2. The app fetches the last 31 days of rainfall for that district.
3. An MLP turns the rainfall pattern into a flood **risk score** (0 to 1), which is grouped into Low, Medium or High.
4. The dashboard shows the level, what pushed the score up or down, safety steps and helplines.

## How it works

```mermaid
flowchart LR
  A[Dashboard] --> B[FastAPI] --> C[Coordinator]
  C --> D[Monitoring agent<br>Open-Meteo rainfall]
  D --> E[Prediction agent<br>MLP risk score]
  E --> F[Advisory agent<br>advice and helplines]
  B --> G[(SQLite history)]
```

| Agent | Job |
|---|---|
| Monitoring | Gets 31 days of daily rainfall for the district from Open-Meteo |
| Prediction | Builds the features and runs the MLP; explains the score by switching feature groups off |
| Advisory | Returns a message, safety steps and helplines for the risk level |
| Coordinator | Calls the three agents in order |

The agents are plain Python classes, not LLMs. More detail is in [docs/MODEL.md](docs/MODEL.md).

## Results

Trained on 2009 to 2018, tuned on 2019 to 2020 and tested on unseen data from 2021 to September 2023 (162 flood days out of 28,084).

| Setting | Precision | Recall | F1 |
|---|---|---|---|
| High risk and above | 0.10 | 0.08 | 0.09 |
| Medium risk and above | 0.02 | 0.68 | 0.05 |

ROC-AUC **0.854**, PR-AUC **0.055** (random guessing would give about 0.006).

In simple words: the model ranks risky days well, and "Medium or above" catches about two thirds of flood days, but most alerts are false alarms because flood days are rare (about 0.6%).

## Data

About **1.67 GB** in total, kept in Google Drive and not in this repo:
- District daily rainfall (266 MB) and the India Flood Inventory, used for the model.
- IMD 0.25 degree gridded rainfall, 1970 to 2024 (about 1.4 GB), used to cross-check the district data (mean weekly correlation 0.90), for long-term rainfall analysis, and in modelling experiments (training on the grid, and adding grid features) that did not beat the current model.
- Simulated river discharge for all 30 districts (Open-Meteo Flood API, 2008 to 2023), tested as extra model features. It improved validation scores but gave no clear gain on the test years, so the app keeps the current model. The work is on the `river-features` branch.

Download the grid with `python scripts/download_imd.py`. Details are in [docs/DATA.md](docs/DATA.md).

## Run it

Requires Python 3.12 or similar and an internet connection (rainfall, map and charts).

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000. The API test page is at http://localhost:8000/docs.

Tip: to see a non-zero result, use a monsoon date, for example Kodagu on 2022-08-05.

## Tests

```bash
pip install pytest httpx
python -m pytest -v
```

The tests use made-up rainfall, so they need no internet. They check the agents, the API responses and error cases, and that a wet monsoon day scores higher than a dry winter day.

## Project structure

```
flood_project/
├── agents.py          # Monitoring, Prediction, Advisory agents and Coordinator
├── main.py            # FastAPI app and SQLite history
├── static/index.html  # Dashboard (Leaflet map and Chart.js)
├── models/mlp.joblib  # Trained MLP, scaler, thresholds and climatology
├── data/districts.csv # District names and codes
├── notebooks/         # Data cleaning and training notebook
├── scripts/           # Data download script
├── tests/             # pytest tests
└── docs/              # Data, model and API documentation
```

## Limitations

- **Incomplete flood labels.** A "0" means "no recorded flood", not "no flood". Uttara Kannada and Bidar have no usable flood records, so results for them are untested.
- **Many false alerts** at the Medium level, because floods are rare.
- **Rainfall source differs.** The model was trained on one rainfall dataset but uses Open-Meteo for live data.
- **Rainfall only.** Terrain, rivers, soil and drainage are not used.
- **Not a probability.** The score ranks risk and is not a calibrated chance of flooding.
- **District level only.** It cannot say which street or village will flood.

## Future work

Better dated flood records from district reports, river discharge data, a probability calibration step and a district history view.

## Credits

The multi-agent layout was inspired by [riya-1408/AI-Flood-Resilience-Network](https://github.com/riya-1408/AI-Flood-Resilience-Network). The data, features, model and code here are separate and written for this project.

Author: Shakthi Priyadarshini R