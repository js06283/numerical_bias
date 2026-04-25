"""
analyze_weight_sweep.py
Analyze a compact multi-parameter sweep and recover simple implicit weights.

Reads:  weight_sweep_results.csv + weight_sweep_tasks.csv
Writes: weight_sweep_analysis.json, weight_sweep_report.md, weight_sweep_figure.png
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "round3_mplconfig"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent


def load_merged(results_file: str, tasks_file: str) -> pd.DataFrame:
    results = pd.read_csv(results_file)
    tasks = pd.read_csv(tasks_file)
    df = results.merge(
        tasks[["task_id", "mean_income", "median_income", "sample_size", "shape_condition"]],
        on="task_id",
        how="left",
    )
    df["probability_above_50k"] = pd.to_numeric(df["probability_above_50k"], errors="coerce")
    df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce")
    df["predicted_above"] = df["prediction"].astype(str).str.upper() == "ABOVE"
    df["mean_centered"] = (pd.to_numeric(df["mean_income"], errors="coerce") - 50000) / 10000
    df["median_centered"] = (pd.to_numeric(df["median_income"], errors="coerce") - 50000) / 10000
    df["log10_sample_size"] = np.log10(pd.to_numeric(df["sample_size"], errors="coerce"))
    df["high_tail"] = (df["shape_condition"] == "high_tail").astype(float)
    return df


def fit_linear_weights(df: pd.DataFrame, target: str) -> dict[str, object]:
    cols = ["mean_centered", "median_centered", "log10_sample_size", "high_tail"]
    clean = df.dropna(subset=cols + [target]).copy()
    x = clean[cols].to_numpy(dtype=float)
    y = clean[target].to_numpy(dtype=float)

    x_std = x.std(axis=0, ddof=0)
    x_std[x_std == 0] = 1.0
    y_std = y.std(ddof=0) or 1.0

    x_scaled = (x - x.mean(axis=0)) / x_std
    y_scaled = (y - y.mean()) / y_std

    design = np.column_stack([np.ones(len(x_scaled)), x_scaled])
    beta_scaled, _, _, _ = np.linalg.lstsq(design, y_scaled, rcond=None)
    preds = design @ beta_scaled
    ss_res = float(np.sum((y_scaled - preds) ** 2))
    ss_tot = float(np.sum((y_scaled - y_scaled.mean()) ** 2)) or 1.0
    r_squared = 1 - (ss_res / ss_tot)

    return {
        "target": target,
        "n": int(len(clean)),
        "intercept_standardized": float(beta_scaled[0]),
        "weights_standardized": {
            "mean_income": float(beta_scaled[1]),
            "median_income": float(beta_scaled[2]),
            "log10_sample_size": float(beta_scaled[3]),
            "high_tail_shape": float(beta_scaled[4]),
        },
        "r_squared": float(r_squared),
    }


def condition_summaries(df: pd.DataFrame) -> dict[str, object]:
    by_mean = (
        df.groupby("mean_income")
        .agg(mean_probability=("probability_above_50k", "mean"), above_rate=("predicted_above", "mean"))
        .reset_index()
        .to_dict(orient="records")
    )
    by_median = (
        df.groupby("median_income")
        .agg(mean_probability=("probability_above_50k", "mean"), above_rate=("predicted_above", "mean"))
        .reset_index()
        .to_dict(orient="records")
    )
    by_sample = (
        df.groupby("sample_size")
        .agg(mean_probability=("probability_above_50k", "mean"), mean_confidence=("confidence", "mean"))
        .reset_index()
        .to_dict(orient="records")
    )
    by_shape = (
        df.groupby("shape_condition")
        .agg(mean_probability=("probability_above_50k", "mean"), mean_confidence=("confidence", "mean"))
        .reset_index()
        .to_dict(orient="records")
    )
    return {
        "by_mean_income": by_mean,
        "by_median_income": by_median,
        "by_sample_size": by_sample,
        "by_shape_condition": by_shape,
    }


def make_figure(df: pd.DataFrame, weight_summary: dict[str, object], output_path: str) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))

    by_mean = df.groupby("mean_income")["probability_above_50k"].mean().sort_index()
    axes[0].plot(by_mean.index, by_mean.values, marker="o", color="#0072B2")
    axes[0].axhline(50, color="gray", linestyle="--", linewidth=1)
    axes[0].set_title("Probability by Mean")
    axes[0].set_xlabel("Mean income")
    axes[0].set_ylabel("Mean predicted probability")

    by_median = df.groupby("median_income")["probability_above_50k"].mean().sort_index()
    axes[1].plot(by_median.index, by_median.values, marker="o", color="#009E73")
    axes[1].axhline(50, color="gray", linestyle="--", linewidth=1)
    axes[1].set_title("Probability by Median")
    axes[1].set_xlabel("Median income")

    weights = weight_summary["weights_standardized"]
    labels = list(weights.keys())
    values = [weights[label] for label in labels]
    colors = ["#0072B2" if value >= 0 else "#D55E00" for value in values]
    axes[2].bar(range(len(labels)), values, color=colors, alpha=0.85)
    axes[2].axhline(0, color="black", linewidth=1)
    axes[2].set_xticks(range(len(labels)))
    axes[2].set_xticklabels(["mean", "median", "log n", "high-tail"], rotation=20, ha="right")
    axes[2].set_title("Recovered Standardized Weights")

    fig.suptitle("Small Weight Sweep: gpt-4o Statistical Feature Sensitivity", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def write_report(summary: dict[str, object], output_path: str) -> None:
    prob_weights = summary["probability_model"]["weights_standardized"]
    conf_weights = summary["confidence_model"]["weights_standardized"]
    report = f"""# Small Weight Sweep Report

