"""End-to-end CLI for CIFCT: snapshot the CIGBR mart, forecast at six horizons, compare with the official forecast."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.core.cifct_config import HORIZONS, REFERENCE_HORIZON, CifctPipelineConfig
from src.evaluation.forecast_evaluation import build_cifct_evaluation_report
from src.ingestion.warehouse_snapshot import load_half_hours, refresh_snapshot
from src.modeling.forecast_models import forecast_horizon, forecast_reference_variants
from src.visualization.cifct_static_figures import FIGURE_FILES, render_cifct_figures


def _records(table: pd.DataFrame) -> list[dict]:
    """JSON-ready rows with rounded floats."""
    return json.loads(table.round(2).to_json(orient="records", date_format="iso"))


def execute_cifct_pipeline(root_dir: Path) -> dict:
    """Run the full pipeline, write results.json and figures, and return the results dictionary."""
    config = CifctPipelineConfig.create_default(root_dir)
    refreshed = refresh_snapshot(config.paths.source_db, config.paths.input_path)
    half_hours = load_half_hours(config.paths.input_path)
    predictions = pd.concat([forecast_horizon(half_hours, h, config.model) for h in HORIZONS], ignore_index=True)
    variants = forecast_reference_variants(half_hours, REFERENCE_HORIZON, config.model)
    report = build_cifct_evaluation_report(predictions, variants)
    beats = report.scores_df[report.scores_df["lgbm_change"] < report.scores_df["official"]]
    results = {
        "dataset": {"half_hours": len(half_hours), "test_half_hours": int(predictions["horizon"].eq(1).sum()),
                    "snapshot_refreshed_from_cigbr": refreshed},
        "kpis": {"official_mae": round(float(report.scores_df["official"].iloc[0]), 1),
                 "longest_horizon_beating_official_h": float(beats["hours_ahead"].max()),
                 **{f"mae_{row.method}": round(row.mae, 1) for row in report.reference_df.itertuples()}},
        "scores_by_horizon": _records(report.scores_df),
    }
    config.paths.artifacts_dir.mkdir(parents=True, exist_ok=True)
    config.paths.results_json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    render_cifct_figures(report, config.paths.images_dir)
    return results


if __name__ == "__main__":
    output = execute_cifct_pipeline(Path(__file__).parent)
    print(json.dumps({k: output[k] for k in ("dataset", "kpis", "scores_by_horizon")}, indent=2))
    print("Figures:", ", ".join(FIGURE_FILES))
