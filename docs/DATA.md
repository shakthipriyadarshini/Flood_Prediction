# Data

## Files used for the model

| File | What it holds | Use |
|---|---|---|
| `daily-rainfall-data-district-level.csv` | Daily rainfall by district, 2009 to July 2024 | Features |
| `India_Flood_Inventory_v3.csv` | Flood events with start and end dates and district codes | Flood labels |

Add the download links for both files here before sharing the repo.

Other files were downloaded (population and density from the 2011 Census, flooded area, flood impact, DFSI) but they are **not** used in the final model.

The raw rainfall file is 266 MB, so it is not stored in this repo. Together with the IMD grid below, the project's data totals about 1.67 GB, kept in Google Drive.

## Cleaning steps

1. Kept only Karnataka (state code 29): 30 districts.
2. Used the `actual` rainfall column. The `rfs` column was about four times too low compared with normal rainfall.
3. Filled missing rainfall with the district's average for that day of the year (2009 to 2018).
4. Matched flood events to districts using district codes, plus district names for Karnataka events whose codes were missing.
5. **Fixed swapped day and month in some dates.** For example, "10 Jan to 31 Oct" was really "1 to 31 Oct". Before the fix, one year had 7,151 flood district-days.
6. Events longer than 15 days were too vague to label day by day, so those days were left out of training.
7. Stopped at 30 September 2023, the month of the last recorded event.
8. Dropped Bidar and Uttara Kannada from training because they had no usable flood labels.

## Label meaning

A day is labelled **1** if the district was inside a recorded flood event, otherwise **0**. Because the inventory is incomplete, some 0 days may really have been floods.

## Split by time

| Set | Period | Purpose |
|---|---|---|
| Train | 2009 to 2018 | Learn |
| Validation | 2019 to 2020 | Early stopping and thresholds |
| Test | 2021 to Sep 2023 | Final score, run once |

## IMD gridded rainfall (cross-check, analysis and a training experiment)

| Item | Detail |
|---|---|
| Source | IMD Pune, 0.25 degree daily gridded rainfall over India, one file per year |
| Used here | 1970 to 2024 (55 years), 135 by 129 grid points over India |
| Size | About 1.4 GB (about 25 MB per year), stored in Google Drive, not in this repo |
| Download | `python scripts/download_imd.py --start 1970 --end 2024 --out data/imd_grid` |

### Cross-check against the district rainfall file

For each district, the grid cell nearest its headquarters was compared with the district rainfall file over 5,521 overlapping days (2009 to 2024).

- Mean weekly correlation: **0.90** (range 0.72 to 0.95). Daily correlations were lower (0.61 to 0.92).
- Lowest weekly: Belagavi 0.72, Mysuru 0.80, Mandya 0.82. A single grid cell can differ from the whole district, especially in hilly areas.
- The two sources may share underlying station data, so this shows consistency, not fully independent proof.
- Results: `docs/grid_crosscheck.csv`.

### Long-term rainfall findings (Karnataka region, approximate box)

- July is the wettest month (about 245 mm), then August, June and September. June to October brings most of the year's rain.
- Yearly rainfall ranges from about 790 mm to about 1,400 mm, with multi-year wet and dry spells and no steady trend.
- The area averaged is a rough rectangle, so it includes small parts of neighbouring states.
- Charts: `docs/figs/6_monthly_long.png` and `docs/figs/7_annual_long.png`.

### Training on the grid (did not help)

The MLP was retrained on rainfall taken from the grid. Recorded flood days per 5-year block were sparse for 1970 to 1989 (239, 27, 143, 138) and larger from 1990 (272, 858, 383, 816 for 1990 to 2009), so the longer trial used 1990 onwards. See `MODEL.md` for results. The original district-file model was kept. A later trial that added three grid-block features to the existing 10 also gave no gain (see `MODEL.md`).

## River discharge (Open-Meteo Flood API)

| Item | Detail |
|---|---|
| Source | Open-Meteo Flood API, simulated river discharge (GloFAS-based) |
| Used here | 30 districts, 1 Dec 2008 to 30 Sep 2023, one value per day at the point nearest each district headquarters |
| Download | `python scripts/download_river.py` (saves after each district and resumes) |
| File | `data/river_discharge.csv`, not committed to the repo |

The free API limits requests per hour and per day, and long date ranges count as several requests, so the first download stopped after 16 districts with a 429 error. The script waits and resumes, and the rest was finished later.

It was tested as extra model features. See `MODEL.md` for results.