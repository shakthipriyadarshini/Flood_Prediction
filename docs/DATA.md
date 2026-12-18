# Data

## Files used for the model

| File | What it holds | Use |
|---|---|---|
| `daily-rainfall-data-district-level.csv` | Daily rainfall by district, 2009 to July 2024 | Features |
| `India_Flood_Inventory_v3.csv` | Flood events with start and end dates and district codes | Flood labels |

Add the download links for both files here before sharing the repo.

Other files were downloaded (population and density from the 2011 Census, flooded area, flood impact, DFSI) but they are **not** used in the final model.

The raw rainfall file is 266 MB, so it is not stored in this repo.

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