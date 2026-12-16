"""Static figures for CIFCT."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.core.cifct_contracts import CifctEvaluationReport

FIGURE_FILES: tuple[str, ...] = ("cifct_mae_by_horizon.png", "cifct_reference_horizon.png", "cifct_example_week.png")
COLORS = {"persistence": "#94A3B8", "same_time_yesterday": "#D97706", "lgbm_change": "#0F766E", "official": "#BE123C"}
LABELS = {"persistence": "Persistence (last known value)", "same_time_yesterday": "Same time yesterday",
          "lgbm_change": "LightGBM on past intensity", "official": "Official forecast"}


def _finish(axis, title: str) -> None:
    """Shared styling."""
    axis.set_title(title, loc="left", fontweight="bold", color="#111827", fontsize=10)
    axis.grid(color="#E2E8F0", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)


def plot_mae_by_horizon(report: CifctEvaluationReport) -> plt.Figure:
    """MAE against forecast horizon, with the official forecast as a flat reference."""
    scores = report.scores_df
    fig, axis = plt.subplots(figsize=(9, 4.6), facecolor="#F8FAFC")
    for method in ("persistence", "same_time_yesterday", "lgbm_change"):
        axis.plot(scores["hours_ahead"], scores[method], marker="o", color=COLORS[method], label=LABELS[method])
    axis.axhline(scores["official"].iloc[0], color=COLORS["official"], linestyle="--", label=LABELS["official"])
    axis.set_xscale("log", base=2)
    axis.set_xticks(scores["hours_ahead"], [f"{h:g} h" for h in scores["hours_ahead"]])
    axis.set_xlabel("Forecast horizon")
    axis.set_ylabel("MAE, Oct-Dec 2024 (gCO2/kWh)")
    axis.legend(frameon=False, fontsize=8)
    _finish(axis, "Past intensity alone beats the official forecast up to one hour ahead, not beyond")
    return fig


def plot_reference_horizon(report: CifctEvaluationReport) -> plt.Figure:
    """MAE of each method at the 24-hour horizon."""
    table = report.reference_df.sort_values("mae")
    colors = ["#BE123C" if "leak" in m else "#0F766E" if "change" in m else "#94A3B8" for m in table["method"]]
    fig, axis = plt.subplots(figsize=(9, 3.8), facecolor="#F8FAFC")
    bars = axis.barh(table["method"], table["mae"], color=colors)
    axis.bar_label(bars, labels=[f"{v:.1f}" for v in table["mae"]], fontsize=8, padding=3)
    axis.invert_yaxis()
    axis.set_xlabel("MAE at 24 hours ahead, Oct-Dec 2024 (gCO2/kWh)")
    _finish(axis, "24 h ahead: past intensity adds almost nothing; the same half-hour mix only wins by leaking")
    return fig


def plot_example_week(report: CifctEvaluationReport) -> plt.Figure:
    """One November week: actual, official forecast and the one-hour-ahead model."""
    week = report.example_df
    fig, axis = plt.subplots(figsize=(10, 4.2), facecolor="#F8FAFC")
    axis.plot(week["period_utc"], week["actual"], color="#111827", linewidth=1.6, label="Actual")
    axis.plot(week["period_utc"], week["official"], color=COLORS["official"], linewidth=1, label=LABELS["official"])
    axis.plot(week["period_utc"], week["lgbm_change"], color=COLORS["lgbm_change"], linewidth=1,
              label="LightGBM, 1 hour ahead")
    axis.set_ylabel("gCO2/kWh")
    axis.legend(frameon=False, fontsize=8)
    _finish(axis, "Week of 4 November 2024: actual intensity, official forecast and the 1-hour-ahead model")
    return fig


def render_cifct_figures(report: CifctEvaluationReport, images_dir: Path) -> list[Path]:
    """Write every figure and return the paths."""
    images_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, builder in zip(FIGURE_FILES, (plot_mae_by_horizon, plot_reference_horizon, plot_example_week)):
        fig = builder(report)
        fig.tight_layout()
        fig.savefig(images_dir / name, dpi=200, facecolor=fig.get_facecolor())
        plt.close(fig)
        paths.append(images_dir / name)
    return paths
