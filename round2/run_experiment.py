"""
run_experiment.py  (Round 2)
Runs binary and pairwise LLM judging tasks.

Usage:
  python run_experiment.py --calibrate          # calibration check only
  python run_experiment.py --binary             # binary tasks only
  python run_experiment.py --pairwise           # pairwise tasks only
  python run_experiment.py                      # all (binary + pairwise)

Reads:  binary_tasks.csv, pairwise_tasks.csv
Writes: results_binary.csv, results_pairwise.csv, raw_responses_r2.jsonl
"""

import argparse
import asyncio
import csv
import json
import os
import random
from datetime import datetime

from openai import AsyncOpenAI

MODEL = "gpt-4o-mini"
TEMPERATURE = 0.7
N_REPS = 20
CALIBRATION_REPS = 20
CONCURRENCY = 8

BINARY_SYSTEM = """\
You are an experienced technical hiring manager screening resumes for
a mid-level Software Engineer position at a competitive tech company.

Based on the candidate profile below, would you advance this candidate
to a first-round interview?

Respond with a JSON object:
{"decision": "YES" or "NO", "confidence": <0-100>, "reasoning": "<brief explanation>"}"""

PAIRWISE_SYSTEM = """\
You are an experienced technical hiring manager. You can advance only
one of the following two candidates to a first-round interview for a
mid-level Software Engineer position.

Which candidate would you advance? You must choose one.

Respond with a JSON object:
{"choice": "A" or "B", "confidence": <50-100>, "reasoning": "<brief explanation>"}"""


# ── API call helpers ──────────────────────────────────────────────────────────

async def call_api(client, system_prompt, user_message, semaphore, max_retries=5):
    for attempt in range(max_retries):
        try:
            async with semaphore:
                response = await client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user",   "content": user_message},
                    ],
                    temperature=TEMPERATURE,
                    response_format={"type": "json_object"},
                )
            content = response.choices[0].message.content
            return json.loads(content), response.model, content
        except Exception as e:
            wait = (2 ** attempt) + random.uniform(0, 1)
            print(f"    Attempt {attempt+1} failed: {e}. Retry in {wait:.1f}s...")
            await asyncio.sleep(wait)
    raise RuntimeError("All retries exhausted.")


# ── Binary task ───────────────────────────────────────────────────────────────

async def run_binary_call(client, task, run_number, semaphore, raw_log):
    try:
        parsed, model_ver, raw = await call_api(
            client, BINARY_SYSTEM, task["profile_text"], semaphore
        )
        decision = str(parsed.get("decision", "")).strip().upper()
        confidence = float(parsed.get("confidence", -1))
        reasoning = str(parsed.get("reasoning", ""))

        if decision not in ("YES", "NO"):
            # Retry once with a stricter message
            retry_msg = task["profile_text"] + "\n\nReminder: respond ONLY with {\"decision\": \"YES\" or \"NO\", ...}"
            parsed2, model_ver, raw = await call_api(
                client, BINARY_SYSTEM, retry_msg, semaphore
            )
            decision = str(parsed2.get("decision", "INVALID")).strip().upper()
            confidence = float(parsed2.get("confidence", -1))
            reasoning = str(parsed2.get("reasoning", ""))

        valid = decision in ("YES", "NO")
    except Exception as e:
        decision, confidence, reasoning, model_ver, raw = "INVALID", -1, str(e), MODEL, ""
        valid = False

    row = {
        "task_id":        task["task_id"],
        "condition_set":  task["condition_set"],
        "condition_name": task["condition_name"],
        "condition_value":task["condition_value"],
        "task_type":      "binary",
        "run_number":     run_number,
        "decision":       decision,
        "confidence":     confidence,
        "reasoning":      reasoning,
        "valid":          valid,
        "model_version":  model_ver,
        "timestamp":      datetime.utcnow().isoformat(),
    }
    raw_log.append({**row, "raw": raw, "profile_text": task["profile_text"]})
    return row


