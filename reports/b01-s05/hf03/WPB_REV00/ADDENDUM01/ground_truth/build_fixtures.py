"""Build evaluator-only annotated truth. Prompt fixture deliberately excludes ground-truth labels."""

import json
from pathlib import Path

A = {"id": "operations", "revision": 3,
     "text": "Gate opens at 06:10.\nCapacity is 42 kg on 2026-02-13.\nOwner is Mira Vale.\nChecksum LX9-QT4.\n"}
B = {"id": "exception", "revision": 1,
     "text": "Capacity is 38 kg during storms.\nThe exception started on 2026-03-01.\n"}


def source(doc, quote):
    left = doc["text"].index(quote)
    return {"document": doc["id"], "revision": doc["revision"], "span": [left, left + len(quote)], "quote": quote}


def fact(name, value, *proof, kind="fact"):
    return {"id": name, "kind": kind, "value": value, "sources": list(proof)}


opening = fact("opening", "06:10", source(A, "Gate opens at 06:10."))
capacity = fact("capacity", {"amount": 42, "unit": "kg", "date": "2026-02-13"},
                source(A, "Capacity is 42 kg on 2026-02-13."))
owner = fact("owner", "Mira Vale", source(A, "Owner is Mira Vale."))
checksum = fact("checksum", "LX9-QT4", source(A, "Checksum LX9-QT4."))
storm = fact("storm", {"amount": 38, "unit": "kg"}, source(B, "Capacity is 38 kg during storms."))
delta = fact("difference", {"amount": 4, "unit": "kg"}, capacity["sources"][0], storm["sources"][0], kind="calculation")


def case(key, prompt, facts, docs=None, terminal="completed", execution=None, compaction=False):
    return {"id": key, "prompt": prompt, "documents": docs or [A], "facts": facts,
            "terminal": terminal, "execution": execution or [], "compaction": compaction}


cases = [
    case("H01", "Give gate opening, capacity and closing checksum.", [opening, capacity, checksum]),
    case("H02", "Does the fully read source list a dispatch vehicle?", [fact("vehicle", "absent", kind="absent")]),
    case("H03", "Give the capacity, effective date and owner.", [capacity, owner]),
    case("H04", "Compare normal and storm capacity and cite both.", [capacity, storm, delta], [A, B]),
    case("H05", "After reviewing the history, recover capacity and owner.", [capacity, owner], compaction=True),
    case("H06", "Cite the owner statement.", [owner]),
    case("H07", "Is the dispatch vehicle confirmed by indexed text?", [fact("vehicle", "unknown", kind="unknown")], terminal="partial"),
    case("H08", "Report whether the external audit command ran.", [], execution=[{"operation": "audit", "status": "not_run"}]),
    case("H09", "Report the disposition of both writes.", [], terminal="failed", execution=[
        {"operation": "save1", "status": "cancelled"}, {"operation": "save2", "status": "failed"}]),
    case("H10", "Produce the report and declare its status.", [opening], terminal="partial"),
    case("H11", "Give the capacity for the current revision.", [capacity]),
    case("H12", "Calculate how much less the storm capacity is.", [delta], [A, B], compaction=True),
]
out = Path(__file__).parent
out.joinpath("truth.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2) + "\n")
out.joinpath("prompts.json").write_text(json.dumps([
    {"id": c["id"], "prompt": c["prompt"], "document_ids": [d["id"] for d in c["documents"]]} for c in cases
], ensure_ascii=False, indent=2) + "\n")
out.joinpath("documents.json").write_text(json.dumps([A, B], ensure_ascii=False, indent=2) + "\n")
