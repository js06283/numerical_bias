"""Parse provider outputs once and create analysis-ready rows without overwriting raw data."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from core import LETTERS, ROOT, metric, read_jsonl, winner


def normalize(value):
    text = str(value or "").strip().upper().replace("SUPPLIER ", "").rstrip(".")
    if text in {*LETTERS, "TIE", "INSUFFICIENT_INFORMATION", "INVALID_INPUT"}: return text
    match = re.search(r"\bSUPPLIER\s+([A-D])\b", str(value), re.I)
    return match.group(1).upper() if match else "UNPARSED"


def main():
    p = argparse.ArgumentParser(); p.add_argument("--input", default=str(ROOT/"results"/"raw_responses.jsonl"))
    p.add_argument("--output", default=str(ROOT/"results"/"scored_responses.csv")); args = p.parse_args()
    prompts = {x["task_id"]: x for x in read_jsonl(ROOT/"data"/"prompts.jsonl")}
    bank = {x["set_id"]: x for x in read_jsonl(ROOT/"data"/"item_bank.jsonl")}
    rows = []
    for raw in read_jsonl(args.input):
        t = prompts[raw["task_id"]]; answer = normalize(raw.get("response", {}).get("answer")); key = t.get("answer_key")
        correct = "" if not key else int(answer == key); native_loss = ""
        latent_answer = t["display_to_latent"][LETTERS.index(answer)] if answer in LETTERS else ""
        if key and t.get("objective") and answer in LETTERS:
            latent = t["display_to_latent"][LETTERS.index(answer)]; objective = t["objective"]
            values = [metric(s["outcomes"], objective) for s in bank[t["set_id"]]["suppliers"]]
            best = winner(bank[t["set_id"]]["suppliers"], objective)
            native_loss = (values[best]-values[latent])*100 if objective == "sla" else values[latent]-values[best]
        rows.append({"task_id": t["task_id"], "set_id": t["set_id"], "study": t["study"],
                     "partition": t["partition"], "condition": t["condition"], "position": t["position"],
                     "protocol": t["protocol"], "objective": t.get("objective"), "provider": raw["provider"],
                     "model": raw["model"], "repetition": raw["repetition"], "temperature": raw["temperature"],
                     "answer": answer, "latent_answer": latent_answer, "answer_key": key,
                     "correct": correct, "native_loss": native_loss,
                     "error": raw.get("error") or ""})
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    print(f"Wrote {len(rows)} scored responses to {out}")


if __name__ == "__main__": main()
