"""Frozen configuration for CIFCT: source warehouse, horizons, test period, model settings and paths."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

SOURCE_ENV: str = "CIFCT_SOURCE_DB"
SOURCE_QUERY: str = """select period_utc, period_local, forecast, actual, gas_pct, wind_pct, solar_pct, nuclear_pct
                       from marts.fct_half_hours order by period_utc"""
EXPECTED_ROWS: int = 17568
HORIZONS: tuple[int, ...] = (1, 2, 4, 8, 16, 48)
REFERENCE_HORIZON: int = 48
TEST_START: str = "2024-10-01"


@dataclass(frozen=True)
class ModelConfig:
    """LightGBM settings shared by every horizon."""

    n_estimators: int = 400
    learning_rate: float = 0.05
    num_leaves: int = 31
    random_state: int = 0


@dataclass(frozen=True)
class CifctPathConfig:
    """Source warehouse, committed input snapshot and outputs."""

    project_root: Path
    source_db: Path
    input_path: Path
    artifacts_dir: Path
    results_json_path: Path
    images_dir: Path


@dataclass(frozen=True)
class CifctPipelineConfig:
    """Master immutable configuration."""

    paths: CifctPathConfig
    model: ModelConfig = field(default_factory=ModelConfig)

    @classmethod
    def create_default(cls, root_dir: Path) -> CifctPipelineConfig:
        """Default paths; the source warehouse is the CIGBR DuckDB file next to this project."""
        root = root_dir.resolve()
        source = Path(os.environ.get(SOURCE_ENV, root.parent / "CIGBR" / "data" / "cigbr.duckdb"))
        paths = CifctPathConfig(project_root=root, source_db=source,
                                input_path=root / "data" / "input" / "cigbr_fct_half_hours.parquet",
                                artifacts_dir=root / "artifacts", results_json_path=root / "artifacts" / "results.json",
                                images_dir=root / "images")
        return cls(paths=paths)
