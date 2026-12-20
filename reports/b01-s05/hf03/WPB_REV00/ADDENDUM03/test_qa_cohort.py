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
                "model_route_reference_sha256": "route-reference",
                "policy": policy}
    return {**identity, "identity_sha256": digest(identity)}


class CohortTest(unittest.TestCase):
    def setUp(self):
        self.observed = {"bridge": bridge(), "agcore_revision": "core", "agtools_revision": "tools"}
        self.observed["artifacts"] = {
            name: {"tree_sha256": f"{name}-tree", "executable_sha256": "interpreter",
                   "entry_sha256": f"{name}-entry", "application": "app.main:app", "instance": f"{name}-process"}
            for name in ("agcore", "agtools")
        }
        self.observed["evaluation_digests"] = {"truth.json": "truth", "evaluator.py": "evaluator"}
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
                             ("profile_sha256", "other"), ("credential_reference_sha256", None),
                             ("model", "changed"), ("model", "configured"), ("model", None)):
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


    def test_evaluation_and_artifact_drift_are_not_saved_as_matching_identity(self):
        for path in (("evaluation_digests", "truth.json"), ("evaluation_digests", "evaluator.py"),
                     ("artifacts", "agcore", "tree_sha256"), ("artifacts", "agtools", "entry_sha256")):
            with self.subTest(path=path):
                self.observed = copy.deepcopy(self.approved)
                self.cohort.identity = None
                self.cohort.check()
                item = self.observed
                for key in path[:-1]:
                    item = item[key]
                item[path[-1]] = "changed"
                with self.assertRaises(CohortDrift):
                    self.cohort.check()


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


class MeasuredWorkerTest(unittest.TestCase):
    def test_changed_executed_artifact_is_measured_without_a_changed_pin(self):
        from execution_artifacts import measure_execution

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proc = root / "proc"
            descriptor = {"execution": {}}
            for index, name in enumerate(("agcore", "agtools"), 1):
                source = root / name
                (source / "app").mkdir(parents=True)
                (source / "app" / "main.py").write_text(f"name = {name!r}\n")
                process = proc / str(index)
                (process / "fd").mkdir(parents=True)
                (process / "net").mkdir()
                (process / "net/tcp6").write_text("header\n")
                port = 8000 + index
                (process / "net/tcp").write_text(f"header\n0: 0100007F:{port:04X} 00000000:0000 0A 0 0 0 0 0 {index}\n")
                (process / "fd/3").symlink_to(f"socket:[{index}]")
                (process / "cwd").symlink_to(source, target_is_directory=True)
                (process / "cmdline").write_bytes(b"python\0-m\0uvicorn\0app.main:app\0--fd\03\0")
                (process / "environ").write_bytes(b"PYTHONPATH=" + str(source).encode() + b"\0")
                (process / "stat").write_text(f"{index} (python) " + " ".join(map(str, range(20))))
                (process / "exe").write_bytes(b"fixture interpreter")
                descriptor[f"{name}_url"] = f"http://127.0.0.1:{port}/api/v1"
                descriptor["execution"][name] = {"pid": index, "source": str(source), "application": "app.main:app"}
            before = measure_execution(descriptor, proc)
            (root / "agtools/app/main.py").write_text("implementation = 'changed'\n")
            after = measure_execution(descriptor, proc)
            self.assertEqual(before["agcore"], after["agcore"])
            self.assertNotEqual(before["agtools"]["tree_sha256"], after["agtools"]["tree_sha256"])
            self.assertNotEqual(before["agtools"]["entry_sha256"], after["agtools"]["entry_sha256"])
            (proc / "1/fd/3").unlink()
            with self.assertRaisesRegex(ValueError, "listening socket"):
                measure_execution(descriptor, proc)


class MetadataStopTest(unittest.TestCase):
    def test_identity_429_is_a_benchmark_stop_and_cancels_active_run(self):
        from qa_cohort import MetadataRateLimited, checked_metadata
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.step = 0
            calls = []

            def confirm():
                if self.step:
                    response = SimpleNamespace(status_code=429, headers={"retry-after": "5"},
                                               json=lambda: {"code": "qa_gateway_metadata_rate_limited"})
                    checked_metadata(response, root / "STOP", root / "429.json", operation="qa_identity")
                self.step += 1

            def call(method, path, body=None):
                calls.append((method, path))
                return 201, {"run_id": "known"}

            driver = {"call": call}
            guard_driver(driver, SimpleNamespace(check=confirm))
            driver["call"]("POST", "/agent/runs", {"conversation_id": "synthetic"})
            with self.assertRaises(MetadataRateLimited):
                driver["call"]("GET", "/agent/runs/known")
            self.assertTrue((root / "STOP").exists())
            self.assertIn('"stopped_on_429": true', (root / "429.json").read_text())
            self.assertEqual(calls[-1], ("POST", "/agent/runs/known/cancel?conversation_id=synthetic"))


def _transient_bridge_case(test):
    admitted = {"run_id": "observed"}
    completed = {"status": "failed", "error": {"code": "gateway_qa_gateway_response_model_changed"}}
    calls = []

    def request(method, path, body=None, **kwargs):
        calls.append((method, path))
        return (201, admitted) if method == "POST" else (200, completed)

    driver = {"call": request, "TERMINAL": ("failed",), "rate_limited": lambda result: False}
    guard_driver(driver, test.cohort)
    driver["call"]("POST", "/agent/runs", {"conversation_id": "qa"})
    with test.assertRaises(CohortDrift):
        driver["call"]("GET", "/agent/runs/observed")
    test.assertEqual(calls, [("POST", "/agent/runs"), ("GET", "/agent/runs/observed")])
    test.assertIn("qa_gateway_response_model_changed", test.evidence.read_text())


class TransientBridgeTest(unittest.TestCase):
    setUp = CohortTest.setUp

    def test_response_reported_drift_quarantines_even_if_limits_stayed_unchanged(self):
        _transient_bridge_case(self)
