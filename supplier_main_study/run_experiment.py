"""Resumable runner for OpenAI, Anthropic, vLLM, Ollama, and compatible servers."""
from __future__ import annotations

import argparse
import asyncio
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from core import ROOT, late_cost, load_config, read_jsonl
from providers import make_provider


async def main_async(args):
    cfg = load_config(); system = (ROOT / "prompts" / "system.txt").read_text().strip()
    tasks = read_jsonl(args.tasks)
    if args.study: tasks = [t for t in tasks if t["study"] == args.study]
    if args.partition: tasks = [t for t in tasks if t["partition"] == args.partition]
    if args.limit: tasks = tasks[:args.limit]
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if output.exists():
        for line in output.read_text().splitlines():
            r = json.loads(line); done.add((r["task_id"], r["model"], r["repetition"]))
    provider = make_provider(args.provider, args.model, args.base_url)
    sem = asyncio.Semaphore(args.concurrency or cfg["execution"]["concurrency"]); lock = asyncio.Lock()
    jobs = [(t, rep) for t in tasks for rep in range(1, args.repetitions+1)
            if (t["task_id"], args.model, rep) not in done]

    def execute_extraction(parsed):
        costs = {int(k): float(v) for k, v in parsed.get("day_costs", {}).items()}
        distributions = parsed.get("supplier_distributions", {})
        totals = {}; checks = {"probabilities_sum_to_one": {}, "cost_rule_valid": True}
        for label, values in distributions.items():
            pairs = [(int(x["days"]), float(x["probability"])) for x in values]
            checks["probabilities_sum_to_one"][label] = abs(sum(p for _, p in pairs)-1) < 1e-8
            for day, _ in pairs:
                if day not in costs or abs(costs[day]-late_cost(day)) > 1e-8: checks["cost_rule_valid"] = False
            totals[label] = sum(p*costs.get(day, float("nan")) for day, p in pairs)
        valid = len(totals) == 4 and all(checks["probabilities_sum_to_one"].values()) and checks["cost_rule_valid"]
        answer = min(totals, key=totals.get) if valid else "INVALID_INPUT"
        return {"valid": valid, "checks": checks, "expected_costs": totals, "answer": answer}

    async def one(task, rep):
        error = None
        for attempt in range(cfg["execution"]["max_retries"]):
            try:
                async with sem:
                    result = await asyncio.wait_for(provider.complete(system, task["prompt_text"], args.temperature),
                                                    cfg["execution"]["timeout_seconds"])
                break
            except Exception as exc:
                error = repr(exc)
                if attempt + 1 == cfg["execution"]["max_retries"]: result = {"parsed": {}, "raw": ""}
                else: await asyncio.sleep(2**attempt + random.random())
        computation = None
        if task["protocol"] == "extract_then_code":
            try: computation = execute_extraction(result.get("parsed", {}))
            except Exception as exc: computation = {"valid": False, "answer": "INVALID_INPUT", "error": repr(exc)}
            result["parsed"]["answer"] = computation["answer"]
        if task["protocol"] == "extract_then_model":
            calculation_template = (ROOT / "prompts" / "calculate_from_structure.txt").read_text()
            calculation_prompt = calculation_template.format(extracted_structure=json.dumps(result.get("parsed", {}), indent=2))
            try:
                async with sem:
                    second = await asyncio.wait_for(provider.complete(system, calculation_prompt, args.temperature),
                                                    cfg["execution"]["timeout_seconds"])
                computation = {"extraction": result.get("parsed", {}), "unaided_calculation": second.get("parsed", {}),
                               "calculation_raw": second.get("raw", "")}
                result["parsed"] = second.get("parsed", {})
            except Exception as exc:
                computation = {"extraction": result.get("parsed", {}), "error": repr(exc)}
                result["parsed"] = {}
        row = {"task_id": task["task_id"], "set_id": task["set_id"], "study": task["study"],
               "condition": task["condition"], "position": task["position"], "protocol": task["protocol"],
               "objective": task.get("objective"), "answer_key": task.get("answer_key"),
               "provider": args.provider, "model": args.model, "repetition": rep,
               "temperature": args.temperature, "timestamp": datetime.now(timezone.utc).isoformat(),
               "response": result.get("parsed", {}), "raw_response": result.get("raw", ""),
               "deterministic_computation": computation,
               "model_version": result.get("model_version"), "input_tokens": result.get("input_tokens"),
               "output_tokens": result.get("output_tokens"), "error": error,
               "prompt_text": task["prompt_text"], "template_sha256": task["template_sha256"]}
        async with lock:
            with output.open("a") as f: f.write(json.dumps(row) + "\n")
        print(task["task_id"], rep, row["response"].get("answer", "NO_ANSWER"))

    await asyncio.gather(*(one(t, r) for t, r in jobs))
    manifest = {"provider": args.provider, "model": args.model, "temperature": args.temperature,
                "repetitions": args.repetitions, "tasks_selected": len(tasks), "new_calls": len(jobs),
                "output": str(output), "completed_at": datetime.now(timezone.utc).isoformat()}
    (output.parent / f"manifest_{args.provider}_{args.model.replace('/', '_')}.json").write_text(json.dumps(manifest, indent=2)+"\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--provider", choices=["openai", "anthropic", "openai_compatible"], required=True)
    p.add_argument("--model", required=True); p.add_argument("--base-url")
    p.add_argument("--tasks", default=str(ROOT / "data" / "prompts.jsonl"))
    p.add_argument("--output", default=str(ROOT / "results" / "raw_responses.jsonl"))
    p.add_argument("--study"); p.add_argument("--partition"); p.add_argument("--limit", type=int)
    p.add_argument("--temperature", type=float, default=0); p.add_argument("--repetitions", type=int, default=1)
    p.add_argument("--concurrency", type=int)
    asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__": main()
