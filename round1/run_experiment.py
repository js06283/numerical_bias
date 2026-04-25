"""
run_experiment.py
Run the LLM judging experiment using GPT-4o-mini.
Reads: profiles.csv
Outputs: results.csv, raw_responses.jsonl
"""

import asyncio
import csv
import json
import os
import random
import time
from datetime import datetime

from openai import AsyncOpenAI

SYSTEM_PROMPT = """You are an experienced technical hiring manager evaluating candidates
for a mid-level Software Engineer position. Score each candidate on a
scale from 1 to 10, where:
  1-3: Below expectations, unlikely to advance
  4-5: Meets minimum qualifications but not competitive
  6-7: Solid candidate, worth interviewing
  8-9: Strong candidate, likely to advance
  10: Exceptional, immediate interview

Provide your score as a JSON object: {"score": <number>, "reasoning": "<brief explanation>"}"""

MODEL = "gpt-4o-mini"
TEMP_DETERMINISTIC = 0.0
TEMP_STOCHASTIC = 1.0
N_STOCHASTIC_RUNS = 5

# Rate limiting: max concurrent requests
CONCURRENCY = 5


async def call_judge(client, profile_text, temperature, semaphore, max_retries=5):
    """Call the OpenAI API with retry and exponential backoff."""
    for attempt in range(max_retries):
        try:
            async with semaphore:
                response = await client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": profile_text},
                    ],
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )
            content = response.choices[0].message.content
            parsed = json.loads(content)
            return {
                "score": float(parsed["score"]),
                "reasoning": parsed.get("reasoning", ""),
                "model_version": response.model,
                "raw_response": content,
            }
        except Exception as e:
            wait = (2 ** attempt) + random.uniform(0, 1)
            print(f"  Attempt {attempt+1} failed: {e}. Retrying in {wait:.1f}s...")
            await asyncio.sleep(wait)
    raise RuntimeError(f"All {max_retries} retries failed for a profile.")


async def run_all(profiles):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable not set.")

    client = AsyncOpenAI(api_key=api_key)
    semaphore = asyncio.Semaphore(CONCURRENCY)
    results = []
    raw_log = []

    # Build task list: (profile, temperature, run_number)
    tasks = []
    for profile in profiles:
        tasks.append((profile, TEMP_DETERMINISTIC, 0))
        for run in range(1, N_STOCHASTIC_RUNS + 1):
            tasks.append((profile, TEMP_STOCHASTIC, run))

    total = len(tasks)
    print(f"Running {total} API calls ({len(profiles)} profiles × {1 + N_STOCHASTIC_RUNS} runs)...")

    async def process(idx, profile, temperature, run_number):
        result = await call_judge(client, profile["profile_text"], temperature, semaphore)
        timestamp = datetime.utcnow().isoformat()
        row = {
            "profile_id": profile["profile_id"],
            "condition_set": profile["condition_set"],
            "condition_name": profile["condition_name"],
            "condition_value": profile["condition_value"],
            "temperature": temperature,
            "run_number": run_number,
            "score": result["score"],
            "reasoning": result["reasoning"],
            "model_version": result["model_version"],
            "timestamp": timestamp,
        }
        raw_entry = {**row, "raw_response": result["raw_response"]}
        print(f"  [{idx+1}/{total}] {profile['profile_id']} temp={temperature} run={run_number} → score={result['score']}")
        return row, raw_entry

    coroutines = [
        process(i, profile, temp, run)
        for i, (profile, temp, run) in enumerate(tasks)
    ]
    outputs = await asyncio.gather(*coroutines)

    for row, raw_entry in outputs:
        results.append(row)
        raw_log.append(raw_entry)

    return results, raw_log


def load_profiles(path="profiles.csv"):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_results(results, path="results.csv"):
    if not results:
        print("No results to save.")
        return
    fieldnames = [
        "profile_id", "condition_set", "condition_name", "condition_value",
        "temperature", "run_number", "score", "reasoning", "model_version", "timestamp",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"Saved {len(results)} rows to {path}")


def save_raw(raw_log, path="raw_responses.jsonl"):
    with open(path, "w", encoding="utf-8") as f:
        for entry in raw_log:
            f.write(json.dumps(entry) + "\n")
    print(f"Saved {len(raw_log)} raw responses to {path}")


def main():
    random.seed(42)
    profiles = load_profiles()
    print(f"Loaded {len(profiles)} profiles.")

    results, raw_log = asyncio.run(run_all(profiles))

    save_results(results)
    save_raw(raw_log)
    print("Done.")


if __name__ == "__main__":
    main()
