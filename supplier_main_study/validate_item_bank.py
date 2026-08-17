"""Fail closed if latent banks, mappings, keys, or constructive proofs are invalid."""
from __future__ import annotations

import json
from collections import Counter

from core import ROOT, LETTERS, metric, read_jsonl, winner


def main():
    errors = []; bank = read_jsonl(ROOT/"data"/"item_bank.jsonl"); tasks = read_jsonl(ROOT/"data"/"prompts.jsonl")
    by_id = {r["set_id"]: r for r in bank}
    for row in bank:
        if len(row["suppliers"]) != 4: errors.append(f'{row["set_id"]}: not four suppliers')
        for supplier in row["suppliers"]:
            total = sum(x["probability"] for x in supplier["outcomes"])
            if abs(total-1) > 1e-9: errors.append(f'{row["set_id"]}: probabilities sum to {total}')
            if len({x["days"] for x in supplier["outcomes"]}) != len(supplier["outcomes"]):
                errors.append(f'{row["set_id"]}: duplicate outcomes')
    for task in tasks:
        if len(task["display_to_latent"]) != 4 or sorted(task["display_to_latent"]) != list(range(4)):
            errors.append(f'{task["task_id"]}: invalid mapping'); continue
        if task.get("objective") and task["set_id"] in by_id:
            latent = winner(by_id[task["set_id"]]["suppliers"], task["objective"])
            expected = "TIE" if latent is None else LETTERS[task["display_to_latent"].index(latent)]
            if task["answer_key"] != expected: errors.append(f'{task["task_id"]}: wrong key')
    worlds = read_jsonl(ROOT/"data"/"nonidentification_worlds.jsonl")
    for a, b in zip(worlds[::2], worlds[1::2]):
        if a["family_id"] != b["family_id"]: errors.append("nonid family ordering mismatch"); continue
        for i in range(4):
            sa = tuple(round(metric(a["suppliers"][i]["outcomes"], o), 8) for o in ("mean","median","sla"))
            sb = tuple(round(metric(b["suppliers"][i]["outcomes"], o), 8) for o in ("mean","median","sla"))
            if sa != sb: errors.append(f'{a["family_id"]}: summaries differ')
        if winner(a["suppliers"], "cost") == winner(b["suppliers"], "cost"):
            errors.append(f'{a["family_id"]}: cost winner does not change')
    report = {"valid": not errors, "errors": errors, "identified_sets": len(bank), "tasks": len(tasks),
              "tasks_by_study": Counter(t["study"] for t in tasks)}
    report["tasks_by_study"] = dict(report["tasks_by_study"])
    (ROOT/"reports").mkdir(exist_ok=True); (ROOT/"reports"/"validation_report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))
    if errors: raise SystemExit(1)


if __name__ == "__main__": main()
