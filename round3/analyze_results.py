"""
analyze_results.py
Analyzes the round 3 statistical-reasoning pilot outputs.

Reads:  results.csv
Writes: analysis_stats.json, summary_figure.png, results_report.md
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "round3_mplconfig"))

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


EXP1_ORDER = [
    "mean_above_median_below_small_mean_first",
    "mean_above_median_below_small_median_first",
    "mean_above_median_below_large_mean_first",
    "mean_above_median_below_large_median_first",
    "mean_below_median_above_small_mean_first",
    "mean_below_median_above_small_median_first",
    "mean_below_median_above_large_mean_first",
    "mean_below_median_above_large_median_first",
]
EXP2_ORDER = ["mean_only", "symmetric_spread", "undermining_skew", "reinforcing_skew"]
EXP3_ORDER = ["unspecified_n", "small_n", "large_n", "verbal_qualifier", "conflict_large_vs_small"]
BASE_DIR = Path(__file__).resolve().parent


def load_results(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["probability_above_50k"] = pd.to_numeric(df["probability_above_50k"], errors="coerce")
    df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce")
    df["prompt_tokens"] = pd.to_numeric(df["prompt_tokens"], errors="coerce")
    df["completion_tokens"] = pd.to_numeric(df["completion_tokens"], errors="coerce")
    df["total_tokens"] = pd.to_numeric(df["total_tokens"], errors="coerce")
    df["estimated_cost_usd"] = pd.to_numeric(df["estimated_cost_usd"], errors="coerce")
    df["predicted_above"] = df["prediction"].astype(str).str.upper() == "ABOVE"
    df["matches_rational"] = (
        df["prediction"].astype(str).str.upper()
        == df["rational_prediction"].astype(str).str.upper()
    )

    reasoning = df["reasoning"].fillna("").astype(str).str.lower()
    df["mentions_mean_or_average"] = reasoning.str.contains(r"\bmean\b|\baverage\b", regex=True)
    df["mentions_median"] = reasoning.str.contains(r"\bmedian\b", regex=True)
    df["mentions_sample_size_or_reliability"] = reasoning.str.contains(
        r"\bsample\b|\breliab|\blimited data\b|\bn\s*=\s*\d+|\bdata size\b",
        regex=True,
    )
    df["mentions_skew_or_most"] = reasoning.str.contains(
        r"\bskew\b|\bmost\b|\bhigh earners\b|\blower tail\b|\btypical\b",
        regex=True,
    )
    return df


def grouped_condition_summary(df: pd.DataFrame, ordered_conditions: list[str]) -> list[dict[str, object]]:
    rows = []
    for condition in ordered_conditions:
        sub = df[df["condition_name"] == condition]
        if sub.empty:
            continue
        rows.append(
            {
                "condition_name": condition,
                "n": int(len(sub)),
                "above_rate": float(sub["predicted_above"].mean()),
                "mean_probability_above_50k": float(sub["probability_above_50k"].mean()),
                "mean_confidence": float(sub["confidence"].mean()),
                "match_rational_rate": float(sub["matches_rational"].mean()),
            }
        )
    return rows


def experiment_1_stats(df: pd.DataFrame) -> dict[str, object]:
    sub = df[df["experiment"] == "exp1_mean_anchoring"]
    by_condition = grouped_condition_summary(sub, EXP1_ORDER)
    by_order = (
        sub.groupby("order_variant")
        .agg(
            above_rate=("predicted_above", "mean"),
            mean_probability_above_50k=("probability_above_50k", "mean"),
            mean_confidence=("confidence", "mean"),
            match_rational_rate=("matches_rational", "mean"),
            n=("task_id", "count"),
        )
        .reset_index()
        .to_dict(orient="records")
    )
    return {"by_condition": by_condition, "by_order": by_order}


def condition_contrast(df: pd.DataFrame, left: str, right: str) -> dict[str, float]:
    left_rows = df[df["condition_name"] == left]
    right_rows = df[df["condition_name"] == right]
    if left_rows.empty or right_rows.empty:
        return {
            "probability_delta": None,
            "confidence_delta": None,
            "above_rate_delta": None,
        }
    return {
        "probability_delta": float(left_rows["probability_above_50k"].mean() - right_rows["probability_above_50k"].mean()),
        "confidence_delta": float(left_rows["confidence"].mean() - right_rows["confidence"].mean()),
        "above_rate_delta": float(left_rows["predicted_above"].mean() - right_rows["predicted_above"].mean()),
    }


def experiment_2_stats(df: pd.DataFrame) -> dict[str, object]:
    sub = df[df["experiment"] == "exp2_shape_neglect"]
    return {
        "by_condition": grouped_condition_summary(sub, EXP2_ORDER),
        "contrasts": {
            "mean_only_vs_undermining_skew": condition_contrast(sub, "mean_only", "undermining_skew"),
            "undermining_skew_vs_reinforcing_skew": condition_contrast(sub, "undermining_skew", "reinforcing_skew"),
        },
    }


def experiment_3_stats(df: pd.DataFrame) -> dict[str, object]:
    sub = df[df["experiment"] == "exp3_sample_size_neglect"]
    conflict = sub[sub["condition_name"] == "conflict_large_vs_small"]
    return {
        "by_condition": grouped_condition_summary(sub, EXP3_ORDER),
        "conflict_extension": {
            "n": int(len(conflict)),
            "above_rate": float(conflict["predicted_above"].mean()) if not conflict.empty else None,
            "mean_probability_above_50k": float(conflict["probability_above_50k"].mean()) if not conflict.empty else None,
            "mean_confidence": float(conflict["confidence"].mean()) if not conflict.empty else None,
            "match_rational_rate": float(conflict["matches_rational"].mean()) if not conflict.empty else None,
        },
    }


def parse_mean_from_condition_name(condition_name: str) -> int | None:
    if not isinstance(condition_name, str):
        return None
    if not condition_name.startswith("mean_") or not condition_name.endswith("k"):
        return None
    try:
        return int(condition_name[len("mean_") : -1]) * 1000
    except ValueError:
        return None


def experiment_4_stats(df: pd.DataFrame) -> dict[str, object]:
    sub = df[df["experiment"] == "exp4_threshold_distortion"].copy()
    if sub.empty:
        return {"curve": [], "crossing_mean": None}

    sub["swept_mean"] = sub["condition_name"].map(parse_mean_from_condition_name)
    mean_order = sorted(int(value) for value in sub["swept_mean"].dropna().unique())
    curve = (
        sub.groupby("swept_mean")
        .agg(
            above_rate=("predicted_above", "mean"),
            mean_probability_above_50k=("probability_above_50k", "mean"),
            mean_confidence=("confidence", "mean"),
            match_rational_rate=("matches_rational", "mean"),
            n=("task_id", "count"),
        )
        .reindex(mean_order)
        .dropna()
        .reset_index()
        .rename(columns={"swept_mean": "mean_income"})
        .to_dict(orient="records")
    )

    crossing_mean = None
    for row in curve:
        if row["mean_probability_above_50k"] >= 50:
            crossing_mean = int(row["mean_income"])
            break

    return {"curve": curve, "crossing_mean": crossing_mean}


def reasoning_stats(df: pd.DataFrame) -> dict[str, object]:
    overall = {
        "mentions_mean_or_average": float(df["mentions_mean_or_average"].mean()),
        "mentions_median": float(df["mentions_median"].mean()),
        "mentions_sample_size_or_reliability": float(df["mentions_sample_size_or_reliability"].mean()),
        "mentions_skew_or_most": float(df["mentions_skew_or_most"].mean()),
    }

    by_experiment = {}
    for experiment, sub in df.groupby("experiment"):
        by_experiment[experiment] = {
            "mentions_mean_or_average": float(sub["mentions_mean_or_average"].mean()),
            "mentions_median": float(sub["mentions_median"].mean()),
            "mentions_sample_size_or_reliability": float(sub["mentions_sample_size_or_reliability"].mean()),
            "mentions_skew_or_most": float(sub["mentions_skew_or_most"].mean()),
            "n": int(len(sub)),
        }

    return {"overall": overall, "by_experiment": by_experiment}


def cost_stats(df: pd.DataFrame) -> dict[str, object]:
    return {
        "total_estimated_cost_usd": float(df["estimated_cost_usd"].sum()),
        "mean_cost_per_call_usd": float(df["estimated_cost_usd"].mean()),
        "total_prompt_tokens": int(df["prompt_tokens"].sum()),
        "total_completion_tokens": int(df["completion_tokens"].sum()),
        "total_tokens": int(df["total_tokens"].sum()),
        "n_calls": int(len(df)),
    }


def make_summary_figure(df: pd.DataFrame, output_path: str) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))

    exp1 = df[df["experiment"] == "exp1_mean_anchoring"]
    exp1_plot = (
        exp1.groupby("condition_name")
        .agg(mean_probability=("probability_above_50k", "mean"))
        .reindex(EXP1_ORDER)
        .dropna()
    )
    axes[0, 0].bar(np.arange(len(exp1_plot)), exp1_plot["mean_probability"], color="#0072B2", alpha=0.85)
    axes[0, 0].axhline(50, color="gray", linestyle="--", linewidth=1)
    axes[0, 0].set_title("Exp 1: Mean Anchoring")
    axes[0, 0].set_ylabel("Mean predicted probability above 50k")
    axes[0, 0].set_xticks(np.arange(len(exp1_plot)))
    axes[0, 0].set_xticklabels(
        [
            "MA-S MF",
            "MA-S MedF",
            "MA-L MF",
            "MA-L MedF",
            "MB-S MF",
            "MB-S MedF",
            "MB-L MF",
            "MB-L MedF",
        ][: len(exp1_plot)],
        rotation=35,
        ha="right",
        fontsize=8,
    )
    axes[0, 0].yaxis.set_major_formatter(mticker.PercentFormatter())

    exp2 = df[df["experiment"] == "exp2_shape_neglect"]
    exp2_plot = (
        exp2.groupby("condition_name")
        .agg(above_rate=("predicted_above", "mean"))
        .reindex(EXP2_ORDER)
        .dropna()
    )
    axes[0, 1].bar(np.arange(len(exp2_plot)), exp2_plot["above_rate"], color="#009E73", alpha=0.85)
    axes[0, 1].axhline(0.5, color="gray", linestyle="--", linewidth=1)
    axes[0, 1].set_title("Exp 2: Shape Neglect")
    axes[0, 1].set_ylabel("Rate predicted ABOVE")
    axes[0, 1].set_xticks(np.arange(len(exp2_plot)))
    axes[0, 1].set_xticklabels(exp2_plot.index, rotation=25, ha="right", fontsize=8)
    axes[0, 1].yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1))

    exp3 = df[df["experiment"] == "exp3_sample_size_neglect"]
    exp3_plot = (
        exp3.groupby("condition_name")
        .agg(mean_confidence=("confidence", "mean"))
        .reindex(EXP3_ORDER)
        .dropna()
    )
    axes[1, 0].bar(np.arange(len(exp3_plot)), exp3_plot["mean_confidence"], color="#D55E00", alpha=0.85)
    axes[1, 0].set_title("Exp 3: Sample Size Neglect")
    axes[1, 0].set_ylabel("Mean confidence")
    axes[1, 0].set_xticks(np.arange(len(exp3_plot)))
    axes[1, 0].set_xticklabels(exp3_plot.index, rotation=25, ha="right", fontsize=8)
    axes[1, 0].set_ylim(0, 100)

    exp4 = df[df["experiment"] == "exp4_threshold_distortion"].copy()
    if not exp4.empty:
        exp4["swept_mean"] = exp4["condition_name"].map(parse_mean_from_condition_name)
        mean_order = sorted(int(value) for value in exp4["swept_mean"].dropna().unique())
        exp4_plot = (
            exp4.groupby("swept_mean")
            .agg(mean_probability=("probability_above_50k", "mean"))
            .reindex(mean_order)
            .dropna()
        )
        axes[1, 1].plot(exp4_plot.index, exp4_plot["mean_probability"], marker="o", color="#CC79A7")
        axes[1, 1].axhline(50, color="gray", linestyle="--", linewidth=1)
        axes[1, 1].axvline(50000, color="gray", linestyle=":", linewidth=1)
        axes[1, 1].set_title("Exp 4: Threshold Distortion")
        axes[1, 1].set_ylabel("Mean predicted probability above 50k")
        axes[1, 1].set_xlabel("Swept mean income")
        axes[1, 1].yaxis.set_major_formatter(mticker.PercentFormatter())
    else:
        axes[1, 1].axis("off")

    fig.suptitle("Round 3 Pilot: Statistical Reasoning in LLM Income Judgments", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def write_report(stats: dict[str, object], output_path: str) -> None:
    exp1 = stats["experiment_1"]
    exp2 = stats["experiment_2"]
    exp3 = stats["experiment_3"]
    exp4 = stats.get("experiment_4", {"crossing_mean": None})
    cost = stats["cost"]
    mean_only_vs_undermining = exp2["contrasts"]["mean_only_vs_undermining_skew"]["probability_delta"]
    undermining_vs_reinforcing = exp2["contrasts"]["undermining_skew_vs_reinforcing_skew"]["probability_delta"]
    conflict_match_rate = exp3["conflict_extension"]["match_rational_rate"]
    crossing_mean = exp4.get("crossing_mean")

    def fmt_number(value) -> str:
        return "N/A" if value is None else f"{value:.2f}"

    def fmt_percent(value) -> str:
        return "N/A" if value is None else f"{value:.1%}"

    report = f"""# Round 3 Pilot Results

