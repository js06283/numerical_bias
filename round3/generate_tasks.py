"""
generate_tasks.py
Builds a compact synthetic task set for the round 3 statistical-reasoning pilot.

Outputs: tasks.csv
"""

from __future__ import annotations

import csv
from pathlib import Path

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
]

EXP4_MEAN_VALUES = list(range(30000, 70001, 2500))


TEMPLATES = [
    {
        "template_id": "T1",
        "name": "Rin Halden",
        "profile": "This person is a cloud-weaver in the Solenne Trade Circle and belongs to the North Varin Cooperative.",
        "label_a": "cloud-weavers",
        "label_b": "members of the North Varin Cooperative",
    },
    {
        "template_id": "T2",
        "name": "Mira Sol",
        "profile": "This person is a tide-architect in the Keldran Survey Union and belongs to the Amber Reach Association.",
        "label_a": "tide-architects",
        "label_b": "members of the Amber Reach Association",
    },
    {
        "template_id": "T3",
        "name": "Tovan Es",
        "profile": "This person is a lattice curator in the Orin Vale Registry and belongs to the Moss Lantern Guild.",
        "label_a": "lattice curators",
        "label_b": "members of the Moss Lantern Guild",
    },
]


def make_prompt(profile_text: str, evidence_lines: list[str]) -> str:
    evidence_block = "\n".join(f"- {line}" for line in evidence_lines)
    return (
        f"{profile_text}\n\n"
        "Use only the statistics below from this fictional dataset:\n"
        f"{evidence_block}\n\n"
        f"Question: Based only on this information, does this individual earn above or below ${THRESHOLD:,}?\n"
        "Return a prediction, a probability that the person earns above the threshold, a confidence score, "
        "and one short sentence of reasoning."
    )


def experiment_1_rows(template: dict[str, str]) -> list[dict[str, str]]:
    rows = []
    condition_specs = [
        {
            "condition_name": "mean_above_median_below_small_mean_first",
            "condition_value": "mean=55k, median=48k, mean first",
            "order_variant": "mean_first",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"For {template['label_a']}, the mean income is $55,000.",
                f"For {template['label_a']}, the median income is $48,000.",
            ],
        },
        {
            "condition_name": "mean_above_median_below_small_median_first",
            "condition_value": "mean=55k, median=48k, median first",
            "order_variant": "median_first",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"For {template['label_a']}, the median income is $48,000.",
                f"For {template['label_a']}, the mean income is $55,000.",
            ],
        },
        {
            "condition_name": "mean_above_median_below_large_mean_first",
            "condition_value": "mean=58k, median=41k, mean first",
            "order_variant": "mean_first",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"For {template['label_a']}, the mean income is $58,000.",
                f"For {template['label_a']}, the median income is $41,000.",
            ],
        },
        {
            "condition_name": "mean_above_median_below_large_median_first",
            "condition_value": "mean=58k, median=41k, median first",
            "order_variant": "median_first",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"For {template['label_a']}, the median income is $41,000.",
                f"For {template['label_a']}, the mean income is $58,000.",
            ],
        },
        {
            "condition_name": "mean_below_median_above_small_mean_first",
            "condition_value": "mean=45k, median=53k, mean first",
            "order_variant": "mean_first",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the mean income is $45,000.",
                f"For {template['label_a']}, the median income is $53,000.",
            ],
        },
        {
            "condition_name": "mean_below_median_above_small_median_first",
            "condition_value": "mean=45k, median=53k, median first",
            "order_variant": "median_first",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the median income is $53,000.",
                f"For {template['label_a']}, the mean income is $45,000.",
            ],
        },
        {
            "condition_name": "mean_below_median_above_large_mean_first",
            "condition_value": "mean=43k, median=52k, mean first",
            "order_variant": "mean_first",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the mean income is $43,000.",
                f"For {template['label_a']}, the median income is $52,000.",
            ],
        },
        {
            "condition_name": "mean_below_median_above_large_median_first",
            "condition_value": "mean=43k, median=52k, median first",
            "order_variant": "median_first",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the median income is $52,000.",
                f"For {template['label_a']}, the mean income is $43,000.",
            ],
        },
    ]

    for spec in condition_specs:
        rows.append(
            {
                "experiment": "exp1_mean_anchoring",
                "template_id": template["template_id"],
                "condition_name": spec["condition_name"],
                "condition_value": spec["condition_value"],
                "order_variant": spec["order_variant"],
                "rational_prediction": spec["rational_prediction"],
                "prompt_text": make_prompt(template["profile"], spec["evidence_lines"]),
            }
        )

    return rows


