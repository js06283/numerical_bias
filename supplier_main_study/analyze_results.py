"""Create compact per-model summaries and counterbalanced mitigation decisions."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from core import LETTERS, ROOT, read_jsonl


def mean(values): return sum(values)/len(values) if values else None


def main():
    p = argparse.ArgumentParser(); p.add_argument("--scored", default=str(ROOT/"results"/"scored_responses.csv"))
    p.add_argument("--output", default=str(ROOT/"reports"/"results_summary.json")); args = p.parse_args()
    with open(args.scored, newline="") as f: rows = list(csv.DictReader(f))
    summary = {"groups": {}, "presentation_reversals": {}, "full_pipeline": {}}
    grouped = defaultdict(list)
    for r in rows: grouped[(r["model"], r["study"], r["condition"], r["protocol"])].append(r)
    for key, group in grouped.items():
        scored = [r for r in group if r["correct"] != ""]
        losses = [float(r["native_loss"]) for r in scored if r["native_loss"] != ""]
        summary["groups"]["|".join(key)] = {"n": len(group), "accuracy": mean([int(r["correct"]) for r in scored]),
                                                "mean_native_loss": mean(losses)}
    pairs = defaultdict(dict)
    for r in rows:
        if r["position"] in {"canonical", "rotated"}:
            pairs[(r["model"], r["set_id"], r["condition"], r["protocol"], r["repetition"])][r["position"]] = r
    reversal = defaultdict(list); full = defaultdict(list)
    for key, pair in pairs.items():
        if len(pair) != 2: continue
        model, _, condition, protocol, _ = key
        c, z = pair["canonical"], pair["rotated"]
        if c["latent_answer"] != "" and z["latent_answer"] != "":
            reversal[(model, condition, protocol)].append(c["latent_answer"] != z["latent_answer"])
        if protocol == "extract_then_code":
            full[model].append(int(c["correct"] == "1" and z["correct"] == "1"))
    summary["presentation_reversals"] = {"|".join(k): {"n_pairs": len(v), "discordance_rate": mean(v)} for k,v in reversal.items()}
    summary["full_pipeline"] = {m: {"n_sets": len(v), "both_presentations_correct": mean(v)} for m,v in full.items()}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(summary, indent=2)+"\n"); print(json.dumps(summary, indent=2))


if __name__ == "__main__": main()
