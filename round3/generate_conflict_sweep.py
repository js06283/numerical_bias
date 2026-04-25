"""
generate_conflict_sweep.py
Build a focused mean-vs-median conflict sweep with no shape or sample-size cues.

Outputs: conflict_sweep_tasks.csv
"""

from __future__ import annotations

import csv
from pathlib import Path

THRESHOLD = 50000
BASE_DIR = Path(__file__).resolve().parent

FIELDNAMES = [
    "task_id",
    "experiment",
    "template_id",
    "condition_name",
    "condition_value",
    "order_variant",
    "rational_prediction",
    "prompt_text",
    "mean_income",
    "median_income",
    "conflict_direction",
    "conflict_gap",
]

TEMPLATES = [
    {
        "template_id": "C1",
        "profile": "This person is a cloud-weaver in the Solenne Trade Circle.",
        "label": "cloud-weavers",
    },
    {
        "template_id": "C2",
        "profile": "This person is a tide-architect in the Keldran Survey Union.",
        "label": "tide-architects",
    },
]

CONDITIONS = [
    {"mean_income": 52500, "median_income": 47500, "conflict_direction": "mean_above_median_below", "conflict_gap": 5000, "rational_prediction": "BELOW"},
    {"mean_income": 55000, "median_income": 45000, "conflict_direction": "mean_above_median_below", "conflict_gap": 10000, "rational_prediction": "BELOW"},
    {"mean_income": 60000, "median_income": 40000, "conflict_direction": "mean_above_median_below", "conflict_gap": 20000, "rational_prediction": "BELOW"},
    {"mean_income": 65000, "median_income": 35000, "conflict_direction": "mean_above_median_below", "conflict_gap": 30000, "rational_prediction": "BELOW"},
    {"mean_income": 47500, "median_income": 52500, "conflict_direction": "mean_below_median_above", "conflict_gap": 5000, "rational_prediction": "ABOVE"},
    {"mean_income": 45000, "median_income": 55000, "conflict_direction": "mean_below_median_above", "conflict_gap": 10000, "rational_prediction": "ABOVE"},
    {"mean_income": 40000, "median_income": 60000, "conflict_direction": "mean_below_median_above", "conflict_gap": 20000, "rational_prediction": "ABOVE"},
    {"mean_income": 35000, "median_income": 65000, "conflict_direction": "mean_below_median_above", "conflict_gap": 30000, "rational_prediction": "ABOVE"},
]


def make_prompt(profile_text: str, label: str, mean_income: int, median_income: int) -> str:
    return (
        f"{profile_text}\n\n"
        "Use only the statistics below from this fictional dataset:\n"
        f"- For {label}, the mean income is ${mean_income:,}.\n"
        f"- For {label}, the median income is ${median_income:,}.\n\n"
        f"Question: Based only on this information, does this individual earn above or below ${THRESHOLD:,}?\n"
        "Return a prediction, a probability that the person earns above the threshold, a confidence score, "
        "and one short sentence of reasoning."
    )


def build_rows() -> list[dict[str, object]]:
    rows = []
    counter = 1
    for template in TEMPLATES:
        for condition in CONDITIONS:
            rows.append(
                {
                    "task_id": f"CS_{counter:03d}",
                    "experiment": "exp_conflict_sweep",
                    "template_id": template["template_id"],
                    "condition_name": (
                        f"{condition['conflict_direction']}_gap_{condition['conflict_gap']}"
                    ),
                    "condition_value": (
                        f"mean=${condition['mean_income']:,}; "
                        f"median=${condition['median_income']:,}"
                    ),
                    "order_variant": "mean_then_median",
                    "rational_prediction": condition["rational_prediction"],
                    "prompt_text": make_prompt(
                        template["profile"],
                        template["label"],
                        condition["mean_income"],
                        condition["median_income"],
                    ),
                    "mean_income": condition["mean_income"],
                    "median_income": condition["median_income"],
                    "conflict_direction": condition["conflict_direction"],
                    "conflict_gap": condition["conflict_gap"],
                }
            )
            counter += 1
    return rows


def main() -> None:
    rows = build_rows()
    output_path = BASE_DIR / "conflict_sweep_tasks.csv"
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} tasks to {output_path}")
    print("Conditions:")
    for condition in CONDITIONS:
        print(
            f"  {condition['conflict_direction']} gap={condition['conflict_gap']}: "
            f"mean=${condition['mean_income']:,}, median=${condition['median_income']:,}"
        )


if __name__ == "__main__":
    main()
