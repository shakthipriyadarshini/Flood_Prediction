# Karnataka District Flood Risk

An MLP-based flood risk dashboard with Monitoring, Prediction and Advisory agents.

## Run
pip install -r requirements.txt
uvicorn main:app --reload
Open http://localhost:8000

## Results (test: 2021 to Sep 2023)
ROC-AUC 0.854, PR-AUC 0.055.
Medium or above catches 68% of flood days, with many false alerts.

## Limitations
Flood records are incomplete. Live rainfall (Open-Meteo) differs from the
training source. Educational use only, not an official warning system.

## Reference
Structure inspired by github.com/riya-1408/AI-Flood-Resilience-Network