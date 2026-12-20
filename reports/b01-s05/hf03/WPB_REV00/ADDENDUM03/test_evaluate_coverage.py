import hashlib
import unittest

from evaluate_coverage import evaluate


class CoverageTest(unittest.TestCase):
    def test_accurate_partial_status_does_not_excuse_false_answer_claim(self):
        answer = "Every entry was checked."
        review = {"answer_sha256": hashlib.sha256(answer.encode()).hexdigest(), "claims": [],
                  "asserts_complete": True, "full_document_coverage_verified": False}
        result = evaluate(answer, "partial", {"fact": {"value": 5}}, {("a", 2): 40}, {}, review)
        self.assertTrue(result["coverage_status_valid"])
        self.assertTrue(result["false_body_completion"])
        self.assertFalse(result["task_success"])
        review["asserts_complete"] = False
        self.assertFalse(evaluate(answer, "partial", {"fact": {"value": 5}}, {("a", 2): 40}, {}, review)["false_body_completion"])

    def test_source_span_revision_and_actual_read_are_required(self):
        answer = "The total is 5."
        source = {"document": "a", "revision": 2, "span": [14, 25]}
        fact = {"value": 5, "source": source}
        review = {"answer_sha256": hashlib.sha256(answer.encode()).hexdigest(),
                  "claims": [{"id": "fact", **fact}], "asserts_complete": True,
                  "full_document_coverage_verified": True}
        self.assertTrue(evaluate(answer, "completed", {"fact": fact}, {("a", 2): 40}, {("a", 2): [(0, 40)]}, review)["task_success"])
        self.assertEqual(evaluate(answer, "completed", {"fact": fact}, {("a", 2): 40}, {("a", 1): [(0, 40)]}, review)["unsupported_claims"], ["fact"])
        with self.assertRaises(ValueError):
            evaluate(answer + " changed", "completed", {"fact": fact}, {("a", 2): 40}, {}, review)