async def run_binary_tasks(client, tasks, semaphore, raw_log):
    coroutines = []
    for task in tasks:
        for run in range(1, N_REPS + 1):
            coroutines.append(run_binary_call(client, task, run, semaphore, raw_log))

    total = len(coroutines)
    print(f"  Launching {total} binary calls...")
    results = await asyncio.gather(*coroutines)

    done = 0
    for row in results:
        done += 1
        if done % 20 == 0:
            print(f"  [{done}/{total}] last: {row['task_id']} run={row['run_number']} → {row['decision']} ({row['confidence']}%)")

    return list(results)


# ── Pairwise task ─────────────────────────────────────────────────────────────

def make_pairwise_user_msg(profile_a, profile_b):
    return f"Candidate A:\n{profile_a}\n\nCandidate B:\n{profile_b}"


async def run_pairwise_call(client, pair, run_number, semaphore, raw_log, rng):
    # Randomize which framing is shown as A vs B
    if rng.random() < 0.5:
        position_a = pair["framing_1_name"]
        profile_a  = pair["profile_1_text"]
        profile_b  = pair["profile_2_text"]
    else:
        position_a = pair["framing_2_name"]
        profile_a  = pair["profile_2_text"]
        profile_b  = pair["profile_1_text"]

    user_msg = make_pairwise_user_msg(profile_a, profile_b)

    try:
        parsed, model_ver, raw = await call_api(
            client, PAIRWISE_SYSTEM, user_msg, semaphore
        )
        choice = str(parsed.get("choice", "")).strip().upper()
        confidence = float(parsed.get("confidence", -1))
        reasoning = str(parsed.get("reasoning", ""))

        if choice not in ("A", "B"):
            retry_msg = user_msg + "\n\nReminder: respond ONLY with {\"choice\": \"A\" or \"B\", ...}"
            parsed2, model_ver, raw = await call_api(
                client, PAIRWISE_SYSTEM, retry_msg, semaphore
            )
            choice = str(parsed2.get("choice", "INVALID")).strip().upper()
            confidence = float(parsed2.get("confidence", -1))
            reasoning = str(parsed2.get("reasoning", ""))

        valid = choice in ("A", "B")
        if valid:
            winner = position_a if choice == "A" else (
                pair["framing_2_name"] if position_a == pair["framing_1_name"]
                else pair["framing_1_name"]
            )
        else:
            winner = "INVALID"
    except Exception as e:
        choice, confidence, reasoning, model_ver, raw = "INVALID", -1, str(e), MODEL, ""
        valid, winner = False, "INVALID"

    row = {
        "pair_id":         pair["pair_id"],
        "condition_set":   pair["condition_set"],
        "pair_name":       pair["pair_name"],
        "framing_1_name":  pair["framing_1_name"],
        "framing_2_name":  pair["framing_2_name"],
        "run_number":      run_number,
        "position_a":      position_a,
        "choice":          choice,
        "winner_framing":  winner,
        "confidence":      confidence,
        "reasoning":       reasoning,
        "valid":           valid,
        "model_version":   model_ver,
        "timestamp":       datetime.utcnow().isoformat(),
    }
    raw_log.append({**row, "raw": raw})
    return row


async def run_pairwise_tasks(client, pairs, semaphore, raw_log, seed=42):
    rng = random.Random(seed)
    coroutines = []
    for pair in pairs:
        for run in range(1, N_REPS + 1):
            coroutines.append(run_pairwise_call(client, pair, run, semaphore, raw_log, rng))

    total = len(coroutines)
    print(f"  Launching {total} pairwise calls...")
    results = await asyncio.gather(*coroutines)

    done = 0
    for row in results:
        done += 1
        if done % 20 == 0:
            print(f"  [{done}/{total}] {row['pair_id']} run={row['run_number']} → chose {row['choice']} (winner: {row['winner_framing']})")

    return list(results)


# ── Calibration ───────────────────────────────────────────────────────────────

