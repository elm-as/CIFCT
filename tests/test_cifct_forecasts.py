"""Unit tests for CIFCT: snapshot checks, no look-ahead in features, leak variant, scoring."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.core.cifct_contracts import CifctDataError
from src.evaluation.forecast_evaluation import score_horizons
from src.features.lag_features import SAME_HALF_HOUR_MIX, build_horizon_frame
from src.ingestion.warehouse_snapshot import load_half_hours

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "data" / "input" / "cigbr_fct_half_hours.parquet"


def _toy(n: int = 1000) -> pd.DataFrame:
    times = pd.date_range("2024-09-01", periods=n, freq="30min")
    rng = np.random.default_rng(0)
    frame = pd.DataFrame({"period_utc": times, "period_local": times, "actual": 100 + rng.normal(0, 5, n).cumsum(),
                          "forecast": 100.0})
    return frame.assign(**{c: rng.random(n) for c in SAME_HALF_HOUR_MIX})


def test_features_never_use_values_after_the_issue_time() -> None:
    toy = _toy()
    frame = build_horizon_frame(toy, horizon=4)
    changed = toy.copy()
    changed.loc[500:, "actual"] += 1000
    other = build_horizon_frame(changed, horizon=4)
    before = slice(0, 503)
    pd.testing.assert_frame_equal(frame.features.iloc[before], other.features.iloc[before])


def test_leak_variant_adds_only_the_mix_columns() -> None:
    honest = build_horizon_frame(_toy(), 2).features.columns
    leaky = build_horizon_frame(_toy(), 2, "mix").features.columns
    assert set(leaky) - set(honest) == set(SAME_HALF_HOUR_MIX)


def test_level_variant_has_zero_offset() -> None:
    assert build_horizon_frame(_toy(), 2, "level").offset.fillna(0).eq(0).all()


def test_scores_are_mean_absolute_errors() -> None:
    table = pd.DataFrame({"horizon": 1, "actual": [10.0, 20.0], "persistence": [12.0, 18.0], "official": [10.0, 20.0],
                          "same_time_yesterday": [0.0, 0.0], "lgbm_change": [11.0, 21.0]})
    row = score_horizons(table).iloc[0]
    assert row["persistence"] == 2 and row["official"] == 0 and row["lgbm_change"] == 1


def test_incomplete_snapshot_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "x.parquet"
    _toy(10).to_parquet(path)
    with pytest.raises(CifctDataError):
        load_half_hours(path)


def test_committed_snapshot_is_the_full_year() -> None:
    assert len(load_half_hours(SNAPSHOT)) == 17568
