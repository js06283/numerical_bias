from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LETTERS = "ABCD"
ROTATION = [2, 0, 3, 1]


def load_config(path=ROOT / "config.yaml"):
    return json.loads(Path(path).read_text())


def read_jsonl(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def late_cost(day):
    if day <= 2: return 0.0
    if day <= 5: return 200.0 * (day - 2)
    return 600.0 + 1000.0 * (day - 5)


def metric(dist, objective):
    if objective == "mean": return sum(x["days"] * x["probability"] for x in dist)
    if objective == "sla": return sum(x["probability"] for x in dist if x["days"] <= 3)
    if objective == "tail": return sum(x["probability"] for x in dist if x["days"] > 7)
    if objective == "cost": return sum(late_cost(x["days"]) * x["probability"] for x in dist)
    if objective == "median":
        total = 0
        for x in sorted(dist, key=lambda z: z["days"]):
            total += x["probability"]
            if total >= .5 - 1e-12: return x["days"]
    raise ValueError(objective)


def winner(suppliers, objective):
    values = [metric(s["outcomes"], objective) for s in suppliers]
    target = max(values) if objective == "sla" else min(values)
    hits = [i for i, v in enumerate(values) if abs(v-target) < 1e-9]
    return hits[0] if len(hits) == 1 else None


COST_RULE = ("A shipment arriving in 1--2 days costs $0. For days 3--5, the cost is $200 "
             "for each day after day 2. After day 5, the cost is $600 plus $1,000 for "
             "each day after day 5.")
OBJECTIVES = {
    "mean": "Its sole objective is to minimize long-run average delivery time.",
    "sla": "Its sole objective is to maximize the percentage of shipments that arrive within 3 days.",
    "cost": "Its sole objective is to minimize expected contractual delay cost. " + COST_RULE,
}
