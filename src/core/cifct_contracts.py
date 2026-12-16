"""Contracts and exceptions for CIFCT."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


class CifctDataError(ValueError):
    """Raised when the input snapshot does not match the expected grid."""


@dataclass(frozen=True)
class HorizonFrame:
    """Features and target for one horizon; prediction = model output + offset (0 for the level variant)."""

    features: pd.DataFrame
    target: pd.Series
    offset: pd.Series
    is_test: pd.Series
    is_usable: pd.Series


@dataclass(frozen=True)
class CifctEvaluationReport:
    """Scores per horizon and method, the 24-hour comparison and an example week."""

    scores_df: pd.DataFrame
    reference_df: pd.DataFrame
    example_df: pd.DataFrame
