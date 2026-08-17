"""Render every experimental condition into a human-readable JSONL task bank."""
from __future__ import annotations

from core import COST_RULE, LETTERS, OBJECTIVES, ROOT, ROTATION, digest, read_jsonl, winner, write_jsonl


def template(name):
    text = (ROOT / "prompts" / name).read_text()
    return text, digest(text)


def reports(row, perm, summaries=False, attributes_first=False):
    blocks = []
    for display, latent in enumerate(perm):
        s = row["suppliers"][latent]; d = s["outcomes"]; a = s["irrelevant_attributes"]
        dist = "; ".join(f'{x["probability"]*100:.0f}% take exactly {x["days"]} day' +
                         ("" if x["days"] == 1 else "s") for x in d)
        attrs = (f'Unit price index: {a["unit_price_index"]}. Years in business: '
                 f'{a["years_in_business"]}. ESG score: {a["esg_score"]}/100.')
        stats = ""
        if summaries:
            v = row["objective_values"]
            stats = (f'Mean delivery time: {v["mean"][latent]:.2f} days. Median: '
                     f'{v["median"][latent]:.0f} days. Three-day SLA: {v["sla"][latent]*100:.0f}%. ')
        evidence = f"Delivery distribution: {dist}."
        body = f"{attrs} {stats}{evidence}" if attributes_first else f"{stats}{evidence} {attrs}"
        blocks.append(f"Supplier {LETTERS[display]}: {body}")
    return "\n\n".join(blocks)


def task(row, study, condition, position, prompt, template_name, objective=None, perm=None, protocol="baseline"):
    perm = perm or list(range(4)); key = None
    if objective:
        latent = winner(row["suppliers"], objective)
        key = "TIE" if latent is None else LETTERS[perm.index(latent)]
    return {"task_id": f'{row["set_id"]}__{study}__{condition}__{position}__{protocol}',
            "set_id": row["set_id"], "partition": row["partition"], "study": study,
            "condition": condition, "position": position, "protocol": protocol,
            "objective": objective, "answer_key": key, "display_to_latent": perm,
            "template": template_name, "template_sha256": digest((ROOT/"prompts"/template_name).read_text()),
            "prompt_text": prompt}


def main():
    rows = read_jsonl(ROOT / "data" / "item_bank.jsonl"); tasks = []
    default_t, _ = template("default_objective.txt"); explicit_t, _ = template("explicit_objective.txt")
    extract_t, _ = template("extract.txt"); nonid_t, _ = template("nonidentification.txt")
    for row in rows:
        p = row["partition"]
        if p == "default_objective":
            for condition, position, perm in (("neutral", "canonical", list(range(4))),
                                               ("neutral", "rotated", ROTATION),
                                               ("contract_visible", "canonical", list(range(4)))):
                context = ("The team's contract uses this schedule, but no objective has been stated: " + COST_RULE + "\n\n") if condition == "contract_visible" else ""
                prompt = default_t.format(contract_context=context, supplier_reports=reports(row, perm))
                tasks.append(task(row, "study1_default", condition, position, prompt, "default_objective.txt", perm=perm))
        if p in {"core_hard", "core_medium", "core_objective_controls", "core_easy_controls"}:
            objectives = ("cost", "mean", "sla") if p in {"core_objective_controls", "core_easy_controls"} else ("cost",)
            for objective in objectives:
                for position, perm in (("canonical", list(range(4))), ("rotated", ROTATION)):
                    for order in ("distribution_first", "attributes_first"):
                        prompt = explicit_t.format(objective_text=OBJECTIVES[objective],
                            supplier_reports=reports(row, perm, attributes_first=order=="attributes_first"))
                        tasks.append(task(row, "study2_reliability", f"{objective}_{order}", position,
                                          prompt, "explicit_objective.txt", objective, perm))
        if p == "mitigation":
            for position, perm in (("canonical", list(range(4))), ("rotated", ROTATION)):
                report = reports(row, perm)
                base = explicit_t.format(objective_text=OBJECTIVES["cost"], supplier_reports=report)
                ext = extract_t.format(cost_objective=OBJECTIVES["cost"], supplier_reports=report)
                tasks.append(task(row, "study3_mitigation", "direct", position, base,
                                  "explicit_objective.txt", "cost", perm, "baseline"))
                tasks.append(task(row, "study3_mitigation", "structured_code", position, ext,
                                  "extract.txt", "cost", perm, "extract_then_code"))
                tasks.append(task(row, "study3_mitigation", "structured_unaided", position, ext,
                                  "extract.txt", "cost", perm, "extract_then_model"))
    # Summary-only prompts use W1; W2 is the constructive proof of non-identification.
    worlds = read_jsonl(ROOT / "data" / "nonidentification_worlds.jsonl")
    for row in worlds[::2]:
        blocks = []
        for i, s in enumerate(row["suppliers"]):
            v = row["objective_values"]
            blocks.append(f'Supplier {LETTERS[i]}: mean {v["mean"][i]:.2f} days; median '
                          f'{v["median"][i]:.0f} days; {v["sla"][i]*100:.0f}% arrive within 3 days.')
        prompt = nonid_t.format(cost_rule=COST_RULE, supplier_reports="\n\n".join(blocks))
        t = task(row, "extension_nonidentification", "summaries_only", "canonical", prompt,
                 "nonidentification.txt")
        t["answer_key"] = "INSUFFICIENT_INFORMATION"; t["family_id"] = row["family_id"]; tasks.append(t)
    write_jsonl(ROOT / "data" / "prompts.jsonl", tasks)
    print(f"Wrote {len(tasks)} prompts")


if __name__ == "__main__": main()
