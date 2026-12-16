"""Per-horizon LightGBM forecasts and the persistence and same-time-yesterday baselines."""

from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.core.cifct_config import ModelConfig
from src.core.cifct_contracts import HorizonFrame
from src.features.lag_features import build_horizon_frame

REFERENCE_VARIANTS: tuple[str, ...] = ("level", "mix")


def fit_predict_test(frame: HorizonFrame, settings: ModelConfig) -> np.ndarray:
    """Train on usable half-hours before the test start and predict the usable test half-hours."""
    train, test = frame.is_usable & ~frame.is_test, frame.is_usable & frame.is_test
    model = lgb.LGBMRegressor(n_estimators=settings.n_estimators, learning_rate=settings.learning_rate,
                              num_leaves=settings.num_leaves, random_state=settings.random_state, verbose=-1)
    model.fit(frame.features[train], frame.target[train])
    return model.predict(frame.features[test]) + frame.offset[test].to_numpy()


def forecast_horizon(half_hours: pd.DataFrame, horizon: int, settings: ModelConfig) -> pd.DataFrame:
    """Test-period predictions of every method for one horizon."""
    frame = build_horizon_frame(half_hours, horizon)
    test = frame.is_usable & frame.is_test
    return pd.DataFrame({
        "period_utc": half_hours.loc[test, "period_utc"].to_numpy(),
        "horizon": horizon,
        "actual": half_hours.loc[test, "actual"].to_numpy(),
        "official": half_hours.loc[test, "forecast"].to_numpy(),
        "persistence": frame.offset[test].to_numpy(),
        "same_time_yesterday": half_hours["actual"].shift(max(48, horizon))[test].to_numpy(),
        "lgbm_change": fit_predict_test(frame, settings),
    })


def forecast_reference_variants(half_hours: pd.DataFrame, horizon: int, settings: ModelConfig) -> pd.DataFrame:
    """At the reference horizon, the level-target model and the leaky model, aligned on the same test rows."""
    test = build_horizon_frame(half_hours, horizon).is_usable & build_horizon_frame(half_hours, horizon).is_test
    columns = {"period_utc": half_hours.loc[test, "period_utc"].to_numpy()}
    for variant in REFERENCE_VARIANTS:
        frame = build_horizon_frame(half_hours, horizon, variant)
        columns[f"lgbm_{variant}"] = fit_predict_test(frame, settings)
    return pd.DataFrame(columns)
