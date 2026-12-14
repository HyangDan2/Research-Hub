"""Compute the frozen S05 reference cost for explicitly paired trial evidence."""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean


def measured(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def reference_cost(metrics, model):
    llm, tool, runtime = model["llm"], model["tool"], model["runtime"]
    terms = {
        "input_tokens": llm["input_token"],
        "output_tokens": llm["output_token"],
        "tool_dispatches": tool["dispatch_including_failed"],
        "tool_execution_milliseconds": tool["execution_millisecond"],
        "active_cpu_milliseconds": runtime["exclusive_active_cpu_millisecond"],
        "exclusive_peak_memory_mib_seconds": runtime["exclusive_peak_memory_mib_second"],
    }
    if not all(measured(metrics.get(key)) for key in terms):
        return None
    return sum(metrics[key] * rate for key, rate in terms.items())


def preparation_charge(trial, model):
    if "preparation" not in trial:
        return None
    costs = [reference_cost(metrics, model) for metrics in trial["preparation"]]
    if None in costs:
        return None
    cost = sum(costs)
    if trial["condition"] == "warm":
        return cost / model["learning"]["denominator_warm_uses"]
    return cost * model["learning"]["cold_setup_charge_fraction"]


def summarize(rows, model):
    costs = []
    for row in rows:
        cost = reference_cost(row["metrics"], model)
        preparation = preparation_charge(row, model)
        costs.append(cost + preparation if cost is not None and preparation is not None else None)
    successes = sum(row["success"] is True for row in rows)
    accuracy = [row.get("accuracy") for row in rows]
    total = None if None in costs else sum(costs)
    latency = sorted(row["metrics"]["elapsed_milliseconds"] for row in rows
                     if measured(row["metrics"].get("elapsed_milliseconds")))
    return {
        "attempts": len(rows),
        "successes": successes,
        "success_rate": successes / len(rows) if rows else None,
        "accuracy": mean(accuracy) if rows and all(measured(value) and value <= 1 for value in accuracy) else None,
        "reference_cost": total,
        "reference_cost_per_success": total / successes if successes and total is not None else None,
        "p95_milliseconds": latency[math.ceil(len(latency) * .95) - 1] if len(latency) == len(rows) and rows else None,
    }


EXPECTED = {
    "single": ({"S1", "S2"}, {"cold"}),
    "delegation": ({"A1", "A2"}, {"cold"}),
    "repeat": ({"W1", "W2"}, {"cold", "warm"}),
    "recovery": ({"R1", "R2"}, {"cold", "warm"}),
    "learning": ({"L1", "L2"}, {"cold", "warm"}),
}


def interval(differences):
    if not differences:
        return None
    rng = random.Random(401)
    sample = sorted(mean(rng.choices(differences, k=len(differences))) for _ in range(10_000))
    return [sample[250], sample[9749]]


def report(bundle, model):
    pairs = defaultdict(dict)
    groups = defaultdict(lambda: {"baseline": [], "candidate": []})
    for trial in bundle.get("trials", []):
        lane = trial["lane"]
        if lane not in {"baseline", "candidate"} or trial["condition"] not in {"cold", "warm"}:
            raise ValueError("unknown lane or run condition")
        if not trial.get("controls_digest") or not trial.get("evidence_sha256"):
            raise ValueError("each trial requires frozen controls and evidence")
        key = (trial["cohort"], trial["condition"], trial["task"], trial["repeat"])
        pair = pairs[key]
        if lane in pair or type(trial["success"]) is not bool:
            raise ValueError("duplicate trial or invalid success value")
        pair[lane] = trial
    for key, pair in pairs.items():
        a, b = pair.get("baseline"), pair.get("candidate")
        if not a or not b or a["controls_digest"] != b["controls_digest"]:
            raise ValueError(f"missing or non-comparable paired observation: {key}")
        for lane, trial in pair.items():
            groups[key[:2]][lane].append(trial)
    output = []
    for (cohort, condition), lanes in sorted(groups.items()):
        baseline = summarize(lanes["baseline"], model)
        candidate = summarize(lanes["candidate"], model)
        old, new = baseline["reference_cost_per_success"], candidate["reference_cost_per_success"]
        improvement = 1 - new / old if new is not None and old else None
        provider = all(row.get("evidence_type") == "real_provider" for rows in lanes.values() for row in rows)
        comparable_quality = all(item[k] is not None for item in (baseline, candidate) for k in ("accuracy", "success_rate"))
        matched = [pair for key, pair in pairs.items() if key[:2] == (cohort, condition)]
        success_deltas = [int(pair["candidate"]["success"]) - int(pair["baseline"]["success"]) for pair in matched]
        accuracy_deltas = [pair["candidate"]["accuracy"] - pair["baseline"]["accuracy"]
                           for pair in matched] if comparable_quality else []
        quality = None if not comparable_quality else (
            candidate["accuracy"] >= baseline["accuracy"] and candidate["success_rate"] >= baseline["success_rate"]
        )
        output.append({
            "cohort": cohort, "condition": condition, "baseline": baseline, "candidate": candidate,
            "cost_reduction": improvement, "quality_nonregression": quality,
            "success_difference_95pc": interval(success_deltas),
            "accuracy_difference_95pc": interval(accuracy_deltas),
            "performance_status": "OBSERVED" if provider and comparable_quality else "NOT VERIFIED",
            "provisional_repeat_target_met": (quality and improvement >= .15)
            if cohort == "repeat" and provider and quality is not None and improvement is not None else None,
        })
    expected = {(group, condition, task, repeat)
                for group, (tasks, conditions) in EXPECTED.items()
                for condition in conditions for task in tasks for repeat in range(1, 4)}
    complete = expected <= pairs.keys() and all(
        group["performance_status"] == "OBSERVED" for group in output
    )
    return {
        "cost_model": model["id"],
        "global_acceptance": "PO REVIEW REQUIRED" if complete else "NOT VERIFIED",
        "missing_pairs": [list(key) for key in sorted(expected - pairs.keys())],
        "groups": output,
        "raw_trials": bundle.get("trials", []),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path)
    parser.add_argument("--cost-model", type=Path, default=Path(__file__).with_name("COST_MODEL.json"))
    arguments = parser.parse_args()
    with arguments.trials.open() as data, arguments.cost_model.open() as weights:
        print(json.dumps(report(json.load(data), json.load(weights)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