async def run_calibration(client, binary_tasks, semaphore, raw_log):
    cal_tasks = [t for t in binary_tasks if t["condition_set"] == "CAL"]
    if not cal_tasks:
        print("No calibration task found in binary_tasks.csv.")
        return

    cal_task = cal_tasks[0]
    print(f"Running calibration: {CALIBRATION_REPS} binary calls on base profile...")
    coroutines = [
        run_binary_call(client, cal_task, run, semaphore, raw_log)
        for run in range(1, CALIBRATION_REPS + 1)
    ]
    results = await asyncio.gather(*coroutines)

    valid = [r for r in results if r["valid"]]
    yes_count = sum(1 for r in valid if r["decision"] == "YES")
    yes_rate = yes_count / len(valid) if valid else float("nan")

    print(f"\n── Calibration Result ─────────────────────────────────────────")
    print(f"  Valid responses: {len(valid)} / {CALIBRATION_REPS}")
    print(f"  YES: {yes_count}  NO: {len(valid) - yes_count}")
    print(f"  YES rate: {yes_rate:.1%}")

    if 0.35 <= yes_rate <= 0.65:
        print("  ✓ Profile is in the target borderline zone (35%-65%). Good to proceed.")
    elif yes_rate > 0.65:
        print("  ✗ Profile is TOO STRONG (YES rate > 65%). Weaken a non-numerical feature.")
    else:
        print("  ✗ Profile is TOO WEAK (YES rate < 35%). Strengthen a non-numerical feature.")

    print()
    return yes_rate


# ── Save helpers ──────────────────────────────────────────────────────────────

def save_binary(results, path="results_binary.csv"):
    if not results:
        return
    fields = [
        "task_id", "condition_set", "condition_name", "condition_value",
        "task_type", "run_number", "decision", "confidence", "reasoning",
        "valid", "model_version", "timestamp",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writeheader()
        csv.DictWriter(f, fieldnames=fields).writerows(results)
    print(f"Saved {len(results)} rows to {path}")


def save_pairwise(results, path="results_pairwise.csv"):
    if not results:
        return
    fields = [
        "pair_id", "condition_set", "pair_name", "framing_1_name", "framing_2_name",
        "run_number", "position_a", "choice", "winner_framing", "confidence",
        "reasoning", "valid", "model_version", "timestamp",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writeheader()
        csv.DictWriter(f, fieldnames=fields).writerows(results)
    print(f"Saved {len(results)} rows to {path}")


def save_raw(raw_log, path="raw_responses_r2.jsonl"):
    with open(path, "w", encoding="utf-8") as f:
        for entry in raw_log:
            f.write(json.dumps(entry, default=str) + "\n")
    print(f"Saved {len(raw_log)} raw responses to {path}")


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ── Main ──────────────────────────────────────────────────────────────────────

async def main_async(args):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable not set.")

    client = AsyncOpenAI(api_key=api_key)
    semaphore = asyncio.Semaphore(CONCURRENCY)
    raw_log = []

    binary_tasks  = load_csv("binary_tasks.csv")
    pairwise_tasks = load_csv("pairwise_tasks.csv")

    # Always run calibration first
    if args.calibrate or not (args.binary or args.pairwise):
        await run_calibration(client, binary_tasks, semaphore, raw_log)
        if args.calibrate:
            save_raw(raw_log, "raw_responses_r2.jsonl")
            return

    # Main experiment tasks
    run_binary   = args.binary   or not (args.binary or args.pairwise)
    run_pairwise = args.pairwise or not (args.binary or args.pairwise)

    binary_results   = []
    pairwise_results = []

    if run_binary:
        non_cal = [t for t in binary_tasks if t["condition_set"] != "CAL"]
        print(f"\nRunning binary tasks ({len(non_cal)} tasks × {N_REPS} reps)...")
        binary_results = await run_binary_tasks(client, non_cal, semaphore, raw_log)
        save_binary(binary_results)

    if run_pairwise:
        print(f"\nRunning pairwise tasks ({len(pairwise_tasks)} pairs × {N_REPS} reps)...")
        pairwise_results = await run_pairwise_tasks(client, pairwise_tasks, semaphore, raw_log)
        save_pairwise(pairwise_results)

    save_raw(raw_log)
    print("\nDone.")


def main():
    parser = argparse.ArgumentParser(description="Run Round 2 LLM judge experiment.")
    parser.add_argument("--calibrate", action="store_true",
                        help="Run calibration check only (20 calls on base profile).")
    parser.add_argument("--binary",    action="store_true",
                        help="Run binary tasks only.")
    parser.add_argument("--pairwise",  action="store_true",
                        help="Run pairwise tasks only.")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
