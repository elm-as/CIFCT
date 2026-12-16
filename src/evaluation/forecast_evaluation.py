"""Mean absolute errors per horizon and method, the 24-hour comparison and an example test week."""

from __future__ import annotations

import pandas as pd

from src.core.cifct_config import REFERENCE_HORIZON
from src.core.cifct_contracts import CifctEvaluationReport

METHODS: tuple[str, ...] = ("persistence", "same_time_yesterday", "lgbm_change", "official")
EXAMPLE_HORIZON: int = 2


def _mae(predicted: pd.Series, actual: pd.Series) -> float:
    """Mean absolute error in gCO2/kWh."""
    return float((predicted - actual).abs().mean())


def score_horizons(predictions: pd.DataFrame) -> pd.DataFrame:
    """One row per horizon with the MAE of every method."""
    rows = [{"horizon": h, "hours_ahead": h / 2, **{m: _mae(part[m], part["actual"]) for m in METHODS}}
            for h, part in predictions.groupby("horizon")]
    return pd.DataFrame(rows)


def score_reference(predictions: pd.DataFrame, variants: pd.DataFrame) -> pd.DataFrame:
    """MAE at the reference horizon: baselines, change target, level target and the leaky model."""
    part = predictions[predictions["horizon"] == REFERENCE_HORIZON].merge(variants, on="period_utc")
    labels = {"same_time_yesterday": "Same time yesterday", "lgbm_level": "LightGBM, level target",
              "lgbm_change": "LightGBM, change target", "official": "Official forecast (horizon unknown)",
              "lgbm_mix": "LightGBM + same half-hour mix (leak)"}
    return pd.DataFrame([{"method": label, "mae": _mae(part[col], part["actual"])} for col, label in labels.items()])


def build_cifct_evaluation_report(predictions: pd.DataFrame, variants: pd.DataFrame) -> CifctEvaluationReport:
    """Assemble the scores and a one-week example from the test period."""
    example = predictions[predictions["horizon"] == EXAMPLE_HORIZON]
    example = example[(example["period_utc"] >= "2024-11-04") & (example["period_utc"] < "2024-11-11")]
    return CifctEvaluationReport(scores_df=score_horizons(predictions),
                                 reference_df=score_reference(predictions, variants), example_df=example)
