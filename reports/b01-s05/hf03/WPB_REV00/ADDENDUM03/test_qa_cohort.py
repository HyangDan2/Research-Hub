import copy
import tempfile
import unittest
from pathlib import Path

from qa_cohort import Cohort, CohortDrift, digest, guard_driver


def bridge():
    policy = {"requests_per_minute": 30, "min_spacing_seconds": 2}
    identity = {"bridge_source_sha256": "source", "profile_sha256": "profile", "policy_sha256": digest(policy),
                "credential_reference_sha256": "reference", "route": "qa", "route_version": 3,
                "gateway_revision": 9, "engine": "provider", "model": "model", "bridge_instance": "instance",
                "policy": policy}
    return {**identity, "identity_sha256": digest(identity)}


class CohortTest(unittest.TestCase):
    def setUp(self):
        self.observed = {"bridge": bridge(), "agcore_revision": "core", "agtools_revision": "tools"}
        self.approved = copy.deepcopy(self.observed)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.evidence = Path(directory.name) / "quarantine.json"
        self.cohort = Cohort(self.approved, lambda: copy.deepcopy(self.observed), self.evidence)

    def change_bridge(self, **fields):
        updated = self.observed["bridge"]
        updated.pop("identity_sha256")
        updated.update(fields)
        updated["identity_sha256"] = digest(updated)

    def test_first_run_blocks_source_profile_route_and_missing_credential(self):
        for field, value in (("bridge_source_sha256", "other"), ("route_version", 4),
                             ("profile_sha256", "other"), ("credential_reference_sha256", None)):
            with self.subTest(field=field):
                self.observed["bridge"] = bridge()
                self.change_bridge(**{field: value})
                calls = []
                driver = {"call": lambda *args, **kwargs: calls.append(args)}
                guard_driver(driver, self.cohort)
                with self.assertRaises(CohortDrift):
                    driver["call"]("POST", "/agent/runs", {"conversation_id": "synthetic"})
                self.assertEqual(calls, [])

    def test_changed_instance_cancels_only_admitted_run_and_quarantines(self):
        calls = []

        def request(method, path, body=None, **kwargs):
            calls.append((method, path))
            return 201, {"run_id": "observed"}

        driver = {"call": request, "TERMINAL": ("completed",)}
        guard_driver(driver, self.cohort)
        driver["call"]("POST", "/agent/runs", {"conversation_id": "qa"})
        self.change_bridge(bridge_instance="new-instance")
        with self.assertRaises(CohortDrift):
            driver["call"]("GET", "/agent/runs/observed")
        self.assertEqual(calls, [("POST", "/agent/runs"), ("POST", "/agent/runs/observed/cancel?conversation_id=qa")])
        self.assertTrue(self.evidence.is_file())


class RateLimitTest(unittest.TestCase):
    def test_http_429_latches_before_next_run_and_retains_raw_error(self):
        from email.message import Message
        from io import BytesIO
        from unittest.mock import patch
        from urllib.error import HTTPError

        from qa_cohort import qa_runtime_call

        class RateLimited(RuntimeError):
            pass

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            recorded = []
            driver = {
                "BASE": "http://offline.invalid", "HDR": {}, "OUT": output, "STOP": output / "stop",
                "RateLimited": RateLimited, "write_json": lambda path, data: recorded.append(data),
            }
            headers = Message()
            headers["Retry-After"] = "7"
            error = HTTPError("http://offline.invalid", 429, "limited", headers, BytesIO(b'{"code":"synthetic_upstream"}'))
            with patch("qa_cohort.urlopen", side_effect=error) as transport:
                call = qa_runtime_call(driver)
                for _ in range(2):
                    with self.assertRaises(RateLimited):
                        call("POST", "/agent/runs", {})
                self.assertEqual(transport.call_count, 1)
                self.assertEqual(recorded[0]["body"], {"code": "synthetic_upstream"})
                self.assertEqual(recorded[0]["retry_after"], "7")
                self.assertTrue(driver["STOP"].is_file())
