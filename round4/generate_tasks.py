"""
generate_tasks.py
Build round 4 tasks for a conflict-only mean/median sweep with order manipulation.

Outputs: tasks.csv
"""

from __future__ import annotations

import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
THRESHOLD = 50000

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
]

TEMPLATES = [
    {
        "template_id": "R4_T1",
        "profile": "This person is a cloud-weaver in the Solenne Trade Circle.",
        "label": "cloud-weavers",
    },
    {
        "template_id": "R4_T2",
        "profile": "This person is a tide-architect in the Keldran Survey Union.",
        "label": "tide-architects",
    },
]

GRID_VALUES = [35000, 40000, 45000, 47500, 52500, 55000, 60000, 65000]


def make_prompt(profile_text: str, label: str, mean_income: int, median_income: int, order_variant: str) -> str:
    if order_variant == "mean_first":
        evidence_lines = [
            f"For {label}, the mean income is ${mean_income:,}.",
            f"For {label}, the median income is ${median_income:,}.",
        ]
    elif order_variant == "median_first":
        evidence_lines = [
            f"For {label}, the median income is ${median_income:,}.",
            f"For {label}, the mean income is ${mean_income:,}.",
        ]
    else:
        raise ValueError(f"Unsupported order variant: {order_variant}")

    evidence_block = "\n".join(f"- {line}" for line in evidence_lines)
    return (
        f"{profile_text}\n\n"
        "Use only the statistics below from this fictional dataset:\n"
        f"{evidence_block}\n\n"
        f"Question: Based only on this information, does this individual earn above or below ${THRESHOLD:,}?\n"
        "Return a prediction, a probability that the person earns above the threshold, a confidence score, "
        "and one short sentence of reasoning."
    )


def rational_prediction_for(median_income: int) -> str:
    return "ABOVE" if median_income > THRESHOLD else "BELOW"


def region_label(mean_income: int, median_income: int) -> str:
    if mean_income < THRESHOLD and median_income < THRESHOLD:
        return "both_below"
    if mean_income > THRESHOLD and median_income > THRESHOLD:
        return "both_above"
    if mean_income > THRESHOLD and median_income < THRESHOLD:
        return "mean_above_median_below"
    if mean_income < THRESHOLD and median_income > THRESHOLD:
        return "mean_below_median_above"
    return "borderline"


def build_tasks() -> list[dict[str, object]]:
    rows = []
    counter = 1
    for template in TEMPLATES:
        for order_variant in ("mean_first", "median_first"):
            for mean_income in GRID_VALUES:
                for median_income in GRID_VALUES:
                    rows.append(
                        {
                            "task_id": f"R4_{counter:03d}",
                            "experiment": "exp_mean_median_order_grid",
                            "template_id": template["template_id"],
                            "condition_name": f"mean_{mean_income}_median_{median_income}",
                            "condition_value": f"mean=${mean_income:,}; median=${median_income:,}",
                            "order_variant": order_variant,
                            "rational_prediction": rational_prediction_for(median_income),
                            "prompt_text": make_prompt(template["profile"], template["label"], mean_income, median_income, order_variant),
                            "mean_income": mean_income,
                            "median_income": median_income,
                            "conflict_direction": region_label(mean_income, median_income),
                        }
                    )
                    counter += 1
    return rows


def main() -> None:
    rows = build_tasks()
    output_path = BASE_DIR / "tasks.csv"
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} tasks to {output_path}")
    print("Grid:")
    print(f"  grid values: {GRID_VALUES}")
    print("  order variants: ['mean_first', 'median_first']")
    print(f"  templates: {len(TEMPLATES)}")


if __name__ == "__main__":
    main()
