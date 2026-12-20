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

## Training on the IMD grid (did not help)

To use the larger IMD dataset, the same MLP was trained on rainfall from the grid cell nearest each district headquarters, with the same features, loss and split. Three seeds each; the decision was made on validation (2019 to 2020), and test scores are shown only for reporting.

| Version | Training years | Training rows | Mean validation PR-AUC | Test ROC-AUC | Test PR-AUC |
|---|---|---|---|---|---|
| **Current model (district file)** | 2009 to 2018 | 101,041 (861 flood days) | **0.134** | **0.854** | **0.055** |
| Grid, first trial | 2009 to 2018 | 101,853 | 0.062 | 0.843 | 0.037 |
| Grid, longer history | 1990 to 2018 | 295,266 | 0.071 | 0.822 | 0.033 |

Test results for the longer-history version: High level precision 0.06, recall 0.11; Medium and above precision 0.02, recall 0.44.

**Possible reasons (not proven):**
- One grid cell per district is a weaker stand-in for the whole district than the district rainfall file.
- Older flood records may be less complete or less accurate, so more years added noise.

The original model was kept. A better grid approach (averaging cells over each district's area using district boundaries) is future work.

## Adding grid features to the current ones (did not help)

Instead of replacing the district rainfall, three features from the 3 by 3 block of IMD cells around each district headquarters were added to the existing 10: the heaviest cell today, the heaviest cell's 7-day total and the block's average 7-day total. The idea came from the error analysis, where local heavy rain was often missed.

Both feature sets were trained with the same 3 seeds and compared on validation years (2019 to 2020) only.

| Features | Validation PR-AUC (3 seeds) | Mean | Validation ROC-AUC |
|---|---|---|---|
| Current 10 features | 0.152, 0.130, 0.121 | **0.134** | 0.892 |
| 10 plus 3 grid features | 0.149, 0.104, 0.136 | 0.129 | 0.895 |

The new features won on only 1 of 3 seeds and were not clearly better, so the original model was kept.

## Adding river discharge (validation gain, no clear test gain)

The error analysis showed many floods with little local rain, so three river features were added to the existing 10: today's simulated river discharge (log), discharge relative to the district's normal (median from training years only) and the 3-day change in discharge. Data: Open-Meteo Flood API (simulated discharge), all 30 districts, 2008 to 2023.

**Validation (2019 to 2020), 3 seeds:**

| Features | PR-AUC per seed | Mean | Wins |
|---|---|---|---|
| Current 10 | 0.152, 0.130, 0.121 | 0.134 | n/a |
| 10 plus 3 river features | 0.197, 0.194, 0.213 | **0.201** | 3 of 3 |

The 13-feature MLP was then trained (best epochs 10, 16 and 10; 20, 26 and 20 epochs run) and scored **once** on the test years (2021 to Sep 2023):

| Model | ROC-AUC | PR-AUC | High: precision / recall | Medium and above: precision / recall |
|---|---|---|---|---|
| Current model | **0.854** | 0.055 | 0.10 / 0.08 (13 floods caught, 122 false alarms) | 0.02 / 0.68 (110 caught, 4,354 false alarms) |
| River model | 0.850 | **0.061** | 0.21 / 0.04 (7 caught, 26 false alarms) | 0.03 / 0.59 (95 caught, 3,161 false alarms) |

**Reading the result:** the clear validation gain did not carry over to the test years. ROC-AUC is slightly lower and PR-AUC slightly higher, which is within noise for 162 test flood days. The river model gives about 27% fewer false alarms at Medium but also catches fewer floods.

**Possible reasons (not proven):** the validation years hold only 86 flood days from a few events, including the large 2019 river floods that river flow suits well, while the test years contain different flood types. Discharge is also simulated flow at one point near each district headquarters, and the app would use the live version of the same product.

**Decision:** the app keeps the simpler current model. The river version is kept on the `river-features` branch. Measured river-gauge data and reservoir release records are future work.