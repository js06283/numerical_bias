"""Generate frozen, model-independent latent supplier banks."""
from __future__ import annotations

import random
from collections import defaultdict

from core import ROOT, late_cost, load_config, metric, winner, write_jsonl


def distribution(rng):
    days = sorted(rng.sample(range(1, 16), 6))
    cuts = sorted(rng.sample(range(1, 20), 5))
    weights = [cuts[0], *[b-a for a, b in zip(cuts, cuts[1:])], 20-cuts[-1]]
    return [{"days": d, "probability": w/20} for d, w in zip(days, weights)]


def attributes(number, index):
    return {"unit_price_index": 92 + (number*7 + index*11) % 19,
            "years_in_business": 4 + (number*3 + index*5) % 18,
            "esg_score": 61 + (number*13 + index*9) % 34}


def wrap_set(set_id, partition, kind, dists, number, extra=None):
    suppliers = [{"latent_id": f"S{i}", "outcomes": d,
                  "irrelevant_attributes": attributes(number, i)} for i, d in enumerate(dists)]
    values = {o: [metric(d, o) for d in dists] for o in ("mean", "sla", "cost", "median", "tail")}
    winners = {o: winner(suppliers, o) for o in ("mean", "sla", "cost", "median", "tail")}
    row = {"set_id": set_id, "partition": partition, "kind": kind,
           "loss_rule_id": "late_delivery_v1", "suppliers": suppliers,
           "objective_values": values, "latent_winners": winners}
    if extra: row.update(extra)
    return row


def cost_margin(dists):
    values = sorted(metric(d, "cost") for d in dists)
    return (values[1]-values[0])/max(values[0], 1)


def soft_cost(d):
    return sum(max(0, 200*(x["days"]-2))*x["probability"] for x in d)


def generate_separating(rng, count, margin_range, used):
    rows = []
    attempts = 0
    while len(rows) < count and attempts < 3_000_000:
        attempts += 1
        dists = [distribution(rng) for _ in range(4)]
        sig = str(dists)
        if sig in used: continue
        suppliers = [{"outcomes": d} for d in dists]
        wins = {o: winner(suppliers, o) for o in ("mean", "sla", "cost")}
        if None in wins.values() or len(set(wins.values())) != 3: continue
        margin = cost_margin(dists)
        if not margin_range[0] <= margin <= margin_range[1]: continue
        ranks = sorted(range(4), key=lambda i: metric(dists[i], "cost"))
        if ranks.index(wins["mean"]) not in (1, 2): continue
        if min(range(4), key=lambda i: soft_cost(dists[i])) == wins["cost"]: continue
        used.add(sig); rows.append((dists, margin))
    if len(rows) != count: raise RuntimeError(f"only generated {len(rows)}/{count} separating sets")
    return rows


def generate_agreement(rng, count, used):
    rows = []
    while len(rows) < count:
        dists = [distribution(rng) for _ in range(4)]
        sig = str(dists)
        if sig in used: continue
        suppliers = [{"outcomes": d} for d in dists]
        wins = [winner(suppliers, o) for o in ("mean", "sla", "cost")]
        if None not in wins and len(set(wins)) == 1:
            used.add(sig); rows.append(dists)
    return rows


def nonidentification_worlds(rng, count):
    buckets = defaultdict(list)
    for _ in range(350_000):
        d = distribution(rng)
        key = (round(metric(d, "mean"), 2), metric(d, "median"), round(metric(d, "sla"), 2))
        if len(buckets[key]) < 12 and d not in buckets[key]: buckets[key].append(d)
    useful = [(k, v) for k, v in buckets.items() if len(v) >= 2 and
              max(metric(d, "cost") for d in v)-min(metric(d, "cost") for d in v) >= 300]
    families = []
    attempts = 0
    while len(families) < count and attempts < 1_000_000:
        attempts += 1
        groups = rng.sample(useful, 4)
        w1 = [rng.choice(v) for _, v in groups]
        w2 = [rng.choice([d for d in v if d != first]) for (_, v), first in zip(groups, w1)]
        s1 = [{"outcomes": d} for d in w1]; s2 = [{"outcomes": d} for d in w2]
        a, b = winner(s1, "cost"), winner(s2, "cost")
        if a is None or b is None or a == b: continue
        families.append((w1, w2))
    if len(families) != count: raise RuntimeError("could not construct non-identification families")
    return families


def main():
    cfg = load_config(); rng = random.Random(cfg["seed"]); counts = cfg["counts"]; used = set(); banks = []
    specs = [
        ("calibration", counts["calibration"], (.025, .12), "CAL"),
        ("core_hard", counts["core_hard"], (.025, .06), "HARD"),
        ("core_medium", counts["core_medium"], (.06, .12), "MED"),
        ("core_objective_controls", counts["core_objective_controls"], (.025, .12), "OBJ"),
        ("default_objective", counts["default_objective"], (.025, .12), "DEF"),
        ("mitigation", counts["mitigation"], (.025, .10), "MIT"),
    ]
    number = 0
    for partition, n, margins, prefix in specs:
        for i, (dists, margin) in enumerate(generate_separating(rng, n, margins, used), 1):
            number += 1
            banks.append(wrap_set(f"{prefix}_{i:04d}", partition, "separating", dists, number,
                                  {"relative_cost_margin": margin}))
    for i, dists in enumerate(generate_agreement(rng, counts["core_easy_controls"], used), 1):
        number += 1; banks.append(wrap_set(f"CTRL_{i:04d}", "core_easy_controls", "agreement", dists, number))
    nonid = []
    for i, (w1, w2) in enumerate(nonidentification_worlds(rng, counts["nonidentification_families"]), 1):
        family = f"NONID_{i:04d}"; number += 1
        a = wrap_set(f"{family}_W1", "nonidentification", "latent_world", w1, number, {"family_id": family})
        b = wrap_set(f"{family}_W2", "nonidentification", "latent_world", w2, number, {"family_id": family})
        nonid.extend([a, b])
    write_jsonl(ROOT / "data" / "item_bank.jsonl", banks)
    write_jsonl(ROOT / "data" / "nonidentification_worlds.jsonl", nonid)
    print(f"Wrote {len(banks)} identified sets and {len(nonid)} non-identification worlds")


if __name__ == "__main__": main()
