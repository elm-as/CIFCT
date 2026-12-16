"""Features available h half-hours before the target time.

Variants: "change" (lags relative to the last known value, target = change), "level" (raw lags, target = level)
and "mix" ("change" plus the target half-hour's generation mix, which is not known in advance: a leak).
"""

from __future__ import annotations

import pandas as pd

from src.core.cifct_config import TEST_START
from src.core.cifct_contracts import HorizonFrame

SAME_HALF_HOUR_MIX: tuple[str, ...] = ("gas_pct", "wind_pct", "solar_pct", "nuclear_pct")
VARIANTS: tuple[str, ...] = ("change", "level", "mix")


def _calendar(half_hours: pd.DataFrame) -> pd.DataFrame:
    """Local hour of day (fractional) and weekday of the target half-hour."""
    local = pd.to_datetime(half_hours["period_local"])
    return pd.DataFrame({"hour": local.dt.hour + local.dt.minute / 60, "weekday": local.dt.dayofweek})


def build_horizon_frame(half_hours: pd.DataFrame, horizon: int, variant: str = "change") -> HorizonFrame:
    """Lags of at least `horizon` steps and the mean of the last known day, for the chosen variant."""
    actual = half_hours["actual"]
    last_known = actual.shift(horizon)
    offset = 0 if variant == "level" else last_known
    features = _calendar(half_hours)
    for lag in sorted({horizon + 1, horizon + 2, horizon + 4, max(48, horizon), 336}):
        features[f"lag_{lag}"] = actual.shift(lag) - offset
    features["mean_last_known_day"] = last_known.rolling(48, min_periods=40).mean() - offset
    features["last_known"] = last_known
    usable = actual.notna() & features.notna().all(axis=1)
    if variant == "mix":
        features = features.join(half_hours[list(SAME_HALF_HOUR_MIX)])
    target = actual if variant == "level" else actual - last_known
    is_test = pd.to_datetime(half_hours["period_utc"]) >= pd.Timestamp(TEST_START)
    return HorizonFrame(features=features, target=target, offset=last_known * (variant != "level"),
                        is_test=is_test, is_usable=usable)