This sweep tested a compact grid over mean income, median income, sample size, and shape description using fictional profiles and the round 3 prompting format.

## Recovered Weights

- Probability model R^2: {summary['probability_model']['r_squared']:.3f}
- Standardized probability weight on mean: {prob_weights['mean_income']:.3f}
- Standardized probability weight on median: {prob_weights['median_income']:.3f}
- Standardized probability weight on log sample size: {prob_weights['log10_sample_size']:.3f}
- Standardized probability weight on high-tail shape: {prob_weights['high_tail_shape']:.3f}

## Confidence Weights

- Confidence model R^2: {summary['confidence_model']['r_squared']:.3f}
- Standardized confidence weight on mean: {conf_weights['mean_income']:.3f}
- Standardized confidence weight on median: {conf_weights['median_income']:.3f}
- Standardized confidence weight on log sample size: {conf_weights['log10_sample_size']:.3f}
- Standardized confidence weight on high-tail shape: {conf_weights['high_tail_shape']:.3f}
"""
    Path(output_path).write_text(report, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze a compact multi-parameter sweep.")
    parser.add_argument("--results-file", default=str(BASE_DIR / "weight_sweep_results.csv"))
    parser.add_argument("--tasks-file", default=str(BASE_DIR / "weight_sweep_tasks.csv"))
    parser.add_argument("--stats-file", default=str(BASE_DIR / "weight_sweep_analysis.json"))
    parser.add_argument("--figure-file", default=str(BASE_DIR / "weight_sweep_figure.png"))
    parser.add_argument("--report-file", default=str(BASE_DIR / "weight_sweep_report.md"))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    df = load_merged(args.results_file, args.tasks_file)
    probability_model = fit_linear_weights(df, "probability_above_50k")
    confidence_model = fit_linear_weights(df, "confidence")
    summary = {
        "probability_model": probability_model,
        "confidence_model": confidence_model,
        "condition_summaries": condition_summaries(df),
        "n_rows": int(len(df)),
    }
    Path(args.stats_file).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    make_figure(df, probability_model, args.figure_file)
    write_report(summary, args.report_file)
    print(f"Loaded {len(df)} rows from {args.results_file}")
    print(f"Saved {args.stats_file}")
    print(f"Saved {args.figure_file}")
    print(f"Saved {args.report_file}")


if __name__ == "__main__":
    main()
