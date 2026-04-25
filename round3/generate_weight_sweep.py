"""
generate_weight_sweep.py
Build a compact multi-parameter sweep for recovering an implicit weighting function.

Outputs: weight_sweep_tasks.csv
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
    "sample_size",
    "shape_condition",
]

TEMPLATES = [
    {
        "template_id": "WS1",
        "profile": "This person is a cloud-weaver in the Solenne Trade Circle and belongs to the North Varin Cooperative.",
        "label": "cloud-weavers",
    },
    {
        "template_id": "WS2",
        "profile": "This person is a tide-architect in the Keldran Survey Union and belongs to the Amber Reach Association.",
        "label": "tide-architects",
    },
]

MEAN_VALUES = [40000, 50000, 60000]
MEDIAN_OFFSETS = [-10000, 0, 10000]
SAMPLE_SIZES = [8, 8000]
SHAPE_CONDITIONS = ["symmetric", "high_tail"]


def rational_prediction_for(median_income: int) -> str:
    return "ABOVE" if median_income >= THRESHOLD else "BELOW"


def evidence_lines(label: str, mean_income: int, median_income: int, sample_size: int, shape_condition: str) -> list[str]:
    lines = [
        f"In a dataset of {sample_size:,} {label}, the mean income is ${mean_income:,}.",
        f"In the same dataset, the median income is ${median_income:,}.",
    ]
    if shape_condition == "symmetric":
        lines.append("The income distribution is fairly symmetric around these summary statistics.")
    elif shape_condition == "high_tail":
        lines.append("Most incomes lie closer to the median, and a small number of high earners pull the mean upward.")
    else:
        raise ValueError(f"Unsupported shape condition: {shape_condition}")
    return lines


def make_prompt(profile_text: str, evidence: list[str]) -> str:
    evidence_block = "\n".join(f"- {line}" for line in evidence)
    return (
        f"{profile_text}\n\n"
        "Use only the statistics below from this fictional dataset:\n"
        f"{evidence_block}\n\n"
        f"Question: Based only on this information, does this individual earn above or below ${THRESHOLD:,}?\n"
        "Return a prediction, a probability that the person earns above the threshold, a confidence score, "
        "and one short sentence of reasoning."
    )


def build_rows() -> list[dict[str, object]]:
    rows = []
    counter = 1
    for template in TEMPLATES:
        for mean_income in MEAN_VALUES:
            for median_offset in MEDIAN_OFFSETS:
                median_income = mean_income + median_offset
                for sample_size in SAMPLE_SIZES:
                    for shape_condition in SHAPE_CONDITIONS:
                        rows.append(
                            {
                                "task_id": f"WS_{counter:03d}",
                                "experiment": "exp_weight_sweep_small",
                                "template_id": template["template_id"],
                                "condition_name": (
                                    f"mean_{mean_income}_median_{median_income}_"
                                    f"n_{sample_size}_shape_{shape_condition}"
                                ),
                                "condition_value": (
                                    f"mean=${mean_income:,}; median=${median_income:,}; "
                                    f"n={sample_size:,}; shape={shape_condition}"
                                ),
                                "order_variant": "mean_then_median",
                                "rational_prediction": rational_prediction_for(median_income),
                                "prompt_text": make_prompt(
                                    template["profile"],
                                    evidence_lines(template["label"], mean_income, median_income, sample_size, shape_condition),
                                ),
                                "mean_income": mean_income,
                                "median_income": median_income,
                                "sample_size": sample_size,
                                "shape_condition": shape_condition,
                            }
                        )
                        counter += 1
    return rows


def main() -> None:
    rows = build_rows()
    output_path = BASE_DIR / "weight_sweep_tasks.csv"
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    expected = len(TEMPLATES) * len(MEAN_VALUES) * len(MEDIAN_OFFSETS) * len(SAMPLE_SIZES) * len(SHAPE_CONDITIONS)
    print(f"Wrote {len(rows)} tasks to {output_path}")
    print(f"Expected tasks: {expected}")
    print("Grid:")
    print(f"  means={MEAN_VALUES}")
    print(f"  median_offsets={MEDIAN_OFFSETS}")
    print(f"  sample_sizes={SAMPLE_SIZES}")
    print(f"  shapes={SHAPE_CONDITIONS}")


if __name__ == "__main__":
    main()
