"""QA-only launcher and cohort guard. The approved manifest comes from the PO."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


from execution_artifacts import measure_execution


class MetadataRateLimited(RuntimeError):
    """An actual 429 during read-only identity/admission verification."""


def checked_metadata(response, stop_file, evidence, *, operation):
    if response.status_code == 429:
        stop_file.touch(exist_ok=True)
        try:
            body = response.json()
        except ValueError:
            body = None
        # The private bridge contract exposes only a stable code. Never store an upstream body.
        code = body.get("code") if isinstance(body, dict) else None
        if not isinstance(code, str) or not code.replace("_", "").isalnum() or len(code) > 60:
            code = None
        retry_after = response.headers.get("retry-after", "")
        evidence.write_text(json.dumps({"stopped_on_429": True, "source": operation, "http_status": 429,
                                        "code": code, "retry_after": retry_after if retry_after.isdecimal() else None}, indent=2))
        raise MetadataRateLimited(operation)
    response.raise_for_status()
    return response.json()


def evaluation_digests(root):
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (*sorted((root / "ADDENDUM01" / "ground_truth").glob("*.json")),
                     root / "ADDENDUM01" / "grounding_eval.py",
                     root / "ADDENDUM03" / "evaluate_coverage.py",
                     root / "ADDENDUM03" / "execution_artifacts.py",
                     root / "ADDENDUM03" / "qa_cohort.py")
    }


class CohortDrift(RuntimeError):
    """Approval identity cannot be established or changed after admission."""


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


class Cohort:
    """Pin the measured bridge instance for the duration of this benchmark."""

    def __init__(self, approved, measure, evidence_path):
        self.approved = approved
        self.measure = measure
        self.evidence_path = evidence_path
        self.identity = None

    def check(self):
        try:
            observed = self.measure()
            bridge = observed["bridge"]
            canonical = {key: value for key, value in bridge.items() if key != "identity_sha256"}
            fields = ("bridge_source_sha256", "profile_sha256", "policy_sha256", "credential_reference_sha256",
                      "route", "route_version", "gateway_revision", "engine", "model", "model_route_reference_sha256")
            expected = self.approved["bridge"]
            if (bridge.get("identity_sha256") != digest(canonical)
                    or bridge["policy_sha256"] != digest(bridge["policy"])
                    or any(expected.get(field) is None or expected[field] != bridge.get(field) for field in fields)
                    or bridge["model"] in {"configured", "unknown"}
                    or not bridge["bridge_instance"]
                    or (expected.get("bridge_instance") is not None
                        and expected["bridge_instance"] != bridge["bridge_instance"])
                    or not self.approved.get("evaluation_digests")
                    or self.approved["evaluation_digests"] != observed["evaluation_digests"]
                    or not self._artifacts_approved(observed["artifacts"])
                    or bridge["policy"]["requests_per_minute"] != 30
                    or bridge["policy"]["min_spacing_seconds"] < 2
                    or any(not self.approved.get(field) or self.approved[field] != observed.get(field)
                           for field in ("agcore_revision", "agtools_revision"))
                    or (self.identity is not None and self.identity != observed)):
                raise CohortDrift("Observed candidate or QA route differs from the approved cohort.")
        except (CohortDrift, OSError, ValueError, KeyError, TypeError) as exc:
            self.evidence_path.write_text(json.dumps({"status": "quarantined", "reason": str(exc) if isinstance(
                exc, CohortDrift) else type(exc).__name__}, indent=2))
            raise CohortDrift("Benchmark cohort quarantined.") from None
        self.identity = observed
        return observed


    def quarantine(self, reason):
        self.evidence_path.write_text(json.dumps({"status": "quarantined", "reason": reason}, indent=2))
        raise CohortDrift("Benchmark cohort quarantined.")

    def _artifacts_approved(self, artifacts):
        expected = self.approved["artifacts"]
        return all(
            all(expected[name].get(field) and expected[name][field] == artifacts[name].get(field)
                for field in ("tree_sha256", "executable_sha256", "entry_sha256", "application"))
            and artifacts[name].get("instance")
            for name in ("agcore", "agtools")
        )


def qa_runtime_call(driver):
    """Retain the raw QA error before setting the single benchmark-wide 429 stop."""
    def request(method, path, body=None, raw=None, ctype="application/json", timeout=120):
        if method == "POST" and path == "/agent/runs" and driver["STOP"].exists():
            raise driver["RateLimited"]("Benchmark-wide 429 stop already recorded.")
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        headers = {**driver["HDR"], "Content-Type": ctype}
        req = Request(driver["BASE"] + path, method=method, data=data, headers=headers)
        try:
            with urlopen(req, timeout=timeout) as response:
                return response.status, json.loads(response.read() or b"null")
        except HTTPError as err:
            wire = err.read(8192).decode(errors="replace")
            try:
                detail = json.loads(wire)
            except ValueError:
                detail = wire
            if err.code == 429:
                driver["STOP"].touch(exist_ok=True)
                driver["write_json"](driver["OUT"] / "http-429.json", {
                    "http_status": err.code, "method": method, "path": path,
                    "retry_after": err.headers.get("Retry-After"), "body": detail,
                })
                raise driver["RateLimited"](f"HTTP 429 on {method} {path}") from None
            return err.code, detail

    return request


def guard_driver(driver, cohort):
    original = driver["call"]
    active = {}
    bridge_drift_codes = {"qa_gateway_identity_changed", "qa_gateway_model_identity_changed",
                          "qa_gateway_policy_mismatch", "qa_gateway_response_model_changed"}

    def checked_call(method, path, body=None, **kwargs):
        is_start = method == "POST" and path == "/agent/runs"
        is_poll = method == "GET" and path.startswith("/agent/runs/")
        if is_start or is_poll:
            try:
                cohort.check()
            except (MetadataRateLimited, CohortDrift):
                if active:
                    original("POST", f"/agent/runs/{active['id']}/cancel?"
                             + urlencode({"conversation_id": active["conversation"]}))
                raise
        status, result = original(method, path, body, **kwargs)
        if is_start and status in (200, 201, 202):
            active.update(id=result["run_id"], conversation=body["conversation_id"])
        if is_poll and isinstance(result, dict) and result.get("status") in driver["TERMINAL"]:
            # Preserve terminal 429 detection in the existing driver even if metadata also changes.
            if not driver["rate_limited"](result):
                error = result.get("error") or {}
                codes = [error.get("code"), *(item.get("error") for item in result.get("model_usage") or ())]
                active.clear()
                for code in codes:
                    if isinstance(code, str) and code.removeprefix("gateway_") in bridge_drift_codes:
                        cohort.quarantine(f"Bridge reported drift: {code}")
                cohort.check()
            active.clear()
        return status, result

    driver["call"] = checked_call


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--approval", required=True, type=Path)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    approved = json.loads(args.approval.read_text())
    if approved.get("live_approved") is not True or not approved.get("po_approval_url"):
        parser.error("A recorded PO Live approval is required")
    if not args.out.parent.is_dir() or Path(os.environ["WPB_BENCH_STOP"]).exists():
        parser.error("The output parent must exist and the stop marker must be absent")

    import httpx

    # The bridge acts on the existing private QA socket. The token never enters artifact data.
    transport = httpx.HTTPTransport(uds=os.environ["AGCORE_GATEWAY_SOCKET"], retries=0)
    token = Path(os.environ["AGCORE_GATEWAY_TOKEN_FILE"]).read_text().strip()
    pinned = Path(os.environ["WPB_QA_DATA"]) / ".qa-upstreams.json"
    descriptor = Path("/run/hd2ai-beta-qa-upstreams/upstreams.json")
    stop_file = Path(os.environ["WPB_BENCH_STOP"])
    stopped = args.out.with_name(args.out.name + ".429.json")
    evidence_root = Path(__file__).resolve().parents[1]
    quarantine = args.out.with_name(args.out.name + ".quarantined.json")
    if quarantine.exists():
        parser.error("A quarantined cohort requires a new approved execution directory")
    with httpx.Client(transport=transport, base_url="http://qa-gateway.invalid", trust_env=False,
                      headers={"Authorization": f"Bearer {token}"}) as client:
        route = approved["bridge"]["route"]

        def measure():
            try:
                response = client.get(f"/internal/{route}/limits")
                observed = checked_metadata(response, stop_file, stopped, operation="qa_identity")["qa_identity"]
            except httpx.HTTPError as exc:
                raise CohortDrift("QA bridge metadata rejected the request.") from exc
            lock = json.loads(pinned.read_text())
            live_descriptor = json.loads(descriptor.read_text())
            if live_descriptor.get("model_mode") != "gateway":
                raise CohortDrift("The observed runtime is not using the QA bridge.")
            return {"agcore_revision": lock["agcore_revision"], "agtools_revision": lock["agtools_revision"],
                    "bridge": observed, "artifacts": measure_execution(live_descriptor),
                    "evaluation_digests": evaluation_digests(evidence_root)}

        cohort = Cohort(approved, measure, quarantine)
        try:
            identity = cohort.check()
        except MetadataRateLimited:
            raise SystemExit(42) from None
        started = time.time()
        script = Path(__file__).resolve().parents[1] / "ADDENDUM02" / "LIVE" / "benchmark.py"
        sys.argv = [str(script), str(args.corpus), str(args.out), "B1", "3"]
        archived = runpy.run_path(str(script))
        driver = archived["main"].__globals__
        driver["call"] = qa_runtime_call(driver)
        guard_driver(driver, cohort)
        summary = driver["SUMMARY"]
        summary.pop("gateway_revision", None)
        summary.pop("route_version", None)
        summary.pop("route", None)
        summary["cohort_identity"] = identity
        summary["evaluation_digests"] = identity["evaluation_digests"]
        driver["save_summary"]()
        try:
            driver["main"]("B1", 3)
            cohort.check()
            response = client.get(f"/internal/{route}/admission", params={"after": started})
            admission = checked_metadata(response, stop_file, stopped, operation="qa_admission")
        except (driver["RateLimited"], MetadataRateLimited) as exc:
            stop_file.touch(exist_ok=True)
            summary.update(stopped_on_429=True, stop_reason=str(exc))
            driver["save_summary"]()
            raise SystemExit(42) from None
        if admission.get("qa_identity") != identity["bridge"]:
            quarantine.write_text(json.dumps({"status": "quarantined", "reason": "admission identity changed"}))
            raise CohortDrift("QA admission identity differs from the benchmark cohort.")
        driver["write_json"](args.out / "bridge-admission.json", admission)
        failures = [row for row in summary["runs"] if row["status"] != "completed"
                    or row["codes_found"] != row["codes_expected"]
                    or not row["document_coverage"] or any(doc.get("ratio") != 1 for doc in row["document_coverage"])
                    or row["estimated_input_tokens"] is None or row["estimated_input_tokens"] > 161000]
        summary["provider_usage_evidence_gaps"] = [
            row["run_id"] for row in summary["runs"]
            if row.get("provider_prompt_tokens") is None or row.get("provider_output_tokens") is None
        ]
        summary["b1_prerequisites_met"] = len(summary["runs"]) == 3 and not failures
        # Coverage and independent assertions must still be scored from the actual evidence.
        driver["save_summary"]()


if __name__ == "__main__":
    main()
