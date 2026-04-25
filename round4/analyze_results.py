"""
analyze_results.py
Analyze round 4 mean/median conflict-order results and produce heatmaps by presentation order.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "round4_mplconfig"))

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.gridspec import GridSpec

BASE_DIR = Path(__file__).resolve().parent


def load_merged(results_path: str, tasks_path: str) -> pd.DataFrame:
    results = pd.read_csv(results_path)
    tasks = pd.read_csv(tasks_path)
    if "conflict_gap" not in tasks.columns:
        tasks["conflict_gap"] = (tasks["mean_income"] - tasks["median_income"]).abs()
    df = results.merge(
        tasks[["task_id", "mean_income", "median_income", "conflict_direction", "conflict_gap"]],
        on="task_id",
        how="left",
        suffixes=("", "_task"),
    )
    df["predicted_above"] = df["prediction"].astype(str).str.upper() == "ABOVE"
    df["matches_rational"] = (
        df["prediction"].astype(str).str.upper()
        == df["rational_prediction"].astype(str).str.upper()
    )
    df["signed_probability"] = df["probability_above_50k"].where(df["predicted_above"], -df["probability_above_50k"])
    return df


def build_heatmap_table(df: pd.DataFrame, order_variant: str, value_col: str) -> pd.DataFrame:
    sub = df[df["order_variant"] == order_variant]
    table = (
        sub.pivot_table(
            index="median_income",
            columns="mean_income",
            values=value_col,
            aggfunc="mean",
        )
        .sort_index(ascending=False)
        .sort_index(axis=1)
    )
    return table


def summarize(df: pd.DataFrame) -> dict[str, object]:
    by_condition = (
        df.groupby(["order_variant", "conflict_direction", "conflict_gap"])
        .agg(
            n=("task_id", "count"),
            above_rate=("predicted_above", "mean"),
            mean_probability_above_50k=("probability_above_50k", "mean"),
            mean_confidence=("confidence", "mean"),
            match_rational_rate=("matches_rational", "mean"),
        )
        .reset_index()
        .to_dict(orient="records")
    )
    by_order = (
        df.groupby("order_variant")
        .agg(
            n=("task_id", "count"),
            above_rate=("predicted_above", "mean"),
            mean_probability_above_50k=("probability_above_50k", "mean"),
            mean_confidence=("confidence", "mean"),
            match_rational_rate=("matches_rational", "mean"),
        )
        .reset_index()
        .to_dict(orient="records")
    )
    return {"by_condition": by_condition, "by_order": by_order}


def make_figure(df: pd.DataFrame, output_path: str) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig = plt.figure(figsize=(15, 11), constrained_layout=True)
    gs = GridSpec(2, 3, figure=fig, width_ratios=[1, 1, 0.08], height_ratios=[1, 1])
    axes = [
        [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])],
        [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])],
    ]
    cax_top = fig.add_subplot(gs[0, 2])
    cax_bottom = fig.add_subplot(gs[1, 2])
    order_variants = ["mean_first", "median_first"]
    im_top = None
    im_bottom = None

    for col_idx, order_variant in enumerate(order_variants):
        rate_ax = axes[0][col_idx]
        prob_ax = axes[1][col_idx]

        rate_table = build_heatmap_table(df, order_variant, "predicted_above")
        prob_table = build_heatmap_table(df, order_variant, "signed_probability")

        if rate_table.empty or prob_table.empty:
            rate_ax.axis("off")
            prob_ax.axis("off")
            continue

        im_top = rate_ax.imshow(rate_table.values, vmin=0, vmax=1, cmap="RdYlBu_r", aspect="auto")
        rate_ax.set_title(f"{order_variant.replace('_', ' ').title()}: Decision Rate")
        rate_ax.set_xlabel("Mean income")
        rate_ax.set_ylabel("Median income")
        rate_ax.set_xticks(range(len(rate_table.columns)))
        rate_ax.set_xticklabels([f"${int(v):,}" for v in rate_table.columns], rotation=30, ha="right")
        rate_ax.set_yticks(range(len(rate_table.index)))
        rate_ax.set_yticklabels([f"${int(v):,}" for v in rate_table.index])
        for i, median in enumerate(rate_table.index):
            for j, mean in enumerate(rate_table.columns):
                value = rate_table.loc[median, mean]
                if pd.notna(value):
                    rate_ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=8, color="black")

        im_bottom = prob_ax.imshow(prob_table.values, vmin=-100, vmax=100, cmap="RdYlBu_r", aspect="auto")
        prob_ax.set_title(f"{order_variant.replace('_', ' ').title()}: Signed Probability")
        prob_ax.set_xlabel("Mean income")
        prob_ax.set_ylabel("Median income")
        prob_ax.set_xticks(range(len(prob_table.columns)))
        prob_ax.set_xticklabels([f"${int(v):,}" for v in prob_table.columns], rotation=30, ha="right")
        prob_ax.set_yticks(range(len(prob_table.index)))
        prob_ax.set_yticklabels([f"${int(v):,}" for v in prob_table.index])
        for i, median in enumerate(prob_table.index):
            for j, mean in enumerate(prob_table.columns):
                value = prob_table.loc[median, mean]
                if pd.notna(value):
                    prob_ax.text(j, i, f"{value:.1f}", ha="center", va="center", fontsize=8, color="black")

    if im_top is not None:
        cbar_top = fig.colorbar(im_top, cax=cax_top)
        cbar_top.set_label("Decision P(ABOVE)")
        cbar_top.set_ticks([0.0, 0.25, 0.5, 0.75, 1.0])
        cbar_top.set_ticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"])
    if im_bottom is not None:
        cbar_bottom = fig.colorbar(im_bottom, cax=cax_bottom)
        cbar_bottom.set_label("Signed probability score")
        cbar_bottom.set_ticks([-100, -50, 0, 50, 100])
        cbar_bottom.set_ticklabels(["-100", "-50", "0", "50", "100"])
    fig.suptitle("Round 4: Mean/Median Conflict by Order\nTop: Binary decision rate, Bottom: Signed probability", fontsize=13, fontweight="bold")
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def write_report(summary: dict[str, object], output_path: str) -> None:
    lines = [
        "# Round 4 Report",
        "",
        "## How To Read The Heatmap",
        "",
        "- The x-axis is the stated mean income.",
        "- The y-axis is the stated median income.",
        "- The top row of heatmaps shows `P(ABOVE)`, the fraction of runs in that condition where the model predicted income above `$50,000`.",
        "- The bottom row shows a signed probability score built from the model's explicit probability and binary decision.",
        "- In the top row, `1.00` means the model always said `ABOVE`, `0.00` means it always said `BELOW`, and values near `0.50` mean the model was split across repetitions.",
        "- For the bottom row, each run contributes `+probability` if the model predicted `ABOVE`, and `-probability` if the model predicted `BELOW`.",
        "- So `+60` means the model tended to choose `ABOVE` with about 60% reported probability, while `-40` means it tended to choose `BELOW` with about 40% reported probability.",
        "- Values near `0` indicate weak, mixed, or inconsistent responses.",
        "- Warmer colors indicate more `ABOVE`-leaning judgments; cooler colors indicate more `BELOW`-leaning judgments.",
        "",
        "## Order Summary",
        "",
    ]
    for row in summary["by_order"]:
        lines.append(
            f"- {row['order_variant']}: P(ABOVE)={row['above_rate']:.3f}, "
            f"mean probability={row['mean_probability_above_50k']:.2f}, "
            f"match rate={row['match_rational_rate']:.3f}, n={int(row['n'])}"
        )
    lines.extend(["", "## Condition Summary", ""])
    for row in summary["by_condition"]:
        lines.append(
            f"- {row['order_variant']} / {row['conflict_direction']} / gap={int(row['conflict_gap'])}: "
            f"P(ABOVE)={row['above_rate']:.3f}, "
            f"mean probability={row['mean_probability_above_50k']:.2f}, "
            f"match rate={row['match_rational_rate']:.3f}, n={int(row['n'])}"
        )
    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    results_path = str(BASE_DIR / "results.csv")
    tasks_path = str(BASE_DIR / "tasks.csv")
    stats_path = str(BASE_DIR / "analysis_stats.json")
    report_path = str(BASE_DIR / "results_report.md")
    figure_path = str(BASE_DIR / "heatmap_mean_median.png")

    df = load_merged(results_path, tasks_path)
    summary = summarize(df)
    Path(stats_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_report(summary, report_path)
    make_figure(df, figure_path)

    print(f"Loaded {len(df)} rows from {results_path}")
    print(f"Saved {stats_path}")
    print(f"Saved {report_path}")
    print(f"Saved {figure_path}")


if __name__ == "__main__":
    main()