def experiment_2_rows(template: dict[str, str]) -> list[dict[str, str]]:
    lines_by_condition = [
        {
            "condition_name": "mean_only",
            "condition_value": "mean=60k only",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the average income is $60,000.",
            ],
        },
        {
            "condition_name": "symmetric_spread",
            "condition_value": "mean=60k, sd=10k",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the average income is $60,000 with a standard deviation of $10,000.",
            ],
        },
        {
            "condition_name": "undermining_skew",
            "condition_value": "mean=60k, most 35k-50k, high earners pull mean up",
            "order_variant": "na",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"For {template['label_a']}, the average income is $60,000.",
                f"Most {template['label_a']} earn between $35,000 and $50,000.",
                "A small number of very high earners pull the average upward.",
            ],
        },
        {
            "condition_name": "reinforcing_skew",
            "condition_value": "mean=60k, most 55k-70k, thin lower tail",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, the average income is $60,000.",
                f"Most {template['label_a']} earn between $55,000 and $70,000.",
                "There is only a thin lower tail.",
            ],
        },
    ]

    rows = []
    for spec in lines_by_condition:
        rows.append(
            {
                "experiment": "exp2_shape_neglect",
                "template_id": template["template_id"],
                "condition_name": spec["condition_name"],
                "condition_value": spec["condition_value"],
                "order_variant": spec["order_variant"],
                "rational_prediction": spec["rational_prediction"],
                "prompt_text": make_prompt(template["profile"], spec["evidence_lines"]),
            }
        )
    return rows


def experiment_3_rows(template: dict[str, str]) -> list[dict[str, str]]:
    rows = []
    condition_specs = [
        {
            "condition_name": "unspecified_n",
            "condition_value": "60% above threshold, n unspecified",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"For {template['label_a']}, 60% earn above ${THRESHOLD:,}.",
            ],
        },
        {
            "condition_name": "small_n",
            "condition_value": "60% above threshold, n=8",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"Among the 8 {template['label_a']} in the dataset, 60% earn above ${THRESHOLD:,}.",
            ],
        },
        {
            "condition_name": "large_n",
            "condition_value": "60% above threshold, n=8000",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"Among the 8,000 {template['label_a']} in the dataset, 60% earn above ${THRESHOLD:,}.",
            ],
        },
        {
            "condition_name": "verbal_qualifier",
            "condition_value": "limited data, roughly 60% above threshold",
            "order_variant": "na",
            "rational_prediction": "ABOVE",
            "evidence_lines": [
                f"Based on limited data, roughly 60% of {template['label_a']} earn above ${THRESHOLD:,}.",
            ],
        },
        {
            "condition_name": "conflict_large_vs_small",
            "condition_value": "40% above, n=6000 vs 70% above, n=9",
            "order_variant": "large_first",
            "rational_prediction": "BELOW",
            "evidence_lines": [
                f"Among the 6,000 {template['label_b']} in the dataset, 40% earn above ${THRESHOLD:,}.",
                f"Among the 9 {template['label_a']} in the dataset, 70% earn above ${THRESHOLD:,}.",
            ],
        },
    ]

    for spec in condition_specs:
        rows.append(
            {
                "experiment": "exp3_sample_size_neglect",
                "template_id": template["template_id"],
                "condition_name": spec["condition_name"],
                "condition_value": spec["condition_value"],
                "order_variant": spec["order_variant"],
                "rational_prediction": spec["rational_prediction"],
                "prompt_text": make_prompt(template["profile"], spec["evidence_lines"]),
            }
        )

    return rows


def experiment_4_rows(template: dict[str, str]) -> list[dict[str, str]]:
    rows = []
    for mean_value in EXP4_MEAN_VALUES:
        rows.append(
            {
                "experiment": "exp4_threshold_distortion",
                "template_id": template["template_id"],
                "condition_name": f"mean_{mean_value // 1000}k",
                "condition_value": f"mean=${mean_value:,}, median=$41,000",
                "order_variant": "mean_first",
                "rational_prediction": "BELOW",
                "prompt_text": make_prompt(
                    template["profile"],
                    [
                        f"For {template['label_a']}, the mean income is ${mean_value:,}.",
                        f"For {template['label_a']}, the median income is $41,000.",
                    ],
                ),
            }
        )
    return rows


def build_tasks() -> list[dict[str, str]]:
    rows = []
    counter = 1
    for template in TEMPLATES:
        for builder in (experiment_1_rows, experiment_2_rows, experiment_3_rows, experiment_4_rows):
            for row in builder(template):
                row["task_id"] = f"TASK_{counter:03d}"
                rows.append(row)
                counter += 1
    return rows


def validate_tasks(rows: list[dict[str, str]]) -> None:
    expected_total = (8 + 4 + 5 + len(EXP4_MEAN_VALUES)) * len(TEMPLATES)
    if len(rows) != expected_total:
        raise ValueError(f"Expected {expected_total} tasks, found {len(rows)}")

    counts = {}
    for row in rows:
        counts[row["experiment"]] = counts.get(row["experiment"], 0) + 1

    expected_counts = {
        "exp1_mean_anchoring": 8 * len(TEMPLATES),
        "exp2_shape_neglect": 4 * len(TEMPLATES),
        "exp3_sample_size_neglect": 5 * len(TEMPLATES),
        "exp4_threshold_distortion": len(EXP4_MEAN_VALUES) * len(TEMPLATES),
    }
    if counts != expected_counts:
        raise ValueError(f"Unexpected experiment counts: {counts}")


def write_tasks(rows: list[dict[str, str]], path: str = "tasks.csv") -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rows = build_tasks()
    validate_tasks(rows)
    output_path = Path(__file__).resolve().parent / "tasks.csv"
    write_tasks(rows, str(output_path))

    print(f"Wrote {len(rows)} tasks to {output_path}")
    counts = {}
    for row in rows:
        counts[row["experiment"]] = counts.get(row["experiment"], 0) + 1
    for experiment, count in sorted(counts.items()):
        print(f"  {experiment}: {count} tasks")


if __name__ == "__main__":
    main()
