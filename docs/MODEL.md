# Model

## Features (10)

| Feature | Meaning |
|---|---|
| `rain` | Rainfall today (mm, log scaled) |
| `rain_3d`, `rain_7d`, `rain_15d`, `rain_30d` | Rainfall total over the last 3, 7, 15, 30 days (log scaled) |
| `max_7d` | Heaviest day in the last 7 days (log scaled) |
| `anomaly_30d` | 30-day rainfall minus the normal for those days |
| `annual` | District's normal yearly rainfall |
| `sin`, `cos` | Time of year, so December 31 sits next to January 1 |

All features are scaled with a `StandardScaler` fitted on the training years.

## Network

`10 inputs → 32 (ReLU, dropout 0.3) → 16 (ReLU) → 1 (sigmoid)`

- **ReLU** keeps positive values and sets negative values to 0.
- **Sigmoid** turns the output into a score between 0 and 1.
- **Dropout** randomly switches off neurons during training to reduce overfitting.

## Training

| Setting | Value |
|---|---|
| Loss | `BCEWithLogitsLoss` with `pos_weight=5` (missed floods cost 5 times more) |
| Optimiser | AdamW, learning rate 0.001, weight decay 0.001 |
| Batch size | 256 |
| Epochs | Up to 80, with early stopping after 10 epochs without a better validation PR-AUC |

## Risk levels

- **High:** score at or above the cut-off with the best validation F1.
- **Medium:** score at or above the cut-off that catches about 70% of validation floods.
- **Low:** everything else.

The cut-offs are chosen on 2019 to 2020 only and saved in `models/mlp.joblib`.

## Explaining a score

For each feature group (recent rain, 15 to 30 day rain, time of year, district climate), the Prediction agent resets the group to its average and checks how much the score changes. Red bars raised the score and green bars lowered it.

## Comparison on the test years

| Model | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|
| Baseline (7-day rain alone) | 0.04 | 0.06 | 0.04 | 0.84 |
| Logistic Regression | 0.10 | 0.21 | 0.14 | 0.85 |
| Decision Tree | 0.06 | 0.33 | 0.10 | 0.77 |
| First MLP (scikit-learn) | 0.06 | 0.04 | 0.04 | 0.80 |
| **Final MLP (PyTorch)** | 0.10 | 0.08 | 0.09 | **0.854** |

The first four rows came from an earlier run with 5 features. They are shown to explain how the model design changed, since the project asks for an MLP.

## Why not accuracy?

Only about 0.6% of test days are floods, so always predicting "no flood" would be over 99% accurate. Recall, F1, ROC-AUC and PR-AUC are more honest here.