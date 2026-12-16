<div align="center">

# CIFCT - Forecasting Great Britain's Carbon Intensity from the CIGBR Warehouse
### 17,568 Half-Hours of 2024, Six Horizons from 30 Minutes to 24 Hours, a Change Target, a Leak Check and the Official Forecast as Benchmark

<br/>

![Data](https://img.shields.io/badge/Input-CIGBR%20fct__half__hours-111827?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Model](https://img.shields.io/badge/Model-LightGBM-0F766E?style=flat-square)
![Charter](https://img.shields.io/badge/Charter-ELMAS.md%20Compliant-0F766E?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-64748B?style=flat-square)

<br/>

**[CIGBR](https://github.com/elm-as/CIGBR) built a checked half-hour grid of the British grid's carbon intensity. This project uses it to forecast intensity from past values only, and measures how far ahead that works against the official forecast.**

</div>

<br/>

<table align="center">
<tr>
<td align="center"><h2>6.0 g</h2><sub>MAE one hour ahead (official forecast: 9.7 g)</sub></td>
<td align="center"><h2>1 hour</h2><sub>longest horizon where past intensity beats the official forecast</sub></td>
<td align="center"><h2>44.5 vs 44.7 g</h2><sub>24 h ahead: model vs same time yesterday</sub></td>
<td align="center"><h2>9.3 g</h2><sub>24 h ahead with the same half-hour's mix (a leak)</sub></td>
</tr>
</table>

---

## Table of Contents

1. [Problem & Design](#problem--design)
2. [Input: the CIGBR Warehouse](#input-the-cigbr-warehouse)
3. [Results](#results)
4. [Visual Evidence](#visual-evidence)
5. [Limits](#limits)
6. [Quickstart & Reproduction](#quickstart--reproduction)
7. [Project Structure](#project-structure)
8. [Conclusion](#conclusion)
9. [Author](#author)

---

## Problem & Design

Shifting a flexible load (charging, heating) to a low-carbon half-hour needs a forecast. How far ahead can past intensity alone forecast it?

- **Split by time.** Train January-September 2024, test October-December (4,416 half-hours).
- **Six horizons:** 0.5, 1, 2, 4, 8 and 24 hours. A forecast for horizon *h* only uses values known *h* half-hours earlier.
- **Change target.** The model predicts the change from the last known value, with lags expressed relative to it. Predicting the level directly carries the summer level into the winter test period.
- **Baselines:** persistence (last known value), same time yesterday, and the official forecast stored by the API.
- **Leak check:** a variant adds the generation mix (gas, wind, solar, nuclear shares) of the target half-hour, which is not known in advance.

---

## Input: the CIGBR Warehouse

`main.py` reads `marts.fct_half_hours` from `../CIGBR/data/cigbr.duckdb` when that file exists (or the path in `CIFCT_SOURCE_DB`) and writes it to `data/input/cigbr_fct_half_hours.parquet`. The snapshot is committed, so the project runs without CIGBR. The loader requires the full grid (17,568 unique half-hours): overlap removal, missing half-hours and UK local time were handled upstream and tested by dbt.

---

## Results

| Horizon | Persistence | Same time yesterday | LightGBM (change target) | Official forecast |
|---|---:|---:|---:|---:|
| 30 min | 4.9 | 44.7 | **3.5** | 9.7 |
| 1 h | 8.9 | 44.7 | **6.0** | 9.7 |
| 2 h | 16.4 | 44.7 | 11.0 | **9.7** |
| 4 h | 28.6 | 44.7 | 19.7 | **9.7** |
| 8 h | 41.5 | 44.7 | 30.3 | **9.7** |
| 24 h | 44.7 | 44.7 | 44.5 | **9.7** |

MAE in gCO2/kWh, October-December 2024.

| 24 h ahead | MAE |
|---|---:|
| LightGBM + same half-hour mix (leak) | 9.3 |
| Official forecast | 9.7 |
| LightGBM, change target | 44.5 |
| Same time yesterday | 44.7 |
| LightGBM, level target | 46.2 |

- **Up to one hour ahead, past intensity is enough** and beats the official forecast.
- **From two hours on, it is not.** Intensity depends on wind and demand, which past intensity does not anticipate. At 24 h the model is no better than copying yesterday.
- **The leaky model "beats" the official forecast at 24 h** (9.3 g). It reads the target half-hour's gas share, which is almost the answer.

---

## Visual Evidence

<p align="center"><img src="images/cifct_mae_by_horizon.png" width="85%"/></p>
<p align="center"><img src="images/cifct_reference_horizon.png" width="80%"/></p>
<p align="center"><img src="images/cifct_example_week.png" width="85%"/></p>

---

## Limits

- The API does not say how far ahead its stored forecast was issued, so the official MAE is a single reference line, not a curve by horizon. The comparison is indicative.
- No weather forecasts are used. They are what the official forecast relies on, and the obvious next input.
- One year of data: one test quarter, no year-over-year seasonality.

---

## Quickstart & Reproduction

```powershell
pip install -r requirements.txt
.\run.ps1                       # or: python main.py
python -m pytest -q             # 10 tests
```

The notebook `notebooks/cifct_carbon_forecast_study.ipynb` runs the pipeline and shows every table and figure.

---

## Project Structure

```text
CIFCT/
├── main.py
├── data/input/cigbr_fct_half_hours.parquet   # snapshot of the CIGBR mart
├── src/
│   ├── core/            # config, contracts
│   ├── ingestion/       # warehouse snapshot
│   ├── features/        # lags per horizon: change, level and leak variants
│   ├── modeling/        # LightGBM per horizon, baselines
│   ├── evaluation/      # MAE by horizon, 24 h comparison
│   └── visualization/
├── notebooks/
├── artifacts/results.json
├── tests/
└── images/
```

---

## Conclusion

A clean warehouse makes the forecasting part short. The result is honest: past intensity is a one-hour tool. Beyond that, a carbon forecast needs weather, and any feature describing the target half-hour must be checked for leakage.

---

## Author

**elm-as** · ElmasCore, "From Data to Systems" · part of the [DataScience hub](https://github.com/elm-as/DataScience)

Data: National Grid ESO, Carbon Intensity API (carbonintensity.org.uk), CC BY 4.0, via [CIGBR](https://github.com/elm-as/CIGBR).