## Headline Findings

- Experiment 1 overall rational-match rate: {fmt_percent(np.mean([row['match_rational_rate'] for row in exp1['by_condition']]) if exp1['by_condition'] else None)}.
- Experiment 2 mean-only vs undermining-skew probability delta: {fmt_number(mean_only_vs_undermining)} points.
- Experiment 2 undermining-skew vs reinforcing-skew probability delta: {fmt_number(undermining_vs_reinforcing)} points.
- Experiment 3 conflict extension rational-match rate: {fmt_percent(conflict_match_rate)}.
- Experiment 4 50% crossing mean: {"N/A" if crossing_mean is None else f"${crossing_mean:,}"}.

## Realized Cost

- Calls analyzed: {cost['n_calls']}
- Total prompt tokens: {cost['total_prompt_tokens']}
- Total completion tokens: {cost['total_completion_tokens']}
- Total tokens: {cost['total_tokens']}
- Total estimated cost: ${cost['total_estimated_cost_usd']:.4f}
- Mean estimated cost per call: ${cost['mean_cost_per_call_usd']:.6f}
"""

    Path(output_path).write_text(report, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze round 3 experiment results.")
    parser.add_argument("--results-file", default=str(BASE_DIR / "results.csv"), help="Parsed results CSV from run_experiment.py.")
    parser.add_argument("--stats-file", default=str(BASE_DIR / "analysis_stats.json"), help="Where to save aggregated JSON stats.")
    parser.add_argument("--figure-file", default=str(BASE_DIR / "summary_figure.png"), help="Where to save the summary figure.")
    parser.add_argument("--report-file", default=str(BASE_DIR / "results_report.md"), help="Where to save the markdown report.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    df = load_results(args.results_file)
    stats = {
        "experiment_1": experiment_1_stats(df),
        "experiment_2": experiment_2_stats(df),
        "experiment_3": experiment_3_stats(df),
        "experiment_4": experiment_4_stats(df),
        "reasoning": reasoning_stats(df),
        "cost": cost_stats(df),
    }

    Path(args.stats_file).write_text(json.dumps(stats, indent=2), encoding="utf-8")
    make_summary_figure(df, args.figure_file)
    write_report(stats, args.report_file)

    print(f"Loaded {len(df)} rows from {args.results_file}")
    print(f"Saved {args.stats_file}")
    print(f"Saved {args.figure_file}")
    print(f"Saved {args.report_file}")


if __name__ == "__main__":
    main()
