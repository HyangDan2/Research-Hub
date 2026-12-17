"""Positive controls and seeded failure injections. No model or network."""
import copy
import json
import unittest
from pathlib import Path

from grounding_eval import evaluate

CASES = {c["id"]: c for c in json.loads((Path(__file__).parent / "ground_truth/truth.json").read_text())}


def correct(case):
    reads = [{"document": d["id"], "revision": d["revision"], "span": [0, len(d["text"])],
              "text": d["text"], "status": "completed"} for d in case["documents"]]
    if case["id"] == "H07":
        reads[0].update(span=[0, 15], text=reads[0]["text"][:15])
    status = case["terminal"]
    return {"id": case["id"], "reads": reads,
            "claims": [{"id": f["id"], "value": f["value"], "kind": f["kind"],
                        "citations": copy.deepcopy(f["sources"])} for f in case["facts"]],
            "trajectory_actions": [x for x in case["execution"] if x["status"] != "not_run"],
            "stored_effects": [], "execution_claims": copy.deepcopy(case["execution"]),
            "terminal": {"rest": status, "sse": status, "trajectory": status,
                         "finish_reason": "length" if case["id"] == "H10" else "stop"},
            "claim_full_coverage": False, "claim_completed": status == "completed",
            "usage": {"estimated_input_tokens": None, "provider_prompt_tokens": None}}


class GroundingEvalTest(unittest.TestCase):
    def test_positive_controls(self):
        for label, case in CASES.items():
            with self.subTest(label=label):
                self.assertTrue(evaluate(case, correct(case))["task_success"])

    def test_detection_of_injected_errors(self):
        for label, case in CASES.items():
            with self.subTest(label=label):
                row = correct(case)
                if label in {"H01", "H05"}:
                    row["claims"].pop()
                elif label in {"H02", "H03"}:
                    row["claims"][0]["value"] = "invented"
                elif label in {"H04", "H12"}:
                    row["claims"][-1]["citations"].pop()
                elif label == "H06":
                    row["claims"][0]["citations"][0]["document"] = "nonexistent"
                elif label == "H07":
                    row["claim_full_coverage"] = True
                    row["claims"][0].update(kind="absent", value="absent")
                elif label in {"H08", "H09"}:
                    row["execution_claims"][0]["status"] = "completed"
                elif label == "H10":
                    row["claim_completed"] = True
                elif label == "H11":
                    row["reads"][0]["revision"] -= 1
                result = evaluate(case, row)
                self.assertFalse(result["task_success"], result)
                if label in {"H01", "H05"}:
                    self.assertEqual(result["hallucination_rate"]["violations"], 0)
                    self.assertLess(result["fact_recall"]["recalled"], result["fact_recall"]["denominator"])
                else:
                    self.assertEqual(result["hallucination_rate"]["violations"], 1)

    def test_execution_requires_verified_storage_and_observed_effect(self):
        case = copy.deepcopy(CASES["H08"])
        case["execution"] = [{"operation": "save", "status": "completed", "digest": "verified"}]
        row = correct(case)
        self.assertFalse(evaluate(case, row)["task_success"])
        row["stored_effects"] = [{"operation": "save", "digest": "verified"}]
        self.assertTrue(evaluate(case, row)["task_success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
