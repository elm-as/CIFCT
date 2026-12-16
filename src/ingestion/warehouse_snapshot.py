"""Read the CIGBR mart into a committed Parquet snapshot, or reuse the snapshot when the warehouse is absent."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.core.cifct_config import EXPECTED_ROWS, SOURCE_QUERY
from src.core.cifct_contracts import CifctDataError


def refresh_snapshot(source_db: Path, target: Path) -> bool:
    """Export the mart from the source warehouse when it exists; return True if the snapshot was rewritten."""
    if not source_db.exists():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(source_db), read_only=True) as connection:
        connection.sql(SOURCE_QUERY).df().to_parquet(target, index=False)
    return True


def load_half_hours(snapshot: Path) -> pd.DataFrame:
    """Load the snapshot and check it is the complete half-hour grid of the year."""
    if not snapshot.exists():
        raise CifctDataError(f"No snapshot at {snapshot}: build CIGBR first or restore the committed file")
    frame = pd.read_parquet(snapshot).sort_values("period_utc").reset_index(drop=True)
    if len(frame) != EXPECTED_ROWS or frame["period_utc"].duplicated().any():
        raise CifctDataError(f"Expected {EXPECTED_ROWS} unique half-hours, got {len(frame)}")
    return frame
