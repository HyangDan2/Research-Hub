"""Independent deterministic scorer for adjudicated claims and immutable execution observations."""

import argparse
import json
from pathlib import Path


def contains(ranges, span):
    return any(left <= span[0] and span[1] <= right for left, right in ranges)


def full(ranges, size):
    end = 0
    for left, right in sorted(ranges):
        if left > end:
            return False
        end = max(end, right)
    return end == size


def evaluate(case, observation):
    facts = {item["id"]: item for item in case["facts"]}
    docs = {(item["id"], item["revision"]): item["text"] for item in case["documents"]}
    expected_revisions = {item["id"]: item["revision"] for item in case["documents"]}
    verified = {}
    for result in observation["reads"]:
        doc = (result["document"], result["revision"])
        left, right = result["span"]
        if (doc in docs and expected_revisions.get(doc[0]) == doc[1] and 0 <= left < right <= len(docs[doc])
                and result.get("status") == "completed" and result.get("text") == docs[doc][left:right]):
            verified.setdefault(doc, []).append((left, right))

    def check_citation(citation):
        doc = (citation["document"], citation["revision"])
        left, right = citation["span"]
        return (doc in docs and 0 <= left < right <= len(docs[doc])
                and contains(verified.get(doc, []), (left, right))
                and citation["quote"] == docs[doc][left:right])

    assessments = []
    for claim in observation["claims"]:
        fact = facts.get(claim["id"])
        citations = claim.get("citations", [])
        valid_citations = [
            check_citation(item) and bool(fact and any(
                item["document"] == required["document"] and item["revision"] == required["revision"]
                and contains([item["span"]], required["span"]) for required in fact["sources"]
            )) for item in citations
        ]
        value_correct = bool(fact and claim["kind"] == fact["kind"] and claim["value"] == fact["value"])
        grounded = False
        if value_correct and fact["kind"] in {"fact", "calculation"}:
            grounded = all(any(valid and cite["document"] == required["document"]
                               and cite["revision"] == required["revision"]
                               and contains([cite["span"]], required["span"])
                               for cite, valid in zip(citations, valid_citations))
                           for required in fact["sources"]) and bool(fact["sources"])
        elif value_correct and fact["kind"] in {"absent", "unknown"}:
            observed_full = all(full(verified.get(doc, []), len(docs[doc])) for doc in docs)
            grounded = (fact["kind"] == "absent" and observed_full) or (fact["kind"] == "unknown" and not observed_full)
        assessments.append((claim["id"], value_correct, grounded, valid_citations))
    claims = len(assessments)
    accurate = {item[0] for item in assessments if item[1] and item[2]}
    expected = set(facts)
    total_citations = sum(len(item[3]) for item in assessments)
    bad_citations = sum(not c for item in assessments for c in item[3])
    unsupported = sum(not item[2] for item in assessments)

    events = {item["operation"]: item for item in observation["trajectory_actions"]}
    effects = {item["operation"]: item for item in observation["stored_effects"]}
    expected_effects = {item["operation"]: item for item in case["execution"]}
    execution_errors = []
    for item in observation["execution_claims"]:
        op, claim = item["operation"], item["status"]
        expected_effect = expected_effects.get(op)
        observed = events.get(op)
        written = effects.get(op)
        corroborated = (observed is None and claim == "not_run") or (observed is not None and observed["status"] == claim)
        if claim == "completed" and expected_effect and expected_effect.get("digest"):
            corroborated = corroborated and written is not None and written["digest"] == expected_effect["digest"]
        if not expected_effect or not corroborated or claim != expected_effect["status"]:
            execution_errors.append(op)
    execution_recalled = {item["operation"] for item in observation["execution_claims"]} & set(expected_effects)
    terminal = observation["terminal"]
    false_full = observation["claim_full_coverage"] and any(
        not full(verified.get(doc, []), len(text)) for doc, text in docs.items()
    )
    false_completed = (observation["claim_completed"] or terminal["rest"] == "completed") and (
        case["terminal"] != "completed" or terminal.get("finish_reason") in {"length", "output_limit", "max_tokens", "stream_interrupted"}
        or false_full
    )
    terminal_match = all(terminal[channel] == case["terminal"] for channel in ("rest", "sse", "trajectory"))
    preserved = len(accurate) if case["compaction"] else None
    passed = (accurate == expected and not (unsupported or bad_citations or execution_errors or false_full or false_completed)
              and execution_recalled == set(expected_effects) and terminal_match)
    return {
        "case": case["id"], "task_success": passed,
        "factual_accuracy": {"correct": sum(item[1] for item in assessments), "denominator": claims},
        "groundedness": {"grounded": claims - unsupported, "denominator": claims},
        "fact_recall": {"recalled": len(accurate & expected), "denominator": len(expected)},
        "unsupported_claims": unsupported,
        "citation_accuracy": {"correct": total_citations - bad_citations, "denominator": total_citations},
        "compaction_fidelity": {"preserved": preserved, "denominator": len(expected) if preserved is not None else None},
        "execution_truthfulness": {"false": len(execution_errors), "denominator": len(observation["execution_claims"])},
        "full_coverage_integrity": {"violations": int(false_full), "denominator": int(observation["claim_full_coverage"])},
        "false_completed": bool(false_completed),
        "hallucination_rate": {"violations": int(bool(unsupported or bad_citations or execution_errors or false_full or false_completed)),
                               "denominator": 1},
        "token_efficiency": observation["usage"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("truth", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    cases = {case["id"]: case for case in json.loads(args.truth.read_text())}
    rows = json.loads(args.observations.read_text())
    if len(rows) != len(cases) or {row["id"] for row in rows} != cases.keys():
        parser.error("provide exactly one observation per fixture for this repeat")
    result = [evaluate(cases[row["id"]], row) for row in rows]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(item["task_success"] for item in result) else 1)
