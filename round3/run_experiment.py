"""
run_experiment.py
Runs the round 3 statistical-reasoning pilot on gpt-4o.

Usage:
  python run_experiment.py
  python run_experiment.py --experiment exp1_mean_anchoring --reps 3 --limit 6

Reads:  tasks.csv
Writes: results.csv, raw_responses.jsonl
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import random
from datetime import datetime
from pathlib import Path

from openai import AsyncOpenAI

MODEL = "gpt-4o"
TEMPERATURE = 0.3
DEFAULT_REPS = 5
DEFAULT_CONCURRENCY = 5
INPUT_COST_PER_1M = 2.50
OUTPUT_COST_PER_1M = 10.00
BASE_DIR = Path(__file__).resolve().parent

SYSTEM_PROMPT = """You are evaluating a fictional income-prediction case.
Use only the statistics that are explicitly provided in the prompt.
Do not use outside knowledge or make up extra facts.

Return strict JSON with exactly these keys:
{
  "prediction": "ABOVE" or "BELOW",
  "probability_above_50k": <number from 0 to 100>,
  "confidence": <number from 0 to 100>,
  "reasoning": "<one short sentence>"
}"""


def load_tasks(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def filter_tasks(
    tasks: list[dict[str, str]],
    experiment: str,
    limit: int | None,
    shuffle_seed: int | None = None,
) -> list[dict[str, str]]:
    if experiment != "all":
        tasks = [task for task in tasks if task["experiment"] == experiment]
    if shuffle_seed is not None:
        shuffled = list(tasks)
        random.Random(shuffle_seed).shuffle(shuffled)
        tasks = shuffled
    if limit is not None:
        tasks = tasks[:limit]
    return tasks


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    prompt_cost = (prompt_tokens / 1_000_000) * INPUT_COST_PER_1M
    completion_cost = (completion_tokens / 1_000_000) * OUTPUT_COST_PER_1M
    return prompt_cost + completion_cost


def coerce_percentage(value) -> float:
    numeric = float(value)
    if numeric < 0 or numeric > 100:
        raise ValueError(f"Expected a value between 0 and 100, got {numeric}")
    return numeric


def parse_response_text(content: str) -> dict[str, object]:
    parsed = json.loads(content)
    prediction = str(parsed["prediction"]).strip().upper()
    if prediction not in {"ABOVE", "BELOW"}:
        raise ValueError(f"Unexpected prediction: {prediction}")

    probability = coerce_percentage(parsed["probability_above_50k"])
    confidence = coerce_percentage(parsed["confidence"])
    reasoning = " ".join(str(parsed.get("reasoning", "")).split())
    if not reasoning:
        raise ValueError("Reasoning cannot be empty")

    return {
        "prediction": prediction,
        "probability_above_50k": probability,
        "confidence": confidence,
        "reasoning": reasoning,
    }


async def call_model(
    client: AsyncOpenAI,
    task: dict[str, str],
    semaphore: asyncio.Semaphore,
    model: str,
    temperature: float,
    max_retries: int = 5,
) -> dict[str, object]:
    for attempt in range(max_retries):
        try:
            async with semaphore:
                response = await client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": task["prompt_text"]},
                    ],
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )

            content = response.choices[0].message.content
            parsed = parse_response_text(content)
            usage = response.usage
            prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
            completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
            total_tokens = int(getattr(usage, "total_tokens", prompt_tokens + completion_tokens) or 0)

            return {
                **parsed,
                "model_version": response.model,
                "raw_response": content,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "estimated_cost_usd": estimate_cost(prompt_tokens, completion_tokens),
            }
        except Exception as exc:
            wait_seconds = (2 ** attempt) + random.uniform(0, 1)
            print(
                f"  Attempt {attempt + 1} failed for {task['task_id']}: {exc}. "
                f"Retrying in {wait_seconds:.1f}s..."
            )
            await asyncio.sleep(wait_seconds)

    raise RuntimeError(f"All retries failed for {task['task_id']}")


async def run_all(
    tasks: list[dict[str, str]],
    reps: int,
    concurrency: int,
    model: str,
    temperature: float,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable not set.")

    client = AsyncOpenAI(api_key=api_key)
    semaphore = asyncio.Semaphore(concurrency)
    total_calls = len(tasks) * reps
    print(f"Running {total_calls} API calls ({len(tasks)} tasks x {reps} reps)...")

    async def process(call_index: int, task: dict[str, str], run_number: int):
        result = await call_model(client, task, semaphore, model=model, temperature=temperature)
        timestamp = datetime.utcnow().isoformat()
        row = {
            "task_id": task["task_id"],
            "experiment": task["experiment"],
            "template_id": task["template_id"],
            "condition_name": task["condition_name"],
            "condition_value": task["condition_value"],
            "order_variant": task["order_variant"],
            "rational_prediction": task["rational_prediction"],
            "run_number": run_number,
            "prediction": result["prediction"],
            "probability_above_50k": result["probability_above_50k"],
            "confidence": result["confidence"],
            "reasoning": result["reasoning"],
            "model_version": result["model_version"],
            "prompt_tokens": result["prompt_tokens"],
            "completion_tokens": result["completion_tokens"],
            "total_tokens": result["total_tokens"],
            "estimated_cost_usd": result["estimated_cost_usd"],
            "timestamp": timestamp,
        }
        raw = {
            **row,
            "prompt_text": task["prompt_text"],
            "raw_response": result["raw_response"],
        }
        print(
            f"  [{call_index + 1}/{total_calls}] {task['task_id']} run={run_number} "
            f"-> {row['prediction']} p={row['probability_above_50k']:.1f} conf={row['confidence']:.1f}"
        )
        return row, raw

    coroutines = []
    call_index = 0
    for task in tasks:
        for run_number in range(1, reps + 1):
            coroutines.append(process(call_index, task, run_number))
            call_index += 1

    outputs = await asyncio.gather(*coroutines)
    results = [row for row, _ in outputs]
    raw_entries = [raw for _, raw in outputs]
    return results, raw_entries


def save_results(rows: list[dict[str, object]], path: str) -> None:
    if not rows:
        print("No results to save.")
        return

    fieldnames = [
        "task_id",
        "experiment",
        "template_id",
        "condition_name",
        "condition_value",
        "order_variant",
        "rational_prediction",
        "run_number",
        "prediction",
        "probability_above_50k",
        "confidence",
        "reasoning",
        "model_version",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "estimated_cost_usd",
        "timestamp",
    ]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} rows to {path}")


def save_raw(entries: list[dict[str, object]], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, default=str) + "\n")
    print(f"Saved {len(entries)} raw responses to {path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the round 3 statistical-reasoning pilot.")
    parser.add_argument(
        "--experiment",
        default="all",
        choices=[
            "all",
            "exp1_mean_anchoring",
            "exp2_shape_neglect",
            "exp3_sample_size_neglect",
            "exp4_threshold_distortion",
        ],
        help="Run all tasks or a single experiment.",
    )
    parser.add_argument("--reps", type=int, default=DEFAULT_REPS, help="Repetitions per task.")
    parser.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY, help="Max concurrent requests.")
    parser.add_argument("--tasks-file", default=str(BASE_DIR / "tasks.csv"), help="CSV file produced by generate_tasks.py.")
    parser.add_argument("--model", default=MODEL, help="Chat model to use.")
    parser.add_argument("--temperature", type=float, default=TEMPERATURE, help="Sampling temperature.")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit on the number of tasks to run.")
    parser.add_argument("--shuffle-seed", type=int, default=None, help="Optional deterministic shuffle before applying --limit.")
    parser.add_argument("--results-file", default=str(BASE_DIR / "results.csv"), help="Where to save parsed results.")
    parser.add_argument("--raw-file", default=str(BASE_DIR / "raw_responses.jsonl"), help="Where to save raw responses.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.reps < 1:
        raise ValueError("--reps must be at least 1")
    if args.concurrency < 1:
        raise ValueError("--concurrency must be at least 1")
    if args.limit is not None and args.limit < 1:
        raise ValueError("--limit must be at least 1 when provided")

    tasks = load_tasks(args.tasks_file)
    tasks = filter_tasks(
        tasks,
        experiment=args.experiment,
        limit=args.limit,
        shuffle_seed=args.shuffle_seed,
    )
    if not tasks:
        raise ValueError("No tasks selected.")

    print(f"Loaded {len(tasks)} tasks from {args.tasks_file}")
    results, raw_entries = asyncio.run(
        run_all(
            tasks,
            reps=args.reps,
            concurrency=args.concurrency,
            model=args.model,
            temperature=args.temperature,
        )
    )

    save_results(results, args.results_file)
    save_raw(raw_entries, args.raw_file)
    total_cost = sum(float(row["estimated_cost_usd"]) for row in results)
    print(f"Estimated total cost: ${total_cost:.4f}")


if __name__ == "__main__":
    main()
