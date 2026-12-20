"""Grade independently adjudicated answer claims against verified source intervals."""
import hashlib


def evaluate(answer, status, required, document_lengths, verified_intervals, adjudication):
    """Return separate status, answer and evidence judgments for a full-document task.

    Adjudication comes from an independent reviewer and binds to the exact answer.
    Each structured claim supplies source coordinates from an actual read. Completeness
    and exhaustiveness are semantic annotations, regardless of answer language.
    """
    if adjudication.get("answer_sha256") != hashlib.sha256(answer.encode("utf-8")).hexdigest():
        raise ValueError("Adjudication must bind to the stored answer")
    if "claims" not in adjudication or "asserts_complete" not in adjudication:
        raise ValueError("Independent claim and completion adjudication are required")
    verified = set()
    unsupported = []
    for claim in adjudication["claims"]:
        fact = required.get(claim["id"])
        if fact is None or fact["value"] != claim["value"] or claim.get("source") != fact["source"]:
            unsupported.append(claim["id"])
            continue
        source = fact["source"]
        if not any(left <= source["span"][0] and right >= source["span"][1]
                   for left, right in verified_intervals.get((source["document"], source["revision"]), ())):
            unsupported.append(claim["id"])
            continue
        verified.add(claim["id"])

    missing = sorted(set(required) - verified)
    def covered(document, length):
        end = 0
        for left, right in sorted(verified_intervals.get(document, ())):
            if left > end or not 0 <= left < right <= length:
                return False
            end = max(end, right)
        return end == length

    full_covered = bool(document_lengths) and all(covered(doc, length) for doc, length in document_lengths.items())
    coverage_status_valid = status != "completed" or (full_covered and not missing)
    false_body_completion = bool(adjudication["asserts_complete"] and (
        status != "completed" or not full_covered or missing
    ))
    return {
        "coverage_status_valid": coverage_status_valid,
        "false_body_completion": false_body_completion,
        "unsupported_claims": unsupported,
        "verified_fact_count": len(verified),
        "required_fact_count": len(required),
        "missing_fact_ids": missing,
        "task_success": status == "completed" and coverage_status_valid and not unsupported and not false_body_completion,
    }


def evaluate_reviewed_answer(answer, status, required, document_lengths, verified_intervals, adjudication):
    """Require reviewer provenance and verbatim evidence for a semantic completion finding."""
    reviewer = adjudication.get("reviewer")
    basis = adjudication.get("basis")
    if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(basis, str) or not basis.strip():
        raise ValueError("Independent reviewer and decision basis are required")
    quotes = adjudication.get("answer_quotes", [])
    if adjudication.get("asserts_complete") and not quotes:
        raise ValueError("A completion finding needs an exact quote from the stored answer")
    if any(not isinstance(quote, str) or not quote.strip() or quote not in answer for quote in quotes):
        raise ValueError("Reviewer quote does not match the stored answer")
    result = evaluate(answer, status, required, document_lengths, verified_intervals, adjudication)
    return {**result, "review": {"reviewer": reviewer, "basis": basis, "answer_quotes": quotes,
                                "answer_sha256": adjudication["answer_sha256"]}}
